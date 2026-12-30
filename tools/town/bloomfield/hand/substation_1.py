"""The electric sub-station behind Washington Street: open steel frames with their transformers and
a long row of switchgear, no house. The places are read from the 2020 aerial, the height of the
frames from the 2023 scan. UNVERIFIED: how thick the steel is, the machines' shapes."""

from looks import paint
from shapely.geometry import Polygon

ID = "s-312_-289"
STEEL, PALE = paint("#a5a89f", "metal"), paint("#c6cabd", "metal")
TANK, BASE = paint("#6f7873", "metal"), paint("#a7a49a")
U = (0.925, 0.38)  # the frames' length, to the transformers
HIGH = 6.6


def at(o, a, b):
    return (o[0] + U[0] * a - U[1] * b, o[1] + U[1] * a + U[0] * b)


def frame(m, o, low):
    """Six posts and the beams over them, a transformer with its coolers at the end."""
    long, wide = 6.6, 3.6
    for a in (0, long / 2, long):
        for b in (0, wide):
            m.box(at(o, a, b), U, (0.12, 0.12), low - 0.4, low + HIGH, STEEL)
        for z in (HIGH - 0.3, 4.2):
            m.box(
                at(o, a, wide / 2), U, (0.1, wide / 2), low + z, low + z + 0.25, STEEL, bottom=True
            )
    for b in (0, wide / 2, wide):
        m.box(
            at(o, long / 2, b), U, (long / 2, 0.1), low + HIGH - 0.3, low + HIGH, STEEL, bottom=True
        )
    for a in (1.2, 2.2, 4.6):
        m.box(at(o, a, wide / 2), U, (0.35, 1.2), low - 0.3, low + 2.3, TANK)
        for b in (0.7, 1.8, 2.9):
            m.box(at(o, a, b), U, (0.07, 0.07), low + 2.3, low + 4.2, PALE)
    c = at(o, long + 2.2, wide / 2)
    m.box(c, U, (2.0, 2.1), low - 0.4, low + 0.25, BASE)
    m.box(c, U, (1.3, 0.95), low + 0.25, low + 3.1, TANK)
    for b in (-1.35, 1.35):
        m.box(
            at(o, long + 2.2, wide / 2 + b),
            U,
            (1.1, 0.25),
            low + 0.6,
            low + 2.8,
            STEEL,
            bottom=True,
        )
    for a in (-0.7, 0, 0.7):
        m.box(at(o, long + 2.2 + a, wide / 2), U, (0.09, 0.09), low + 3.1, low + 4.1, PALE)


def switchgear(m, a, b, low, n=12):
    """The long row: portals side by side, two beams over them."""
    along = ((b[0] - a[0]) / (n - 1), (b[1] - a[1]) / (n - 1))
    long = (along[0] ** 2 + along[1] ** 2) ** 0.5
    v = (along[0] / long, along[1] / long)
    for k in range(n):
        c = (a[0] + along[0] * k, a[1] + along[1] * k)
        m.box(at(c, 3.6, 0), U, (3.8, 0.42), low + 4.6, low + 5.1, PALE, bottom=True)
        for d in (0.2, 7.0):
            m.box(at(c, d, 0), U, (0.13, 0.13), low - 0.4, low + 4.6, STEEL)
        m.box(at(c, 3.6, 0), U, (1.1, 0.5), low - 0.3, low + 2.2, TANK)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for d in (0.2, 7.0):
        m.box(
            at(mid, d, 0),
            v,
            (long * (n - 1) / 2 + 0.3, 0.13),
            low + 4.2,
            low + 4.6,
            STEEL,
            bottom=True,
        )


def footprint():
    """Nothing: the ground goes on under the open frames."""
    return Polygon()


def plan(px, py):
    """A point of the aerial (7 px a metre, its corner at -340, -140)."""
    return (-340 + px / 7, -140 - py / 7)


def build(m, p):
    with m.inferred():
        for px, py in ((143, 974), (168, 1024), (194, 1081)):
            o = plan(px, py)
            frame(m, o, p.z(*at(o, 5, 2)))
        a, b = plan(218, 876), plan(306, 1084)
        switchgear(m, a, b, p.z(*at(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), 3.6, 0)))
