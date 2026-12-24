"""The letters DICKSON HALL over both entrances: a strong upright type with serifs, read from the
photograph of August 2026 at 330 pixels a metre. Pure; a letter is one or more anticlockwise
outlines on a field one unit high that touch but do not overlap, which the theatre's `plate` turns
into a raised plate."""

import math

from kassertheater.letters import glyph, plate

STEM, FINE, FOOT, THICK = 0.19, 0.09, 0.075, 0.07  # stems, fine strokes, serifs and their height


def _arc(x, y, rx, ry, a0, a1, n=12):
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in turn]


def _stem(x, w=STEM, left=True, right=True):
    """An upright from `x` with serifs on the sides that have them."""
    s, t, r = FOOT, THICK, x + w
    ring = [(x - s, 0)] if left else [(x, 0)]
    ring += (
        [(r + s, 0), (r + s, t), (r, t), (r, 1 - t), (r + s, 1 - t), (r + s, 1)] if right else []
    )
    ring += [] if right else [(r, 0), (r, 1)]
    return [
        *ring,
        *([(x - s, 1), (x - s, 1 - t), (x, 1 - t), (x, t), (x - s, t)] if left else [(x, 1)]),
    ]


def _d():
    x, w, t = STEM, 0.86, FINE
    outer, inner = (
        _arc(x + 0.12, 0.5, w - x - 0.12, 0.5, -90, 90),
        _arc(x + 0.12, 0.5, w - x - 0.12 - STEM, 0.5 - t, 90, -90),
    )
    return [_stem(0, right=False), [(x, 0), *outer, (x, 1), (x, 1 - t), *inner, (x, t)]]


def _c():
    """An open ring whose ends stand upright, the upper one with a barb."""
    outer = _arc(0.47, 0.5, 0.47, 0.51, 48, 312, 18)
    inner = _arc(0.49, 0.5, 0.3, 0.42, 312, 48, 18)
    low, high = outer[-1], outer[0]
    return [[(0.84, 0.95), (0.8, 0.95), high, *outer[1:-1], low, (0.83, 0.2), (0.79, 0.24), *inner,
             (0.8, 0.68), (0.84, 0.68)]]  # fmt: skip


def _k():
    arm = [
        (STEM, 0.4),
        (0.66, 0.93),
        (0.84, 0.93),
        (0.84, 1),
        (0.48, 1),
        (0.48, 0.93),
        (0.54, 0.93),
    ]
    leg = [
        (0.3, 0.531),
        (0.62, 0.07),
        (0.56, 0.07),
        (0.56, 0),
        (0.95, 0),
        (0.95, 0.07),
        (0.87, 0.07),
    ]
    return [_stem(0), [*arm, (STEM, 0.52)], [*leg, (0.44, 0.679)]]


def _o():
    right = [*_arc(0.48, 0.5, 0.48, 0.51, -90, 90), *_arc(0.48, 0.5, 0.28, 0.43, 90, -90)]
    left = [*_arc(0.48, 0.5, 0.48, 0.51, 90, 270), *_arc(0.48, 0.5, 0.28, 0.43, 270, 90)]
    return [right, left]


def _n():
    w, f, s, t = 0.86, 0.1, FOOT, THICK
    left = [(-s, 0), (f + s, 0), (f + s, t), (f, t), (f, 0.83), (0, 1 - t), (0, t), (-s, t)]
    right = [(w - f, 0.3), (w, 0.3), (w, 1 - t), (w + s, 1 - t), (w + s, 1), (w - f - s, 1),
             (w - f - s, 1 - t), (w - f, 1 - t)]  # fmt: skip
    slope = [(-s, 1 - t), (0, 1 - t), (f, 0.83), (w - 0.12, 0), (w, 0), (w, 0.3), (w - f, 0.3),
             (0.2, 1), (-s, 1)]  # fmt: skip
    return [left, right, slope]


def _h():
    x, a, b = 0.62, 0.47, 0.47 + FINE
    return [_stem(0), _stem(x), [(STEM, a), (x, a), (x, b), (STEM, b)]]


def _a():
    """A fine left leg and a strong right one, that lean on each other."""
    s, t = FOOT, THICK
    left = [(-s, 0), (0.2, 0), (0.2, t), (0.125, t), (0.44, 0.86), (0.4, 1), (0.03, t), (-s, t)]
    right = [(0.56, 0), (0.98, 0), (0.98, t), (0.905, t), (0.52, 1), (0.4, 1), (0.44, 0.86),
             (0.7, t), (0.56, t)]  # fmt: skip
    y, z = 0.3, 0.38
    x = [0.125 + 0.315 * (v - t) / (0.86 - t) for v in (y, z)]
    r = [0.7 - 0.26 * (v - t) / (0.86 - t) for v in (y, z)]
    return [left, right, [(x[0], y), (r[0], y), (r[1], z), (x[1], z)]]


def _l():
    s, t, f = FOOT, THICK, FINE
    foot = [(-s, 0), (0.66, 0), (0.7, 0.28), (0.64, 0.28), (0.54, f), (STEM, f)]
    return [[*foot, (STEM, 1 - t), (STEM + s, 1 - t), (STEM + s, 1), (-s, 1), (-s, 1 - t),
             (0, 1 - t), (0, t), (-s, t)]]  # fmt: skip


DRAWN = {"D": _d, "I": lambda: [_stem(0)], "C": _c, "K": _k, "S": lambda: glyph("S"), "O": _o,
         "N": _n, "H": _h, "A": _a, "L": _l}  # fmt: skip


def plates(line, sign):
    """Every letter as a closed plate on the wall `line`. `sign` has under `at` the letters with
    their left and right sides along the wall, the two levels `z` and how far they stand `out`."""
    faces, tall = [], sign["z"][1] - sign["z"][0]
    for name, a0, a1 in sign["at"]:
        rings = DRAWN[name]()
        x = [p[0] for ring in rings for p in ring]
        wide = (a1 - a0) / tall / (max(x) - min(x))
        rings = [[(p[0] * wide, p[1]) for p in ring] for ring in rings]
        faces += plate(line, a0, sign["z"], rings, (-0.01, sign["out"]))
    return faces
