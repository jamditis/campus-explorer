"""The open shelter of the playground at Bloomfield Avenue and High Street: a low roof of
green ribbed metal on dark green steel posts, no walls. Seen in the street, October 2026; its two
low slopes with a ridge, its teal green and the green floor of the yard beside it: seen from above
in Google Earth, by eye, December 2026. Outline and height from the scan, the floor's place from the
aerial of 2020. UNVERIFIED: how many posts it has, which way the ridge runs."""

import looks
from facade import Wall
from shapely.geometry import Polygon, box

ID = "s-407_354"
AT, U = (-411.27, 354.38), (0.91051, -0.41348)
LONG, DEEP = 8.2, 4.2
LOW, RISE = 2.55, 0.6  # the eaves over the ground, how far the roof rises to its ridge
GREEN = "#24483a"
ROOF = looks.material("boards", "#2b6457")
FLOOR = looks.paint("#57595a")
STEEL = looks.paint(GREEN, "metal")
RIB = looks.paint("#25574b", "metal")
YARD = [(-404.5, 379.3), (-411.5, 363.0), (-399.5, 358.7), (-392.2, 375.7)]  # aerial 2020
GREEN_FLOOR = looks.paint("#2f5a50")


def spot(x, y):
    return AT[0] + U[0] * x - U[1] * y, AT[1] + U[1] * x + U[0] * y


def footprint():
    roof = Polygon([spot(x, y) for x, y in ((0, 0), (LONG, 0), (LONG, DEEP), (0, DEEP))])
    return roof.union(Polygon(YARD).buffer(-0.3))  # the green floor reaches over the cut's edge


def yard_floor(m, p):
    """The green floor of the play yard, laid on the ground in pieces of two metres."""
    yard = Polygon(YARD)
    x0, y0, x1, y1 = (int(q) for q in yard.bounds)
    for x in range(x0 - 2, x1 + 2, 2):
        for y in range(y0 - 2, y1 + 2, 2):
            piece = yard.intersection(box(x, y, x + 2, y + 2))
            if piece.area > 0.01:
                ring = list(piece.exterior.coords)[:-1]
                ring = ring if piece.exterior.is_ccw else ring[::-1]
                m.poly([(*q, p.z(*q) + 0.04) for q in ring], GREEN_FLOOR)


def build(m, p):
    if not any(b["id"] == ID for b in p.d["buildings"]):
        return
    foot = max(p.z(*spot(x, y)) for x in (0, LONG) for y in (0, DEEP))
    mid = DEEP / 2
    top = lambda y: foot + LOW + RISE * (1 - abs(y - mid) / mid)  # noqa: E731
    pt = lambda x, y, h=0.0: (*spot(x, y), top(y) + h)  # noqa: E731
    yard_floor(m, p)
    n = 6  # the ground under it, which the plan leaves out
    for i in range(n):
        a, b = (-0.5 + (LONG + 1) * k / n for k in (i, i + 1))
        ring = [spot(x, y) for x, y in ((a, -0.5), (b, -0.5), (b, DEEP + 0.8), (a, DEEP + 0.8))]
        m.poly([(*q, p.z(*q) + 0.03) for q in ring], FLOOR)
    for lo, hi in ((0, mid), (mid, DEEP)):  # two slopes, their undersides, the ribs
        sheet = [pt(0, lo), pt(LONG, lo), pt(LONG, hi), pt(0, hi)]
        m.poly(sheet, ROOF)
        m.poly([(*q[:2], q[2] - 0.1) for q in sheet[::-1]], STEEL)
        for k in range(1, 20):
            x = LONG * k / 20
            m.poly([pt(x - 0.03, lo, 0.04), pt(x + 0.03, lo, 0.04), pt(x + 0.03, hi, 0.04),
                    pt(x - 0.03, hi, 0.04)], RIB)  # fmt: skip
    rim = [pt(0, 0), pt(LONG, 0), pt(LONG, mid), pt(LONG, DEEP), pt(0, DEEP), pt(0, mid)]
    for a, b in zip(rim, [*rim[1:], rim[0]], strict=True):  # its edge
        m.poly([(*a[:2], a[2] - 0.2), (*b[:2], b[2] - 0.2), b, a], STEEL)
    for y in (0.5, DEEP - 0.5):
        w = Wall(m, spot(0.3, y), spot(LONG - 0.3, y), {"beam": STEEL})
        w.slab(0, w.len, top(y) - 0.3, top(y) - 0.1, 0.06, "beam", back=-0.06)
    with m.inferred():
        for x in (0.6, LONG / 2, LONG - 0.6):
            for y in (0.5, DEEP - 0.5):
                c = spot(x, y)
                m.box(c, U, (0.07, 0.07), p.z(*c) - 0.3, top(y) - 0.1, STEEL)
