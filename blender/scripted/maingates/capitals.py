"""The black capitals on the sign walls: a plain upright type with thick and thin strokes that widen
a little toward their ends, drawn after the photograph of December 2025. {letter: (outline, hole or
None)} on a field one unit high; pure rings of (x, y), anticlockwise."""

import math

from facade.patchwork import around
from kassertheater.letters import plate


def _arc(x, y, rx, ry, a0, a1, n):
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in turn]


def _r():
    bowl = _arc(0.36, 0.72, 0.3, 0.28, -80, 90, 8)
    ring = [(0, 0), (0.17, 0), (0.155, 0.44), (0.22, 0.44), (0.55, 0), (0.74, 0), *bowl, (0, 1)]
    eye = [(0.155, 0.53), *_arc(0.33, 0.72, 0.18, 0.19, -90, 90, 6), (0.155, 0.91)]
    return ring, eye


def _s():
    """Two round strokes, thick where they pass into each other and thin at the ends."""
    out = _arc(0.31, 0.74, 0.3, 0.27, 40, 205, 8) + _arc(0.27, 0.27, 0.18, 0.2, 62, -95, 7)
    back = _arc(0.29, 0.27, 0.3, 0.29, -110, 65, 8) + _arc(0.33, 0.73, 0.18, 0.18, 215, 48, 7)
    return [*out, *back]


SHAPES = {
    "A": ([(0, 0), (0.12, 0), (0.225, 0.26), (0.62, 0.26), (0.725, 0), (0.93, 0), (0.53, 1),
           (0.4, 1)], [(0.265, 0.36), (0.58, 0.36), (0.435, 0.76)]),
    "C": ([*_arc(0.5, 0.5, 0.5, 0.52, 46, 314, 16), *_arc(0.53, 0.5, 0.4, 0.425, 312, 48, 14)],
          None),
    "E": ([(0, 0), (0.5, 0), (0.5, 0.12), (0.155, 0.1), (0.155, 0.455), (0.42, 0.445),
           (0.42, 0.56), (0.155, 0.55), (0.155, 0.9), (0.48, 0.885), (0.48, 1), (0, 1)], None),
    "I": ([(0, 0), (0.17, 0), (0.155, 0.5), (0.17, 1), (0, 1), (0.015, 0.5)], None),
    "L": ([(0, 0), (0.53, 0), (0.53, 0.12), (0.155, 0.1), (0.17, 1), (0, 1)], None),
    "M": ([(0, 0), (0.12, 0), (0.21, 0.74), (0.55, 0), (0.63, 0), (0.945, 0.76), (1.04, 0),
           (1.2, 0), (1.07, 1), (0.97, 1), (0.64, 0.25), (0.25, 1), (0.14, 1)], None),
    "N": ([(0.02, 0), (0.14, 0), (0.125, 0.74), (0.79, 0), (0.83, 0), (0.85, 1), (0.73, 1),
           (0.725, 0.28), (0.1, 1), (0, 1)], None),
    "O": (_arc(0.55, 0.5, 0.55, 0.52, 0, 342, 19), _arc(0.55, 0.5, 0.415, 0.42, 0, 342, 19)),
    "R": _r(),
    "S": (_s(), None),
    "T": ([(0.285, 0), (0.455, 0), (0.445, 0.9), (0.74, 0.885), (0.74, 1), (0, 1), (0, 0.885),
           (0.295, 0.9)], None),
    "U": ([*_arc(0.44, 0.36, 0.44, 0.38, 180, 360, 10), (0.89, 1), (0.77, 1),
           *_arc(0.465, 0.36, 0.315, 0.27, 0, -180, 10), (0.16, 1), (0, 1)], None),
    "V": ([(0.36, 0), (0.45, 0), (0.84, 1), (0.73, 1), (0.435, 0.25), (0.17, 1), (0, 1)], None),
    "Y": ([(0.32, 0), (0.48, 0), (0.475, 0.42), (0.8, 1), (0.68, 1), (0.425, 0.53), (0.17, 1),
           (0, 1), (0.325, 0.42)], None),
}  # fmt: skip


def row(line, z, off, letters):
    """Letters between two heights of a wall, each given as (letter, left edge, right edge): every
    one a closed plate between the two distances `off` from the wall."""
    faces, tall = [], z[1] - z[0]
    for c, a0, a1 in letters:
        ring, hole = SHAPES[c]
        x0, x1 = min(x for x, _ in ring), max(x for x, _ in ring)
        k = (a1 - a0) / tall / (x1 - x0)
        rings = around(ring, [hole] if hole else [])
        faces += plate(line, a0, z, [[((x - x0) * k, y) for x, y in r] for r in rings], off)
    return faces
