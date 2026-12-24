"""The upright type with serifs over the west entrance: the small letters, the F and the full stop;
the other capitals are those of facade/serifs.py. A letter is one or more outlines on a field whose
capitals are one unit high, anticlockwise; outlines of one letter run into each other. Pure."""

import math

from facade import serifs
from kassertheater.letters import plate

STEM, FINE, SERIF, LOW = 0.16, 0.08, 0.07, 0.68  # stem, thin stroke, serif, height of an x
GAP, SPACE = 0.075, 0.24  # between two letters, and what a word break adds


def box(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def slant(x0, x1, wide, y0=0.0, y1=LOW):
    """A stroke whose foot begins at `x0` and whose head begins at `x1`."""
    return [(x0, y0), (x0 + wide, y0), (x1 + wide, y1), (x1, y1)]


def turn(x, y, rx, ry, a0, a1, n=8):
    """A round stroke about (x, y) from one bearing to another, thick at the sides."""
    marks = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    outer = [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in marks]
    inner = [(x + (rx - STEM) * math.cos(t), y + (ry - FINE) * math.sin(t)) for t in marks]
    return [*outer, *inner[::-1]]


def ring(x, y, rx, ry):
    return [turn(x, y, rx, ry, 90, 270), turn(x, y, rx, ry, -90, 90)]


def stem(x, top, foot=True):
    """An upright from the line to `top`, with a beak to the left and serifs at its foot."""
    out = [box(x, x + STEM, 0, top), [(x - SERIF, top - 0.11), (x, top - 0.09), (x, top)]]
    return [*out, box(x - SERIF, x + STEM + SERIF, 0, 0.06)] if foot else out


def arch(x):
    """The round of an h from one stem to the next, and that stem."""
    return [turn(x + 0.27, LOW - 0.26, 0.27, 0.28, 0, 150), *stem(x + 0.38, 0.45)[::2]]


SMALL = {
    "o": ring(0.31, LOW / 2, 0.31, LOW / 2 + 0.02),
    "e": [turn(0.29, LOW / 2, 0.29, LOW / 2 + 0.02, 0, 320, 14), box(0.1, 0.5, 0.34, 0.41)],
    "a": [
        turn(0.26, 0.45, 0.24, 0.25, 0, 155),
        *ring(0.23, 0.2, 0.23, 0.22),
        box(0.34, 0.5, 0.06, 0.45),
        [(0.34, 0.06), (0.42, -0.01), (0.58, 0.0), (0.58, 0.06), (0.5, 0.08)],
    ],
    "d": [
        *ring(0.29, LOW / 2, 0.29, LOW / 2 + 0.02),
        *stem(0.44, 1.05, False),
        box(0.6, 0.67, 0, 0.06),
    ],  # fmt: skip
    "h": [*stem(SERIF, 1.05), *arch(SERIF + 0.03)],
    "i": [*stem(SERIF, LOW), box(SERIF - 0.01, SERIF + STEM + 0.01, 0.84, 1.02)],
    "r": [*stem(SERIF, LOW), turn(0.4, 0.42, 0.2, 0.27, 35, 165)],
    "t": [
        box(0.1, 0.26, 0.14, 0.9),
        box(0, 0.4, LOW - 0.07, LOW),
        turn(0.29, 0.15, 0.19, 0.17, 180, 310),
    ],  # fmt: skip
    "u": [
        box(SERIF, SERIF + STEM, 0.2, LOW),
        box(0, SERIF, LOW - 0.06, LOW),
        turn(0.32, 0.24, 0.25, 0.26, 180, 340),
        *stem(0.46, LOW, False),
        box(0.62, 0.69, 0, 0.06),
    ],
    "w": [
        slant(0.21, 0.04, 0.15),
        slant(0.21, 0.4, 0.08),
        slant(0.57, 0.4, 0.15),
        slant(0.57, 0.77, 0.08),
        box(-0.03, 0.26, LOW - 0.06, LOW),
        box(0.66, 0.92, LOW - 0.06, LOW),
    ],
    "x": [
        slant(0.36, 0.05, 0.18),
        slant(0.06, 0.4, 0.08),
        *(box(x, x + 0.26, y, y + 0.06) for x, y in ((0, 0), (0.33, 0), (0, 0.62), (0.31, 0.62))),
    ],
    "F": [
        box(SERIF, SERIF + 0.17, 0, 1),
        box(0, 0.31, 0, 0.06),
        box(0, 0.62, 1 - FINE, 1),
        [(0.57, 0.76), (0.62, 0.76), (0.62, 0.95), (0.52, 0.95)],
        box(0.2, 0.46, 0.46, 0.46 + FINE),
        box(0.42, 0.47, 0.37, 0.63),
    ],
    ".": [turn(0.09, 0.09, 0.09, 0.09, 0, 360, 10)[:10]],
}


def shape(c):
    return SMALL[c] if c in SMALL else serifs.LETTERS[c]()[0]


def word(line, text, a, z, off):
    """The letters of `text` as closed plates between two places `a` and two levels on a wall,
    between the two distances `off` before it."""
    x, places = 0.0, []
    for c in text:
        if c == " ":
            x += SPACE
            continue
        rings = shape(c)
        across = [px for ring in rings for px, _ in ring]
        places.append((x, rings))
        x += max(across) - min(across) + GAP
    k, out = (a[1] - a[0]) / ((x - GAP) * (z[1] - z[0])), []
    for x0, rings in places:
        shift = min(px for ring in rings for px, _ in ring)
        for ring in rings:
            left = min(px for px, _ in ring)
            at = a[0] + (x0 + left - shift) * k * (z[1] - z[0])
            out += plate(line, at, z, [[(px * k, py) for px, py in ring]], off)
    return out
