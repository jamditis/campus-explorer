"""The hawk's body under its feathers as distance shapes: trunk, neck, thighs and leg feathers.

The hawk's frame, used by every module of this area: x the way it faces, y to its left, z up, in
metres from the middle of the pad on the paving. Sizes come from the body's outline in seven
photographs (measured.json holds the points they share).
"""

import numpy as np
from redhawk import shapes

# middle line of the trunk with its radius, from the rump to the back of the head
TRUNK = (
    (-0.425, -0.030, 1.222, 0.034),
    (-0.330, -0.022, 1.318, 0.098),
    (-0.208, -0.027, 1.403, 0.157),
    (0.089, -0.014, 1.402, 0.244),
    (0.291, -0.023, 1.519, 0.251),
    (0.535, -0.037, 1.736, 0.210),
    (0.689, -0.026, 1.716, 0.175),
)
# the rump spreads out flat, scales and all, over the roots of the tail: points and radius of a bar
# across it, squeezed along the way up from the tail
RUMP = (
    (-0.345, -0.200, 1.272, 0.050),
    (-0.342, -0.030, 1.308, 0.088),
    (-0.345, 0.142, 1.288, 0.050),
)
RUMP_FLAT = (-0.64, 0.0, 0.77, 0.62)
# level sections of thighs and leg feathers: z, x, y, half-width, front, back, turn
LEG_RIGHT = (
    (0.500, -0.012, -0.188, 0.088, 0.122, 0.137, -90),
    (0.560, -0.005, -0.170, 0.055, 0.106, 0.108, -90),
    (0.640, 0.024, -0.175, 0.032, 0.099, 0.064, -91),
    (0.720, 0.057, -0.178, 0.030, 0.109, 0.094, -83),
    (0.820, 0.102, -0.170, 0.024, 0.132, 0.106, -82),
    (0.920, 0.127, -0.162, 0.036, 0.172, 0.128, -77),
    (1.020, 0.110, -0.161, 0.067, 0.160, 0.148, -90),
    (1.140, 0.068, -0.138, 0.106, 0.147, 0.175, -106),
    (1.280, 0.024, -0.138, 0.128, 0.125, 0.165, -109),
)
LEG_LEFT = (
    (0.500, -0.036, 0.167, 0.087, 0.114, 0.169, -91),
    (0.560, -0.046, 0.150, 0.074, 0.101, 0.154, -83),
    (0.640, -0.033, 0.109, 0.053, 0.090, 0.119, -77),
    (0.720, -0.023, 0.102, 0.054, 0.062, 0.113, -83),
    (0.820, 0.014, 0.104, 0.058, 0.075, 0.119, -95),
    (0.920, 0.036, 0.106, 0.070, 0.086, 0.126, -112),
    (1.020, 0.016, 0.106, 0.081, 0.084, 0.134, -106),
    (1.140, 0.007, 0.116, 0.102, 0.096, 0.163, -81),
    (1.280, 0.044, 0.111, 0.112, 0.143, 0.154, -57),
)
# upper arms where they leave the shoulders, sunk into the body
SHOULDERS = {
    "left": ((0.24, 0.03, 1.66, 0.11), (0.32, 0.08, 1.79, 0.095), (0.355, 0.125, 1.897, 0.066)),
    "right": ((0.24, -0.06, 1.66, 0.11), (0.34, -0.15, 1.80, 0.095), (0.380, -0.235, 1.925, 0.066)),
}


def trunk(x, y, z):
    """Rump, belly, breast and neck in one."""
    rump = shapes.tube(x, y, z, RUMP, RUMP_FLAT, steps=3)
    return shapes.join(shapes.tube(x, y, z, TRUNK, steps=4), rump, 0.10)


def legs(x, y, z):
    """Both thighs and the long feathers that hang from them to the rock."""
    return np.minimum(
        shapes.loft(x, y, z, LEG_RIGHT, 2.3, 0.03), shapes.loft(x, y, z, LEG_LEFT, 2.3, 0.03)
    )


def field(x, y, z):
    """Trunk, legs and shoulders grown together."""
    out = shapes.join(trunk(x, y, z), legs(x, y, z), 0.10)
    for path in SHOULDERS.values():
        out = shapes.join(out, shapes.tube(x, y, z, path, steps=3), 0.08)
    return out
