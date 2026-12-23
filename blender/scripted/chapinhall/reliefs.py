"""The carved ornament of the old hall's gable, put together from the shapes of Russ Hall's
carving.py: the bands round the portal, the shields beside its arch, the urn between two swans and
the shield with leaves over the balcony. Pure; each gives closed solids of (x, y, h) on a flat
sheet, x from the middle to the right, y up, in metres.
"""

import math

from facade.patchwork import arc
from russhall.carving import SUNK, dome, leaf, ribbon, rosette, scroll


def turned_over(shapes, x=0.0):
    """The shapes mirrored at the upright line through `x`."""
    return [[[(2 * x - a, b, h) for a, b, h in reversed(r)] for r in shape] for shape in shapes]


def both(shapes):
    """The shapes and their mirror images about the middle."""
    return [*shapes, *turned_over(shapes)]


def moved(shapes, x=0.0, y=0.0):
    return [[[(a + x, b + y, h) for a, b, h in ring] for ring in shape] for shape in shapes]


def quarter(shapes):
    """The shapes turned to the right, so that what stood upright runs along x."""
    return [[[(b, -a, h) for a, b, h in ring] for ring in shape] for shape in shapes]


def knob(at, radius, high, sides=6):
    return dome(at, [(radius, SUNK), (0.75 * radius, 0.7 * high), (0.25 * radius, high)], sides)


def tablet(outline, high):
    """A flat piece with the outline given anticlockwise."""
    foot, top = ([(x, y, h) for x, y in outline] for h in (SUNK, high))
    n = len(outline)
    return [*([foot[k - 1], foot[k], top[k], top[k - 1]] for k in range(n)), top, foot[::-1]]


def foliage(wide, tall, high):
    """One length of the upright bands beside the door: two scrolls with leaves round a bud."""
    w, t = wide, tall
    half = [
        scroll((0.27 * w, 0.3 * t), 0.21 * w, 250, 0.62, 0.19 * w, high, [(0.04 * w, 0.12 * t)]),
        leaf((0.05 * w, 0.0), (0.48 * w, 0.12 * t), 0.27 * w, high),
        leaf((0.04 * w, 0.46 * t), (0.48 * w, 0.6 * t), 0.34 * w, high),
        leaf((0.04 * w, 0.66 * t), (0.47 * w, 0.86 * t), 0.3 * w, high),
        leaf((0.04 * w, 0.8 * t), (0.3 * w, 1.0 * t), 0.22 * w, high),
    ]
    stem = [leaf((0, 0.05 * t), (0, 0.42 * t), 0.26 * w, high), knob((0, 0.5 * t), 0.13 * w, high)]
    return both(half) + [*stem, leaf((0, 0.58 * t), (0, 0.98 * t), 0.26 * w, high)]


def flower(radius, high, petals=6):
    """A small open flower."""
    rings = [(radius, SUNK), (0.92 * radius, high), (0.3 * radius, 0.75 * high)]
    return [dome((0, 0), rings, 2 * petals, 0.3), knob((0, 0), 0.26 * radius, 1.6 * high)]


def tassel(wide, tall, high):
    """What hangs between two flowers: a cup with leaves to both sides and a drop."""
    w, t = wide, tall
    half = [
        leaf((0.04 * w, 0.62 * t), (0.48 * w, 0.92 * t), 0.4 * w, high),
        leaf((0.04 * w, 0.28 * t), (0.45 * w, 0.5 * t), 0.4 * w, high),
    ]
    return [*both(half), leaf((0, 0.98 * t), (0, 0.04 * t), 0.36 * w, high)]


def flowers(long, pitch, wide, high):
    """Flowers and tassels in turn up a narrow band."""
    n, out = round(long / pitch), []
    for k in range(n):
        y = (k + 0.5) * long / n
        unit = flower(0.42 * wide, high) if k % 2 == 0 else tassel(wide, 1.15 * long / n, high)
        out += moved(unit, 0.0, y if k % 2 == 0 else y - 0.575 * long / n)
    return out


def border(wide, tall, deep, pitch, high):
    """Upright leaves in the band of the width `deep` inside a panel's edge."""
    out = []
    for long, off, turn in ((wide, tall, 0), (tall, wide, 1)):
        n = round((long - 2 * deep) / pitch)
        step = (long - 2 * deep) / n
        for k in range(n):
            x, y = -long / 2 + deep + (k + 0.5) * step, off / 2
            for e in (1, -1):
                p, q = (e * x, e * (y - 0.88 * deep)), (e * x, e * (y - 0.1 * deep))
                if turn:
                    p, q = (-p[1], p[0]), (-q[1], q[0])
                out.append(leaf(p, q, 0.85 * step, high))
    return out


