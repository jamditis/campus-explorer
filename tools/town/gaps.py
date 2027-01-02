"""Places at the foot of a building, a terrace or a bridge where a walker looks into nothing: a
recess without a floor, a step without a face, two sides of a base that do not meet, a window
without a sill. The ground is cut for what stands there, and what stands there does not close the
cut (tests/py/test_town_gaps.py). skyholes.py looks from the sky; this looks from the walk.

At each STEP along the edge of a cut, and across each of its corners, an eye stands OFF metres
before the edge and EYE metres over the ground. It looks down to the edge at all heights, FINE
metres apart. Each look must meet a face from its front before it is DEEP metres down."""

import numpy as np
from shapely import contains_xy, prepare

STEP, OFF, EYE, FINE = 1.0, 2.5, 2.3, 0.02  # metres
DEEP, FAR, LEAST = 3.0, 25.0, 2  # metres under the ground, metres from the eye; looks side by side
NEAR = 8.0  # a first look goes so far, and half a metre down; the few that pass it go FAR
TILE = 24.0


def edges(cut, step=STEP):
    """[x, y, ux, uy]: points on the edge of a shape and the way into it, its corners too."""
    rows = []
    rings = [(r, 1 if k == 0 else -1) for g in getattr(cut, "geoms", [cut])
             for k, r in enumerate([g.exterior, *g.interiors])]  # fmt: skip
    for ring, side in rings:
        q = np.array(ring.coords)[:-1]
        side *= 1 if ring.is_ccw else -1  # 1: the cut is on the left
        to = np.roll(q, -1, 0) - q
        long = np.hypot(*to.T)
        q, to, long = q[long > 1e-3], to[long > 1e-3], long[long > 1e-3]
        if len(q) < 3:
            continue
        u = to / long[:, None]
        n = np.stack([-u[:, 1], u[:, 0]], 1) * side
        for a, d, m, w in zip(q, u, n, long, strict=True):
            k = max(1, round(w / step))
            rows += [(*(a + d * w * (i + 0.5) / k), *m) for i in range(k)]
        old = np.roll(u, 1, 0)
        out = (old[:, 0] * u[:, 1] - old[:, 1] * u[:, 0]) * side > 0.2  # a corner that stands out
        mid = (n + np.roll(n, 1, 0))[out]
        rows += [(*a, *m) for a, m in zip(q[out], mid / np.hypot(*mid.T)[:, None], strict=True)]
    return np.array(rows).reshape(-1, 4)


def looks(t, eye, way, foot, far=FAR, deep=DEEP):
    """Which heights over the edge, one each FINE metres, a look from `eye` over the edge goes
    through without a face: a bool for each. `t`: triangles near, [k, 3, 3]."""
    u = np.array([-way[1], way[0]])
    rel = t[:, :, :2] - eye[:2]
    s, side = rel @ way, rel @ u + 1.7e-4
    near = (side.min(1) < 0) & (side.max(1) > 0) & (s.max(1) > 0) & (s.min(1) < far)
    t, s, side = t[near], s[near], side[near]
    high = np.arange(0.01, EYE - 0.3, FINE)
    to = np.stack([np.full(len(high), OFF), foot + high - eye[2]], 1)
    end = np.full(len(high), np.inf)
    if len(t):
        z = t[:, :, 2] - eye[2]
        # the two sides of a triangle that cross the plane of the looks
        lone = np.where((side > 0).sum(1) == 1, (side > 0).argmax(1), (side <= 0).argmax(1))
        r, points = np.arange(len(t)), []
        for k in (1, 2):
            o = (lone + k) % 3
            f = side[r, lone] / (side[r, lone] - side[r, o])
            points.append(np.stack([s[r, lone] + f * (s[r, o] - s[r, lone]),
                                    z[r, lone] + f * (z[r, o] - z[r, lone])], 1))  # fmt: skip
        a, b = points
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n = np.stack([n[:, :2] @ way, n[:, 2]], 1)
        e = b - a
        with np.errstate(all="ignore"):
            den = to[:, None, 0] * e[:, 1] - to[:, None, 1] * e[:, 0]
            go = (a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]) / den
            on = (a[:, 0] * to[:, None, 1] - a[:, 1] * to[:, None, 0]) / den
            hit = (to @ n.T < 0) & (go > 1e-4) & (on > -1e-3) & (on < 1 + 1e-3)
        end = np.where(hit, go, np.inf).min(1)
    # how far a look goes until it is under the ground. One that meets a face still deeper sees the
    # bed of a brook or a railway.
    under = (foot - deep - eye[2]) / to[:, 1]
    return np.where(deep < DEEP, end > under, np.isinf(end)) & (under * OFF < far)


