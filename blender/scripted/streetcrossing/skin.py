"""What a reduced figure keeps of its full surface: a share of the triangles for each region, and
normals that show the folds the triangles are too large for. numpy only."""

import numpy as np
from streetcrossing import figures, shapes

TRIANGLES = 5700  # of one figure in the model: 40,000 for the set
SHARE = {"face": 800, "ears": 120, "head": 560, "hands": 460, "feet": 460}  # the body has the rest
SPOTS = np.array([[1, 1, 4], [1, 4, 1], [4, 1, 1], [2, 2, 2]]) / 6  # four points in a triangle


def regions(parts, verts, bold=1.0):
    """The region of each vertex: a place in SHARE, or len(SHARE) for the body. A hand, a shoe and
    a head are where their own part's surface is, however close the clothes hang beside them."""
    order = list(SHARE)
    out = np.full(len(verts), len(order))
    for part in parts:
        if part["name"] == "head":
            region = "head"
        elif part["name"].endswith(" hand"):
            region = "hands"
        elif part.get("use") in figures.SHOES:
            region = "feet"
        else:
            continue
        low, high = figures.reach(part)
        near = np.nonzero(((verts > low - 0.02) & (verts < high + 0.02)).all(axis=1))[0]
        away = figures.shape(part, *verts[near].T, 0.03, bold)
        own = near[away < 0.005]
        out[own] = order.index(region)
        if region == "head":
            p = np.stack(shapes.local(*verts[own].T, part["at"], figures.frame_of(part)), 1)
            p = p / figures.size_of(part)
            face = ((p - [0, 0.075, -0.03]) ** 2).sum(axis=1) < 0.078**2
            out[own[face]] = order.index("face")
            if any(p["name"] == "ears" for p in part.get("more", [])):
                ear = np.abs(p - [0, -0.012, -0.01]) < [1, 0.03, 0.046]
                out[own[ear.all(axis=1) & (np.abs(p[:, 0]) > 0.068)]] = order.index("ears")
    return out


def read(parts, at, step):
    """How far points are from the full surface, and its unit normals there: five readings each,
    one at the point and four `step` round it."""
    way = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]) / np.sqrt(3)
    off = np.multiply.outer(np.vstack([[0, 0, 0], way]), np.broadcast_to(step, len(at)))
    points = (at + off.transpose(0, 2, 1)).reshape(-1, 3)
    away, *near = figures.field(parts, *points.T).reshape(5, -1)
    out = np.einsum("wn,wk->nk", near, way)
    return away, out / np.maximum(np.linalg.norm(out, axis=1), 1e-12)[:, None]


def without_flaps(verts, faces):
    """The mesh less its flaps: two triangles back to back on the same three corners, nothing
    between them. Blender would keep one of the two and leave its edges open."""
    corners = np.sort(faces, axis=1)
    _, place, count = np.unique(corners, axis=0, return_inverse=True, return_counts=True)
    used, faces = np.unique(faces[count[place.ravel()] == 1], return_inverse=True)
    return verts[used], faces.reshape(-1, 3)


def turned_over(parts, verts, faces):
    """Which triangles face away from the outside of the surface under them."""
    a, b, c = verts[faces].transpose(1, 0, 2)
    out = np.cross(b - a, c - a)
    long = np.linalg.norm(out, axis=1)
    _, true = read(parts, (a + b + c) / 3, np.sqrt(long) / 4 + 0.002)
    return (out * true).sum(axis=1) < 0.1 * long


def _onto(parts, verts):
    """Points near the surface, moved onto it."""
    for _ in range(3):
        away, out = read(parts, verts, 0.004)
        verts = verts - np.clip(away, -0.01, 0.01)[:, None] * out
    return verts


