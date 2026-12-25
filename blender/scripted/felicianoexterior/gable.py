"""The curved gable that ends the three portals of the Feliciano School of Business: shoulders, a
step, and an arc between its two ends; and the copings that lie on it. Pure; places are (a, z) on
the wall's line, `a` counted from the gable's middle, where the line starts."""

import math

from facade import moulding
from facade.patchwork import box


def arc(half, low, high, parts=14):
    """The arc that rises from `low` at both ends, `half` from the middle, to `high`."""
    rise = high - low
    r = (half**2 + rise**2) / (2 * rise)
    turn = math.asin(half / r)
    at = [turn * (2 * i / parts - 1) for i in range(parts + 1)]
    return [(r * math.sin(t), high - r + r * math.cos(t)) for t in at]


def middle(g):
    """The high part between the steps, from left to right."""
    return [(-g["step"], g["high"]), *arc(g["arc"], g["high"], g["top"]), (g["step"], g["high"])]


def edge(g):
    """The whole top of the wall under its copings, from left to right."""
    h, b, low = g["half"], g["step"], g["low"]
    return [(-h, low), (-b, low), *middle(g), (b, low), (h, low)]


def copings(line, g, shape, c, ends=None):
    """The copings: one on each shoulder, which ends just past the step, and one on the high part.
    `shape` is their section, a ring of (d, e) with `e` over the wall's top; they reach `over` the
    wall's ends and `past` the step. A wall between two `ends` has no overhang there."""
    b, low, over, past = g["step"], g["low"], c["over"], c["past"]
    a0, a1 = ends or (-g["half"] - over, g["half"] + over)
    high = middle(g)
    high[0], high[-1] = (-b - over, g["high"]), (b + over, g["high"])
    runs = [[(a0, low), (-b + past, low)], high, [(b - past, low), (a1, low)]]
    return [f for path in runs for f in moulding.along(line, path, shape)]


def medallion(at, m, parts=32):
    """The round relief in the gable: (its outline, the ring and the field as places, the bars of
    the cross as boxes)."""

    def ring(r):
        turn = [2 * math.pi * i / parts for i in range(parts)]
        return [(at[0] + r * math.cos(t), at[1] + r * math.sin(t)) for t in turn]

    outer, inner, h = ring(m["r"]), ring(m["r"] - m["band"]), m["bar"] / 2
    long = m["r"] - m["band"] - 0.01
    bars = [box(at[0] - x, at[0] + x, at[1] - z, at[1] + z) for x, z in ((long, h), (h, long))]
    return outer, inner, bars
