"""A curved opening or niche in a wall that relief.py lays out in rectangles: the skin is made with
a square hole round it, and a patchwork of the wall and what lies in the opening closes the hole
point for point. Pure; faces are rings of (s, u, z) that look out."""

import math

from .patchwork import Piece, around, skin
from .relief import Patch, merged, rim

NEAR = 1e-3


def hole(outline, edge=0.12):
    """The hole in a wall's skin for an outline in (a, z) and `edge` metres of wall round it."""
    (a0, a1), (z0, z1) = ((min(v), max(v)) for v in zip(*outline, strict=True))
    return Patch(a0 - edge, a1 + edge, z0 - edge, z1 + edge, 0.0, None)


def fill(line, made, cut, pieces, outline):
    """The skin `made` with `pieces`, which fill `outline`, and the wall round them in the hole
    `cut` that was left for them. The hole must lie clear of the wall's ends."""
    (a0, a1), (z0, z1) = cut.a, cut.z
    wide, tall = a1 - a0, z1 - z0

    def way(p):
        """How far along the hole's edge a point lies from its lower left corner, or None."""
        (a, d), z = line.reach(p[:2]), p[2]
        if abs(d) > NEAR or not (a0 - NEAR < a < a1 + NEAR and z0 - NEAR < z < z1 + NEAR):
            return None
        sides = (
            (z - z0, a - a0),
            (a1 - a, wide + z - z0),
            (z1 - z, wide + tall + a1 - a),
            (a - a0, 2 * wide + tall + z1 - z),
        )
        near = [t for off, t in sides if abs(off) < NEAR]
        return min(near) if near else None

    edge = {t: (line.reach(p[:2])[0], p[2]) for p in rim(made) if (t := way(p)) is not None}
    ring = [edge[t] for t in sorted(edge)]
    if len(ring) < 4 or any(math.dist(p, q) < 1e-6 for p, q in zip(ring, ring[1:], strict=False)):
        raise ValueError("the hole is not in the skin")
    wall = [Piece(r, 0.0, "wall") for r in around(ring, [outline])]
    return merged(made, skin(line, [*wall, *pieces]))
