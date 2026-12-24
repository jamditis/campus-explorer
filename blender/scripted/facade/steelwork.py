"""Plain steel round machines and masts: pipe rails, ladders, open stairs, gratings on a frame.
Pure; a rod is (material key, radius, foot, head), a face a ring of (s, u, z) that looks out."""

import math
from itertools import pairwise

from . import blocks, plates


def rods(points, key, radius):
    """A round bar along the points."""
    return [(key, radius, tuple(p), tuple(q)) for p, q in pairwise(points)]


def guard(points, levels, step, key="rail", radius=0.021):
    """A pipe rail along the points of a floor's edge: a bar at each height in `levels` over the
    floor, the last the highest, and uprights no more than `step` apart."""
    out = []
    for h in levels:
        out += rods([(s, u, z + h) for s, u, z in points], key, radius)
    for k, (p, q) in enumerate(pairwise(points)):
        n = max(1, math.ceil(math.dist(p, q) / step - 0.2))
        for i in range(0 if k == 0 else 1, n + 1):
            s, u, z = (a + (b - a) * i / n for a, b in zip(p, q, strict=True))
            out.append((key, radius, (s, u, z - 0.02), (s, u, z + levels[-1])))
    return out


def ladder(foot, top, wide, across, key="rail", step=0.3, over=0.0):
    """An upright ladder at the point `foot` (s, u, z) up to the height `top`, its rungs along the
    unit vector `across`; its two sides go on `over` more."""
    s, u, z = foot
    ends = [(s + k * wide * across[0], u + k * wide * across[1]) for k in (-0.5, 0.5)]
    out = [(key, 0.024, (*e, z), (*e, top + over)) for e in ends]
    n = max(1, round((top - z) / step))
    for i in range(1, n + 1):
        h = z + (top - z) * i / n - 0.02
        out.append((key, 0.012, (*ends[0], h), (*ends[1], h)))
    return out


def stairs(foot, head, wide, treads, thick=0.04, deep=0.26, string=(0.05, 0.24)):
    """An open steel stair from `foot` to `head`, the middle of its lowest and its highest edge
    (s, u, z): treads between two strings, the floor above being the last step."""
    (s0, u0, _), (s1, u1, _) = foot, head
    long = math.hypot(s1 - s0, u1 - u0)
    x, y = (s1 - s0) / long, (u1 - u0) / long
    out = []
    for k in (-0.5, 0.5):
        off = k * (wide + string[0])
        a, b = ((s - off * y, u + off * x, z + 0.02) for s, u, z in (foot, head))
        out += plates.bar((a, b), *string)
    half = wide / 2 + 0.01
    for i in range(1, treads):
        t = i / treads
        s, u, z = (p + (q - p) * t for p, q in zip(foot, head, strict=True))
        ring = [
            (s + a * x - b * y, u + a * y + b * x)
            for a, b in ((0, -half), (deep, -half), (deep, half), (0, half))
        ]
        out += solid(ring, z - thick, z)
    return out


def solid(ring, z0, z1):
    """A closed upright solid over an anticlockwise ring in plan."""
    n = len(ring)
    low, high = ([(*p, z) for p in ring] for z in (z0, z1))
    walls = [[low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)]
    return [*walls, low[::-1], high]


def frame(s, u, z, beam):
    """A ring of beams round a floor between two values of s and of u; `z` are the undersides and
    the tops of the beams, `beam` their width."""
    ring = [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]
    return blocks.loop(ring, [(-beam, z[0]), (0.0, z[0]), (0.0, z[1]), (-beam, z[1])])
