"""The roof over the pumps of the service station: a white deck on four posts, open on all sides,
its place, size and height from the plan and the aerial. UNVERIFIED: posts, islands, pumps."""

import looks
from shapely.geometry import Polygon

ID = "1289150702"
DECK, SHARE = 0.85, (0.24, 0.76)  # the deck's height; where the two rows of posts stand


def footprint():
    return Polygon()


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    ring = list(Polygon(b["body"][0][0]).minimum_rotated_rectangle.exterior.coords)[:4]
    if Polygon(ring).exterior.is_ccw is False:
        ring = ring[::-1]
    if (ring[0][0] - ring[1][0]) ** 2 + (ring[0][1] - ring[1][1]) ** 2 < (
            ring[1][0] - ring[2][0]) ** 2 + (ring[1][1] - ring[2][1]) ** 2:  # fmt: skip
        ring = ring[1:] + ring[:1]  # its long side first
    a, c, d = ring[0], ring[1], ring[3]
    at = lambda s, t: (a[0] + (c[0] - a[0]) * s + (d[0] - a[0]) * t,  # noqa: E731
                       a[1] + (c[1] - a[1]) * s + (d[1] - a[1]) * t)  # fmt: skip
    long, wide = (((q[0] - a[0]) ** 2 + (q[1] - a[1]) ** 2) ** 0.5 for q in (c, d))
    u = ((d[0] - a[0]) / wide, (d[1] - a[1]) / wide)
    white, band = looks.paint("#e6e6e1", "metal"), looks.paint("#5f6d73", "metal")
    grey, stone = looks.paint("#b9bcb9", "metal"), looks.material("concrete", "#a9a69c")
    top, foot = b["body"][0][1], min(p.z(*q) for q in ring)
    m.prism(ring, top - DECK, top, white, bottom=True)
    rim = [
        at(s, t) for s, t in ((-0.006, -0.009), (1.006, -0.009), (1.006, 1.009), (-0.006, 1.009))
    ]
    with m.inferred(lambda mat: True):
        m.prism(rim, top - DECK * 0.62, top - DECK * 0.38, band, bottom=True)
        for s in SHARE:
            x, y = at(s, 0.5)
            z = p.z(x, y)
            m.box((x, y), u, (2.7, 0.55), foot - 0.2, z + 0.16, stone)
            for t in (0.22, 0.78):
                q = at(s, t)
                m.box(q, u, (0.15, 0.15), foot, top - DECK, grey)
            for t in (0.4, 0.6):
                q = at(s, t)
                m.box(q, u, (0.42, 0.25), z + 0.1, z + 1.75, white)
                m.box(q, u, (0.3, 0.27), z + 1.05, z + 1.5, band)
