"""Solids from outlines: a part of a tower as flat faces, with a roof of the given shape.

A ring is a list of (x, y), anticlockwise, without its first point again at the end. A face is a
list of (x, y, z), anticlockwise seen from outside. Pure geometry; no dependency.
"""

from __future__ import annotations

import math

ROUND = 6  # flat strips in a round roof
STEEP = (0.0, 0.5, 0.85)  # sines of the heights a dome's rings stand at, between eave and top


def area(ring):
    """Signed area: positive for an anticlockwise ring."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in _sides(ring)) / 2


def _sides(ring):
    return list(zip(ring, ring[1:] + ring[:1], strict=True))


def middle(ring):
    """The centre of the ring's area."""
    a = area(ring) * 6
    if abs(a) < 1e-9:
        return sum(p[0] for p in ring) / len(ring), sum(p[1] for p in ring) / len(ring)
    ox, oy = ring[0]
    x = y = 0.0
    for p, q in _sides([(p[0] - ox, p[1] - oy) for p in ring]):
        c = p[0] * q[1] - q[0] * p[1]
        x += (p[0] + q[0]) * c
        y += (p[1] + q[1]) * c
    return ox + x / a, oy + y / a


def tidy(ring, tolerance):
    """The ring anticlockwise, without the corners that move its outline by less than tolerance."""
    ring = [tuple(map(float, p[:2])) for p in ring]
    if len(ring) > 1 and math.dist(ring[0], ring[-1]) < 1e-6:
        ring.pop()
    if area(ring) < 0:
        ring.reverse()
    while len(ring) > 3:
        off = [_off(ring[i - 1], ring[i], ring[(i + 1) % len(ring)]) for i in range(len(ring))]
        least = min(range(len(ring)), key=off.__getitem__)
        if off[least] >= tolerance:
            break
        ring.pop(least)
    return ring


def _off(a, p, b):
    """How far p stands off the segment from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d2 = dx * dx + dy * dy
    t = 0.0 if d2 == 0 else ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / d2
    t = min(1.0, max(0.0, t))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def box(ring):
    """The smallest rectangle round the ring: its long direction (unit) and its two extents,
    (low, high) along that direction and (low, high) to the left of it."""
    best = None
    for a, b in _sides(ring):
        d = math.dist(a, b)
        if d < 1e-9:
            continue
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        s = [p[0] * u[0] + p[1] * u[1] for p in ring]
        t = [p[1] * u[0] - p[0] * u[1] for p in ring]
        size = (max(s) - min(s)) * (max(t) - min(t))
        if best is None or size < best[0] - 1e-9:
            best = (size, u, (min(s), max(s)), (min(t), max(t)))
    _, u, along, left = best
    if along[1] - along[0] < left[1] - left[0]:  # the long side first
        u, along, left = (-u[1], u[0]), left, (-along[1], -along[0])
    return u, along, left


def _cut(ring, u, lines):
    """The ring with a corner added where it crosses each line p.u = c."""
    out = []
    for a, b in _sides(ring):
        out.append(a)
        sa, sb = a[0] * u[0] + a[1] * u[1], b[0] * u[0] + b[1] * u[1]
        hits = sorted((c - sa) / (sb - sa) for c in lines if (sa - c) * (sb - c) < -1e-12)
        out += [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for t in hits]
    return out


def _between(ring, u, low, high):
    """The part of the ring with low <= p.u <= high."""
    for sign, c in ((1, low), (-1, -high)):
        out = []
        for a, b in _sides(ring):
            sa, sb = (sign * (p[0] * u[0] + p[1] * u[1]) - c for p in (a, b))
            if sa >= -1e-9:
                out.append(a)
            if (sa < -1e-9 and sb > 1e-9) or (sa > 1e-9 and sb < -1e-9):
                t = sa / (sa - sb)
                out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        ring = out
        if len(ring) < 3:
            return []
    return ring


def _walls(ring, low, tops):
    """Upright faces from `low` up to each corner's own height."""
    faces = []
    for i, (a, b) in enumerate(_sides(ring)):
        za, zb = tops[i], tops[(i + 1) % len(ring)]
        face = [(*a, low), (*b, low)]
        if zb > low + 1e-6:
            face.append((*b, zb))
        if za > low + 1e-6:
            face.append((*a, za))
        if len(face) > 2:
            faces.append(face)
    return faces