def inside(t, eye):
    """Whether an eye stands in a body: what is over it is a roof, seen from within."""
    p = t[(t[:, :, :2].min(1) < eye[:2]).all(1) & (t[:, :, :2].max(1) > eye[:2]).all(1)]
    a, u, v = p[:, 0], p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    d = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    a, u, v, d = (q[abs(d) > 1e-9] for q in (a, u, v, d))
    w = eye[:2] - a[:, :2]
    i = (w[:, 0] * v[:, 1] - w[:, 1] * v[:, 0]) / d
    j = (u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]) / d
    z = a[:, 2] + i * u[:, 2] + j * v[:, 2]
    on = (i >= 0) & (j >= 0) & (i + j <= 1) & (z > eye[2])
    return bool(on.any() and d[on][z[on].argmin()] > 0)


def cropped(rows, axis, k, more):
    """The triangles of (corners, lowest, highest) that reach the k-th strip of TILE metres."""
    t, lo, hi = rows
    a = (hi[:, axis] > k * TILE - more) & (lo[:, axis] < (k + 1) * TILE + more)
    return t[a], lo[a], hi[a]


def found(t, cut, ground, solid, bounds=None, again=None):
    """[(x, y, lowest, highest)] of the places, metres over the ground there. `t`: all triangles,
    [n, 3, 3]; `cut`: where there is no ground; `ground(x, y)`: how high it is; `solid`: where
    nobody walks. `again`: only round these rows that it found before."""
    cut = cut.simplify(0.02)
    rows = edges(cut)
    if again is not None:
        at = np.array([(x, y, 2.5 + n) for x, y, *_, n in again])  # a long gap is one row
        rows = rows[[bool((np.hypot(*(at[:, :2] - r[:2]).T) < at[:, 2]).any()) for r in rows]]
    eyes = rows[:, :2] - OFF * rows[:, 2:]
    solid = solid | cut
    prepare(solid)
    free = np.ones(len(rows), bool)
    for k in (0.4, 0.7, 1.0):
        free &= ~contains_xy(solid, *(rows[:, :2] - k * OFF * rows[:, 2:]).T)
    if bounds:
        x0, y0, x1, y1 = bounds
        free &= (rows[:, 0] > x0) & (rows[:, 0] < x1) & (rows[:, 1] > y0) & (rows[:, 1] < y1)
    rows, eyes, out = rows[free], eyes[free], []
    lo, hi = t.min(1), t.max(1)
    tile, last = np.floor(rows[:, :2] / TILE).astype(int), None
    for i, j in np.unique(tile, axis=0):  # a column of tiles first, then each tile in it
        if i != last:
            column, last = cropped((t, lo, hi), 0, i, FAR), i
        big = cropped(column, 1, j, FAR)
        small = cropped(cropped(big, 1, j, NEAR), 0, i, NEAR)
        some = np.flatnonzero((tile == (i, j)).all(1))
        for k in some:
            x, y, *way = rows[k]
            foot, way = ground(x, y), np.array(way)
            eye = np.array([*eyes[k], max(foot, ground(*eyes[k])) + EYE])

            def see(q, deep, **more):
                near = (q[2][:, 2] > foot - 4 * deep) & (q[1][:, 2] < eye[2])  # noqa: B023
                return looks(q[0][near], eye, way, foot, deep=deep, **more)  # noqa: B023

            if see(small, 0.5, far=NEAR).sum() < LEAST or inside(small[0], eye):
                continue
            open_ = see(big, DEEP)
            if open_.sum() >= LEAST:
                h = np.flatnonzero(open_) * FINE
                row = (x, y, h[0], h[-1])
                out.append((*(round(float(v), 2) for v in row), int(open_.sum())))
    return joined(out)


def town(m, cut, ground, solid, bounds, again=None):
    """`found` in a mesh.Mesh."""
    parts = [np.asarray(pos, float)[np.asarray(idx, int).reshape(-1, 3)]
             for pos, _, idx in m.parts.values() if len(idx)]  # fmt: skip
    return found(np.concatenate(parts), cut, ground, solid, bounds, again)


def unknown(rows, known, near=2.0):
    """Those of `rows` that a place's list of known ones (gaps.json) does not have."""
    return [r for r in rows
            if all(np.hypot(r[0] - x, r[1] - y) > near for x, y, *_ in known)]  # fmt: skip


def joined(rows, near=1.6):
    """The places that lie beside each other as one: (x, y, lowest, highest, how many)."""
    out = []
    while rows:
        part, rows = [rows[0]], rows[1:]
        for q in part:
            part += [r for r in rows if abs(r[0] - q[0]) < near and abs(r[1] - q[1]) < near]
            rows = [r for r in rows if r not in part]
        x, y, lo, hi, _ = zip(*part, strict=True)
        k = len(part) // 2
        out.append((x[k], y[k], min(lo), max(hi), len(part)))
    return sorted(out, key=lambda r: -r[4])
