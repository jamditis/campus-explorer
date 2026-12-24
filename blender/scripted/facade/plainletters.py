"""Bold plain capitals without serifs, as on banners: {letter: (outline, hole, ...)} on a field one
unit high, for words.word. Pure; rings of (x, y), anticlockwise."""

import math
from itertools import pairwise

PEN = 0.2  # the breadth of an upright stroke
FLAT = 0.17  # of a level one


def _arc(x, y, rx, ry, a0, a1, n=9):
    """Points of an oval from one angle to another, in degrees."""
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in turn]


def _stroke(path, pen=PEN):
    """The outline of a line drawn with a pen, square at its ends and mitred at its corners."""
    ways = [
        [(b - a) / math.dist(p, q) for a, b in zip(p, q, strict=True)] for p, q in pairwise(path)
    ]
    left, right = [], []
    for (x, y), a, b in zip(path, [ways[0], *ways], [*ways, ways[-1]], strict=True):
        nx, ny = -(a[1] + b[1]), a[0] + b[0]
        k = pen / (nx * nx + ny * ny)
        left.append((x + nx * k, y + ny * k))
        right.append((x - nx * k, y - ny * k))
    return right + left[::-1]


def _bowl(x, y0, y1, reach, pen=PEN):
    """The outer and the inner side of a round belly between two levels, both upward from the
    stem's side at `x`; `reach` is its breadth."""
    y, ry = (y0 + y1) / 2, (y1 - y0) / 2
    r = min(ry, reach)
    outer = _arc(x + reach - r, y, r, ry, -90, 90)
    return outer, _arc(x + reach - r, y, r - pen, ry - FLAT, -90, 90)


def _b():
    low, eye = _bowl(PEN, 0, 0.55, 0.7)
    high, top = _bowl(PEN, 0.52, 1, 0.65)
    waist = [q for q in high if q[1] > 0.56]
    low = [q for q in low if q[1] < 0.52]
    return [(0, 0), *low, *waist, (0, 1)], _eye(eye), _eye(top)


def _eye(side):
    """The hole between a stem and the inner side of its belly."""
    return [(PEN, side[0][1]), *side, (PEN, side[-1][1])]


def _d():
    outer, inner = _bowl(PEN, 0, 1, 0.7)
    return [(0, 0), *outer, (0, 1)], _eye(inner)


def _p():
    outer, inner = _bowl(PEN, 0.37, 1, 0.65)
    return [(0, 0), (PEN, 0), (PEN, 0.37), *outer, (0, 1)], _eye(inner)


def _r():
    outer, inner = _bowl(PEN, 0.4, 1, 0.68)
    low = [(0, 0), (PEN, 0), (PEN, 0.4), (0.42, 0.4), (0.66, 0), (0.9, 0), (0.62, 0.42)]
    return [*low, *(q for q in outer if q[0] > 0.66 or q[1] > 0.8), (0, 1)], _eye(inner)


def _s():
    high = _arc(0.42, 0.71, 0.29, 0.205, 20, 270, 14)
    low = _arc(0.42, 0.295, 0.31, 0.21, 90, -160, 14)[1:]
    return (_stroke([*high, *low], FLAT),)


def _e(wide=0.68):
    ring = [(0, 0), (wide, 0), (wide, FLAT), (PEN, FLAT), (PEN, 0.415), (wide - 0.05, 0.415)]
    ring += [(wide - 0.05, 0.585), (PEN, 0.585), (PEN, 1 - FLAT), (wide, 1 - FLAT), (wide, 1)]
    return ([*ring, (0, 1)],)


SHAPES = {
    "A": ([(0, 0), (0.21, 0), (0.29, 0.22), (0.66, 0.22), (0.74, 0), (0.95, 0), (0.59, 1),
           (0.36, 1)], [(0.35, 0.39), (0.6, 0.39), (0.475, 0.76)]),
    "B": _b(),
    "C": (_stroke([*_arc(0.5, 0.5, 0.4, 0.415, 42, 318, 18)], 0.175),),
    "D": _d(),
    "E": _e(),
    "G": (_stroke([*_arc(0.5, 0.5, 0.4, 0.415, 38, 318, 18), (0.83, 0.44), (0.52, 0.44)], 0.175),),
    "H": ([(0, 0), (PEN, 0), (PEN, 0.41), (0.58, 0.41), (0.58, 0), (0.78, 0), (0.78, 1), (0.58, 1),
           (0.58, 0.59), (PEN, 0.59), (PEN, 1), (0, 1)],),
    "I": ([(0, 0), (PEN, 0), (PEN, 1), (0, 1)],),
    "M": ([(0, 0), (0.19, 0), (0.19, 0.7), (0.4, 0), (0.56, 0), (0.77, 0.7), (0.77, 0), (0.96, 0),
           (0.96, 1), (0.68, 1), (0.48, 0.33), (0.28, 1), (0, 1)],),
    "N": ([(0, 0), (0.19, 0), (0.19, 0.67), (0.58, 0), (0.79, 0), (0.79, 1), (0.6, 1), (0.6, 0.33),
           (0.21, 1), (0, 1)],),
    "O": (_arc(0.51, 0.5, 0.51, 0.51, 0, 340, 17), _arc(0.51, 0.5, 0.3, 0.335, 0, 340, 17)),
    "P": _p(),
    "R": _r(),
    "S": _s(),
    "T": ([(0.31, 0), (0.51, 0), (0.51, 1 - FLAT), (0.82, 1 - FLAT), (0.82, 1), (0, 1),
           (0, 1 - FLAT), (0.31, 1 - FLAT)],),
    "V": ([(0.35, 0), (0.58, 0), (0.93, 1), (0.71, 1), (0.465, 0.26), (0.22, 1), (0, 1)],),
    "W": ([(0.26, 0), (0.47, 0), (0.665, 0.68), (0.86, 0), (1.07, 0), (1.33, 1), (1.12, 1),
           (0.965, 0.32), (0.77, 1), (0.56, 1), (0.365, 0.32), (0.21, 1), (0, 1)],),
    "Y": ([(0.365, 0), (0.565, 0), (0.565, 0.38), (0.93, 1), (0.7, 1), (0.465, 0.57), (0.23, 1),
           (0, 1), (0.365, 0.38)],),
}  # fmt: skip
