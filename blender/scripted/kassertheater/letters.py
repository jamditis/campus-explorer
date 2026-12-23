"""The letters on the front wall as plates that stand a little off it. Pure.

A letter is drawn on a field one unit high: one or more anticlockwise outlines of (x, y) that share
whole edges, so that an A, a D or an R can have its opening. Their shapes follow the photographs of
2006 and 2012: even strokes, round bowls, a pointed A.
"""

import math

PEN = 0.155  # the width of a stroke
STEPS = 6  # on a quarter circle


def _arc(x, y, r, a0, a1):
    """The points of a circle round (x, y) from one angle to another, in degrees."""
    n = max(2, round(abs(a1 - a0) / 90 * STEPS))
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + r * math.cos(t), y + r * math.sin(t)) for t in turn]


def _a(w=0.88, tip=1.05, low=0.29, high=0.42, pen=0.175):
    lean, mid = w / 2 / tip, w / 2
    half = [(0, 0), (pen, 0), (pen + low * lean, low), (mid, low), (mid, high)]
    half += [(pen + high * lean, high), (mid, (mid - pen) / lean), (mid, tip)]
    return [half, [(w - x, y) for x, y in reversed(half)]]


def _d(w=0.84, p=PEN):
    x, r = w - 0.5, 0.5
    low = [(0, 0), *_arc(x, 0.5, r, -90, 0), *_arc(x, 0.5, r - p, 0, -90), (p, p), (p, 0.5)]
    high = [*_arc(x, 0.5, r, 0, 90), (0, 1), (0, 0.5), (p, 0.5), (p, 1 - p)]
    return [[*low, (0, 0.5)], [*high, *_arc(x, 0.5, r - p, 90, 0)]]


def _r(w=0.64, foot=0.44, bowl=0.58, p=PEN):
    r = (1 - foot) / 2
    x, y = bowl - r, foot + r
    low = [
        (0, 0),
        (p, 0),
        (p, foot),
        (p + 0.05, foot),
        (w - 0.2, 0),
        (w, 0),
        (x + 0.1, foot + 0.02),
    ]
    low += _arc(x, y, r, -62, 0) + _arc(x, y, r - p, 0, -90) + [(p, foot + p), (p, y), (0, y)]
    high = [*_arc(x, y, r, 0, 90), (0, 1), (0, y), (p, y), (p, 1 - p)]
    return [low, [*high, *_arc(x, y, r - p, 90, 0)]]


def _s(p=PEN, top=0.19, foot=0.2075, x=0.285):
    """Two circles and the straight piece that touches both."""
    half = p / 2
    up, down = 1 - half - top, half + foot
    turn = math.degrees(math.acos((top + foot) / (up - down)))
    turn = 90 - turn
    right = _arc(x, up, top + half, 35, 180 + turn) + _arc(x, down, foot - half, turn, -145)
    left = _arc(x, up, top - half, 35, 180 + turn) + _arc(x, down, foot + half, turn, -145)
    return [right + left[::-1]]


def _bars(w, arm, p=PEN):
    """An E."""
    low, high = 0.5 - p / 2 + 0.01, 0.5 + p / 2 + 0.01
    ring = [(0, 0), (w, 0), (w, p), (p, p), (p, low), (arm, low), (arm, high), (p, high)]
    return [[*ring, (p, 1 - p), (w, 1 - p), (w, 1), (0, 1)]]


def _x(w=0.71, p=0.2):
    mid, side = w / 2, (w + p) / 2
    notch = (mid - p) / (w - p)
    ring = [(0, 0), (p, 0), (mid, notch), (w - p, 0), (w, 0), (side, 0.5), (w, 1), (w - p, 1)]
    return [[*ring, (mid, 1 - notch), (p, 1), (0, 1), (w - side, 0.5)]]


def _n(w=0.86, p=PEN, tip=0.1, slope=1.16):
    drop = slope * (w - tip - p)
    ring = [(0, 0), (p, 0), (p, drop), (w - tip, 0), (w, 0), (w, 1), (w - p, 1), (w - p, 1 - drop)]
    return [[*ring, (tip, 1), (0, 1)]]


def _k(w=0.72, p=PEN):
    ring = [(0, 0), (p, 0), (p, 0.4), (w - 0.21, 0), (w, 0), (0.34, 0.52), (0.67, 1), (0.47, 1)]
    return [[*ring, (p, 0.56), (p, 1), (0, 1)]]


def _h(w=0.755, p=PEN):
    low, high = 0.45, 0.45 + p
    ring = [(0, 0), (p, 0), (p, low), (w - p, low), (w - p, 0), (w, 0), (w, 1), (w - p, 1)]
    return [[*ring, (w - p, high), (p, high), (p, 1), (0, 1)]]


def _t(w=0.68, p=PEN):
    a, b = (w - p) / 2, (w + p) / 2
    return [[(a, 0), (b, 0), (b, 1 - p), (w, 1 - p), (w, 1), (0, 1), (0, 1 - p), (a, 1 - p)]]


GLYPHS = {
    "A": _a(),
    "D": _d(),
    "E": _bars(0.52, 0.48),
    "H": _h(),
    "K": _k(),
    "L": [[(0, 0), (0.5, 0), (0.5, PEN), (PEN, PEN), (PEN, 1), (0, 1)]],
    "N": _n(),
    "R": _r(),
    "S": _s(),
    "T": _t(),
    "X": _x(),
}


def glyph(name):
    return GLYPHS[name]


def plate(line, a, z, rings, off):
    """A letter's outlines as a closed plate on the wall `line` with its left edge at `a`, between
    two levels `z` and between the two distances `off` from the wall."""
    (z0, z1), (near, far) = z, off
    left = min(x for ring in rings for x, _ in ring)

    def at(p, out):
        return (*line.at(a + (p[0] - left) * (z1 - z0), -out), z0 + p[1] * (z1 - z0))

    edges = {}
    for ring in rings:
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            keys = [tuple(round(c, 6) for c in e) for e in (p, q)]
            if edges.pop((keys[1], keys[0]), None) is None:
                edges[tuple(keys)] = (p, q)
    faces = [[at(p, far) for p in ring] for ring in rings]
    faces += [[at(p, near) for p in reversed(ring)] for ring in rings]
    return [
        *faces,
        *([at(p, far), at(p, near), at(q, near), at(q, far)] for p, q in edges.values()),
    ]
