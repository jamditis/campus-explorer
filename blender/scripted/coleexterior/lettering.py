"""The letters COLE HALL over the main door: an upright narrow type, read from the photographs of
2024 and 2026. Pure; a letter is drawn on a field one unit high, as letters.py of the theatre has
it, and becomes a plate on the wall by that module's `plate`."""

import math

from kassertheater.letters import plate

PEN, THIN = 0.155, 0.14  # the width of upright and of level strokes


def _end(w, bow, pen=0.0, thin=0.0):
    """The rounded upper end of a letter from its right side to its left one."""
    r, h = w / 2 - pen, bow - thin
    turn = [math.pi * i / 8 for i in range(9)]
    return [(w / 2 + r * math.cos(t), 1 - bow + h * math.sin(t)) for t in turn]


def _under(points):
    """The same end at the foot, from the left side to the right one."""
    return [(x, 1 - y) for x, y in reversed(points)]


def _o(w, bow=0.33):
    outer, inner = _end(w, bow), _end(w, bow, PEN, THIN)
    high = [(w, 0.5), *outer, (0, 0.5), (PEN, 0.5), *reversed(inner), (w - PEN, 0.5)]
    return [high, [(w - x, 1 - y) for x, y in high]]


def _c(w, low=0.38, high=0.665, bow=0.33):
    outer, inner = _end(w, bow), _end(w, bow, PEN, THIN)
    out = [(w - PEN, high), (w, high), *outer, *_under(outer), (w, low), (w - PEN, low)]
    return [[*out, *reversed(_under(inner)), *reversed(inner)]]


def _l(w):
    return [[(0, 0), (w, 0), (w, THIN), (PEN, THIN), (PEN, 1), (0, 1)]]


def _e(w):
    a, b = 0.5 - THIN / 2 + 0.01, 0.5 + THIN / 2 + 0.01
    ring = [(0, 0), (w, 0), (w, THIN), (PEN, THIN), (PEN, a), (w - 0.04, a), (w - 0.04, b)]
    return [[*ring, (PEN, b), (PEN, 1 - THIN), (w - 0.01, 1 - THIN), (w - 0.01, 1), (0, 1)]]


def _h(w):
    a, b = 0.47, 0.47 + THIN
    ring = [(0, 0), (PEN, 0), (PEN, a), (w - PEN, a), (w - PEN, 0), (w, 0), (w, 1), (w - PEN, 1)]
    return [[*ring, (w - PEN, b), (PEN, b), (PEN, 1), (0, 1)]]


def _a(w, tip=0.18, low=0.235, high=0.365, foot=0.17):
    mid = w / 2
    lean = mid - tip / 2
    half = [(0, 0), (foot, 0), (foot + low * lean, low), (mid, low), (mid, high)]
    half += [(foot + high * lean, high), (mid, (mid - foot) / lean), (mid, 1), (lean, 1)]
    return [half, [(w - x, y) for x, y in reversed(half)]]


DRAWN = {"A": _a, "C": _c, "E": _e, "H": _h, "L": _l, "O": _o}


def plates(line, sign):
    """Every letter as a closed plate on the wall `line`; `sign` has the letters with the two sides
    of each along the wall, the line they stand on and their height."""
    z, tall = sign["foot"], sign["tall"]
    return [
        face
        for name, a0, a1 in sign["letters"]
        for face in plate(
            line, a0, (z, z + tall), DRAWN[name]((a1 - a0) / tall), (-0.01, sign["thick"])
        )
    ]
