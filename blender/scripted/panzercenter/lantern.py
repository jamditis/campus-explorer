"""The four black lanterns of the front: a plate, a curved arm and an eight-sided glass that widens
to a pointed cap. Pure; pieces are (material key, faces), rods (key, radius, foot, head)."""

import math

from facade import blocks, lowroof, masonry

SIDES = 8


def _solid(at, rows):
    skin, ends = blocks.turned(at, rows, SIDES)
    return [*skin, *ends]


def lantern(line, a, v):
    """A lantern on the wall `line` at `a`: `v` has the levels of its `plate`, the way `out` to its
    middle, and (radius, z) from below for its `cup`, its `glass` and its `cap`."""
    at, (z0, z1), half = line.at(a, -v["out"]), v["plate"]["z"], v["plate"]["wide"] / 2
    iron = _solid(at, v["cup"]) + _solid(at, v["cap"])
    iron += masonry.block(line, (a - half, a + half), (-0.05, 0.02), (z0, z1))
    iron += masonry.block(
        line, (a - half + 0.02, a + half - 0.02), (-0.07, 0), (z0 + 0.04, z1 - 0.04)
    )
    path = lowroof.rounded([(*line.at(a, -o), z) for o, z in v["arm"]], 0.05)
    skin, ends = lowroof.pipe(path, 0.028, 8)
    (r0, h0), (r1, h1) = v["glass"][0], v["glass"][-1]
    rods = []
    for i in range(SIDES):
        t = 2 * math.pi * i / SIDES
        p, q = (
            (at[0] + (r + 0.004) * math.cos(t), at[1] + (r + 0.004) * math.sin(t), h)
            for r, h in ((r0, h0), (r1, h1))
        )
        rods.append(("iron", 0.009, p, q))
    return [("amber", _solid(at, v["glass"])), ("iron", [*iron, *ends]), ("round iron", skin)], rods
