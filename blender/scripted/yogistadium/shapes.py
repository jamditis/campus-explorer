"""Small solids that several parts of the stadium share: spheres, tubes that bend, plates in an
upright plane. Pure; faces are rings of (s, u, z) that look out."""

import math

from facade import blocks, mass

LOW = 0.02  # m: how far a solid reaches into its neighbour


def ball(at, radius, sides=12, rows=8):
    """A closed sphere round (s, u, z)."""
    s, u, z = at
    turn = [math.pi * i / rows for i in range(1, rows)]
    tip = 0.02 * radius
    profile = [(tip, z - radius)]
    profile += [(radius * math.sin(t), z - radius * math.cos(t)) for t in turn]
    skin, ends = blocks.turned((s, u), [*profile, (tip, z + radius)], sides)
    return [*skin, *ends]


def post(at, radius, z, sides=8):
    """A closed round post between two heights; `radius` may be a pair, at the foot and the top."""
    r = radius if isinstance(radius, tuple) else (radius, radius)
    skin, ends = blocks.turned(at, [(r[0], z[0]), (r[1], z[1])], sides)
    return [*skin, *ends]


def tie(line, p, q, wide, d):
    """A flat bar from p to q, points (a, z) in the plane of `line`, between two depths `d`."""
    n = math.dist(p, q) * 2 / wide
    x, z = (q[1] - p[1]) / n, (p[0] - q[0]) / n  # to the right of the way from p to q
    ring = [
        (p[0] + x, p[1] + z),
        (q[0] + x, q[1] + z),
        (q[0] - x, q[1] - z),
        (p[0] - x, p[1] - z),
    ]
    return mass.upright(line, ring, d)


def slab(line, a, z, d):
    """An upright box on a line between two values each of a, z and the depth."""
    return mass.upright(line, [(a[0], z[0]), (a[1], z[0]), (a[1], z[1]), (a[0], z[1])], d)


def bent(key, radius, points):
    """A bent tube as the rods that mesh.objects makes round."""
    return [(key, radius, p, q) for p, q in zip(points, points[1:], strict=False)]