def shield(wide, tall, high):
    """A shield with a curled edge and a round charge."""
    w, t = wide / 2, tall / 2
    edge = [(0.0, -t), (0.55 * w, -0.72 * t), (0.86 * w, -0.2 * t), (0.8 * w, 0.4 * t),
            (w, 0.8 * t), (0.62 * w, t), (0.3 * w, 0.84 * t)]  # fmt: skip
    ring = [*edge, *((-x, y) for x, y in reversed(edge[1:]))]
    hoop = arc((0, 0.1 * t), 0.3 * w, 0, 360, 8)
    return [tablet(ring, high), ribbon(hoop, 0.12 * w, 1.35 * high)]


def spandrel(high):
    """What fills the corner to the right of an arch: a shield, a branch along the upright edge and
    one along the top. (0, 0) is the outer upper corner."""
    out = moved(shield(0.24, 0.3, high), -0.19, -0.2)
    out.append(scroll((-0.1, -0.42), 0.05, 90, -0.9, 0.042, high, [(-0.03, -0.28), (-0.05, -0.36)]))
    out.append(scroll((-0.06, -0.56), 0.04, 120, 0.9, 0.04, high, [(-0.15, -0.44)]))
    out.append(scroll((-0.42, -0.08), 0.05, 0, 0.9, 0.042, high, [(-0.3, -0.05), (-0.36, -0.12)]))
    out.append(scroll((-0.58, -0.05), 0.035, 20, -0.9, 0.036, high, [(-0.46, -0.13)]))
    leaves = [
        ((-0.06, -0.5), (-0.14, -0.56)), ((-0.05, -0.62), (-0.03, -0.74)),
        ((-0.08, -0.6), (-0.1, -0.7)), ((-0.3, -0.13), (-0.38, -0.2)),
        ((-0.44, -0.12), (-0.55, -0.12)), ((-0.6, -0.05), (-0.76, -0.035)),
        ((-0.04, -0.03), (-0.02, -0.12)), ((-0.05, -0.02), (-0.16, -0.03)),
        ((-0.24, -0.33), (-0.17, -0.4))
    ]  # fmt: skip
    for p, q in leaves:
        out.append(leaf(p, q, 0.07, high))
    return out


def swans(high):
    """The relief of the side bays round the urn in its middle: two swans under scrolls."""
    half = [
        # the swan: a neck that bows down to the breast, a body that ends in a long tail, a wing
        ribbon([(0.19, 0.065), (0.15, 0.075), (0.115, 0.055), (0.1, 0.0), (0.12, -0.07),
                (0.16, -0.15)], [0.03, 0.04, 0.04, 0.045, 0.07, 0.12], high),
        ribbon([(0.12, -0.16), (0.22, -0.22), (0.33, -0.2), (0.41, -0.1), (0.41, 0.02),
                (0.32, 0.12), (0.2, 0.17)], [0.05, 0.12, 0.09, 0.07, 0.06, 0.05, 0.02], high),
        leaf((0.18, 0.07), (0.26, 0.035), 0.045, high),
        *(leaf((0.13 + 0.02 * k, -0.12 - 0.015 * k), (0.32 + 0.01 * k, 0.03 - 0.055 * k),
               0.075, 1.3 * high) for k in range(4)),
        scroll((0.3, 0.21), 0.075, 200, -1.25, 0.032, high, [(0.44, 0.0), (0.41, 0.1)]),
        scroll((0.12, 0.23), 0.035, 0, 0.8, 0.025, high),
        knob((0.1, 0.16), 0.032, high), knob((0.15, 0.19), 0.03, high),
        leaf((0.4, 0.16), (0.46, 0.27), 0.05, high), leaf((0.4, 0.14), (0.47, 0.13), 0.05, high),
        leaf((0.36, -0.22), (0.46, -0.27), 0.05, high),
        leaf((0.4, -0.18), (0.47, -0.16), 0.04, high),
        leaf((0.05, 0.12), (0.2, 0.1), 0.05, high),
    ]  # fmt: skip
    return [*both(half), leaf((0, 0.17), (0, 0.27), 0.07, high)]


