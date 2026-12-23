"""Triangle meshes as (vertices, triangles): putting them together, their normals, and tubes.

numpy only. Triangles run anticlockwise seen from outside, and every part is closed.
"""

import itertools

import numpy as np
from redhawk import surface


def gather(parts):
    """Several meshes as one, without joining their surfaces."""
    verts, faces, n = [], [], 0
    for v, f in parts:
        verts.append(np.asarray(v, float))
        faces.append(np.asarray(f, int) + n)
        n += len(v)
    return np.concatenate(verts), np.concatenate(faces)


def triangles(quads):
    """Each quad as two triangles."""
    return np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])


def grid(low, high, step):
    """The three coordinate lists of an even grid in a box."""
    return [
        np.linspace(a, b, int(np.ceil((b - a) / step)) + 1) for a, b in zip(low, high, strict=True)
    ]


def _parted(values):
    """Samples of a distance shape in which no two sheets of its skin touch along an edge: where
    only two opposite corners of a square lie inside, the one nearer to the skin goes outside."""
    values = np.array(values, float)
    left = True
    while left:
        left = False
        for axes in ((0, 1), (0, 2), (1, 2)):
            view = np.moveaxis(values, axes, (0, 1))
            four = np.stack([view[:-1, :-1], view[1:, :-1], view[1:, 1:], view[:-1, 1:]])
            inside = four < 0
            crossed = (inside[0] == inside[2]) & (inside[1] == inside[3])
            where = np.nonzero(crossed & (inside[0] != inside[1]))
            if len(where[0]):
                corner = np.where(four < 0, four, -np.inf)[:, *where].argmax(axis=0)
                more = np.array([(0, 0), (1, 0), (1, 1), (0, 1)])[corner].T
                view[where[0] + more[0], where[1] + more[1], where[2]] = 1e-4
                left = True
    return values


def _untied(verts, faces):
    """The same skin with a vertex of its own for each fan of triangles, where two of them met in
    their tips only."""
    n, at = len(verts), faces.ravel()
    before, after = (np.roll(faces, k, axis=1).ravel() for k in (1, -1))
    order = np.argsort(before * n + at)
    # from corner to corner round a vertex: the triangle on the other side of the edge ahead
    turn = order[np.searchsorted((before * n + at)[order], after * n + at)]
    fan = np.arange(len(at))
    for _ in range(6):
        fan, turn = np.minimum(fan, fan[turn]), turn[turn]
    _, first, faces = np.unique(fan, return_index=True, return_inverse=True)
    return verts[at[first]], faces.reshape(-1, 3)


def skin(field, lines):
    """The surface of a distance shape as triangles, its corners on the surface.

    `field` takes x, y, z; `lines` are the coordinates of the grid it is looked for on.
    """
    x, y, z = np.meshgrid(*lines, indexing="ij", sparse=True)
    values = np.broadcast_to(field(x, y, z), [len(a) for a in lines])
    verts, quads = surface.nets(_parted(values), lines)
    reach = 0.5 * min(np.diff(a).min() for a in lines)
    for _ in range(2):
        away, out = probe(field, verts)
        verts = verts - np.clip(away, -reach, reach)[:, None] * out
    return _untied(verts, triangles(quads))


def probe(field, points, reach=0.004):
    """Distance of points from a shape and the way out of it there (unit vectors)."""
    way = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]) / np.sqrt(3)
    at = points[None] + reach * way[:, None]
    read = field(*at.reshape(-1, 3).T).reshape(4, -1)
    out = np.einsum("wn,wk->nk", read, way)
    out /= np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]
    return field(*points.T), out


def crisp(field, points, reach):
    """Vertices of a skin moved onto the edges and corners of its shape: each to where the planes
    of the surface round it, read `reach` away, meet best."""
    ways = [w for w in itertools.product((-1, 0, 1), repeat=3) if sum(map(abs, w)) in (1, 3)]
    a, b = 0.02 * len(ways) * np.eye(3), 0.0
    for way in np.array(ways, float):
        step = reach * way / np.linalg.norm(way)
        away, out = probe(field, points + step, 0.1 * reach)
        a = a + out[:, :, None] * out[:, None]
        b = b + out * (out @ step - away)[:, None]
    step = np.linalg.solve(a, b[..., None])[..., 0]
    long = np.linalg.norm(step, axis=1)[:, None]
    return points + step * np.minimum(1, reach / np.maximum(long, 1e-12))


def tube(rings, ends=True):
    """A closed skin over rings of points (rows of equal length, anticlockwise seen from the end).

    `ends` closes each end with a fan about its middle.
    """
    rings = np.asarray(rings, float)
    k, n = rings.shape[:2]
    a = np.arange(n)
    b = np.roll(a, -1)
    faces = []
    for i in range(k - 1):
        low, high = i * n, (i + 1) * n
        faces.append(np.stack([low + a, low + b, high + b], 1))
        faces.append(np.stack([low + a, high + b, high + a], 1))
    verts = rings.reshape(-1, 3)
    if ends:
        verts = np.concatenate([verts, rings[[0, -1]].mean(axis=1)])
        faces.append(np.stack([np.full(n, k * n), b, a], 1))
        last = (k - 1) * n
        faces.append(np.stack([np.full(n, k * n + 1), last + a, last + b], 1))
    return verts, np.concatenate(faces)


