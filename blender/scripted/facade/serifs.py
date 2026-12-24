"""Raised names in an upright type with serifs: the letters of moreheadhall/serifs.py and the rest
that a sign may need. Pure; a letter is one or more outlines on a field one unit high,
anticlockwise, and the theatre's `plate` turns it into a closed plate."""

import math
from itertools import pairwise

from kassertheater.letters import plate
from moreheadhall.serifs import FINE, FOOT, STEM, THICK
from moreheadhall.serifs import LETTERS as FIRST

GAP, SPACE = 0.1, 0.42  # between the drawn edges of two letters, and what a word break adds
LEAN = 0.05  # how much closer a letter stands to a slanting A


def _arc(x, y, rx, ry, a0, a1, n):
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in turn]


def _i():
    s, t = FOOT, THICK
    right = [
        (STEM + s, 0),
        (STEM + s, t),
        (STEM, t),
        (STEM, 1 - t),
        (STEM + s, 1 - t),
        (STEM + s, 1),
    ]
    return [[(-s, 0), *right, (-s, 1), (-s, 1 - t), (0, 1 - t), (0, t), (-s, t)]], STEM


def _hook(first):
    """The open round of a C and a G, from its upper tip to `first` degrees below the right."""
    outer = _arc(0.42, 0.5, 0.42, 0.52, 48, 360 - first, 14)
    inner = _arc(0.44, 0.5, 0.44 - STEM, 0.52 - FINE, 360 - first, 48, 14)
    return outer, inner


def _c():
    outer, inner = _hook(42)
    tip = [(0.72, 0.68), (0.76, 0.68), (0.76, 1.0), (0.72, 1.0)]
    return [[*outer, *inner, tip[0], tip[1], tip[2], tip[3]]], 0.78


def _g():
    outer, inner = _hook(62)
    stem = [(0.8, 0.06), (0.8, 0.42), (0.87, 0.42), (0.87, 0.48), (0.5, 0.48), (0.5, 0.42),
            (0.8 - STEM, 0.42), (0.8 - STEM, 0.1)]  # fmt: skip
    tip = [(0.72, 0.68), (0.76, 0.68), (0.76, 1.0), (0.72, 1.0)]
    return [[*outer, *stem, *inner[1:], *tip]], 0.87


def _u():
    s, t, w = FOOT, THICK, 0.74
    outer = _arc(w / 2, 0.36, w / 2, 0.38, 180, 360, 10)
    inner = _arc((w + STEM - FINE) / 2, 0.36, (w - STEM - FINE) / 2, 0.38 - FINE, 0, -180, 10)
    left = [(STEM, 1 - t), (STEM + s, 1 - t), (STEM + s, 1), (-s, 1), (-s, 1 - t), (0, 1 - t)]
    right = [(w, 1 - t), (w + s, 1 - t), (w + s, 1), (w - FINE - s, 1), (w - FINE - s, 1 - t),
             (w - FINE, 1 - t)]  # fmt: skip
    return [[*outer, *right, *inner, *left]], w


def _t():
    s, t, m = FOOT, THICK, 0.36
    a, b = m - STEM / 2, m + STEM / 2
    return [[(a - s, 0), (b + s, 0), (b + s, t), (b, t), (b, 1 - FINE), (0.6, 1 - FINE),
             (0.67, 0.74), (0.72, 0.74), (0.72, 1), (0, 1), (0, 0.74), (0.05, 0.74),
             (0.12, 1 - FINE), (a, 1 - FINE), (a, t), (a - s, t)]], 0.72  # fmt: skip


def _s():
    w, n = 0.54, 7
    right = [
        *_arc(w / 2, 0.27, w / 2, 0.29, -120, 60, n),
        *_arc(w / 2, 0.75, 0.12, 0.2, 240, 90, n),
    ]
    right += [(0.44, 0.86), (0.47, 0.7), (0.52, 0.7), (0.52, 1.0)]
    left = [*_arc(w / 2, 0.74, w / 2, 0.28, 90, 236, n), *_arc(w / 2, 0.26, 0.12, 0.2, 60, -90, n)]
    left += [(0.1, 0.14), (0.05, 0.32), (0.0, 0.32), (0.0, 0.02)]
    return [[*right, *left]], w


