"""Closed bodies whose faces look into them: the viewer draws a face from its outside alone, so
such a body looks hollow (tests/py/test_town_outward.py). Faces that share corners are one body."""

import numpy as np

GRID, THIN = 1e-3, 1e-5  # corners this near are one, metres; the least volume of a body, m3


def bodies(pos, idx):
    """A number for each triangle, the same for all of one body, and its corners as numbers."""
    spots = np.round(np.asarray(pos, float) / GRID).astype(np.int64)
    _, at = np.unique(spots, axis=0, return_inverse=True)
    t = at.reshape(-1)[np.asarray(idx, int).reshape(-1, 3)]
    top = np.arange(t.max() + 1)
    while True:
        low = top[t].min(1)
        new = top.copy()
        for k in range(3):
            np.minimum.at(new, top[t[:, k]], low)
        new = new[new]
        if (new == top).all():
            return top[t[:, 0]], t
        top = new


def hollow(pos, idx):
    """[(middle, size)] of the closed bodies of some triangles that are inside out."""
    if not len(idx):
        return []
    body, t = bodies(pos, idx)
    whole = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])
    body, t = body[whole], t[whole]
    q = np.asarray(pos, float)[np.asarray(idx, int).reshape(-1, 3)[whole]]
    if not len(t):
        return []
    names, body = np.unique(body, return_inverse=True)
    # closed: each side of a face is the side of another one, the other way round
    many = int(t.max()) + 1
    a, b = np.concatenate([t[:, (0, 1)], t[:, (1, 2)], t[:, (2, 0)]]).T
    there, back = a * many + b, b * many + a
    sides, count = np.unique(there, return_counts=True)
    i = np.searchsorted(sides, back).clip(max=len(sides) - 1)
    j = np.searchsorted(sides, there)
    single = (sides[i] != back) | (count[i] != count[j])
    is_open = np.zeros(len(names), bool)
    is_open[np.tile(body, 3)[single]] = True
    lo = np.full((len(names), 3), np.inf)
    hi = -lo
    np.minimum.at(lo, body, q.min(1))
    np.maximum.at(hi, body, q.max(1))
    r = q - lo[body][:, None]
    volume = np.bincount(body, np.einsum("ij,ij->i", r[:, 0], np.cross(r[:, 1], r[:, 2])) / 6)
    return [([round(float(v), 1) for v in (lo[k] + hi[k]) / 2],
             [round(float(v), 2) for v in hi[k] - lo[k]])
            for k in np.flatnonzero(~is_open & (volume < -THIN))]  # fmt: skip


def town(m):
    """[(material, middle, size)] of the bodies of a mesh.Mesh that are inside out."""
    return [(key[0][1], *e) for key, (pos, _, idx) in m.parts.items() for e in hollow(pos, idx)]
