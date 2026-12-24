"""The letters BLANTON HALL: an upright roman capital with small serifs. A, H, L, N and O are those
of Dickson Hall, whose type is of the same kind; B and T are drawn here from the photograph of 2023.
Pure."""

import math

from dicksonhall.lettering import DRAWN, FINE, FOOT, STEM, THICK
from kassertheater.letters import plate

SPLIT = 0.53  # where the two bowls of the B meet


def _bowl(x, y0, y1, reach, n=10):
    """Half of a B: from the stem along the lower edge, round, and back along the upper one."""
    mid, half = (y0 + y1) / 2, (y1 - y0) / 2
    flat = reach - half * 0.95
    turn = [math.radians(-90 + 180 * i / n) for i in range(n + 1)]
    outer = [(flat + half * 0.95 * math.cos(t), mid + half * math.sin(t)) for t in turn]
    rx, ry = half * 0.95 - STEM * 0.95, half - FINE
    inner = [(flat + rx * math.cos(t), mid + ry * math.sin(t)) for t in reversed(turn)]
    return [(x, y0), *outer, (x, y1), (x, y1 - FINE), *inner, (x, y0 + FINE)]


def _b():
    s, t = FOOT, THICK
    stem = [(-s, 0), (STEM, 0), (STEM, 1), (-s, 1), (-s, 1 - t), (0, 1 - t), (0, t), (-s, t)]
    return [stem, _bowl(STEM, 0, SPLIT, 0.68), _bowl(STEM, SPLIT, 1, 0.62)]


def _t():
    s, t, w = FOOT, THICK, 0.84
    left, right = (w - STEM) / 2, (w + STEM) / 2
    ring = [(left - s, 0), (right + s, 0), (right + s, t), (right, t), (right, 1 - FINE)]
    ring += [(w - 0.09, 1 - FINE), (w - 0.05, 0.74), (w, 0.74), (w, 1), (0, 1), (0, 0.74)]
    ring += [(0.05, 0.74), (0.09, 1 - FINE), (left, 1 - FINE), (left, t), (left - s, t)]
    return [ring]


LETTERS = {**DRAWN, "B": _b, "T": _t}


def plates(line, sign):
    """Every letter as a closed plate on the wall `line`. `sign` has under `at` the letters with
    their left and right sides along the wall, the two levels `z` and how far they stand `out`."""
    faces, tall = [], sign["z"][1] - sign["z"][0]
    for name, a0, a1 in sign["at"]:
        rings = LETTERS[name]()
        x = [p[0] for ring in rings for p in ring]
        wide = (a1 - a0) / tall / (max(x) - min(x))
        rings = [[((p[0] - min(x)) * wide, p[1]) for p in ring] for ring in rings]
        faces += plate(line, a0, sign["z"], rings, (-0.01, sign["out"]))
    return faces
