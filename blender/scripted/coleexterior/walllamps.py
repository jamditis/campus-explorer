"""The iron lanterns on the walls: a plate, an arm, and a six-sided glass under a pointed cap.
Pure: pieces are (material key, faces), rods (key, radius, foot, head)."""

import math

from facade import blocks, lowroof, masonry

SIDES = 6


def _solid(at, z, k, w, rows):
    skin, ends = blocks.turned(at, [(r * w, z + h * k) for r, h in rows], SIDES)
    return [*skin, *ends]


def head(at, z, tall, w):
    """The iron of a lantern over and under its glass; `z` is its lower tip."""
    k = tall / 0.61
    low = [(0.012, 0.0), (0.022, 0.03), (0.01, 0.06), (0.045, 0.12), (0.062, 0.15), (0.062, 0.185)]
    top = [(0.125, 0.43), (0.125, 0.45), (0.045, 0.53), (0.02, 0.545), (0.02, 0.57), (0.006, 0.61)]
    return _solid(at, z, k, w, low) + _solid(at, z, k, w, top)


def lantern(line, a, z, v):
    """A lantern before the wall `line` at `a`; `z` is the lower tip's height and `v` its sizes:
    `out` from the wall to its middle, its `tall`, and `scale` in width."""
    at, k, w = line.at(a, -v["out"]), v["tall"] / 0.61, v["scale"]

    iron = head(at, z, v["tall"], w)
    glass = _solid(at, z, k, w, [(0.055, 0.18), (0.1, 0.435)])
    plate = masonry.block(line, (a - 0.045 * w, a + 0.045 * w), (-0.03, 0.02), (z, z + 0.25 * k))
    rods = []
    for i in range(SIDES):
        t = 2 * math.pi * i / SIDES
        p, q = (
            (at[0] + r * w * math.cos(t), at[1] + r * w * math.sin(t), z + h * k)
            for r, h in ((0.058, 0.17), (0.104, 0.44))
        )
        rods.append(("iron", 0.008, p, q))
    arm = [(0.02, 0.15), (0.4 * v["out"], 0.05), (0.8 * v["out"], 0.06), (v["out"], 0.12)]
    joints = [(*line.at(a, -o), z + h * k) for o, h in arm]
    rods += [("iron", 0.012, p, q) for p, q in zip(joints, joints[1:], strict=False)]
    return [("iron", [*iron, *plate]), ("opal", glass)], rods


# (radius, height over the stem's foot), m, read in one photograph on both lanterns of the gable
STAND = [(0.03, 0.0), (0.045, 0.11), (0.045, 0.14), (0.073, 0.15), (0.085, 0.31)]
PANES = [(0.08, 0.30), (0.19, 0.61)]
HOOD = [(0.215, 0.605), (0.215, 0.63), (0.11, 0.70), (0.05, 0.75), (0.035, 0.80), (0.065, 0.815),
        (0.065, 0.825), (0.022, 0.835), (0.02, 0.88), (0.006, 0.95)]  # fmt: skip


def standing(line, a, v):
    """A lantern on a short stem that a knee holds before a tall plate on the wall: `v` has the
    levels of the `plate`, of the stem's `foot` and its way `out`."""
    at, foot, (z0, z1) = line.at(a, -v["out"]), v["foot"], v["plate"]
    iron = _solid(at, foot, 1, 1, STAND) + _solid(at, foot, 1, 1, HOOD)
    iron += masonry.block(line, (a - 0.065, a + 0.065), (-0.05, 0.02), (z0, z1))
    low = foot - 0.11
    knee = [(0.0, low - 0.04), (0.6 * v["out"], low - 0.04), (v["out"], low), (v["out"], foot)]
    path = lowroof.rounded([(*line.at(a, -o), z) for o, z in knee], 0.04)
    skin, ends = lowroof.pipe([*path, (*at, foot + 0.05)], 0.024, 8)
    rods = []
    for i in range(SIDES):
        t = 2 * math.pi * i / SIDES
        (r0, h0), (r1, h1) = PANES
        p, q = (
            (at[0] + r * math.cos(t), at[1] + r * math.sin(t), foot + h)
            for r, h in ((r0 + 0.004, h0), (r1 + 0.004, h1))
        )
        rods.append(("iron", 0.008, p, q))
    glass = _solid(at, foot, 1, 1, PANES)
    return [("opal", glass), ("iron", [*iron, *ends]), ("round iron", skin)], rods