def settled(parts, verts, faces, rounds=6):
    """Vertices near the surface moved onto it. The corners of a triangle that turns over on the
    way go to the middle of their neighbours first."""
    ends = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    count = np.bincount(ends[:, 0], minlength=len(verts))[:, None]
    verts, look = _onto(parts, verts), np.arange(len(faces))
    for _ in range(rounds):
        loose = np.unique(faces[look[turned_over(parts, verts, faces[look])]])
        if len(loose) == 0:
            break
        middle = np.zeros_like(verts)
        np.add.at(middle, ends[:, 0], verts[ends[:, 1]])
        verts[loose] = _onto(parts, (verts[loose] + middle[loose] / count[loose]) / 2)
        look = np.nonzero(np.isin(faces, loose).any(axis=1))[0]
    return verts


def _unit(rows):
    return rows / np.maximum(np.linalg.norm(rows, axis=-1, keepdims=True), 1e-12)


def _seen(parts, verts, faces):
    """What each triangle should look like: its area, and the full surface at SPOTS in it: how far
    off it is (n, 4) and its normals (n, 4, 3)."""
    a, b, c = verts[faces].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    points = np.einsum("bi,tij->tbj", SPOTS, verts[faces]).reshape(-1, 3)
    step = np.repeat(np.clip(np.sqrt(area) / 6, 0.003, 0.008), len(SPOTS))
    away, true = read(parts, points, step)
    return area, away.reshape(len(faces), -1), true.reshape(len(faces), -1, 3)


def _fitted(own, verts, faces, seen, rounds=60):
    """Vertex normals so that shading between the vertices comes as close as it can to the full
    surface: least squares over the SPOTS. `own` are the surface's normals at the vertices."""
    a, b, c = verts[faces].transpose(1, 0, 2)
    area, _, true = seen
    facing = (true * _unit(np.cross(b - a, c - a))[:, None]).sum(axis=2).ravel()
    weight = np.repeat(area, len(SPOTS)) * (facing > -0.2)  # not where a hem folds under it
    true = true.reshape(-1, 3)
    corner, share = np.repeat(faces, len(SPOTS), axis=0), np.tile(SPOTS, (len(faces), 1))

    def spread(values):
        total = [
            np.bincount(corner.ravel(), (share * v[:, None]).ravel(), len(verts)) for v in values.T
        ]
        return np.stack(total, 1)

    size = np.bincount(corner.ravel(), (share**2 * weight[:, None]).ravel(), len(verts))
    hold = 0.02 * (size + size.mean())[:, None]  # ties loose vertices to their own normal
    x = own
    rest = spread(weight[:, None] * true) + hold * x

    def applied(v):
        return spread(weight[:, None] * (share[..., None] * v[corner]).sum(axis=1)) + hold * v

    rest = rest - applied(x)  # conjugate gradients, scaled by the diagonal
    scaled = rest / (size[:, None] + hold)
    way, now = scaled, (rest * scaled).sum(axis=0)
    for _ in range(rounds):
        push = applied(way)
        by = now / np.maximum((way * push).sum(axis=0), 1e-30)
        x, rest = x + by * way, rest - by * push
        scaled = rest / (size[:, None] + hold)
        now, last = (rest * scaled).sum(axis=0), now
        if now.max() < 1e-14:
            break
        way = scaled + now / np.maximum(last, 1e-30) * way
    return _unit(x)


def _misfit(normals, faces, seen):
    """How unlike the full surface each triangle shades and lies, times its area."""
    area, away, true = seen
    own = _unit(np.einsum("bi,tij->tbj", SPOTS, normals[faces]))
    return area * (((own - true) ** 2).sum(axis=2) + (away / 0.018) ** 2).sum(axis=1)


def _slim(a, b, c):
    """From 0, a sliver, to 1, a triangle of equal sides."""
    sides = ((b - a) ** 2 + (c - b) ** 2 + (a - c) ** 2).sum(axis=1)
    return 2 * np.sqrt(3) * np.linalg.norm(np.cross(b - a, c - a), axis=1) / (sides + 1e-18)


