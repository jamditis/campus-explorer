"""The order the skyline's faces are drawn in, and which of them anyone can see.

20 km away the viewer's depth buffer cannot tell one tower from the next (with the walker's near
plane its steps are 250 m deep), so the faces are stored far to near and drawn in that order over
each other. Every camera stands on or over the campus, and what stands outside the circle of the
cameras lies in one order for all of them: of two things on one line of sight the one farther from
the middle of the circle is the farther one. That holds for things that are small against their
distance. For the long sheds and rows of the near plain `painter` is given several eyes, and an
order that is right from all of them.
Needs numpy, and Pillow for `seen`.
"""

from __future__ import annotations

import heapq

import numpy as np

BIN = np.radians(0.01)  # 3.7 m at 21 km
MIDDLE = np.radians(120)  # bearings are counted from here: the cut lies north-west, over the hills


def _flat(faces):
    """All corners in one array, and where each face's corners start."""
    size = np.array([len(f) for f in faces])
    start = np.concatenate([[0], np.cumsum(size)])
    return np.array([p for f in faces for p in f], float).reshape(-1, 3), start


def normals(faces) -> np.ndarray:
    p, start = _flat(faces)
    q = np.roll(p, -1, axis=0)
    q[start[1:] - 1] = p[start[:-1]]
    return np.add.reduceat(np.cross(p, q), start[:-1], axis=0)


def turned(faces, eyes) -> np.ndarray:
    """Which faces look toward at least one of the eyes."""
    n = normals(faces)
    first = np.array([f[0] for f in faces])
    hit = [np.einsum("ij,ij->i", n, np.asarray(e) - first) > 1e-6 for e in eyes]
    return np.any(hit, axis=0)


def spans(faces, eye=(0.0, 0.0), fine=BIN):
    """For each face and each narrow bin of bearing it covers, seen from `eye`: the distance of
    its far side. Returns three arrays: face, bin, distance."""
    p, start = _flat(faces)
    x, y = p[:, 0] - eye[0], p[:, 1] - eye[1]
    s, c = np.sin(MIDDLE), np.cos(MIDDLE)
    p[:, 0], p[:, 1] = x * c - y * s, x * s + y * c
    q = np.roll(p, -1, axis=0)
    q[start[1:] - 1] = p[start[:-1]]
    owner = np.repeat(np.arange(len(faces)), np.diff(start))
    a, b = np.arctan2(p[:, 0], p[:, 1]), np.arctan2(q[:, 0], q[:, 1])
    swap = a > b
    p[swap], q[swap] = q[swap].copy(), p[swap].copy()
    a, b = np.minimum(a, b), np.maximum(a, b)
    lo, hi = np.floor(a / fine).astype(int), np.floor(b / fine).astype(int)
    count = hi - lo + 1
    edge = np.repeat(np.arange(len(lo)), count)
    step = np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count)
    bins = lo[edge] + step
    t = np.clip((bins + 0.5) * fine, a[edge], b[edge])
    # where the ray at bearing t meets the edge
    s, c = np.sin(t), np.cos(t)
    d = q[edge] - p[edge]
    cross = d[:, 0] * c - d[:, 1] * s
    safe = np.where(np.abs(cross) < 1e-9, 1.0, cross)
    along = np.where(np.abs(cross) < 1e-9, 0.5, (p[edge, 1] * s - p[edge, 0] * c) / safe)
    at = p[edge, :2] + np.clip(along, 0, 1)[:, None] * d[:, :2]
    far = np.hypot(at[:, 0], at[:, 1])
    face = owner[edge]
    by = np.lexsort((bins, face))
    face, bins, far = face[by], bins[by], far[by]
    new = np.concatenate([[True], (face[1:] != face[:-1]) | (bins[1:] != bins[:-1])])
    at = np.flatnonzero(new)
    return face[at], bins[at], np.maximum.reduceat(far, at)


def painter(faces, group=None, eyes=((0.0, 0.0),), fine=BIN) -> list[int]:
    """Face numbers from far to near, so that no face covers a nearer one when each is drawn over
    the last, seen from any of the `eyes` (the first one settles what they leave open). The faces
    of one `group` (a tower) come one after the other, except where two towers stand in each
    other's way: the file packs best so."""
    count = len(faces)
    group = np.zeros(count, int) if group is None else np.unique(group, return_inverse=True)[1]
    height = np.array([sum(p[2] for p in f) / len(f) for f in faces])
    depth = np.zeros(count)
    links = []
    for eye in eyes:
        face, bins, far = spans(faces, eye, fine)
        if not links:
            np.maximum.at(depth, face, far)
        by = np.lexsort((height[face], -np.round(far, 2), bins))
        face, bins = face[by], bins[by]
        pair = np.flatnonzero(bins[1:] == bins[:-1])
        links.append(np.unique(np.stack([face[pair], face[pair + 1]], 1), axis=0))
    links = np.unique(np.vstack(links), axis=0)
    links = links[links[:, 0] != links[:, 1]]
    # towers first: those that wait for each other are one knot
    between = np.unique(group[links], axis=0)
    between = between[between[:, 0] != between[:, 1]]
    knot = _knots(int(group.max(initial=0)) + 1, between)[group]
    apart = np.unique(knot[links], axis=0)
    apart = apart[apart[:, 0] != apart[:, 1]]
    away = np.zeros(int(knot.max(initial=0)) + 1)
    np.maximum.at(away, knot, depth)
    inside = links[knot[links[:, 0]] == knot[links[:, 1]]]
    where = knot[inside[:, 0]]
    inside, cut = inside[np.argsort(where, kind="stable")], np.sort(where)
    of = np.argsort(knot, kind="stable")
    sorted_ = knot[of]
    out = []
    for k in _line(len(away), apart, away, np.zeros(len(away)), np.zeros(len(away), int)):
        own = of[slice(*np.searchsorted(sorted_, [k, k + 1]))]
        few = inside[slice(*np.searchsorted(cut, [k, k + 1]))]
        few = np.searchsorted(own, few)  # own is in rising order
        out += own[_line(len(own), few, depth[own], height[own], group[own])].tolist()
    return out


