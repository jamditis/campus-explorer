"""Places where a town has no surface under the sky: the ground was cut for a building or a court
that does not cover it, and a visitor looks into nothing (tests/py/test_town_skyholes.py)."""

import numpy as np
from shapely.geometry import box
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
