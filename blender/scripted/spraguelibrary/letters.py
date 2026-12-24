"""The letters SPRAGUE LIBRARY: a round, even type without serifs, read from the photograph of July
2026 at 110 pixels a metre. Pure; a letter is one or more anticlockwise outlines that touch but do
not overlap, as `plate` of kassertheater/letters.py takes them."""

import math

from kassertheater.letters import glyph, plate

P = 0.19  # the width of a stroke on a field one unit high


def _arc(x, y, r, a0, a1, n=8):
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + r * math.cos(t), y + r * math.sin(t)) for t in turn]


def _bowl(foot, top, w):
    """A half-round bowl on a stem, from `foot` to `top`, as (lower half, upper half)."""
    r = (top - foot) / 2
    x, y = w - r, foot + r
    low = [(P, foot), *_arc(x, y, r, -90, 0), *_arc(x, y, r - P, 0, -90), (P, foot + P)]
    high = [*_arc(x, y, r, 0, 90), (P, top), (P, top - P), *_arc(x, y, r - P, 90, 0)]
    return low, high


def _p():
    low, high = _bowl(0.4, 1.0, 0.6)
    stem = [(0, 0), (P, 0), (P, 0.4), (P, 0.4 + P), (P, 1 - P), (P, 1), (0, 1)]
    return [stem, low, high]


def _b():
    first, second = _bowl(0.0, 0.56, 0.66), _bowl(0.56, 1.0, 0.58)
    stem = [(0, 0), (P, 0), (P, P), (P, 0.56 - P), (P, 0.56), (P, 0.56 + P), (P, 1 - P), (P, 1)]
    return [[*stem, (0, 1)], *first, *second]


def _u():
    w, r = 0.68, 0.34
    ring = [(0, 1), *_arc(r, r, r, 180, 360, 14), (w, 1), (w - P, 1)]
    return [[*ring, *_arc(r, r, r - P, 360, 180, 14), (P, 1)]]


def _g():
    r = 0.5
    outer = _arc(r, r, r, 42, 330, 18)
    inner = _arc(r, r, r - P, 330, 42, 18)
    end = (0.98, 0.56)
    return [[*outer, end, (0.55, 0.56), (0.55, 0.56 - P), inner[0], *inner]]


OWN = {
    "P": _p(),
    "B": _b(),
    "U": _u(),
    "G": _g(),
    "I": [[(0, 0), (P, 0), (P, 1), (0, 1)]],
    "Y": [
        [(0.33, 0), (0.33 + P, 0), (0.33 + P, 0.42), (0.85, 1), (0.63, 1), (0.425, 0.62), (0.22, 1),
         (0, 1), (0.33, 0.42)]
    ],
}  # fmt: skip


def fitted(name, wide):
    """A letter's outlines, stretched so that it is `wide` times as wide as it is high."""
    rings = OWN.get(name) or glyph(name)
    x = [p[0] for ring in rings for p in ring]
    return [[((a - min(x)) * wide / (max(x) - min(x)), b) for a, b in ring] for ring in rings]


def word(line, a, z, text, spans, off):
    """A word as closed plates: `spans` are the left and right edges of its letters, counted from
    `a` along the wall `line`; `off` the two distances from the wall."""
    out, high = [], z[1] - z[0]
    for name, (x0, x1) in zip(text, spans, strict=True):
        out += plate(line, a + x0, z, fitted(name, (x1 - x0) / high), off)
    return out
