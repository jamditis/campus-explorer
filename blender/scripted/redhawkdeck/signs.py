"""Lines of plain raised letters on the deck's walls. The theatre's letters serve here too; what its
name does not need is drawn below, on the same field one unit high. Pure."""

import math

from kassertheater import letters

PEN = letters.PEN


def _ring(a0, a1, w, step=18, p=PEN):
    """A round stroke `w` wide from one angle to another: its outer line, then its inner one."""
    n = max(2, round(abs(a1 - a0) / step))
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    r = w / 2
    outer = [(r + r * math.cos(t), 0.5 + 0.5 * math.sin(t)) for t in turn]
    inner = [(r + (r - p) * math.cos(t), 0.5 + (0.5 - p) * math.sin(t)) for t in turn]
    return outer, inner


def _w(w=1.12, p=1.05 * PEN):
    """A W of four even strokes that start and end level."""
    q, h, mid = w / 4, p / 2, w / 2
    low = p / (2 * q - h)  # where two strokes part over their foot
    x = q - h + low * q
    half = [(0, 1), (q - h, 0), (q + h, 0), (mid, 1 - p / (2 * q))]
    ring = [*half, (w - q - h, 0), (w - q + h, 0), (w, 1), (w - p, 1), (w - x, low)]
    return [[*ring, (mid + h, 1), (mid - h, 1), (x, low), (p, 1)]]


def _c(w=0.84):
    outer, inner = _ring(48, 312, w)
    return [[*outer, *inner[::-1]]]


def _g(w=0.92, p=PEN):
    outer, inner = _ring(48, 324, w)
    x, bar = outer[-1][0], 0.5 + p / 2
    foot = [(x, bar), (0.55 * w, bar), (0.55 * w, bar - p), (x - p, bar - p)]
    return [[*outer, *foot, *(q for q in inner[::-1] if q[0] < x - p or q[1] > bar)]]


def _o(w=0.96):
    (a, b), (c, d) = _ring(0, 180, w), _ring(180, 360, w)
    return [[*a, *b[::-1]], [*c, *d[::-1]]]


def _y(w=0.8, p=PEN):
    m, h, fork = w / 2, p / 2, 0.42
    left = [(m - h, 0), (m + h, 0), (m + h, fork), (w, 1), (w - 1.25 * p, 1)]
    return [[*left, (m, fork + 0.24), (1.25 * p, 1), (0, 1), (m - h, fork)]]


def _v(w=0.86, p=PEN):
    m, h = w / 2, p / 2
    return [[(m - h, 0), (m + h, 0), (w, 1), (w - 1.2 * p, 1), (m, 0.3), (1.2 * p, 1), (0, 1)]]


def _i(p=PEN):
    return [[(0, 0), (p, 0), (p, 1), (0, 1)]]


def _p(w=0.66, p=PEN):
    turn = [math.radians(a) for a in range(-90, 91, 30)]
    m, r = 0.72, 0.28
    bowl = [(w - r + r * math.cos(t), m + r * math.sin(t)) for t in turn]
    hole = [(w - r + (r - p) * math.cos(t), m + (r - p) * math.sin(t)) for t in turn]
    stem = [(0, 0), (p, 0), (p, m - r), (p, m - r + p), (p, 1 - p), (p, 1), (0, 1)]
    return [stem, [(p, m - r), *bowl, (p, 1), (p, 1 - p), *hole[::-1], (p, m - r + p)]]


GLYPHS = {
    **{"W": _w(), "C": _c(), "G": _g(), "O": _o()},
    **{"Y": _y(), "V": _v(), "I": _i(), "P": _p()},
}


def glyph(name):
    return GLYPHS.get(name) or letters.glyph(name)


def sign(line, text, middle, z, wide, off):
    """A line of letters on the wall `line`, `wide` from end to end, between two levels `z` and
    between the two distances `off` from the wall."""
    tall, gap, space = z[1] - z[0], 0.13, 0.42
    pens, x = [], 0.0
    for c in text:
        if c == " ":
            x += space
            continue
        rings = glyph(c)
        pens.append((x, rings))
        x += max(p[0] for r in rings for p in r) + gap
    squeeze, faces = wide / ((x - gap) * tall), []
    for at, rings in pens:
        narrow = [[(p[0] * squeeze, p[1]) for p in r] for r in rings]
        faces += letters.plate(line, middle - wide / 2 + at * squeeze * tall, z, narrow, off)
    return faces
