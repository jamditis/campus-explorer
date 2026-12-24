"""The figures of the year 1999 on the stone beside the west entrance, on a field one unit high:
{figure: (outline, hole)}, as facade.words takes them."""

import math


def oval(rx, ry, a0, a1, n):
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(0.3 + rx * math.cos(t), 0.69 + ry * math.sin(t)) for t in turn]


ONE = [(0.0, 0.0), (0.36, 0.0), (0.36, 0.05), (0.25, 0.08), (0.25, 1.0), (0.18, 1.0), (0.0, 0.86),
       (0.02, 0.81), (0.12, 0.85), (0.12, 0.08), (0.0, 0.05)]  # fmt: skip
TAIL = [(0.08, 0.0), (0.33, 0.09), (0.49, 0.28), (0.57, 0.5)]
BACK = [(0.4, 0.33), (0.28, 0.16), (0.07, 0.05)]
SHAPES = {
    "1": (ONE, None),
    "9": ([*TAIL, *oval(0.29, 0.31, 0, 295, 14), *BACK], oval(0.14, 0.24, 0, 337.5, 15)),
}
