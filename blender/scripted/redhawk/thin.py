"""Fewer triangles for a closed skin: edges are collapsed where the surface is flat, so its folds
and corners keep their places. Quadric errors after Garland and Heckbert, in plain Python."""

import heapq

import numpy as np

FLIP = 0.25  # cosine: no triangle turns further than this in one step


def _plane_sums(verts, faces):
    """For every vertex the ten numbers of the summed squared distances from its planes."""
    a, b, c = verts[faces].transpose(1, 0, 2)
    way = np.cross(b - a, c - a)
    size = np.linalg.norm(way, axis=1)
    plane = np.c_[way / np.maximum(size, 1e-15)[:, None], np.zeros(len(way))]
    plane[:, 3] = -(plane[:, :3] * a).sum(axis=1)
    i, j = np.triu_indices(4)
    share = plane[:, i] * plane[:, j] * size[:, None]
    out = np.zeros((len(verts), 10))
    for k in range(3):
        np.add.at(out, faces[:, k], share)
    return [tuple(q) for q in out.tolist()]


def _best(q, a, b):
    """Error and place of the point that replaces an edge: where its planes meet best, or the
    better one of ends and middle when they do not meet near it."""
    aa, ab, ac, ad, bb, bc, bd, cc, cd, dd = q

    def error(p):
        x, y, z = p
        return (
            x * (aa * x + 2 * (ab * y + ac * z + ad))
            + y * (bb * y + 2 * (bc * z + bd))
            + z * (cc * z + 2 * cd)
            + dd
        )

    middle = tuple(0.5 * (s + t) for s, t in zip(a, b, strict=True))
    choice = [middle, a, b]
    u, v, w = bb * cc - bc * bc, ac * bc - ab * cc, ab * bc - ac * bb
    det = aa * u + ab * v + ac * w
    if det > 1e-6 * (aa + bb + cc) ** 3:
        x = -(u * ad + v * bd + w * cd) / det
        y = -(v * ad + (aa * cc - ac * ac) * bd + (ab * ac - aa * bc) * cd) / det
        z = -(w * ad + (ab * ac - aa * bc) * bd + (aa * bb - ab * ab) * cd) / det
        p = (x, y, z)
        if sum((s - t) ** 2 for s, t in zip(p, middle, strict=True)) < sum(
            (s - t) ** 2 for s, t in zip(a, b, strict=True)
        ):
            choice.insert(0, p)
    return min((error(p), k, p) for k, p in enumerate(choice))[::2]


def _normal(a, b, c):
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    return uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx


def _turns(old, new):
    """Whether a triangle turns too far or shrinks to nothing."""
    (a, b, c), (x, y, z) = old, new
    dot = a * x + b * y + c * z
    size = (a * a + b * b + c * c) * (x * x + y * y + z * z)
    return dot <= 0 or dot * dot < FLIP * FLIP * size


def thinned(verts, faces, count, hold=None):
    """The skin with at most `count` triangles. Vertices in the mask `hold` stay as they are."""
    verts = np.round(verts, 6)  # so that no last digit decides which edge goes first
    at = [tuple(p) for p in verts.tolist()]
    sums = _plane_sums(verts, faces)
    tris = [list(t) for t in np.asarray(faces).tolist()]
    round_ = [set() for _ in at]
    for k, t in enumerate(tris):
        for v in t:
            round_[v].add(k)
    fixed = [False] * len(at) if hold is None else list(map(bool, hold))
    age = [0] * len(at)
    heap = []

    def offer(a, b):
        if not (fixed[a] or fixed[b]):
            q = tuple(s + t for s, t in zip(sums[a], sums[b], strict=True))
            error, p = _best(q, at[a], at[b])
            heapq.heappush(heap, (error, a, b, age[a], age[b], p))

    def near(v):
        return {w for k in round_[v] for w in tris[k]} - {v}

    for a, b in {(min(p), max(p)) for t in tris for p in zip(t, t[1:] + t[:1], strict=True)}:
        offer(a, b)
    left = len(tris)
    while left > count and heap:
        _, a, b, age_a, age_b, p = heapq.heappop(heap)
        if age[a] != age_a or age[b] != age_b or not round_[a] or not round_[b]:
            continue
        shared, beside = round_[a] & round_[b], near(a) & near(b)
        if len(shared) != 2 or len(beside) != 2 or min(len(round_[w]) for w in beside) < 4:
            continue  # the skin would touch itself or fold flat
        bad = False
        for v in (a, b):
            for k in round_[v] - shared:
                old = [at[w] for w in tris[k]]
                new = [p if w == v else at[w] for w in tris[k]]
                bad = bad or _turns(_normal(*old), _normal(*new))
        if bad:
            continue
        for k in shared:
            for w in tris[k]:
                round_[w].discard(k)
            tris[k] = None
        for k in round_[b]:
            tris[k] = [a if w == b else w for w in tris[k]]
        round_[a] |= round_[b]
        round_[b] = set()
        at[a] = p
        sums[a] = tuple(s + t for s, t in zip(sums[a], sums[b], strict=True))
        age[a] += 1
        age[b] += 1
        left -= 2
        for w in near(a):
            offer(min(a, w), max(a, w))
    faces = np.array([t for t in tris if t])
    used, faces = np.unique(faces, return_inverse=True)
    return np.array(at)[used], faces.reshape(-1, 3)
