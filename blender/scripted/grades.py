"""Roads at heights of their own: the ground under and beside them (the plan's `roadworks`).

The ground is one height field from the 2017 LiDAR. Where a road was built after it, or crosses
over another, the plan gives the road's height along its centre (`profiles`: [x, y, z] points) and
the ground follows that: exactly on the road, and sloping from its edges back to the LiDAR, or
falling straight down where the plan has a retaining wall (`walls`: lines on the road's edge).
Inside a `graded` ring the LiDAR shows a bank that is gone (it was flown before the roads were
rebuilt): the ground there is nearly level with the lowest road beside it. Beside a road in a cut
(`cuts`: lines on its edge, each with a `slope` in metres out per metre up) the hill may stand
steeper than an earth bank, as the LiDAR has it. Where a road ends on ground that the neighbour
draws at another height, or tilted across the road, it leans into it (`ends`: the end's line with
the metres to add at each side, and how far back it begins, `over`). A bridge's deck is not ground
(roadworks.py builds it): the ground there is the `unders` ring, at the height of what runs below.

Where two roads meet edge to edge at different heights, or the paving between them lies in neither,
the paving is evened out (`Even`): heights spread through the paving, never across a gap in it, so a
deck's end and the road below it do not pull on each other.

Numpy only, tested without Blender (tests/py/test_grades.py).
"""

import geom
import numpy as np
from terrain import _edge_distance, _inside, near_edges

SLOPE = 2.0  # metres out per metre of height: an earth bank beside a road
GRADED = 20.0  # the same up from a road, inside a `graded` ring
WALL = 0.04  # the same behind a retaining wall: the face is hidden inside the wall
EDGE = 4.0  # metres from the footprint's edge over which roads and banks give way to the neighbour
ON = 0.02  # metres: a point this close to a ring's outline is on it


