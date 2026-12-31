"""A broach spire: eight sides over a square tower, whose foot flares to the eaves, and over each
corner of the tower a low pyramid that dies into the slanting side. Pure."""

import math

from .shingles import courses

HALF = math.tan(math.radians(22.5))  # half a side of an octagon, by the radius of its inner circle


def _turned(p, k):
    for _ in range(k):
        p = (-p[1], p[0], p[2])
    return p


def faces(v):
    """The sloping faces, convex rings that look out, and the ring of the flat top."""
    (s, u), (z0, half) = v["at"], v["eave"]
    z1, z2, z3, tip = v["flare"], v["broach"], v["top"], v["tip"]
    slope = v["slope"]

    def r(z):
        return slope * (tip - z)

    a, b = r(z1), r(z3)
    c = r(z2) * math.sqrt(0.5)
    corner, other = (half, half, z0), (half, -half, z0)
    foot0, foot1 = (a, -a * HALF, z1), (a, a * HALF, z1)
    top0, top1 = (b, -b * HALF, z3), (b, b * HALF, z3)
    point = (c, c, z2)
    foot2, top2 = (a * HALF, a, z1), (b * HALF, b, z3)
    middle = tuple((p + q) / 2 for p, q in zip(top1, top2, strict=True))
    side = [
        [other, corner, foot1, foot0],
        [foot0, foot1, top1, top0],
        [corner, point, foot1],
        [corner, foot2, point],
        [foot1, point, middle, top1],
        [point, foot2, top2, middle],
    ]
    out = [[_turned(p, k) for p in ring] for k in range(4) for ring in side]
    lid = [_turned(p, k) for k in range(4) for p in (top0, top1, middle)]
    base = [_turned(corner, k) for k in range(4)][::-1]

    def put(ring):
        return [(s + p[0], u + p[1], p[2]) for p in ring]

    return [put(ring) for ring in out], put(lid), put(base)


def parts(plan):
    v = plan["spire"]
    sides, lid, base = faces(v)
    made = {}
    for k, ring in enumerate(sides):
        for what, found in courses(
            ring, v["step"], v["lift"], v["tones"], k + 40, v["tab"]
        ).items():
            made.setdefault(what, []).extend(found)
    return [
        ("_spire", [(v["under"], [*sides, lid, base])], []),
        ("_shingles_spire", list(made.items()), []),
    ]