def strips(k, n):
    """Where the corners of the triangles of a `tube` of k rings of n points lie: in which strip
    from line to line, on its first line (0) or its second one (1), and on which ring."""
    a, one = np.arange(n), np.ones((n, 1), int)
    strip = np.tile(a[:, None], (2 * k, 3))
    side = [one * (0, 1, 1), one * (0, 1, 0)] * (k - 1) + [one * (0.5, 1, 0), one * (0.5, 0, 1)]
    ring = [one * (i + np.array(r)) for i in range(k - 1) for r in ((0, 0, 1), (0, 1, 1))]
    ring += [0 * one * (1, 1, 1), (k - 1) * one * (1, 1, 1)]
    return strip, np.concatenate(side), np.concatenate(ring)


def wrapped(k, n, top=0.25):
    """The places of those corners in a picture that lies on the tube mirrored: across, from its
    back (1), which is `top` of the way round, to its belly (-1); and along it, from 0 to 1."""
    strip, side, ring = strips(k, n)
    turn = (strip + side) / n - top
    return 1 - 4 * np.abs((turn + 0.5) % 1 - 0.5), ring / (k - 1)


def arched(rings, lean=0.55):
    """A tube whose strips from line to line are arched in their shading only, so that each one
    reads as a round strand: its triangles, and how far the shading leans at their corners.
    `lean` is one number or a column with one for each line."""
    rings = np.asarray(rings, float)
    verts, faces = tube(rings)
    side = np.roll(rings, -1, axis=1) - rings
    side *= lean / np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-6)
    low, high = side[:-1], side[1:]
    one, two = np.stack([-low, low, high], 2), np.stack([-low, high, -high], 2)
    out = np.zeros((len(faces), 3, 3))
    strips = np.concatenate([one, two], axis=1).reshape(-1, 3, 3)
    out[: len(strips)] = strips
    return verts, faces, out


def frames(line, up):
    """Unit vectors along a polyline, to its left and out of it, kept close to `up`."""
    line = np.asarray(line, float)
    along = np.gradient(line, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    out = np.broadcast_to(np.asarray(up, float), along.shape)
    left = np.cross(out, along)
    left /= np.linalg.norm(left, axis=1)[:, None]
    return along, left, np.cross(along, left)


def limb(line, across, high, sides=8, up=(0, 0, 1), bump=None):
    """A round limb along a polyline: half-widths `across` and half-heights `high` at each point.

    `bump` (points, sides) adds to the radius.
    """
    line = np.asarray(line, float)
    _, left, out = frames(line, up)
    turn = 2 * np.pi * np.arange(sides) / sides
    more = 0 if bump is None else np.asarray(bump)
    a = (np.asarray(across, float)[:, None] + more) * np.cos(turn)
    b = (np.asarray(high, float)[:, None] + more) * np.sin(turn)
    return tube(line[:, None] + a[..., None] * left[:, None] + b[..., None] * out[:, None])


def ring(at, out, radius, thick, sides=16, across=6):
    """A closed ring of round section round the axis `out`."""
    out = np.asarray(out, float) / np.linalg.norm(out)
    side = np.cross((0, 0, 1), out)
    side /= np.linalg.norm(side)
    up = np.cross(out, side)
    turn, roll = (2 * np.pi * np.arange(n) / n for n in (sides, across))
    way = np.cos(turn)[:, None] * side + np.sin(turn)[:, None] * up
    r = radius + thick * np.cos(roll)
    verts = at + way[:, None] * r[None, :, None] + (thick * np.sin(roll))[None, :, None] * out
    i, j = np.meshgrid(np.arange(sides), np.arange(across), indexing="ij")
    k, m = (i + 1) % sides, (j + 1) % across
    quads = np.stack([i * across + j, k * across + j, k * across + m, i * across + m], -1)
    return verts.reshape(-1, 3), triangles(quads.reshape(-1, 4))


def ball(at, out, radius, depth, sides=14, rows=4):
    """A flattened ball, its axis along `out`."""
    out = np.asarray(out, float) / np.linalg.norm(out)
    side = np.cross((0, 0, 1), out)
    side /= np.linalg.norm(side)
    up = np.cross(out, side)
    turn = 2 * np.pi * np.arange(sides) / sides
    way = np.cos(turn)[:, None] * side + np.sin(turn)[:, None] * up
    rise = np.linspace(-0.45 * np.pi, 0.45 * np.pi, rows + 1)
    return tube([at + radius * np.cos(r) * way + depth * np.sin(r) * out for r in rise])


def corner_normals(verts, faces, crease=40.0):
    """A normal for every corner of every triangle: the mean over the neighbours round its vertex
    that turn by less than `crease` degrees, so folds stay sharp and the rest is smooth."""
    a, b, c = verts[faces].transpose(1, 0, 2)
    flat = np.cross(b - a, c - a)
    size = np.linalg.norm(flat, axis=1)
    unit = flat / np.maximum(size, 1e-15)[:, None]
    corner = faces.ravel()
    order = np.argsort(corner, kind="stable")
    first = np.r_[0, np.nonzero(np.diff(corner[order]))[0] + 1, len(order)]
    count = np.diff(first)
    out = np.zeros((len(corner), 3))
    limit = np.cos(np.radians(crease))
    for n in np.unique(count):  # vertices with the same number of triangles together
        group = order[first[:-1][count == n][:, None] + np.arange(n)]
        face = group // 3
        near = np.einsum("gik,gjk->gij", unit[face], unit[face]) > limit
        out[group] = np.einsum("gij,gjk->gik", near, flat[face])
    long = np.linalg.norm(out, axis=1)
    bad = long < 1e-12
    out[bad] = np.repeat(unit, 3, axis=0)[bad]
    return (out / np.maximum(np.linalg.norm(out, axis=1), 1e-15)[:, None]).reshape(-1, 3, 3)
