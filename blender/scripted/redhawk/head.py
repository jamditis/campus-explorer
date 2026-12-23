"""The hawk's head: skull, brow and eye sockets as one distance shape."""

import numpy as np
from redhawk import mesh, shapes, thin

MID = -0.021  # the head's middle plane: it looks straight ahead
TILT = 0.055  # its right side sits higher: how much each metre to the left lowers it
LEAN = (1.68, 0.075)  # and its crown leans to the left: from this height on, so much a metre
EYE = (0.892, 0.105, 1.641)  # x, distance from the middle plane, z
LOOK = (0.36, 0.93, -0.04)  # the way the left eye looks: x, away from the middle plane, z
# sections across the head: x, middle height, half-width, reach up, reach down
SKULL = (
    (0.58, 1.696, 0.168, 0.198, 0.176),
    (0.70, 1.699, 0.156, 0.224, 0.186),
    (0.78, 1.681, 0.150, 0.206, 0.166),
    (0.84, 1.667, 0.150, 0.186, 0.146),
    (0.90, 1.642, 0.131, 0.148, 0.128),
    (0.95, 1.614, 0.098, 0.105, 0.103),
    (0.99, 1.606, 0.060, 0.050, 0.052),
    (1.015, 1.603, 0.036, 0.020, 0.022),
    (1.035, 1.598, 0.016, 0.010, 0.010),
)
# the brow's lower edge, where the first tufts begin: x, distance from the middle plane, z
EDGE = (
    *((0.870, 0.119, 1.690), (0.916, 0.110, 1.668), (0.947, 0.094, 1.644)),
    *((0.982, 0.071, 1.617), (1.012, 0.045, 1.595), (1.040, 0.014, 1.580)),
)
BROW = (0.018, 0.024, 0.025, 0.024, 0.019, 0.011)  # its thickness, as a radius


def sided(line, way):
    """A line of (x, distance from the middle plane, z) on the left (1) or right (-1) side."""
    x, side, z = np.array(line, float).T
    return np.stack([x, MID + way * side, z - TILT * way * side], 1)


def field(x, y, z):
    """Skull, hollowed out where the eyes sit, and the two brows over the hollows."""
    z = z + TILT * (y - MID)
    side = np.abs(y - MID - LEAN[1] * np.maximum(z - LEAN[0], 0))
    rows = [(a, 0.0, b, c, d, e, 0.0) for a, b, c, d, e in SKULL]
    out = shapes.loft(side, z, x, rows, 2.1, 0.03)
    middle = np.array(EYE) + 0.030 * np.array(LOOK)
    socket = shapes.ball(x, side, z, middle, (0.045, 0.045, 0.045))
    out = shapes.both(out, -socket, 0.008)
    brow = [(a, b, c + 0.85 * r, r) for (a, b, c), r in zip(EDGE, BROW, strict=True)]
    return shapes.join(out, shapes.tube(x, side, z, brow, steps=3), 0.018)


def skin(count=640):
    """The face's surface below the brow in about `count` triangles. It ends inside the neck and
    under the crown, whose skin carries the strands."""
    lines = (
        np.r_[0.80, 0.835, np.arange(0.858, 1.07, 0.0165)],
        MID + np.r_[-0.15:0.151:19j],
        np.r_[1.46, np.arange(1.485, 1.74, 0.0165)],
    )

    def face(x, y, z):
        crown = 0.87 * (z + TILT * (y - MID) - 1.612) + 0.49 * (x - 1.03)
        return np.maximum(np.maximum(field(x, y, z), 0.815 - x), crown)

    return thin.thinned(*mesh.skin(face, lines), count)