def _strips(ring, low, u, profile):
    """Walls and roof under a roof that is the same all along: its height over the ground is given
    at some places across it, `profile` = [(p.u, height), ...] in rising order."""

    def height(p):
        s = p[0] * u[0] + p[1] * u[1]
        for (c0, z0), (c1, z1) in zip(profile, profile[1:], strict=False):
            if s <= c1 or c1 == profile[-1][0]:
                return z0 + (z1 - z0) * min(1.0, max(0.0, (s - c0) / (c1 - c0)))
        return profile[-1][1]

    ring = _cut(ring, u, [c for c, _ in profile[1:-1]])
    faces = _walls(ring, low, [height(p) for p in ring])
    for (c0, z0), (c1, z1) in zip(profile, profile[1:], strict=False):
        piece = _between(ring, u, c0, c1)
        if len(piece) > 2:
            z = [z0 + (z1 - z0) * (p[0] * u[0] + p[1] * u[1] - c0) / (c1 - c0) for p in piece]
            faces.append([(*p, h) for p, h in zip(piece, z, strict=True)])
    return faces


def _scaled(ring, k):
    x, y = middle(ring)
    return [(x + (p[0] - x) * k, y + (p[1] - y) * k) for p in ring]


def solid(ring, low, top, shape="flat", rise=0.0, toward=None, across=False):
    """The faces of a part that stands on `ring` from `low` up to `top` (metres).

    `rise`: how much of that is roof. `toward`: the bearing a skillion roof falls toward
    (degrees clockwise from north). `across`: the ridge runs along the short side.
    """
    rise = min(rise, top - low)
    eave = top - rise
    if shape in ("flat", None) or rise < 0.05 or len(ring) < 3:
        return _walls(ring, low, [top] * len(ring)) + [[(*p, top) for p in ring]]
    if shape == "skillion":
        a = math.radians(toward or 0.0)
        u = (-math.sin(a), -math.cos(a))  # uphill
        s = [p[0] * u[0] + p[1] * u[1] for p in ring]
        return _strips(ring, low, u, [(min(s), eave), (max(s), top)])
    if shape in ("gabled", "round", "hipped"):
        u, along, left = box(ring)
        if across:
            u, along, left = (-u[1], u[0]), left, (-along[1], -along[0])
        v = (-u[1], u[0])  # across the ridge
        mid, half = (left[0] + left[1]) / 2, (left[1] - left[0]) / 2
        if shape == "gabled":
            return _strips(ring, low, v, [(left[0], eave), (mid, top), (left[1], eave)])
        if shape == "round":
            turn = [math.pi * (1 - i / ROUND) for i in range(ROUND + 1)]
            bow = [(mid + half * math.cos(t), eave + rise * math.sin(t)) for t in turn]
            return _strips(ring, low, v, bow)
        if along[1] - along[0] > 2.2 * half and len(ring) == 4:
            return _walls(ring, low, [eave] * 4) + _hip(ring, eave, top, half)
    if shape in ("dome", "onion"):
        rings = [(_scaled(ring, math.sqrt(1 - s * s)), eave + rise * s) for s in STEEP]
        faces = _walls(ring, low, [eave] * len(ring))
        for (a, za), (b, zb) in zip(rings, rings[1:], strict=False):
            faces += taper(a, za, b, zb, lid=False)
        return faces + _fan(*rings[-1], top)
    if shape == "mansard":
        inner = _scaled(ring, 0.8)
        return _walls(ring, low, [eave] * len(ring)) + taper(ring, eave, inner, top)
    return _walls(ring, low, [eave] * len(ring)) + _fan(ring, eave, top)  # pyramidal, conical