def _n():
    s, t, w = FOOT, THICK, 0.8
    a, b = 0.05 + FINE, w - FINE
    ring = [(-s, 0), (a + s, 0), (a + s, t), (a, t), (a, 0.76), (b, -0.02), (w, -0.02), (w, 1 - t),
            (w + s, 1 - t), (w + s, 1), (b - s, 1), (b - s, 1 - t), (b, 1 - t), (b, 0.3), (0.16, 1),
            (-s, 1), (-s, 1 - t), (0.05, 1 - t), (0.05, t), (-s, t)]  # fmt: skip
    return [ring], w


def _bowls(*levels):
    """A stem with round bowls between pairs of levels: the B and the P."""
    s, t, f, x = FOOT, THICK, FINE, 0.26
    low = min(level[0] for level in levels)
    edge = [(STEM, 0)] if low == 0 else [(STEM + s, 0), (STEM + s, t), (STEM, t)]
    rings, stops = [], set()
    for y0, y1, wide in levels:
        m, r = (y0 + y1) / 2, (y1 - y0) / 2
        outer = _arc(x, m, wide, r, -90, 90, 8)
        inner = _arc(x, m, wide - STEM, r - f, 90, -90, 8)
        rings += [[*outer, *inner], [(STEM, y0), (x, y0), (x, y0 + f), (STEM, y0 + f)]]
        rings.append([(STEM, y1 - f), (x, y1 - f), (x, y1), (STEM, y1)])
        stops |= {y0, y0 + f, y1 - f, y1}
    edge += [(STEM, y) for y in sorted(stops) if y > 0]
    foot = [(-s, 0)] if low == 0 else [(-s, 0)]
    stem = [*foot, *edge, (-s, 1), (-s, 1 - t), (0, 1 - t), (0, t), (-s, t)]
    return [stem, *rings], x + max(level[2] for level in levels)


def _b():
    return _bowls((0, 0.52, 0.36), (0.52, 1, 0.31))


def _p():
    return _bowls((0.44, 1, 0.33))


def _v():
    t = THICK
    ring = [(0.37, -0.02), (0.43, -0.02), (0.72, 1 - t), (0.8, 1 - t), (0.8, 1), (0.54, 1),
            (0.54, 1 - t), (0.64, 1 - t), (0.46, 0.24), (0.25, 1 - t), (0.33, 1 - t), (0.33, 1),
            (-0.02, 1), (-0.02, 1 - t), (0.06, 1 - t)]  # fmt: skip
    return [ring], 0.78


def _y():
    s, t, m = FOOT, THICK, 0.4
    a, b = m - STEM / 2, m + STEM / 2
    ring = [(a - s, 0), (b + s, 0), (b + s, t), (b, t), (b, 0.42), (0.7, 1 - t), (0.78, 1 - t),
            (0.78, 1), (0.52, 1), (0.52, 1 - t), (0.62, 1 - t), (0.43, 0.56), (0.25, 1 - t),
            (0.33, 1 - t), (0.33, 1), (-0.02, 1), (-0.02, 1 - t), (0.06, 1 - t), (a, 0.42), (a, t),
            (a - s, t)]  # fmt: skip
    return [ring], 0.76


def _apostrophe():
    return [[(0.03, 0.66), (0.08, 0.66), (0.14, 0.88), (0.14, 1), (0, 1), (0, 0.88)]], 0.14


LETTERS = {
    **FIRST, "I": _i, "C": _c, "G": _g, "U": _u, "T": _t, "S": _s, "N": _n, "B": _b, "P": _p,
    "V": _v, "Y": _y, "'": _apostrophe,
}  # fmt: skip


def word(line, text, a, z, off):
    """The letters of `text` as closed plates between the two values of `a` and of `z` on a wall,
    standing between the two distances `off` before it."""
    x, places = 0.0, []
    for before, c in pairwise(" " + text):
        if c == " ":
            x += SPACE
            continue
        rings, _ = LETTERS[c]()
        x -= LEAN * (before + c).count("A")
        left, right = (f(px for ring in rings for px, _ in ring) for f in (min, max))
        places.append((x, rings))
        x += right - left + GAP
    k, out = (a[1] - a[0]) / ((x - GAP) * (z[1] - z[0])), []
    for x0, rings in places:
        shape = [[(round(px * k, 5), round(py, 5)) for px, py in ring] for ring in rings]
        out += plate(line, a[0] + x0 * k * (z[1] - z[0]), z, shape, off)
    return out