def along(profile, x, y):
    """Height of a profile ([[x, y, z], ...]) at each point: at the nearest point of its line."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    shape, x, y = x.shape, x.ravel(), y.ravel()
    p, z = np.asarray([q[:3] for q in profile], float), np.empty(len(x))
    for k, e in near_edges(p[:-1, :2], p[1:, :2], x, y):
        t, d = _to_edges(p[e, :2], p[e + 1, :2], x[k], y[k])
        nearest = np.argmin(d, 1)[:, None]
        rise = p[e, 2] + t * (p[e + 1, 2] - p[e, 2])
        z[k] = np.take_along_axis(rise, nearest, 1)[:, 0]
    return z.reshape(shape)


def _line_distance(path, x, y):
    """Distance from each point to an open line."""
    p, out = np.asarray(path, float), np.empty(len(x))
    for k, e in near_edges(p[:-1], p[1:], x, y):
        out[k] = _to_edges(p[e], p[e + 1], x[k], y[k])[1].min(1)
    return out


def _to_edges(a, b, x, y):
    """For every point (rows) and edge a to b (columns): how far along the edge the point's nearest
    place lies, 0 to 1, and its distance."""
    d = b - a
    px, py = x[:, None] - a[:, 0], y[:, None] - a[:, 1]
    t = np.clip((px * d[:, 0] + py * d[:, 1]) / (d * d).sum(1), 0.0, 1.0)
    return t, np.hypot(px - t * d[:, 0], py - t * d[:, 1])


def _on(ring, x, y):
    """Whether each point is inside a closed ring or on its outline (ON)."""
    on = _inside(ring, x, y)
    # the outline, a point every 2 m, marks the 4 m squares it passes and those round them: only
    # points there can be on it
    line = np.floor(np.array([p[:2] for p in geom.resample(ring, 2.0, True)]) / 4).astype(int)
    low = line.min(0) - 1
    near = np.zeros(line.max(0) - low + 2, bool)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            near[line[:, 0] - low[0] + di, line[:, 1] - low[1] + dj] = True
    i, j = (np.floor(v / 4).astype(int) - o for v, o in zip((x, y), low, strict=True))
    k = (i >= 0) & (j >= 0) & (i < near.shape[0]) & (j < near.shape[1]) & ~on
    k[k] = near[i[k], j[k]]
    k = np.flatnonzero(k)
    on[k] = _edge_distance(ring, x[k], y[k]) < ON
    return on


LEVEL = 1.5  # metres: paint this near the paving's height lies on it, further off it is on a deck
STEEP = 0.09  # metres per metre: paving steeper than this is a step between two roads
REACH = 9  # metres round a step in which the paving is evened out
SPREAD = 160  # rounds of averaging with the neighbours: a step runs out over about this ** 0.5 m


def _shifted(a, fill):
    """The four neighbours of every cell of a grid."""
    out = []
    for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
        b = np.roll(a, step, axis)
        edge = [slice(None), slice(None)]
        edge[axis] = 0 if step == 1 else -1
        b[tuple(edge)] = fill
        out.append(b)
    return out


class Even:
    """Paving on a 1 m grid, evened out near its steps. `mask`: paved cells; `z`: the roads'
    heights there, nan where no road gives one."""

    def __init__(self, x0, y0, mask, z):
        self.x0, self.y0 = x0, y0
        z = np.where(mask, z, np.nan)
        for _ in range(60):  # paving no road covers (a curb return): the mean of its neighbours
            todo = mask & np.isnan(z)
            if not todo.any():
                break
            near = np.stack(_shifted(z, np.nan))
            ok = np.isfinite(near)
            mean = np.where(ok, near, 0).sum(0) / np.maximum(ok.sum(0), 1)
            z = np.where(todo & ok.any(0), mean, z)
        known = np.isfinite(z)
        steep = np.zeros(z.shape, bool)
        for b in _shifted(z, np.nan):
            steep |= known & np.isfinite(b) & (np.abs(np.nan_to_num(z - b)) > STEEP)
        part = steep.astype(float)
        for _ in range(REACH):  # 1 at a step, falling to 0 over REACH metres of paving
            part = np.maximum(
                part, np.where(known, np.stack(_shifted(part, 0)).max(0) - 1 / REACH, 0)
            )
        part = part * part * (3 - 2 * part)
        s = np.where(known, z, 0.0)
        for _ in range(SPREAD):
            flow = np.zeros(z.shape)
            for b, k in zip(_shifted(s, 0.0), _shifted(known, False), strict=True):
                flow += np.where(k, b - s, 0.0)
            s = s + np.where(known, 0.24 * np.minimum(part * 2, 1), 0.0) * flow
        self.z, self.known = s, known
        self.off = np.where(known, s - np.where(known, z, 0.0), 0.0)
        # beside the paving the ground moves with it, less and less over 6 m
        off, have = self.off.copy(), known.astype(float)
        for _ in range(6):
            around = np.stack(_shifted(off, 0.0)).sum(0) / np.maximum(
                np.stack(_shifted((have > 0).astype(float), 0.0)).sum(0), 1
            )
            off = np.where(have > 0, off, around * 0.75)
            have = np.maximum(have, np.stack(_shifted(have, 0.0)).max(0))
        self.beside = off
        self.part = np.where(known, part, 0.0)

    def at(self, grid, x, y):
        """The grid between its cells' middles, from the paved cells only (nan where none is)."""
        fx, fy = np.asarray(x) - self.x0 - 0.5, np.asarray(y) - self.y0 - 0.5
        i, j = np.floor(fx).astype(int), np.floor(fy).astype(int)
        total, weight = np.zeros(len(fx)), np.zeros(len(fx))
        every = grid is self.beside
        for di in (0, 1):
            for dj in (0, 1):
                a, b = i + di, j + dj
                ok = (a >= 0) & (b >= 0) & (b < grid.shape[0]) & (a < grid.shape[1])
                a, b = np.where(ok, a, 0), np.where(ok, b, 0)
                w = np.abs(1 - di - (fx - i)) * np.abs(1 - dj - (fy - j)) + 1e-9
                w = np.where(ok & (every | self.known[b, a]), w, 0.0)
                total, weight = total + w * grid[b, a], weight + w
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(weight > 0, total / weight, np.nan)


