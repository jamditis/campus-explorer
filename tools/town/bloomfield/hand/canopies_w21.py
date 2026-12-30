"""Two light roofs behind the shops on Bloomfield Avenue, seen from above in Google Earth, by eye,
December 2026: a white sheet on posts, open at its sides; and a white tent roof on posts beside a
small half-round shed of grey sheet. Their outlines and heights are the scan's.
UNVERIFIED: the number of the posts, the shed's door."""

import math

import looks
from facade import Wall
from shapely import constrained_delaunay_triangles
from shapely.geometry import Polygon

SHEET, TENT = IDS = ("s-213_-69", "s-226_-63")


def build(m, p):
    white, iron = looks.paint("#eff0ed", "plaster"), looks.paint("#8a8e90", "metal")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        u = b["turn"]
        at = lambda x, y, b=b, u=u: (b["at"][0] + u[0] * x - u[1] * y,  # noqa: E731
                                     b["at"][1] + u[1] * x + u[0] * y)  # fmt: skip
        floor(m, p, b["body"][0][0])
        if b["id"] == SHEET:
            sheet(m, p, b["low"], at, u, (3.2, 14.8, 2.2, 7.3), 1.95, 2.5, white, iron)
        else:
            sheet(m, p, b["low"], at, u, (14.5, 27.6, 1.4, 9.6), 2.35, 3.15, white, iron)
            half_round(m, p, b["low"], at, (8.4, 14.0, 2.6, 9.4), 2.4)


def floor(m, p, outline):
    """The yard's asphalt under the roofs: the town's ground leaves out every building's outline."""
    dark = looks.material("concrete", "#55524e")
    ring = Polygon(outline).buffer(0.05, join_style=2)
    for q in constrained_delaunay_triangles(ring).geoms:
        line = list(q.exterior.coords)[:3]
        if not q.exterior.is_ccw:
            line = line[::-1]
        m.poly([(x, y, p.z(x, y) + 0.02) for x, y in line], dark)


def both(m, ring, mat):
    m.poly(ring, mat)
    m.poly(ring[::-1], mat)


def sheet(m, p, low, at, u, box, eaves, ridge, cloth, iron):
    """A low gabled sheet, its ridge along x, on posts."""
    x0, x1, y0, y1 = box
    mid = (y0 + y1) / 2
    pt = lambda x, y, z: (*at(x, y), low + z)  # noqa: E731
    for y in (y0, y1):
        both(m, [pt(x0, y, eaves), pt(x1, y, eaves), pt(x1, mid, ridge), pt(x0, mid, ridge)], cloth)
        both(m, [pt(x0, y, eaves - 0.18), pt(x1, y, eaves - 0.18), pt(x1, y, eaves),
                 pt(x0, y, eaves)], cloth)  # fmt: skip
    for x in (x0, x1):
        both(m, [pt(x, y0, eaves), pt(x, y1, eaves), pt(x, mid, ridge)], cloth)
    n = max(2, round((x1 - x0) / 3.4))
    with m.inferred():
        for k in range(n + 1):
            for y in (y0 + 0.06, y1 - 0.06):
                c = at(x0 + 0.06 + (x1 - x0 - 0.12) * k / n, y)
                m.box(c, u, (0.04, 0.04), p.z(*c) - 0.2, low + eaves, iron)


def half_round(m, p, low, at, box, high):
    """A shed of bent sheet, its axis along y."""
    x0, x1, y0, y1 = box
    mid, half, n = (x0 + x1) / 2, (x1 - x0) / 2, 12
    foot = min(p.z(*at(x, y)) for x in (x0, x1) for y in (y0, y1)) - 0.1 - low
    line = [(mid - half * math.cos(math.pi * k / n), foot + (high - foot)
             * math.sin(math.pi * k / n)) for k in range(n + 1)]  # fmt: skip
    pt = lambda x, y, z: (*at(x, y), low + z)  # noqa: E731
    grey = looks.paint("#a2a7a9", "metal")
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        m.poly([pt(a, y0, za), pt(b, y0, zb), pt(b, y1, zb), pt(a, y1, za)], grey)
    m.poly([pt(x, y0, z) for x, z in line[::-1]], grey)
    m.poly([pt(x, y1, z) for x, z in line], grey)
    with m.inferred():
        w = Wall(m, at(mid - 0.6, y0), at(mid + 0.6, y0), {"door": looks.paint("#7e8486", "metal")})
        w.flat(0, w.len, low + foot, low + 1.9, "door", 0.02)
