"""Words in upright capitals, set between two places on a wall. The letters that lettering.py and
the theatre's letters.py have are used from there; the others are drawn here. Pure."""

import math

from kassertheater.letters import GLYPHS, plate

from . import lettering
from .lettering import PEN, THIN

WIDE = {"I": PEN, "M": 0.72, "N": 0.56, "A": 0.6, "O": 0.56, "C": 0.54, "E": 0.45, "F": 0.44,
        "L": 0.42, "T": 0.52, ".": PEN, " ": 0.24}  # fmt: skip
OTHER, GAP = 0.54, 0.11  # the width of the other letters and the room between two


def _u(w, bow=0.33):
    outer, inner = lettering._end(w, bow), lettering._end(w, bow, PEN, THIN)
    low, high = lettering._under(outer), lettering._under(inner)
    return [[(0, 1), *low, (w, 1), (w - PEN, 1), *reversed(high), (PEN, 1)]]


def _m(w, pen=0.14):
    """Two uprights and a V between them."""
    mid, h = w / 2, 0.3
    half = [(0, 0), (pen, 0), (pen, 0.62), (mid, h), (mid, h + 0.33), (pen * 1.05, 1), (0, 1)]
    return [half, [(w - x, y) for x, y in reversed(half)]]


def _f(w):
    a, b = 0.42, 0.42 + THIN
    ring = [(0, 0), (PEN, 0), (PEN, a), (w - 0.04, a), (w - 0.04, b), (PEN, b), (PEN, 1 - THIN)]
    return [[*ring, (w, 1 - THIN), (w, 1), (0, 1)]]


def _d(w):
    """Two halves, one over the other."""
    ring = [(w, 0.5), (w, 0.78), (w - 0.16, 1), (0, 1), (0, 0.5), (PEN, 0.5), (PEN, 1 - THIN)]
    half = [*ring, (w - 0.22, 1 - THIN), (w - PEN, 0.72), (w - PEN, 0.5)]
    return [half, [(x, 1 - y) for x, y in reversed(half)]]


def _bar(w):
    return [[(0, 0), (w, 0), (w, 1), (0, 1)]]


DRAWN = {
    **lettering.DRAWN, "U": _u, "M": _m, "F": _f, "D": _d, "I": _bar,
    ".": lambda w: [[(0, 0), (w, 0), (w, PEN), (0, PEN)]],
}  # fmt: skip


def rings(name, wide):
    """A letter one unit high and `wide` units wide."""
    if name in DRAWN:
        return DRAWN[name](wide)
    glyph = GLYPHS[name]
    xs = [x for ring in glyph for x, _ in ring]
    k = wide / (max(xs) - min(xs))
    return [[((x - min(xs)) * k, y) for x, y in _thin(ring)] for ring in glyph]


def _thin(ring, off=0.006):
    """The ring without the points that lie closer than `off` to the line between their neighbours:
    small words need fewer than the large ones for which these letters were drawn."""
    out = list(ring)
    for p in ring[1::2]:
        i = out.index(p)
        a, b = out[i - 1], out[(i + 1) % len(out)]
        n = math.dist(a, b)
        if abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) < off * n:
            out.pop(i)
    return out


def word(line, text, a, z, off):
    """The letters of `text` as closed plates between the two values of `a` and of `z`, and between
    the two distances `off` before the wall."""
    tall, x, places = z[1] - z[0], 0.0, []
    for c in text:
        w = WIDE.get(c, OTHER)
        places.append((c, x, w))
        x += w + (0 if c == " " else GAP)
    k = (a[1] - a[0]) / ((x - GAP) * tall)  # how much wider or narrower than drawn
    out = []
    for c, x0, w in places:
        if c != " ":
            out += plate(line, a[0] + x0 * k * tall, z, rings(c, w * k), off)
    return out
