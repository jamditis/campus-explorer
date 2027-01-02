"""Where the town ends and the plain land round it begins: the heights of the town's own ground
along its edge, which that land meets (outskirts.py), and the check that it does. Land that starts
over the town's ground is a crack: one looks under it into the sky (tests/py/test_town_seam.py)."""

import math

import numpy as np
from shapely.geometry import LineString, box

STEP, LOW, TALL = 0.25, 0.05, 2.0  # m: between two samples; the land lies so much lower; a roof
BELT = 12.0  # m: how far out the land has the edge's own points
CRACK = 0.03  # m


class Rim:
    """The ground's height along the edge of a box. `s`: metres along it from its lower left
    corner, against the clock."""

    def __init__(self, m, bounds, z, inset=0.05):
        self.bounds = bounds
        x0, y0, x1, y1 = bounds
        self.wide, self.high = x1 - x0, y1 - y0
        self.round = 2 * (self.wide + self.high)
        self.s = np.arange(0, self.round, STEP)
        at = [self.at(s, inset) for s in self.s]
        ground = np.array([z(*q) for q in at])
        low = lowest(m, at)
        # a house across the edge has no ground under it, only a roof or a floor over it
        low = np.where(np.isnan(low) | (low > ground + TALL), ground, low)
        near = [np.roll(low, k) for k in range(-3, 4)]  # a kerb between two samples
        self.low = np.min(near, 0)

    def at(self, s, inset=0.0):
        """The point at `s`, `inset` inside the edge."""
        x0, y0, x1, y1 = self.bounds
        s, w, h = s % self.round, self.wide, self.high
        if s < w:
            x, y = x0 + s, y0
        elif s < w + h:
            x, y = x1, y0 + s - w
        elif s < 2 * w + h:
            x, y = x1 - (s - w - h), y1
        else:
            x, y = x0, y1 - (s - 2 * w - h)
        clamp = lambda v, a, b: min(max(v, a + inset), b - inset)  # noqa: E731
        return clamp(x, x0, x1), clamp(y, y0, y1)

    def along(self, x, y):
        """`s` of the point of the edge that is the nearest to (x, y)."""
        x0, y0, x1, y1 = self.bounds
        cx, cy = min(max(x, x0), x1), min(max(y, y0), y1)
        w, h = self.wide, self.high
        rows = [(cy - y0, cx - x0), (x1 - cx, w + cy - y0), (y1 - cy, w + h + x1 - cx),
                (cx - x0, 2 * w + h + y1 - cy)]  # fmt: skip
        return min(rows)[1] % self.round

    def z(self, x, y):
        """The height of the land where it meets the edge at its point nearest to (x, y)."""
        u = self.along(x, y) / STEP
        i = int(u)
        a, b = self.low[i % len(self.low)], self.low[(i + 1) % len(self.low)]
        return float(a + (b - a) * (u - i)) - LOW

    def points(self, slack=0.02, far=24.0):
        """The `s` that a line along the heights needs, to `slack` metres."""
        corners = [0, self.wide, self.wide + self.high, 2 * self.wide + self.high, self.round]
        keep = {0}
        marks = {round(c / STEP) for c in corners}
        marks = sorted(marks | {*range(0, len(self.s), int(far / STEP))})
        low = np.append(self.low, self.low[0])
        todo = list(zip(marks, marks[1:], strict=False))
        while todo:
            a, b = todo.pop()
            keep |= {a, b}
            if b - a < 2:
                continue
            k = np.arange(a, b + 1)
            off = np.abs(low[k] - np.interp(k, (a, b), low[[a, b]]))
            if off.max() > slack:
                c = a + int(off.argmax())
                todo += [(a, c), (c, b)]
        return [k * STEP for k in sorted(keep) if k < len(self.s)]

    def creases(self, inside):
        """Lines for the land's net: across the edge at each of `points`, and one round it."""
        x0, y0, x1, y1 = self.bounds
        out = []
        for s in self.points():
            x, y = self.at(s)
            dx = (x == x1) - (x == x0)
            dy = (y == y1) - (y == y0)
            ends = (x - dx * inside, y - dy * inside), (x + dx * BELT, y + dy * BELT)
            out.append(LineString(ends))
        ring = box(*self.bounds).buffer(BELT, join_style="mitre")
        return [*out, ring.exterior]


def lowest(m, at, reach=1.5):
    """The lowest face that looks up at each point of `at`, NaN where there is none."""
    pts, out = np.array(at, float), np.full(len(at), np.inf)
    lo, hi = pts.min(0), pts.max(0)
    cells = {}
    for n, (x, y) in enumerate(pts):
        cells.setdefault((math.floor(x / 4), math.floor(y / 4)), []).append(n)
    for pos, _, idx in m.parts.values():
        if not len(idx):
            continue
        t = np.asarray(pos, float)[np.asarray(idx, int).reshape(-1, 3)]
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        small, large = t[:, :, :2].min(1), t[:, :, :2].max(1)
        edge = ((small < lo + reach) | (large > hi - reach)).any(1)
        for f in np.flatnonzero((turn > 1e-7) & edge):
            i0, j0 = np.floor(small[f] / 4).astype(int)
            i1, j1 = np.floor(large[f] / 4).astype(int)
            if (i1 - i0 + 1) * (j1 - j0 + 1) > len(cells):
                near = range(len(pts))
            else:
                some = [(i, j) for i in range(i0, i1 + 1) for j in range(j0, j1 + 1)]
                near = [n for c in some for n in cells.get(c, ())]
            if not len(near):
                continue
            near = np.asarray(near)
            x, y = pts[near].T
            p, q, r = t[f]
            u = ((q[0] - x) * (r[1] - y) - (q[1] - y) * (r[0] - x)) / turn[f]
            v = ((r[0] - x) * (p[1] - y) - (r[1] - y) * (p[0] - x)) / turn[f]
            w = 1 - u - v
            ok = (u > -1e-6) & (v > -1e-6) & (w > -1e-6)
            out[near[ok]] = np.minimum(out[near[ok]], (u * p[2] + v * q[2] + w * r[2])[ok])
    return np.where(np.isinf(out), np.nan, out)


def cracks(rim, land):
    """[(length, height, from, to)] of the runs of the edge where `land`, the mesh outside, starts
    over the town's ground or is not there, the longest first."""
    out = lowest(land, [rim.at(s, -0.05) for s in rim.s])
    over = np.where(np.isnan(out), np.inf, out - rim.low)
    runs = []
    for k in np.flatnonzero(over > CRACK):
        if runs and k - runs[-1][-1] < 3:
            runs[-1].append(k)
        else:
            runs.append([k])
    spot = lambda k: tuple(round(v, 1) for v in rim.at(rim.s[k]))  # noqa: E731
    rows = [(len(r) * STEP, round(float(over[r].max()), 2), spot(r[0]), spot(r[-1])) for r in runs]
    return sorted(rows, reverse=True)
