"""Flat-roofed blocks as closed shells over their outline, and what runs round or along them. Pure:
faces are rings of (s, u, z) that look out; an outline is anticlockwise as seen from above.
"""

import math

from . import lowroof
from .lines import Line, mitre
from .relief import merged, rim


def side(ring, k):
    """The wall of a side of the outline as a line, and its length."""
    p, q = ring[k], ring[(k + 1) % len(ring)]
    return Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))), math.dist(p, q)


def seam(edge, p, q):
    """From p to q along the open edges that lead back over the straight line between them, or
    straight where there are none."""

    def key(v):
        return tuple(round(c, 4) for c in v)

    out, first, whole = [key(q)], key(p), math.dist(p, q)
    while out[-1] != first:
        v = edge.get(out[-1])
        if v is None or abs(math.dist(p, v) + math.dist(v, q) - whole) > 1e-3:
            return [p, q]
        out.append(v)
    return out[::-1]


def drawn_in(ring, widths):
    """The outline with every side moved in by its own width."""
    out, n = [], len(ring)
    for k in range(n):
        m, w = _right(ring[k - 1], ring[k]), _right(ring[k], ring[(k + 1) % n])
        turn, a, b = m[0] * w[1] - m[1] * w[0], -widths[k - 1], -widths[k]
        s, u = ring[k]
        out.append((s + (a * w[1] - b * m[1]) / turn, u + (b * m[0] - a * w[0]) / turn))
    return out


def shell(ring, foot, top, skins=None, inset=0.4, roof=None):
    """A block as one closed shell {what: faces}: its walls, its underside and its top. `skins`
    are the sides with windows, {side: {what: faces}}. With `roof` the walls stand round a roof at
    that level, `inset` thick; a list gives every side its own width, and 0 ends the roof flush
    with the wall, for a side that lies inside another block. Otherwise the top is flat."""
    skins, n = skins or {}, len(ring)
    out = merged(*skins.values())
    edge = rim(out)
    low, high = ([(*p, z) for p in ring] for z in (foot, top))
    wall, dark = out.setdefault("wall", []), out.setdefault("dark", [])

    def way(*corners):
        """A closed ring through the corners, with the points other faces have between them."""
        pairs = zip(corners, [*corners[1:], corners[0]], strict=True)
        return [v for p, q in pairs for v in seam(edge, p, q)[:-1]]

    widths = inset if isinstance(inset, list) else [inset] * n
    inner = drawn_in(ring, widths)
    lid, floor = ([(*p, z) for p in inner] for z in (top, top if roof is None else roof))
    for k in range(n):
        j = (k + 1) % n
        if k not in skins:
            flush = [] if roof is None or widths[k] else [lid[j], floor[j], floor[k], lid[k]]
            wall.append(way(low[k], low[j], high[j], *flush, high[k]))
        if roof is not None and widths[k]:
            wall.append([*seam(edge, high[k], high[j]), lid[j], lid[k]])
            dark.append([lid[k], lid[j], floor[j], floor[k]])
    wall.append(way(*low[::-1]))
    dark.append(way(*high) if roof is None else floor)
    return out


def box(s, u, z):
    """A closed box between two values each of s, u and z."""
    ring = [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]
    return [*shell(ring, *z)["wall"], [(*p, z[1]) for p in ring]]


def loop(ring, profile):
    """A closed band round an outline; `profile` is an anticlockwise ring of (out, z)."""
    rows, n = [], len(profile)
    for p, q, r in zip([ring[-1], *ring[:-1]], ring, [*ring[1:], ring[0]], strict=True):
        m = mitre(_right(p, q), _right(q, r))
        rows.append([(q[0] + o * m[0], q[1] + o * m[1], z) for o, z in profile])
    return [
        [a[j], b[j], b[(j + 1) % n], a[(j + 1) % n]]
        for a, b in zip(rows, [*rows[1:], rows[0]], strict=True)
        for j in range(n)
    ]


def strip(points, profile, z=None):
    """The same band along a path that runs to the right as seen from outside, closed at its ends;
    `z` are heights to add at its points."""
    ways = [_right(p, q) for p, q in zip(points, points[1:], strict=False)]
    return lowroof.sweep(lowroof.bend(points, ways, z), profile)


def _right(p, q):
    n = math.dist(p, q)
    return (q[1] - p[1]) / n, (p[0] - q[0]) / n


def turned(at, profile, sides=16):
    """A closed upright solid round the point `at`; `profile` is [(radius, z), ...] going up."""
    turn = [2 * math.pi * i / sides for i in range(sides)]
    rows = [
        [(at[0] + r * math.cos(t), at[1] + r * math.sin(t), z) for t in turn] for r, z in profile
    ]
    skin = [
        [a[i - 1], a[i], b[i], b[i - 1]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(sides)
    ]
    return skin, [rows[0][::-1], rows[-1]]