def arms(high):
    """The oval shield with its cross, stars and wheels in a frame of scrolls. (0, 0) is its
    middle."""
    oval = [(0.18 * math.cos(t), 0.22 * math.sin(t)) for t in _turn(20)]
    rim = [(0.24 * math.cos(t), 0.29 * math.sin(t)) for t in _turn(20)]
    out = [tablet(oval, high), ribbon([*rim, rim[0]], 0.045, 1.1 * high)]
    out.append(ribbon([(0, -0.2), (0, 0.2)], 0.03, 1.4 * high))
    out.append(ribbon([(-0.17, 0.0), (0, 0.02), (0.17, 0.0)], 0.03, 1.4 * high))
    for x, y, points in ((-0.08, 0.1, 5), (0.08, -0.09, 5), (0.08, 0.1, 8), (-0.08, -0.09, 8)):
        star = [
            (
                x + (0.04 if k % 2 == 0 else 0.018) * math.sin(math.pi * k / points),
                y + (0.04 if k % 2 == 0 else 0.018) * math.cos(math.pi * k / points),
            )
            for k in range(2 * points)
        ]
        out.append(tablet(star[::-1], 1.4 * high))
    half = [
        scroll((0.05, 0.25), 0.035, 180, -0.9, 0.022, 1.4 * high),
        scroll((0.05, -0.25), 0.035, 180, 0.9, 0.022, 1.4 * high),
        scroll((0.03, 0.42), 0.025, 230, 0.9, 0.018, 1.4 * high),
        leaf((0.02, 0.27), (0.045, 0.4), 0.05, 1.3 * high),
        leaf((0.02, -0.27), (0.06, -0.38), 0.06, 1.3 * high),
        leaf((0.02, -0.36), (0.05, -0.45), 0.05, 1.3 * high),
    ]
    return [
        *out,
        *both(half),
        knob((0, 0.33), 0.035, 1.5 * high),
        knob((0, -0.34), 0.04, 1.5 * high),
    ]


def lunette(high):
    """The branches to the right of the oval shield, down to the arch's foot. (0, 0) is the
    shield's middle."""
    curl = [(0.24, 0.32), (0.33, 0.21), (0.41, 0.15)]
    half = [
        scroll((0.59, 0.07), 0.165, 175, -1.7, 0.06, high, curl),
        rosette((0.59, 0.07), 0.05, 1.3 * high),
        ribbon([(0.32, -0.13), (0.42, -0.1), (0.56, -0.13), (0.72, -0.13), (0.82, -0.07)],
               [0.04, 0.06, 0.07, 0.06, 0.04], high),
        scroll((0.9, -0.15), 0.09, 60, -1.4, 0.05, high, [(0.8, -0.05), (0.88, -0.03)]),
        scroll((1.09, -0.34), 0.06, 50, -1.2, 0.042, high, [(1.0, -0.15), (1.08, -0.22)]),
        scroll((0.33, 0.0), 0.05, 40, 1.2, 0.042, high, [(0.44, 0.11), (0.39, 0.08)]),
        scroll((0.29, -0.23), 0.05, 0, -1.2, 0.042, high, [(0.4, -0.12), (0.37, -0.17)]),
        scroll((0.2, -0.35), 0.035, 0, -1.0, 0.025, high),
        scroll((0.44, 0.23), 0.04, 180, -1.0, 0.036, high, [(0.3, 0.32), (0.36, 0.29)]),
        ribbon([(0.18, -0.46), (0.22, -0.42), (0.3, -0.34), (0.45, -0.26), (0.6, -0.22)],
               [0.05, 0.09, 0.06, 0.05, 0.03], 0.9 * high),
        ribbon([(0.66, -0.21), (0.8, -0.27), (0.95, -0.36), (1.08, -0.48), (1.18, -0.6),
                (1.26, -0.68)], [0.03, 0.05, 0.06, 0.07, 0.08, 0.04], 0.9 * high),
    ]  # fmt: skip
    leaves = [
        ((0.36, -0.13), (0.34, -0.29), 0.08), ((0.4, -0.14), (0.43, -0.26), 0.05),
        ((0.32, -0.14), (0.26, -0.17), 0.05), ((0.76, 0.1), (0.86, 0.02), 0.05),
        ((0.74, 0.17), (0.86, 0.09), 0.05), ((0.5, 0.25), (0.62, 0.27), 0.05),
        ((0.33, 0.3), (0.16, 0.37), 0.045), ((0.68, 0.22), (0.76, 0.13), 0.05),
        ((0.94, -0.03), (1.02, -0.1), 0.05), ((1.02, -0.2), (1.1, -0.18), 0.05),
        ((1.12, -0.42), (1.2, -0.4), 0.05), ((1.14, -0.5), (1.24, -0.52), 0.05),
        ((0.78, -0.2), (0.72, -0.28), 0.05), ((0.5, 0.04), (0.42, 0.02), 0.04),
        ((0.24, -0.4), (0.25, -0.5), 0.04), ((0.46, -0.13), (0.42, 0.0), 0.06),
        ((0.66, -0.13), (0.8, -0.02), 0.06), ((0.5, -0.2), (0.38, -0.3), 0.06),
        ((0.86, -0.28), (0.93, -0.2), 0.05), ((0.42, 0.16), (0.56, 0.26), 0.05),
        ((1.0, -0.42), (1.04, -0.3), 0.05),
    ]  # fmt: skip
    return half + [leaf(p, q, 1.6 * w, high) for p, q, w in leaves]


def _turn(n):
    return [2 * math.pi * k / n for k in range(n)]
