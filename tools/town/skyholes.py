"""Places where a town has no surface under the sky: the ground was cut for a building or a court
that does not cover it, and a visitor looks into nothing (tests/py/test_town_skyholes.py)."""

import numpy as np
from shapely import contains_xy
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

CELL, LEAST = 0.25, 0.4  # metres; m2


def covered(m, bounds, cell=CELL):
    """Which cells of `bounds` have a face at their middle that looks up: [column, row]."""
    x0, y0, x1, y1 = bounds
    wide, high = (int(np.ceil((b - a) / cell - 1e-6)) for a, b in ((x0, x1), (y0, y1)))
    over = np.zeros((wide, high), bool)
    for pos, _, idx in m.parts.values():
        if not len(idx):
            continue
        t = (np.asarray(pos, float)[:, :2] - (x0, y0))[np.asarray(idx, int).reshape(-1, 3)] / cell
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        turn = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        lo = np.maximum(np.ceil(t.min(1) - 0.5), 0).astype(int)
        hi = np.minimum(np.floor(t.max(1) - 0.5), (wide - 1, high - 1)).astype(int)
        size = hi - lo + 1
        good = (turn > 1e-9) & (size > 0).all(1)
        t, lo, size = t[good], lo[good], size[good]
        reach = 2 ** np.ceil(np.log2(size.max(1))).astype(int) if len(t) else np.zeros(0, int)
        for k in np.unique(reach):
            i, j = (v.ravel() for v in np.meshgrid(np.arange(k), np.arange(k), indexing="ij"))
            some = np.flatnonzero(reach == k)
            step = max(1, 2_000_000 // (k * k))
            for n in range(0, len(some), step):
                w = some[n : n + step]
                p, q = lo[w, :1] + i, lo[w, 1:] + j
                ok = (i < size[w, :1]) & (j < size[w, 1:])
                for e in range(3):
                    (ax, ay), (bx, by) = t[w, e].T[:, :, None], t[w, (e + 1) % 3].T[:, :, None]
                    ok &= (bx - ax) * (q + 0.5 - ay) - (by - ay) * (p + 0.5 - ax) >= -1e-6
                over[p[ok], q[ok]] = True
    return over


def town(m, bounds, cell=CELL, least=LEAST):
    """[(middle, m2)] of the places in `bounds` without a surface, the largest first. A slit that
    is narrower than two cells is none."""
    x0, y0 = bounds[:2]
    bare = ~covered(m, bounds, cell)
    block = bare[:-1, :-1] & bare[1:, :-1] & bare[:-1, 1:] & bare[1:, 1:]
    rows = [
        box(x0 + i * cell, y0 + j * cell, x0 + (i + 2) * cell, y0 + (j + 2) * cell)
        for i, j in np.argwhere(block)
    ]
    whole = unary_union(rows)
    found = [g for g in getattr(whole, "geoms", [whole]) if g.area >= least]
    found.sort(key=lambda g: -g.area)
    return [
        ([round(v, 1) for v in g.representative_point().coords[0]], round(g.area, 1)) for g in found
    ]


def left_open(m, cut, bounds, cell=CELL, least=LEAST):
    """What of `cut`, the ground that buildings are to cover, no face of `m` covers. A low part that
    a house leaves out, because its look draws the porch itself, is such a place."""
    x0, y0 = bounds[:2]
    over, found = covered(m, bounds, cell), []
    for g in getattr(cut, "geoms", [cut]):
        i0, j0 = (max(0, int((v - o) / cell)) for v, o in zip(g.bounds[:2], (x0, y0), strict=True))
        i1, j1 = (int((v - o) / cell) + 1 for v, o in zip(g.bounds[2:], (x0, y0), strict=True))
        bare = ~over[i0:i1, j0:j1]
        i, j = np.nonzero(bare)
        inside = contains_xy(g, x0 + (i0 + i + 0.5) * cell, y0 + (j0 + j + 0.5) * cell)
        if inside.sum() * cell * cell >= least:
            found.append(g.difference(shade(m, g.bounds)))
    parts = [q for g in found for q in getattr(g, "geoms", [g]) if q.area >= least]
    return unary_union(parts)


def shade(m, bounds):
    """The faces that look up in a box, as one shape seen from above."""
    x0, y0, x1, y1 = bounds
    faces = []
    for pos, _, idx in m.parts.values():
        if not len(idx):
            continue
        t = np.asarray(pos, float)[:, :2][np.asarray(idx, int).reshape(-1, 3)]
        lo, hi = t.min(1), t.max(1)
        t = t[(lo[:, 0] < x1) & (hi[:, 0] > x0) & (lo[:, 1] < y1) & (hi[:, 1] > y0)]
        u, v = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        faces += [Polygon(q) for q in t[u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0] > 1e-5]]
    return unary_union([f.buffer(0.02) for f in faces])
