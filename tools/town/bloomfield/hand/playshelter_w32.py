"""The open shelter of the playground at Bloomfield Avenue and High Street: one low sloping roof of
dark green ribbed metal on dark green steel posts, no walls. Seen in the street, October 2026;
outline, height and the way of the slope from the scan. UNVERIFIED: how many posts it has."""

import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "s-407_354"
AT, U = (-411.27, 354.38), (0.91051, -0.41348)
LONG, DEEP = 8.2, 4.2
LOW, RISE = 2.35, 0.95  # the lower edge over the ground, how far the roof rises to the other
GREEN = "#24483a"
ROOF = looks.material("boards", GREEN)
FLOOR = looks.paint("#57595a")
STEEL = looks.paint(GREEN, "metal")


def spot(x, y):
    return AT[0] + U[0] * x - U[1] * y, AT[1] + U[1] * x + U[0] * y


def footprint():
    return Polygon([spot(x, y) for x, y in ((0, 0), (LONG, 0), (LONG, DEEP), (0, DEEP))])


def build(m, p):
    if not any(b["id"] == ID for b in p.d["buildings"]):
        return
    foot = max(p.z(*spot(x, y)) for x in (0, LONG) for y in (0, DEEP))
    top = lambda y: foot + LOW + RISE * (1 - y / DEEP)  # noqa: E731
    pt = lambda x, y, h=0.0: (*spot(x, y), top(y) + h)  # noqa: E731
    n = 6  # the ground under it, which the plan leaves out
    for i in range(n):
        a, b = (-0.5 + (LONG + 1) * k / n for k in (i, i + 1))
        ring = [spot(x, y) for x, y in ((a, -0.5), (b, -0.5), (b, DEEP + 0.8), (a, DEEP + 0.8))]
        m.poly([(*q, p.z(*q) + 0.03) for q in ring], FLOOR)
    sheet = [pt(0, 0), pt(LONG, 0), pt(LONG, DEEP), pt(0, DEEP)]
    m.poly(sheet, ROOF)
    m.poly([(*q[:2], q[2] - 0.1) for q in sheet[::-1]], STEEL)
    for a, b in zip(sheet, [*sheet[1:], sheet[0]], strict=True):  # its edge
        m.poly([(*a[:2], a[2] - 0.2), (*b[:2], b[2] - 0.2), b, a], STEEL)
    for k in range(1, 20):  # the ribs
        x = LONG * k / 20
        m.poly([pt(x - 0.03, 0, 0.04), pt(x + 0.03, 0, 0.04), pt(x + 0.03, DEEP, 0.04),
                pt(x - 0.03, DEEP, 0.04)], STEEL)  # fmt: skip
    for y in (0.5, DEEP - 0.5):
        w = Wall(m, spot(0.3, y), spot(LONG - 0.3, y), {"beam": STEEL})
        w.slab(0, w.len, top(y) - 0.3, top(y) - 0.1, 0.06, "beam", back=-0.06)
    with m.inferred():
        for x in (0.6, LONG / 2, LONG - 0.6):
            for y in (0.5, DEEP - 0.5):
                c = spot(x, y)
                m.box(c, U, (0.07, 0.07), p.z(*c) - 0.3, top(y) - 0.1, STEEL)
