"""The trees of the land round the campus from the laser scan's heights (town.py): one tree for each patch of canopy,
as high and as wide as the scan has it there. Pure: numpy only, tested in tests/py/test_fartree.py.

The grids are in model metres, row 0 at the north edge, cells of `cell` metres, west edge at -half.

- The canopy is what stands more than LOW over the ground and is no building (`canopy`).
- The land falls into patches of a side that the caller sets (small near the campus, wide far off), and each patch with
  enough canopy in it gets one tree at its highest point. Where two such points lie closer to each other than most of a
  patch, they are one crown on two patches, and the higher one stays (`treetops`).
- Every square metre of canopy belongs to the tree that stands nearest to it (`shares`), so a lone tree whose crown lies on
  four patches has all of it, and the crowns together cover what the canopy covers. In closed wood they lie over one
  another a little more, so that no ground shows between them.
"""

import numpy as np

LOW, LEAST = 3.0, 5.0  # metres: canopy starts, and the top of the lowest tree
GAP = 2  # cells
SMALL = 7.0  # m2 of canopy: less than this in a patch is a shrub or a branch over the edge
FILL = 1.3  # trees.js CROWN_FILL: the crown that is drawn, over the radius in the list
CLOSED = 1.25  # how far crowns in closed wood reach over their patch (UNVERIFIED, set by eye)
LEAF = 1.2  # a crown in leaf over the twigs that the scan of the bare season hits (UNVERIFIED, set by eye beside the summer aerial of 2025)
TALL = 0.2  # least radius in the list for a tree of height 1: the viewer makes a tree lower whose crown is narrower than its slimmest kind (treecards-math.js farShape)
APART = 0.62  # of a patch's side
REACH = 1.1  # of a patch's side: canopy farther than this from every tree is a twig over a lawn, and nobody's


def spread(a, k):
    """The highest value within `k` cells each way of every cell."""
    for axis in (0, 1):
        p = np.pad(a, [(k, k) if i == axis else (0, 0) for i in (0, 1)])
        a = np.max(
            [
                p[i : i + a.shape[0]] if axis == 0 else p[:, i : i + a.shape[1]]
                for i in range(2 * k + 1)
            ],
            0,
        )
    return a


def canopy(top, ground, solid):
    """Height of the canopy over the ground, 0 where there is none, a building (`solid`) stands or a grid has no value
    (NaN). The scan is of the bare season: a crown is a cloud of twigs with holes, so holes up to GAP cells wide between
    them close (`spread` out and back in). A twig, a wire or a bird alone goes first."""
    h = np.where(solid, 0, top - ground)
    h = np.where(np.isfinite(h) & (h > LOW) & (h < 45), h, 0).astype("f4")
    p = np.pad(h > LOW, 1).astype("i1")
    beside = sum(
        p[1 + i : p.shape[0] - 1 + i, 1 + j : p.shape[1] - 1 + j]
        for i in (-1, 0, 1)
        for j in (-1, 0, 1)
        if i or j
    )
    h[beside < 2] = 0
    wide = spread(h, GAP)
    closed = spread((wide == 0).astype("i1"), GAP) == 0
    return np.where(closed & ~solid, wide, 0)


def shares(h, trees, cell, half, reach):
    """Square metres of the canopy `h` that lie nearer to each tree (rows that begin with x, y) than to any other, up to
    `reach` metres off. The nearest tree goes from cell to cell in strides that get shorter (jump flooding)."""
    if not len(trees):
        return np.zeros(0)
    n, m = h.shape
    cols, rows = (trees[:, 0] + half) / cell - 0.5, (half - trees[:, 1]) / cell - 0.5
    near, best = np.full((n, m), -1, "i4"), np.full((n, m), np.inf, "f4")
    r, c = np.clip(rows.round().astype(int), 0, n - 1), np.clip(cols.round().astype(int), 0, m - 1)
    near[r, c], best[r, c] = np.arange(len(trees)), 0
    y, x = np.arange(n, dtype="f4")[:, None], np.arange(m, dtype="f4")[None]
    row, col = rows.astype("f4"), cols.astype("f4")
    k = 1
    while k * cell < reach:
        k *= 2
    while k:
        for i in (-k, 0, k):
            for j in (-k, 0, k):
                if not (i or j) or max(abs(i) - n, abs(j) - m) >= 0:
                    continue
                to = np.s_[max(0, i) : n + min(0, i), max(0, j) : m + min(0, j)]
                of = near[max(0, -i) : n + min(0, -i), max(0, -j) : m + min(0, -j)].copy()
                d = np.where(of < 0, np.inf, np.hypot(row[of] - y[to[0]], col[of] - x[:, to[1]]))
                closer = d < best[to]
                near[to] = np.where(closer, of, near[to])
                best[to] = np.where(closer, d, best[to])
        k //= 2
    own = near[(h > 0) & (best * cell < reach)]
    return np.bincount(own[own >= 0], minlength=len(trees)) * cell * cell


def treetops(h, cell, half, side, box=None):
    """Trees of the canopy `h` for patches of `side` metres: rows of (x, y, radius, height). `box` (x0, y0, x1, y1) says
    which part of the land to look at (all of it without one)."""
    k = max(1, round(side / cell))
    n, m = (d // k * k for d in h.shape)
    a = h[:n, :m].reshape(n // k, k, m // k, k).swapaxes(1, 2).reshape(n // k, m // k, k * k)
    full, at = (a > 0).sum(2) * cell * cell, a.argmax(2)
    high = np.take_along_axis(a, at[..., None], 2)[..., 0]
    rows, cols = np.nonzero((full >= SMALL) & (high >= LEAST))
    at = at[rows, cols]
    x = -half + (cols * k + at % k + 0.5) * cell
    y = half - (rows * k + at // k + 0.5) * cell
    z = high[rows, cols]
    # the crown's middle lies between the highest point and the middle of the patch's canopy
    ax, ay = np.arange(k * k) % k, np.arange(k * k) // k
    on = a[rows, cols] > 0
    mx = -half + (cols * k + (on * ax).sum(1) / on.sum(1) + 0.5) * cell
    my = half - (rows * k + (on * ay).sum(1) / on.sum(1) + 0.5) * cell
    x, y = (x + mx) / 2, (y + my) / 2
    out = apart(np.stack([x, y, 0 * x, z], 1), APART * side)
    own = shares(h, out, cell, half, REACH * side)
    out = out[own >= SMALL]
    own = own[own >= SMALL]
    share = np.minimum(1, own / side**2)
    out[:, 2] = np.maximum(
        np.sqrt(own / np.pi) * (1 + (CLOSED - 1) * share) * LEAF / FILL, TALL * out[:, 3]
    )
    if box is not None:
        out = out[
            (out[:, 0] >= box[0])
            & (out[:, 0] < box[2])
            & (out[:, 1] >= box[1])
            & (out[:, 1] < box[3])
        ]
    return out


def apart(trees, near):
    """The trees, the highest first, without those that stand closer than `near` to a higher one."""
    trees = trees[np.lexsort((trees[:, 0], trees[:, 1], -trees[:, 3]))]
    cells, keep = {}, []
    for i, (x, y) in enumerate(trees[:, :2].tolist()):
        c, r = int(x // near), int(y // near)
        close = (q for a in (-1, 0, 1) for b in (-1, 0, 1) for q in cells.get((c + a, r + b), ()))
        if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < near * near for q in close):
            continue
        cells.setdefault((c, r), []).append((x, y))
        keep.append(i)
    return trees[keep]
