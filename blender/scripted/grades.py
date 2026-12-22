"""Roads at heights of their own: the ground under and beside them (the plan's `roadworks`).

The ground is one height field from the 2017 LiDAR. Where a road was built after it, or crosses
over another, the plan gives the road's height along its centre (`profiles`: [x, y, z] points) and
the ground follows that: exactly on the road, and sloping from its edges back to the LiDAR, or
falling straight down where the plan has a retaining wall (`walls`: lines on the road's edge).
Inside a `graded` ring the LiDAR shows a bank that is gone (it was flown before the roads were
rebuilt): the ground there is nearly level with the lowest road beside it. A bridge's deck is not
ground (roadworks.py builds it): the ground there is the `unders` ring, at the
height of what runs below.

Where two roads meet edge to edge at different heights, or the paving between them lies in neither,
the paving is evened out (`Even`): heights spread through the paving, never across a gap in it, so a
deck's end and the road below it do not pull on each other.

Numpy only, tested without Blender (tests/py/test_grades.py).
"""

import geom
import numpy as np

SLOPE = 2.0  # metres out per metre of height: an earth bank beside a road
GRADED = 20.0  # the same up from a road, inside a `graded` ring
WALL = 0.04  # the same behind a retaining wall: the face is hidden inside the wall
EDGE = 4.0  # metres from the footprint's edge over which roads and banks give way to the neighbour
ON = 0.02  # metres: a point this close to a ring's outline is on it


def along(profile, x, y):
    """Height of a profile ([[x, y, z], ...]) at each point: at the nearest point of its line."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    best, z = np.full(x.shape, np.inf), np.zeros(x.shape)
    for (ax, ay, az), (bx, by, bz) in zip(profile, profile[1:], strict=False):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
        d = np.hypot(x - ax - t * dx, y - ay - t * dy)
        near = d < best
        best = np.where(near, d, best)
        z = np.where(near, az + t * (bz - az), z)
    return z


def _line_distance(path, x, y):
    """Distance from each point to an open line."""
    best = np.full(x.shape, np.inf)
    for (ax, ay), (bx, by) in zip(path, path[1:], strict=False):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
        best = np.minimum(best, np.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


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
    """`works`: the plan's roadworks (profiles, roads, unders, walls, graded)."""

    def __init__(self, works, paving=()):
        """`paving`: the surfaces ({"ring", "holes"}) the roads make together."""

        def ring(r):
            return [p[:2] for p in geom.expand(r, True)]

        self.profiles = works["profiles"]
        self.roads = [(ring(r["ring"]), self.profiles[r["profile"]]) for r in works["roads"]]
        self.unders = [(ring(r["ring"]), self.profiles[r["profile"]]) for r in works["unders"]]
        self.graded = [ring(r["ring"]) for r in works.get("graded", [])]
        self.walls = [[p[:2] for p in w["path"]] for w in works.get("walls", [])]

        self.paving, self.even = [s for s in paving if s["ring"]], None
        if self.paving:
            self.even = self._even()

    def _roads(self, x, y):
        """Height of the roads at each point and its weight (0 where there is none)."""
        from terrain import _edge_distance, _inside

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
            d = _edge_distance(ring, x[k], y[k])
            on = _inside(ring, x[k], y[k]) | (d < ON)
            w = np.where(on, np.maximum(d, 1e-3), 0.0)
            total[k] += w * along(profile, x[k], y[k])
            weight[k] += w
        return total, weight

    def _paved(self, x, y):
        """Whether each point is on the paving, its edges too."""
        from terrain import _edge_distance, _inside

        out = np.zeros(len(x), bool)
        for s in self.paving:
            r = np.asarray(s["ring"])
            k = np.nonzero(
                (x >= r[:, 0].min() - ON)
                & (x <= r[:, 0].max() + ON)
                & (y >= r[:, 1].min() - ON)
                & (y <= r[:, 1].max() + ON)
            )[0]
            on = _inside(s["ring"], x[k], y[k]) | (_edge_distance(s["ring"], x[k], y[k]) < ON)
            for h in s["holes"]:
                on &= ~_inside(h, x[k], y[k]) | (_edge_distance(h, x[k], y[k]) < ON)
            out[k] |= on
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
        road = self.even.at(self.even.z, x, y)
        on = np.isfinite(road) & (np.abs(np.nan_to_num(road) - z) < LEVEL)
        z = np.where(on, np.nan_to_num(road), z)
        return [(p[0], p[1], float(h)) for p, h in zip(pts, z, strict=True)]

    def apply(self, x, y, z, edge):
        """Heights z of points (x, y), `edge` metres inside the footprint, brought to the roads.
        Where two roads overlap (a ramp joining), each counts by its depth inside its own ring, so
        the height runs on across either one's edge."""
        # imported here: terrain.py needs no roads, and the build hands it this object
        from terrain import _edge_distance, _inside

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
        for ring, profile in self.roads:
            d, h = _edge_distance(ring, x, y), along(profile, x, y)
            # a point whose way to the road meets it at a wall: no bank up to the road there
            slope = np.where(wall <= d + ON, WALL, SLOPE)
            low, high = np.maximum(low, h - d / slope), np.minimum(high, h + d / up)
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
        out[road] = total[road] / weight[road]
        if self.even is not None:
            paved = self._paved(x, y)
            even, part = self.even.at(self.even.z, x, y), self.even.at(self.even.part, x, y)
            # all of it where no road gives a height
            part = np.where(road, np.minimum(np.nan_to_num(part) * 4, 1), 1.0)
            k = paved & np.isfinite(even)
            out = np.where(k, out + part * (np.nan_to_num(even) - out), out)
            beside = np.nan_to_num(self.even.at(self.even.beside, x, y))
            out = np.where(paved, out, out + beside * u)
            road |= paved
        # a road ends at the height of the ground outside, or it would end in a step
        return np.where(road, z + (out - z) * ease, out)
