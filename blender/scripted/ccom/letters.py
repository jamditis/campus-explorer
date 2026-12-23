"""The letters over the tower's window: narrow, even, sans serif capitals one unit high, drawn
after the photographs of 2016 and 2024. Pure; `line_of` sets a line of them on a wall as thin
plates."""

import math

from facade.patchwork import around
from kassertheater.letters import plate

PEN, WIDE = 0.118, 0.46  # a stroke, a letter
TURN = 5  # pieces of a quarter round
SPACE = 0.27  # between words


def _quarter(x, y, r, first, last):
    n = TURN
    return [
        (x + r * math.cos(math.radians(t)), y + r * math.sin(math.radians(t)))
        for t in (first + (last - first) * i / n for i in range(n + 1))
    ]


def _slot(w, p):
    """A tall ring with round ends, drawn in by p."""
    r = w / 2 - p
    return [*_quarter(w / 2, p + r, r, 180, 360), *_quarter(w / 2, 1 - p - r, r, 0, 180)]


def _o(w=WIDE):
    return around(_slot(w, 0.0), [_slot(w, PEN)])


def _c(w=WIDE, tongue=None):
    r, s = w / 2, w / 2 - PEN
    top = [(w, 0.66), *_quarter(r, 1 - r, r, 0, 180)]
    low = [*_quarter(r, r, r, 180, 360), (w, 0.36)]
    back = [(w - PEN, 0.36), *_quarter(r, r, s, 360, 180)]
    over = [*_quarter(r, 1 - r, s, 180, 0), (w - PEN, 0.66)]
    if tongue is None:
        return [[*top, *low, *back, *over]]
    low = [*_quarter(r, r, r, 180, 360), (w, 0.52), (0.52 * w, 0.52), (0.52 * w, 0.52 - PEN)]
    low += [(w - PEN, 0.52 - PEN)]
    return [[*top, *low, *_quarter(r, r, s, 360, 180), *over]]


def _u(w=WIDE):
    r = w / 2
    ring = [(0, 1), *_quarter(r, r, r, 180, 360), (w, 1), (w - PEN, 1)]
    return [[*ring, *_quarter(r, r, r - PEN, 360, 180), (PEN, 1)]]


def _d(w=WIDE):
    r, s = w / 2, w / 2 - PEN
    whole = [(0, 0), *_quarter(w - r, r, r, 270, 360), *_quarter(w - r, 1 - r, r, 0, 90), (0, 1)]
    hole = [(PEN, PEN), *_quarter(w - r, r, s, 270, 360), *_quarter(w - r, 1 - r, s, 0, 90)]
    return around(whole, [[*hole, (PEN, 1 - PEN)]])


def _a(w=0.5):
    tip, m, lean = 0.09, w / 2, (w / 2 - 0.09) / 1.0
    inner, bar = PEN * 1.05, 0.2

    def side(z, less=0.0):
        return lean * z + less

    whole = [(0, 0), (inner, 0), (side(bar, inner), bar), (w - side(bar, inner), bar)]
    whole += [(w - inner, 0), (w, 0), (m + tip, 1), (m - tip, 1)]
    high = bar + 0.13
    hole = [(side(high, inner), high), (w - side(high, inner), high), (m, (m - inner) / lean)]
    return around(whole, [hole])


def _n(w=0.48):
    left = [(0, 0), (PEN, 0), (PEN, 0.66), (w - PEN - 0.02, 0), (w, 0), (w, 1), (w - PEN, 1)]
    return [[*left, (w - PEN, 0.34), (PEN + 0.02, 1), (0, 1)]]


def _m(w=0.6):
    p, m = PEN * 0.95, w / 2
    ring = [(0, 0), (p, 0), (p, 0.68), (m - 0.065, 0), (m + 0.065, 0), (w - p, 0.68), (w - p, 0)]
    return [[*ring, (w, 0), (w, 1), (w - 0.19, 1), (m, 0.36), (0.19, 1), (0, 1)]]


def _bars(w, rows):
    """A stem with arms at the heights `rows`, low ends first."""
    ring = [(0, 0)]
    for z, reach in rows:
        ring += [(PEN, z), (reach, z), (reach, z + PEN), (PEN, z + PEN)]
    ring = [p for p in ring if p != (PEN, 0)] if rows[0][0] == 0 else [(0, 0), (PEN, 0), *ring[1:]]
    ring = [p for p in ring if p != (PEN, 1.0)]
    return [[*ring, (0, 1)]]


def _t(w=0.44):
    a, b = w / 2 - PEN / 2, w / 2 + PEN / 2
    return [
        [(a, 0), (b, 0), (b, 1 - PEN), (w, 1 - PEN), (w, 1), (0, 1), (0, 1 - PEN), (a, 1 - PEN)]
    ]


GLYPHS = {
    "A": _a(),
    "C": _c(),
    "D": _d(),
    "E": _bars(0.4, [(0, 0.4), (0.44, 0.37), (1 - PEN, 0.4)]),
    "F": _bars(0.39, [(0.42, 0.36), (1 - PEN, 0.39)]),
    "G": _c(tongue=True),
    "I": [[(0, 0), (PEN, 0), (PEN, 1), (0, 1)]],
    "L": _bars(0.38, [(0, 0.38)]),
    "M": _m(),
    "N": _n(),
    "O": _o(),
    "T": _t(),
    "U": _u(),
}


def width(letter):
    return max(x for ring in GLYPHS[letter] for x, _ in ring)


def line_of(line, middle, z, wide, text, off):
    """The faces of a line of letters `wide` across round `middle`, between two levels `z`."""
    tall = z[1] - z[0]
    whole = sum(SPACE if c == " " else width(c) for c in text)
    gap = (wide / tall - whole) / (len(text) - 1)
    a, faces = middle - wide / 2, []
    for c in text:
        if c != " ":
            faces += plate(line, a, z, GLYPHS[c], off)
        a += tall * ((SPACE if c == " " else width(c)) + gap)
    return faces