def folded(ring, low, top, under):
    """A part whose roof lies `under` the top by its own metres at each corner, folded from the
    first corner. The ring is anticlockwise."""
    tops = [top - d for d in under]
    a, *rest = [(*p, z) for p, z in zip(ring, tops, strict=True)]
    return _walls(ring, low, tops) + [[a, b, c] for b, c in zip(rest, rest[1:], strict=False)]


def _fan(ring, eave, top):
    tip = (*middle(ring), top)
    return [[(*a, eave), (*b, eave), tip] for a, b in _sides(ring)]


def _hip(ring, eave, top, half):
    """A hipped roof on four corners: the ridge ends half a width inside the short sides."""
    k = 0 if math.dist(ring[0], ring[1]) >= math.dist(ring[1], ring[2]) else 1
    a, b, c, d = ring[k:] + ring[:k]  # a-b and c-d are the long sides
    end = [((d[0] + a[0]) / 2, (d[1] + a[1]) / 2), ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)]
    t = half / math.dist(*end)
    p, q = (
        (*(e + t * (f - e) for e, f in zip(*pair, strict=True)), top) for pair in (end, end[::-1])
    )
    a, b, c, d = ((*x, eave) for x in (a, b, c, d))
    return [[a, b, q, p], [c, d, p, q], [d, a, p], [b, c, q]]


def taper(low_ring, low, top_ring, top, lid=True):
    """Leaning walls between two rings with the same number of corners, corner to corner, and a
    flat top. Where the top is turned (One World Trade Center) the walls are triangles."""
    n = len(low_ring)
    faces = []
    for i in range(n):
        j = (i + 1) % n
        a, b = (*low_ring[i], low), (*low_ring[j], low)
        c, d = (*top_ring[j], top), (*top_ring[i], top)
        if _flat(a, b, c, d):
            faces.append([a, b, c, d])
        else:
            faces += [[a, b, d], [b, c, d]]
    if lid:
        faces.append([(*p, top) for p in top_ring])
    return faces


def normal(face):
    """The outward normal of a face, as long as twice its area."""
    x = y = z = 0.0
    for a, b in _sides(face):
        x += (a[1] - b[1]) * (a[2] + b[2])
        y += (a[2] - b[2]) * (a[0] + b[0])
        z += (a[0] - b[0]) * (a[1] + b[1])
    return x, y, z


def _flat(a, b, c, d):
    n = normal([a, b, c])
    size = math.hypot(*n) or 1.0
    return abs(sum(n[k] * (d[k] - a[k]) for k in range(3))) / size < 0.05


def triangles(face):
    """Corner numbers of the triangles that fill a flat face (ear clipping)."""
    if len(face) == 3:
        return [(0, 1, 2)]
    n = normal(face)
    k = max(range(3), key=lambda i: abs(n[i]))  # look along the axis the face turns to most
    i, j = [(1, 2), (2, 0), (0, 1)][k]
    if n[k] < 0:
        i, j = j, i
    p = [(c[i], c[j]) for c in face]
    left = list(range(len(face)))
    out = []
    while len(left) > 3:
        best = None
        for at in range(len(left)):
            a, b, c = left[at - 1], left[at], left[(at + 1) % len(left)]
            turn = _turn(p[a], p[b], p[c])
            if turn <= 1e-12:
                if turn > -1e-9:  # a corner on a straight side: no triangle, no loss
                    best = (math.inf, at, False)
                    break
                continue
            if any(_inside(p[q], p[a], p[b], p[c]) for q in left if q not in (a, b, c)):
                continue
            longest = max(math.dist(p[a], p[b]), math.dist(p[b], p[c]), math.dist(p[c], p[a]))
            shape = turn / (longest * longest)
            if best is None or shape > best[0]:
                best = (shape, at, True)
        if best is None:  # a ring that crosses itself: fill what is left as a fan
            break
        _, at, real = best
        if real:
            out.append((left[at - 1], left[at], left[(at + 1) % len(left)]))
        left.pop(at)
    out += [(left[0], left[q], left[q + 1]) for q in range(1, len(left) - 1)]
    return out


def _turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _inside(q, a, b, c):
    return _turn(a, b, q) >= 0 and _turn(b, c, q) >= 0 and _turn(c, a, q) >= 0
