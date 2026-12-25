"""Solids for the parts of the softball stadium: a block with a level or sloping top over any
outline, a wall with an arched way through it, and a part turned into its mirror image.

Pure: a face is a ring of (s, u, z) that looks out; outlines are anticlockwise seen from above.
"""

import math

from facade import mass
from facade.lines import Line


def solid(ring, foot, top):
    """A closed block over the outline `ring` [(s, u), ...]; `top` is a level or gives one for a
    point, and is then a plane."""
    level = top if callable(top) else lambda s, u: top
    low, high = [(s, u, foot) for s, u in ring], [(s, u, level(s, u)) for s, u in ring]
    n = len(ring)
    sides = [[low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)]
    return [low[::-1], high, *sides]


def sloped(u, z):
    """A top that runs straight from level z[0] at u[0] to z[1] at u[1]."""
    return lambda _s, v: z[0] + (z[1] - z[0]) * (v - u[0]) / (u[1] - u[0])


def arch(a, spring, top, n=8):
    """The upper edge of an opening from its right side to its left, points (a, z): an arc through
    the two springing points and the crown."""
    (a0, a1), rise = a, top - spring
    half, mid = (a1 - a0) / 2, (a0 + a1) / 2
    r = (half * half + rise * rise) / (2 * rise)
    t = math.asin(min(1.0, half / r)) if rise <= half else math.pi - math.asin(half / r)
    turn = [t - 2 * t * i / n for i in range(n + 1)]
    return [(mid + r * math.sin(v), top - r + r * math.cos(v)) for v in turn]


def pierced(a, z, way, d):
    """An upright wall along s with an arched way through it that starts at its foot: `way` has
    the sides `a`, the `spring` and the `top` of the arch; `d` are the wall's two faces."""
    (a0, a1), (z0, z1), (w0, w1) = a, z, way["a"]
    ring = [(a0, z0), (w0, z0), *arch(way["a"], way["spring"], way["top"])[::-1], (w1, z0)]
    return mass.upright(Line((0.0, 0.0), 0.0), [*ring, (a1, z0), (a1, z1), (a0, z1)], d)


def mirrored(parts):
    """The same parts with s turned about, their faces still looking out."""
    out = []
    for label, pieces, rods in parts:
        faces = [(key, [[(-s, u, z) for s, u, z in r][::-1] for r in rs]) for key, rs in pieces]
        bars = [(key, r, (-a[0], *a[1:]), (-b[0], *b[1:])) for key, r, a, b in rods]
        out.append((label, faces, bars))
    return out
