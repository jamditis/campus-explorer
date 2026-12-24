"""Broad steps between two levels of a plaza that wrap round corners (the Student Center Quad), and
the height fields of the levels they join. Pure (numpy only), tested in tests/py/test_quadplaza.py.

A plan's `fields` give each level's heights as measured points; a surface with `field` takes its
heights from one instead of from the graded LiDAR, which would round the edge between two levels off
over 5 m."""

import geom
import numpy as np


class Field:
    """A smooth height over measured points [x, y, z]: exact at each, a plane far from them
    (a thin-plate spline, so a level court stays level between them)."""

    def __init__(self, points):
        p = np.asarray(points, float)
        if len(p) < 3:
            raise ValueError("a height field needs 3 points or more")
        self.at0 = p[:, :2].mean(0)
        self.xy = p[:, :2] - self.at0
        n = len(p)
        base = np.c_[np.ones(n), self.xy]
        a = np.zeros((n + 3, n + 3))
        a[:n, :n], a[:n, n:], a[n:, :n] = self._r(self.xy), base, base.T
        self.w = np.linalg.solve(a, np.r_[p[:, 2], np.zeros(3)])

    def _r(self, q):
        d2 = ((q[:, None, :] - self.xy[None, :, :]) ** 2).sum(-1)
        return 0.5 * d2 * np.log(np.maximum(d2, 1e-12))

    def __call__(self, x, y):
        q = np.c_[np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float))]
        q = q - self.at0
        return self._r(q) @ self.w[:-3] + np.c_[np.ones(len(q)), q] @ self.w[-3:]


def own_level(surfaces):
    """height(x, y) of the ground there when the surface on top (`surfaces` sorted by layer, as
    layout.load leaves them) has a `field` or a `level` of its own; None elsewhere, where the graded
    LiDAR gives the height. What stands on a terrace stands on it so, and not on the slope that the
    LiDAR's smoothing makes of it."""
    if not any("field" in s or "level" in s for s in surfaces):
        return lambda x, y: None
    top = [
        (geom.bounds(s["ring"]), s, Field(s["field"]) if "field" in s else None)
        for s in reversed(surfaces)
    ]

    def height(x, y):
        for (x0, y0, x1, y1), s, field in top:
            if not (x0 <= x <= x1 and y0 <= y <= y1 and geom.inside(s["ring"], x, y)):
                continue
            if any(geom.inside(h, x, y) for h in s["holes"]):
                continue
            return float(field(x, y)[0]) if field else s.get("level")
        return None

    return height


def beside(line, side, own, z, blend, reach=0.1):
    """Heights of a curb's points: the level of the road beside it where the road has one of its own
    (`own`, see own_level), met with the neighbours by `blend`; elsewhere `z`, the graded ground.
    The curb's body stands `side` (1 left, -1 right) of its line, so the road is on the other."""
    z = np.array(z, float)
    for i, (x, y) in enumerate(geom.offset(line, -side * reach, False)):
        level = own(x, y)
        if level is not None:
            z[i] = float(np.ravel(blend(np.array([x]), np.array([y]), np.array([level])))[0])
    return z


def lines(part, gap=2.0):
    """The flight's plan lines, from the top riser to the foot riser: one row of points per riser,
    the same number in each, corner to corner. `line` runs along the middle of the flight with the
    lower level on its right; a corner with a radius [x, y, r] makes an arc of it."""
    pts, line = [], geom.expand(part["line"], False)
    for a, b in zip(line, line[1:], strict=False):
        n = max(1, round(float(np.hypot(b[0] - a[0], b[1] - a[1])) / gap))
        k = np.arange(n)[:, None] / n
        pts.append(np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k)
    base = [tuple(p) for p in np.concatenate([*pts, [line[-1]]])]
    half, risers = part["run"] / 2, part["risers"]
    off = [half - part["run"] * k / (risers - 1) for k in range(risers)]
    return [np.asarray(geom.offset(base, o, False), float)[:, :2] for o in off]


def outline(part):
    """The closed ring round the flight."""
    rows = lines(part)
    return [tuple(p) for p in rows[0]] + [tuple(p) for p in rows[-1][::-1]]


def levels(rows, upper, lower, rise=0.0):
    """Tread heights: one row per tread (one fewer than the risers), one height per column. The
    risers share the height between the two levels, but none is lower than `rise`: where the lower
    ground climbs along the flight, the lowest steps end in it."""
    top, foot = upper(*rows[0].T), lower(*rows[-1].T)
    n = len(rows)
    each = np.maximum(rise, (top - foot) / n)
    return top, foot, [np.maximum(top - each * (k + 1), foot) for k in range(n - 1)]


def faces(part, upper, lower, depth=0.6):
    """(vertices, quads) of the flight: risers, treads, and its two closed ends. Every face looks
    out; the risers' first and last edges lie on the two levels."""
    rows = lines(part)
    top, foot, tread = levels(rows, upper, lower, part.get("rise", 0.0))
    verts, quads = [], []

    def row(xy, z):
        at = len(verts)
        verts.extend((float(x), float(y), float(h)) for (x, y), h in zip(xy, z, strict=True))
        return at

    n = len(rows[0])
    z = [top, *tread, foot]
    profile = []  # row starts from the upper level's edge down to the lower one's
    for k, xy in enumerate(rows):
        profile += [row(xy, z[k]), row(xy, z[k + 1])]
    for a, b in zip(profile, profile[1:], strict=False):
        quads += [(a + i, b + i, b + i + 1, a + i + 1) for i in range(n - 1)]
    ends = []
    for i in (0, n - 1):
        low = float(min(foot[i], top[i])) - depth
        side = [verts[a + i] for a in profile]
        side += [(*side[-1][:2], low), (*side[0][:2], low)]
        at = len(verts)
        verts.extend(side)
        ring = tuple(range(at, at + len(side)))
        ends.append(ring if i == 0 else ring[::-1])
    return verts, quads, ends