def _turnable(verts, normals, faces):
    """Edges a-b between the triangles a-b-c and b-a-d that could lie from c to d: the corners a,
    b, c, d and the two triangles. The mesh stays closed, no triangle turns over or gets thin."""
    count = len(verts)
    a, b, c = (np.concatenate([faces[:, (i + k) % 3] for i in range(3)]) for k in range(3))
    key = a * count + b
    order = np.argsort(key, kind="stable")
    there = key[order]
    new = np.r_[True, there[1:] != there[:-1], True]
    alone = new[:-1] & new[1:]

    def find(a, b):
        place = np.minimum(np.searchsorted(there, a * count + b), len(there) - 1)
        return place, there[place] == a * count + b

    back, both = find(b, a)
    use = np.nonzero((a < b) & both & alone[np.searchsorted(there, key)] & alone[back])[0]
    other = order[back[use]]
    one, two = use % len(faces), other % len(faces)
    a, b, c, d = a[use], b[use], c[use], c[other]
    may = (c != d) & ~find(c, d)[1] & ~find(d, c)[1]
    pa, pb, pc, pd = verts[a], verts[b], verts[c], verts[d]
    out = _unit(normals[a] + normals[b] + normals[c] + normals[d])
    for p, q in ((pa, pd), (pd, pb)):
        may &= (_unit(np.cross(q - p, pc - p)) * out).sum(axis=1) > 0.3
    before = np.minimum(_slim(pa, pb, pc), _slim(pb, pa, pd))
    may &= np.minimum(_slim(pa, pd, pc), _slim(pd, pb, pc)) > np.minimum(0.12, 0.7 * before)
    return [v[may] for v in (a, b, c, d, one, two)]


def shaded(parts, verts, faces, rounds=4):
    """Triangles and vertex normals of a reduced figure. Thinning leaves many edges lying across
    a fold: an edge turns, a-b to c-d, where its two triangles then shade closer to the full
    surface. That costs no triangle."""
    faces = faces.copy()
    seen = _seen(parts, verts, faces)
    _, own = read(parts, verts, 0.006)
    normals = _fitted(own, verts, faces, seen)
    bad = _misfit(normals, faces, seen)
    fresh = np.ones(len(faces), bool)
    for _ in range(rounds):
        a, b, c, d, one, two = _turnable(verts, normals, faces)
        now = bad[one] + bad[two]
        look = (fresh[one] | fresh[two]) & (now > np.median(bad))
        a, b, c, d, one, two, now = (v[look] for v in (a, b, c, d, one, two, now))
        new = np.concatenate([np.stack([a, d, c], 1), np.stack([d, b, c], 1)])
        then = _seen(parts, verts, new)
        worse = _misfit(normals, new, then)
        gain = now - worse[: len(a)] - worse[len(a) :]
        rank = np.empty(len(a), int)
        rank[np.argsort(-gain, kind="stable")] = np.arange(len(a))
        best = np.full(len(faces), len(a))  # of the edges of one triangle only the best one turns
        np.minimum.at(best, np.r_[one, two], np.r_[rank, rank])
        go = np.nonzero((gain > 0.03 * now) & (rank == best[one]) & (rank == best[two]))[0]
        ends = np.sort(np.stack([c, d], 1)[go], axis=1)
        go = go[np.unique(ends, axis=0, return_index=True)[1]]
        if len(go) == 0:
            break
        put, take = np.r_[one[go], two[go]], np.r_[go, go + len(a)]
        faces[put], bad[put] = new[take], worse[take]
        for whole, part in zip(seen, then, strict=True):
            whole[put] = part[take]
        moved = np.zeros(len(verts), bool)
        moved[new[take]] = True
        fresh = moved[faces].sum(axis=1) > 1
    return faces, _fitted(own, verts, faces, seen)


def normals(parts, verts, faces):
    """A normal for each vertex of a triangle mesh, for shading as the full surface does."""
    return _fitted(read(parts, verts, 0.006)[1], verts, faces, _seen(parts, verts, faces))
