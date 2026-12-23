"""Small feathers in rows: one pattern of a few triangles laid many times over a surface.

A pattern lies in its own plane: `a` along the feather (0 root, 1 tip), `b` across it (-0.5 to
0.5, left positive) and `h`, how far it stands off the surface as a share of its lift. Its root is
sunk into the surface and its underside closed, so nothing floats and no edge is open.
"""

import numpy as np
from redhawk import mesh


def zipped(left, right, along):
    """Triangles of the strip between two lines of vertex numbers that share both their ends;
    `along` says how far on each vertex lies. Seen with the line's way up the page, `left` lies
    left; the triangles run anticlockwise."""
    faces, i, j = [], 0, 0
    while i < len(left) - 1 or j < len(right) - 1:
        on_right = i == len(left) - 1 or (
            j < len(right) - 1 and along[right[j + 1]] <= along[left[i + 1]]
        )
        tri = [right[j], right[j + 1] if on_right else left[i + 1], left[i]]
        i, j = (i, j + 1) if on_right else (i + 1, j)
        if len(set(tri)) == 3:
            faces.append(tri)
    return faces


def pattern(side, spine=(), left=None):
    """A closed feather. `side` lists points (a, b, h) of its right edge from the root to the tip,
    both included; `left` those of the other edge (mirrored when missing); `spine` the points
    between root and tip where the shaft runs. Without a spine the upper side spans from edge to
    edge and the underside from the root; with one the shaft carries the upper side."""
    right = np.asarray(side, float)
    other = right * [1, -1, 1] if left is None else np.asarray(left, float)
    spine = np.asarray(spine, float).reshape(-1, 3)
    n, m, k = len(right), len(other), len(spine)
    verts = np.concatenate([right, other[1:-1], spine])
    rim_right = list(range(n))
    rim_left = [0, *range(n, n + m - 2), n - 1]
    shaft = [0, *range(n + m - 2, n + m - 2 + k), n - 1]
    along = verts[:, 0]
    across = zipped(rim_left, rim_right, along)
    if k:
        faces = zipped(shaft, rim_right, along) + zipped(rim_left, shaft, along)
        faces += [t[::-1] for t in across]
    else:
        rim = rim_right + rim_left[-2:0:-1]
        faces = across + [[b, a, 0] for a, b in zip(rim[1:], rim[2:], strict=False)]
    return verts, np.array(faces)


# The round ends of these two and of the wings' coverts (fans.py) are drawn on them (picture.py):
# their corners lie outside the round and in the dark, like the gaps between the real ones.
SCALE = pattern(  # body scale: it comes from under the row before and rises to a blunt end
    [(0, 0, -3.2), (0.30, -0.50, 0.05), (0.88, -0.41, 0.68), (1.02, 0, 0.78)],
)
PLATE = pattern(  # the arms' longer ones: flat, close together
    [(0, 0, -2.0), (0.18, -0.48, 0.05), (0.80, -0.50, 0.65), (1, -0.36, 0.9), (1, 0.36, 0.9)],
    [(0.58, 0, 0.85)],  # its middle: without it the plate would cut through the round arm
    [(0, 0, -2.0), (0.18, 0.48, 0.05), (0.80, 0.50, 0.65), (1, 0.36, 0.9)],
)
# ragged feather that hangs down the leg
STRAND = pattern(
    [(0, 0, -1.2), (0.25, -0.4, 0.0), (0.6, -0.5, 0.1), (0.85, -0.3, 0.55), (1, 0.05, 1.0)],
    [(0.25, 0, 0.7), (0.6, 0, 1.0)],
)
# broad and smooth, with a low ridge: the hand's
BROAD = pattern(
    [
        *((0, 0, -0.6), (0.14, -0.36, -0.1), (0.45, -0.5, 0.0), (0.76, -0.46, 0.2)),
        *((0.94, -0.28, 0.45), (1, 0.02, 0.55)),
    ],
    [(0.14, 0, 0.5), (0.45, 0.02, 0.95), (0.76, 0.03, 1.0), (0.94, 0.02, 0.9)],
)
BRISTLE = pattern([(0, 0, -1.2), (0.5, -0.5, 0.5), (1, 0, 0.8)])  # short, fine


def lay(shape, at, along, out, length, width, lift, field=None):
    """Lay a pattern at each root point `at`, pointing `along`, standing off toward `out`.

    `length`, `width` and `lift` are one value or one for each feather. With a distance shape in
    `field` every point is set at its height over that surface; else over the plane of the root.
    """
    points, faces = shape
    at, along, out = (np.asarray(v, float) for v in (at, along, out))
    n = len(at)
    length, width, lift = (np.broadcast_to(v, n)[:, None] for v in (length, width, lift))
    left = np.cross(out, along)
    a, b, h = points.T
    high = h * lift
    q = (
        at[:, None]
        + (a * length)[..., None] * along[:, None]
        + (b * width)[..., None] * left[:, None]
    )
    if field is None:
        q = q + high[..., None] * out[:, None]
    else:
        flat = q.reshape(-1, 3)
        away, way = mesh.probe(field, flat)
        step = np.clip(high.ravel() - away, -0.05, 0.05)
        q = (flat + step[:, None] * way).reshape(q.shape)
    index = faces[None] + len(points) * np.arange(n)[:, None, None]
    return q.reshape(-1, 3), index.reshape(-1, 3)