class Grades:
    """`works`: the plan's roadworks (profiles, roads, unders, walls, cuts, ends, graded)."""

    def __init__(self, works, paving=()):
        """`paving`: the surfaces ({"ring", "holes"}) the roads make together."""

        def ring(r):
            return [p[:2] for p in geom.expand(r, True)]

        self.profiles = works["profiles"]
        self.roads = [(ring(r["ring"]), self.profiles[r["profile"]]) for r in works["roads"]]
        self.unders = [(ring(r["ring"]), self.profiles[r["profile"]]) for r in works["unders"]]
        self.graded = [ring(r["ring"]) for r in works.get("graded", [])]
        self.walls = [[p[:2] for p in w["path"]] for w in works.get("walls", [])]
        self.ends = [(np.asarray(e["path"], float), e["over"]) for e in works.get("ends", [])]
        self.cuts = [([p[:2] for p in c["path"]], c["slope"]) for c in works.get("cuts", [])]

        self.paving, self.even = [s for s in paving if s["ring"]], None
        if self.paving:
            self.even = self._even()

    def height(self, profile, x, y):
        """A road's own height at each point, its lean into the ground at its ends included."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        return along(profile, x, y) + self._lean(x, y)

    def _lean(self, x, y):
        """Metres added to the roads' heights beside their ends (`ends`), all of it on the end;
        where two ends reach, each counts by how near it is."""
        x, y = np.asarray(x, float), np.asarray(y, float)
        out, weight, most = np.zeros(len(x)), np.zeros(len(x)), np.zeros(len(x))
        for (a, b), over in self.ends:
            t, d = _to_edges(a[None, :2], b[None, :2], x, y)
            u = np.clip(1 - d[:, 0] / over, 0.0, 1.0)
            w = u * u * (3 - 2 * u)
            out += (a[2] + (b[2] - a[2]) * t[:, 0]) * w
            weight, most = weight + w, np.maximum(most, w)
        return out * most / np.maximum(weight, 1e-9)

    def _roads(self, x, y):
        """Height of the roads at each point and its weight (0 where there is none)."""
        total, weight = np.zeros(len(x)), np.zeros(len(x))
        for ring, profile in self.roads:
            r = np.asarray(ring)
            k = np.nonzero(
                (x >= r[:, 0].min() - ON)
                & (x <= r[:, 0].max() + ON)
                & (y >= r[:, 1].min() - ON)
                & (y <= r[:, 1].max() + ON)
            )[0]
            if not len(k):
                continue
            k = k[_on(ring, x[k], y[k])]
            w = np.maximum(_edge_distance(ring, x[k], y[k]), 1e-3)
            total[k] += w * along(profile, x[k], y[k])
            weight[k] += w
        return total, weight

    def _paved(self, x, y):
        """Whether each point is on the paving, its edges too."""
        out = np.zeros(len(x), bool)
        for s in self.paving:
            r = np.asarray(s["ring"])
            k = np.nonzero(
                (x >= r[:, 0].min() - ON)
                & (x <= r[:, 0].max() + ON)
                & (y >= r[:, 1].min() - ON)
                & (y <= r[:, 1].max() + ON)
            )[0]
            k = k[_on(s["ring"], x[k], y[k])]
            for h in s["holes"]:
                within = np.flatnonzero(_inside(h, x[k], y[k]))
                off = _edge_distance(h, x[k[within]], y[k[within]]) >= ON
                k = np.delete(k, within[off])
            out[k] = True
        return out

    def _even(self):
        rings = np.concatenate([np.asarray(s["ring"]) for s in self.paving])
        x0, y0 = np.floor(rings.min(0)) - 2
        nx, ny = (np.ceil(rings.max(0)) + 2 - (x0, y0)).astype(int)
        gx, gy = np.meshgrid(x0 + 0.5 + np.arange(nx), y0 + 0.5 + np.arange(ny))
        total, weight = self._roads(gx.ravel(), gy.ravel())
        z = np.where(weight > 0, total / np.where(weight > 0, weight, 1), np.nan)
        return Even(x0, y0, self._paved(gx.ravel(), gy.ravel()).reshape(ny, nx), z.reshape(ny, nx))

    def settle(self, pts):
        """Points of paint or a barrier ([x, y, z] at a profile's height) put on the paving they
        stand on; one on a deck, with other paving below, stays."""
        if self.even is None or not pts:
            return pts
        x, y, z = (np.array([p[i] for p in pts], float) for i in (0, 1, 2))
        road = self.even.at(self.even.z, x, y) + self._lean(x, y)
        on = np.isfinite(road) & (np.abs(np.nan_to_num(road) - z) < LEVEL)
        z = np.where(on, np.nan_to_num(road), z)
        return [(p[0], p[1], float(h)) for p, h in zip(pts, z, strict=True)]

    def apply(self, x, y, z, edge):
        """Heights z of points (x, y), `edge` metres inside the footprint, brought to the roads.
        Where two roads overlap (a ramp joining), each counts by its depth inside its own ring, so
        the height runs on across either one's edge."""
        x, y, z = (np.asarray(v, float) for v in (x, y, z))
        total, weight = self._roads(x, y)
        low, high = np.full(len(x), -np.inf), np.full(len(x), np.inf)
        near, at = np.full(len(x), np.inf), np.zeros(len(x))
        wall = np.full(len(x), np.inf)
        for path in self.walls:
            wall = np.minimum(wall, _line_distance(path, x, y))
        up = np.full(len(x), SLOPE)
        for ring in self.graded:
            up = np.where(_inside(ring, x, y), GRADED, up)
        lean = self._lean(x, y)
        cut = [(_line_distance(path, x, y), steep) for path, steep in self.cuts]
        for ring, profile in self.roads:
            d, h = _edge_distance(ring, x, y), along(profile, x, y) + lean
            # a point whose way to the road meets it at a wall: no bank up to the road there
            slope = np.where(wall <= d + ON, WALL, SLOPE)
            rise = up
            for away, steep in cut:  # and one that meets it at a cut: the hill as steep as that
                rise = np.where(away <= d + ON, np.minimum(rise, steep), rise)
            low, high = np.maximum(low, h - d / slope), np.minimum(high, h + d / rise)
            at, near = np.where(d < near, h, at), np.minimum(d, near)
        for ring, profile in self.unders:  # an old bank beside a deck falls to the ground under it
            d = _edge_distance(ring, x, y)
            high = np.minimum(high, along(profile, x, y) + d / SLOPE)
        # between a high road and a low one closer than their banks are wide, the nearer sets it
        both = low > high
        bank = np.where(both, np.clip(at, high, low), np.clip(z, low, high))
        u = np.clip(np.asarray(edge, float) / EDGE, 0.0, 1.0)
        ease = u * u * (3 - 2 * u)
        out = z + (bank - z) * ease
        for ring, profile in self.unders:
            on = _inside(ring, x, y) | (_edge_distance(ring, x, y) < ON)
            out = np.where(on, along(profile, x, y), out)
        road = weight > 0
        out[road] = total[road] / weight[road] + lean[road]
        if self.even is not None:
            paved = self._paved(x, y)
            even = self.even.at(self.even.z, x, y) + lean  # evened first, or it would even a lean
            part = self.even.at(self.even.part, x, y)
            # all of it where no road gives a height
            part = np.where(road, np.minimum(np.nan_to_num(part) * 4, 1), 1.0)
            k = paved & np.isfinite(even)
            out = np.where(k, out + part * (np.nan_to_num(even) - out), out)
            beside = np.nan_to_num(self.even.at(self.even.beside, x, y))
            out = np.where(paved, out, out + beside * u)
            road |= paved
        # a road ends at the height of the ground outside, or it would end in a step
        return np.where(road, z + (out - z) * ease, out)