def _knots(count: int, links: np.ndarray) -> np.ndarray:
    """A number for each node, the same for nodes that lie on one ring of links (Tarjan)."""
    links = links[np.lexsort((links[:, 1], links[:, 0]))]
    after = np.split(links[:, 1], np.searchsorted(links[:, 0], np.arange(1, count)))
    name = np.full(count, -1)
    first, low, stack, on = {}, {}, [], set()
    names = 0
    for root in range(count):
        if root in first:
            continue
        first[root] = low[root] = len(first)
        stack.append(root)
        on.add(root)
        path = [(root, iter(after[root]))]
        while path:
            node, rest = path[-1]
            step = next(rest, None)
            if step is None:
                path.pop()
                if path:
                    low[path[-1][0]] = min(low[path[-1][0]], low[node])
                if low[node] == first[node]:
                    while True:
                        n = stack.pop()
                        on.discard(n)
                        name[n] = names
                        if n == node:
                            break
                    names += 1
                continue
            step = int(step)
            if step not in first:
                first[step] = low[step] = len(first)
                stack.append(step)
                on.add(step)
                path.append((step, iter(after[step])))
            elif step in on:
                low[node] = min(low[node], first[step])
    return name


def _line(count, links, depth, height, group) -> list[int]:
    """The nodes in an order that keeps every link (first before second), farthest first, one
    group at a time where it can; a ring of links breaks at its farthest node."""
    links = links[np.lexsort((links[:, 1], links[:, 0]))] if len(links) else np.empty((0, 2), int)
    after = np.split(links[:, 1], np.searchsorted(links[:, 0], np.arange(1, count)))
    waits = np.bincount(links[:, 1], minlength=count)
    free = {}  # by group: a heap of the nodes nothing waits for
    heads = []  # one entry for each group that may have a free node, farthest first

    def put(f):
        g = int(group[f])
        heapq.heappush(free.setdefault(g, []), (-depth[f], height[f], int(f)))
        heapq.heappush(heads, (free[g][0][0], g))

    for f in np.flatnonzero(waits == 0):
        put(f)
    rest = sorted(range(count), key=lambda f: depth[f])  # popped farthest first to break a ring
    done = np.zeros(count, bool)
    out, now = [], None
    while len(out) < count:
        while now is None or not free.get(now):
            if heads:
                now = heapq.heappop(heads)[1]
            else:  # nodes that wait for each other in a ring: let the farthest go
                while done[rest[-1]]:
                    rest.pop()
                now = int(group[rest[-1]])
                heapq.heappush(free.setdefault(now, []), (0.0, 0.0, rest.pop()))
        f = heapq.heappop(free[now])[2]
        if done[f]:
            continue
        done[f] = True
        out.append(f)
        for g in after[f]:
            waits[g] -= 1
            if waits[g] == 0 and not done[g]:
                put(g)
    return out


def seen(faces, order, eye, ridge=None, fine=1e-4, window=2000) -> np.ndarray:
    """How many picture points each face shows from `eye`, drawn in `order`: points of `fine`
    radians. `ridge(eye, bearings, distances)` gives the height angle of the ground in front."""
    from PIL import Image, ImageDraw

    p, start = _flat(faces)
    d = p - np.asarray(eye, float)
    flat = np.hypot(d[:, 0], d[:, 1])
    turn = np.mod(np.arctan2(d[:, 0], d[:, 1]) - MIDDLE + np.pi, 2 * np.pi) - np.pi
    u, v = turn / fine, np.arctan2(d[:, 2], flat) / fine
    away = np.maximum.reduceat(flat, start[:-1])
    left, right = np.minimum.reduceat(u, start[:-1]), np.maximum.reduceat(u, start[:-1])
    low, high = np.floor(v.min()) - 1, np.ceil(v.max()) + 1
    counts = np.zeros(len(faces), int)
    order = np.asarray(order)
    for x0 in np.arange(np.floor(left.min()), right.max() + 1, window):
        here = order[(right[order] >= x0) & (left[order] <= x0 + window)]
        if not len(here):
            continue
        image = Image.new("I", (window, int(high - low)), -1)
        draw = ImageDraw.Draw(image)
        for f in here:
            s = slice(start[f], start[f + 1])
            ring = np.column_stack([u[s] - x0, high - v[s]]).ravel().tolist()
            draw.polygon(ring, fill=int(f))
        shown = np.array(image)
        rows, cols = np.nonzero(shown >= 0)
        found = shown[rows, cols]
        if ridge is not None:
            ground = ridge(eye, (cols + x0 + 0.5) * fine + MIDDLE, away[found])
            found = found[(high - rows - 0.5) * fine > ground]
        counts += np.bincount(found, minlength=len(faces))
    return counts