def comb(shape, at, flow, length, width, lift, field, steps=12):
    """Lay a pattern along curved lines over a distance shape: each feather begins at its root
    point `at` and follows `flow`, which gives unit vectors for points and the ways out there."""
    points, faces = shape
    n = len(at)
    length, width, lift = (np.broadcast_to(v, n)[:, None] for v in (length, width, lift))
    line, p = [], np.asarray(at, float)
    for _ in range(steps + 1):
        away, out = mesh.probe(field, p)
        p = p - np.clip(away, -0.03, 0.03)[:, None] * out
        along = flow(p, out)
        line.append((p, along, out))
        p = p + along * length / steps
    line = np.array(line)  # step, what, feather, xyz
    a, b, h = points.T
    k = np.rint(a * steps).astype(int)
    on, along, out = line[k, 0], line[k, 1], line[k, 2]  # pattern point, feather, xyz
    q = on + np.cross(out, along) * (b[:, None] * width.T)[..., None]
    q = q + out * (h[:, None] * lift.T)[..., None]
    index = faces[None] + len(points) * np.arange(n)[:, None, None]
    return q.transpose(1, 0, 2).reshape(-1, 3), index.reshape(-1, 3)


def glint(a, b, out, wide, deep=0.004):
    """A thin closed sliver along an edge, where the patina is rubbed down to the metal. It
    reaches `deep` under it."""
    way = b - a
    side = np.cross(way, out)
    side *= wide / np.linalg.norm(side)
    middle = 0.5 * (a + b) + 0.0015 * out
    lift = 0.0008 * out
    verts = np.array([a + 0.06 * way + lift, middle + side, b - 0.10 * way + lift, middle - side])
    under = middle - deep * out
    faces = [(0, 1, 2), (0, 2, 3), (1, 0, 4), (2, 1, 4), (3, 2, 4), (0, 3, 4)]
    return np.concatenate([verts, [under]]), np.array(faces)


def contours(verts, faces, value, level):
    """The closed lines on a closed mesh where `value` (one number for each vertex) is `level`."""
    v = value[faces] - level
    v = np.where(v == 0, 1e-9, v)
    mixed = np.nonzero((v.min(axis=1) < 0) & (v.max(axis=1) > 0))[0]
    onward, place = {}, {}
    for f in mixed:
        ends = {}
        for i in range(3):
            j = (i + 1) % 3
            p, q = v[f, i], v[f, j]
            if (p < 0) == (q < 0):
                continue
            a, b = faces[f, i], faces[f, j]
            key = (min(a, b), max(a, b))
            ends[p < 0] = key
            place[key] = verts[a] + (verts[b] - verts[a]) * (p / (p - q))
        onward[ends[True]] = ends[False]
    loops = []
    while onward:
        start, now = onward.popitem()
        loop = [start]
        while now != start:
            loop.append(now)
            now = onward.pop(now)
        loops.append(np.array([place[k] for k in loop]))
    return loops


def rows(verts, faces, value, levels, wide):
    """Root points of feathers in rows round a surface: along each level line of `value`, about
    `wide` apart (one length, or one for each level), every other row set half a feather on. Gives
    points and their row numbers."""
    at, row = [], []
    wide = np.broadcast_to(wide, len(levels))
    for i, level in enumerate(levels):
        for loop in contours(verts, faces, value, level):
            start = np.argmin(loop[:, 1])  # the same side in every row, so the rows interlock
            loop = np.roll(loop, -start, axis=0)
            closed = np.vstack([loop, loop[:1]])
            way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(closed, axis=0), axis=1))]
            n = int(round(way[-1] / wide[i]))
            if n < 3:
                continue
            q = (np.arange(n) + 0.5 * (i % 2)) / n * way[-1]
            at.append(np.stack([np.interp(q, way, closed[:, k]) for k in range(3)], 1))
            row += [i] * n
    return np.concatenate(at), np.array(row)


def heading(value, points, out, step=0.004):
    """The way `value` grows along the surface at points with outward vectors `out`."""
    way = np.stack(
        [
            (value(*(points + step * e).T) - value(*(points - step * e).T)) / (2 * step)
            for e in np.eye(3)
        ],
        1,
    )
    way -= (way * out).sum(axis=1)[:, None] * out
    return way / np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None]
