"""The black capitals of the name on the south gable, in a light type without serifs. Pure; an
outline lies on a field one unit high, anticlockwise, and may have a hole."""

import math

from facade import blocks, words

PEN, BAR = 0.14, 0.125  # how broad an upright and a level stroke is


def _arc(x, y, rx, ry, a0, a1, n=10):
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in turn]


def _u(wide=0.7, r=0.3):
    low = wide / 2 - PEN
    outer = _arc(wide / 2, r, wide / 2, r, 180, 360)
    inner = _arc(wide / 2, r, low, r - BAR, 360, 180)
    return [*outer, (wide, 1), (wide - PEN, 1), *inner, (PEN, 1), (0, 1)]


def _s():
    outer = _arc(0.33, 0.28, 0.33, 0.3, 200, 450, 14) + _arc(0.33, 0.73, 0.18, 0.15, 270, 30)[1:]
    inner = _arc(0.33, 0.73, 0.31, 0.28, 30, 270, 14) + _arc(0.33, 0.28, 0.19, 0.17, 90, -160)[1:]
    return [*outer, *inner]


def _r():
    belly = _arc(0.36, 0.72, 0.3, 0.28, -90, 90)
    outline = [(0, 0), (PEN, 0), (PEN, 0.44), (0.32, 0.44), (0.52, 0), (0.68, 0), (0.47, 0.455)]
    hole = [(PEN, 0.565), *_arc(0.36, 0.72, 0.16, 0.155, -90, 90), (PEN, 0.875)]
    return [*outline, *belly[4:], (0, 1)], hole


SHAPES = {
    "U": (_u(),),
    "N": ([(0, 0), (PEN, 0), (PEN, 0.76), (0.55, 0), (0.7, 0), (0.7, 1), (0.56, 1), (0.56, 0.24),
           (0.15, 1), (0, 1)],),
    "I": ([(0, 0), (PEN, 0), (PEN, 1), (0, 1)],),
    "V": ([(0.27, 0), (0.42, 0), (0.69, 1), (0.54, 1), (0.345, 0.2), (0.15, 1), (0, 1)],),
    "E": ([(0, 0), (0.6, 0), (0.6, BAR), (PEN, BAR), (PEN, 0.45), (0.55, 0.45), (0.55, 0.57),
           (PEN, 0.57), (PEN, 1 - BAR), (0.6, 1 - BAR), (0.6, 1), (0, 1)],),
    "R": _r(),
    "S": (_s(),),
    "T": ([(0.25, 0), (0.25 + PEN, 0), (0.25 + PEN, 1 - BAR), (0.64, 1 - BAR), (0.64, 1), (0, 1),
           (0, 1 - BAR), (0.25, 1 - BAR)],),
    "Y": ([(0.27, 0), (0.27 + PEN, 0), (0.27 + PEN, 0.4), (0.68, 1), (0.52, 1), (0.34, 0.54),
           (0.16, 1), (0, 1), (0.27, 0.4)],),
    "H": ([(0, 0), (PEN, 0), (PEN, 0.44), (0.56, 0.44), (0.56, 0), (0.7, 0), (0.7, 1), (0.56, 1),
           (0.56, 0.565), (PEN, 0.565), (PEN, 1), (0, 1)],),
    "A": ([(0, 0), (0.15, 0), (0.22, 0.24), (0.5, 0.24), (0.57, 0), (0.72, 0), (0.44, 1),
           (0.28, 1)], [(0.255, 0.36), (0.465, 0.36), (0.36, 0.76)]),
    "L": ([(0, 0), (0.58, 0), (0.58, BAR), (PEN, BAR), (PEN, 1), (0, 1)],),
}  # fmt: skip


def name(v, _plan):
    """The raised letters that a plan entry tells: `words` [text, [left, right]] by their places on
    a wall `on` [p, q], between two heights, with `gap` between two letters, `off` the wall."""
    line, _ = blocks.side(v["on"], 0)
    k = max((0, 1), key=lambda i: abs(line.w[i]))
    made = []
    for text, places in v["words"]:
        a = [(place - line.start[k]) * line.w[k] for place in places]
        made += words.word(SHAPES, line, a, v["z"], v["off"], text, v["gap"])
    return {v["what"]: made}
