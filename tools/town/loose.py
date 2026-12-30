"""Parts that hang in the air: what of a town's mesh touches nothing that stands on the ground
(tests/py/test_town_loose.py). The surfaces are sampled into cubes of CUBE metres; cubes that touch,
also at a corner, are one part. A part is loose when its foot is over HIGH metres from the
ground."""

import math
import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np

CUBE, HIGH, EDGE = 0.15, 2.5, 10.0
SPAN, UP = 1 << 21, 1 << 12  # cubes along x and y, and along z, in one number
STEP = (-1, 0, 1)
NEAR = [(x, y, z) for x in STEP for y in STEP for z in STEP if (x, y, z) > (0, 0, 0)]


FLAT = {"city_lawn", "drive_worn", "painted_street", "sidewalk", "kerb", "wire", "rail_tie",
        "rail_steel", "track_ballast", "BF_shrub_mass"}  # fmt: skip


def cubes(pos, idx):
    """The cubes that the triangles pass through, each as one number."""
    t = np.asarray(pos, float)[np.asarray(idx, int).reshape(-1, 3)]
    long = np.sqrt(((t - np.roll(t, 1, 1)) ** 2).sum(2)).max(1)
    steps = np.ceil(long / (CUBE * 0.7)).astype(int).clip(1)
    out = []
    for n in np.unique(steps):
        u, v = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
        u, v = u[u + v <= n] / n, v[u + v <= n] / n
        some = t[steps == n]
        for k in range(0, len(some), max(1, 4_000_000 // len(u))):
            a, b, c = np.moveaxis(some[k : k + max(1, 4_000_000 // len(u))], 1, 0)[:, :, None]
            q = a + (b - a) * u[:, None] + (c - a) * v[:, None]
            q = np.floor(q / CUBE).astype(np.int64).reshape(-1, 3) + (SPAN // 2, SPAN // 2, UP // 2)
            out.append(np.unique((q[:, 0] * SPAN + q[:, 1]) * UP + q[:, 2]))
    return np.unique(np.concatenate(out)) if out else np.empty(0, np.int64)


def joined(keys):
    """A number for each cube: the same for all cubes of one part. `keys`: sorted, each once."""
    top = np.arange(len(keys))
    pairs = []
    for x, y, z in NEAR:
        to = keys + (x * SPAN + y) * UP + z
        at = np.searchsorted(keys, to).clip(max=len(keys) - 1)
        hit = np.flatnonzero(keys[at] == to)
        pairs.append(np.stack([hit, at[hit]]))
    a, b = np.concatenate(pairs, 1)
    while len(a):
        lo, hi = np.minimum(top[a], top[b]), np.maximum(top[a], top[b])
        np.minimum.at(top, hi, lo)
        while (top[top] != top).any():
            top = top[top]
        apart = top[a] != top[b]
        a, b = a[apart], b[apart]
    return top


def parts(faces, ground, window=None):
    """[(middle, size)] of the loose parts of `faces`, [(points, corners of triangles)]; `ground`:
    the height of the ground at (x, y). Of a `window` (x0, y0, x1, y1) the parts with their middle
    in it, seen with what lies up to EDGE metres round it."""
    found = [cubes(pos, idx) for pos, idx in faces if len(idx)]
    if not found:
        return []
    keys = np.unique(np.concatenate(found))
    x, y = keys // UP // SPAN - SPAN // 2, keys // UP % SPAN - SPAN // 2
    if window:
        w = np.array(window) / CUBE + np.array([-EDGE, -EDGE, EDGE, EDGE]) / CUBE
        some = (x >= w[0]) & (y >= w[1]) & (x <= w[2]) & (y <= w[3])
        keys, x, y = keys[some], x[some], y[some]
        if not len(keys):
            return []
    part = joined(keys)
    order = np.argsort(part, kind="stable")
    starts = np.flatnonzero(np.diff(part[order], prepend=-1))
    q = np.stack([x, y, keys % UP - UP // 2])[:, order]
    lo, hi = np.minimum.reduceat(q, starts, 1).T * CUBE, np.maximum.reduceat(q, starts, 1).T * CUBE
    out = []
    for a, b in zip(lo, hi + CUBE, strict=True):
        mid = [float(c) for c in (a + b) / 2]
        if window and not (window[0] <= mid[0] < window[2] and window[1] <= mid[1] < window[3]):
            continue
        if a[2] - ground(mid[0], mid[1]) > HIGH:
            out.append(([round(c, 1) for c in mid], [round(float(c), 1) for c in b - a]))
    return sorted(out, key=lambda e: -math.prod(e[1]))


def _square(at):
    faces, ground, cell = _square.all
    i, j = at
    near = [f for k, f in faces if abs(k[0] - i) < 2 and abs(k[1] - j) < 2]
    window = (i * cell, j * cell, (i + 1) * cell, (j + 1) * cell)
    return parts([within(f, window) for f in near], ground, window)


def within(face, window):
    """The triangles that reach the window with its edge."""
    pos, idx = face
    t = pos[idx.reshape(-1, 3)][:, :, :2]
    x0, y0, x1, y1 = window
    lo, hi = t.min(1), t.max(1)
    some = (hi[:, 0] > x0 - EDGE) & (hi[:, 1] > y0 - EDGE) & (lo[:, 0] < x1 + EDGE)
    return pos, idx.reshape(-1, 3)[some & (lo[:, 1] < y1 + EDGE)].ravel()


def held(parts, posts, reach=0.3):
    """The parts that hang on a post: its foot (x, y) lies within `reach` metres of them. The posts
    of the kit (props.py) are not in the mesh."""
    return [any(abs(x - at[0]) < size[0] / 2 + reach and abs(y - at[1]) < size[1] / 2 + reach
                for x, y in posts) for at, size in parts]  # fmt: skip


def town(m, ground):
    """The loose parts of a whole mesh.Mesh, square by square, some at a time. Wires, the ground
    itself and what lies on it are left out."""
    faces = [(k[1:3], (np.array(v[0], float), np.array(v[2], int)))
             for k, v in m.parts.items() if k[0][1] not in FLAT]  # fmt: skip
    _square.all = faces, ground, m.cell
    squares = sorted({k for k, _ in faces})
    with ProcessPoolExecutor(min(12, os.cpu_count() or 1), get_context("fork")) as pool:
        return [e for some in pool.map(_square, squares) for e in some]
