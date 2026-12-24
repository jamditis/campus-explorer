"""Cutting an elevation's rings: a convex outline kept between straight limits, and slanted bars
that end at the edges of their field. Pure; points are (a, z), rings anticlockwise as seen from
outside."""

import math


def half(ring, at, over):
    """The part of a convex ring where `at` of a point is not below `over`."""
    out = []
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        f, g = at(p) - over, at(q) - over
        if f >= -1e-9:
            out.append(p)
        if f * g < -1e-15:
            t = f / (f - g)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    clean = [p for p, q in zip(out, [out[-1], *out[:-1]], strict=True) if math.dist(p, q) > 1e-6]
    return clean if len(clean) > 2 else []


def between(ring, a=None, z=None):
    """A convex ring between two values of `a` and two of `z`; an empty list if nothing is left."""
    for k, ends in ((0, a), (1, z)):
        if ends and ring:
            ring = half(ring, lambda p, k=k: p[k], ends[0])
        if ends and ring:
            ring = half(ring, lambda p, k=k: -p[k], -ends[1])
    return ring


def slats(a, z, pitch, wide, lean):
    """The bars of a field that lean at 45 degrees, to the right with `lean` 1 and to the left with
    -1: rings, `pitch` apart along the field and `wide` across, cut off at its edges."""
    (a0, a1), (z0, z1), out = a, z, []
    high, flat = z1 - z0, wide * math.sqrt(2)
    count = max(1, round((a1 - a0 + high) / pitch))
    step = (a1 - a0 + high) / count
    for k in range(count):
        foot = a0 - high + (k + 0.5) * step - flat / 2
        ring = [(foot, z0), (foot + flat, z0), (foot + flat + high, z1), (foot + high, z1)]
        if lean < 0:
            ring = [(a0 + a1 - p, h) for p, h in reversed(ring)]
        ring = between(ring, a, z)
        if ring:
            out.append(ring)
    return out
