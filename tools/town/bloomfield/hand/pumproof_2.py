"""The roof over the pumps of the service station: a deck in blue, white and yellow on four posts,
the tall blue price sign at the corner of the streets and the red and white sign on the office end,
as seen in the street in October 2026. The deck's place, size and height are from the plan and the
aerial. UNVERIFIED: how the colours lie, the posts, islands and pumps, the sizes of both signs."""

import math

import looks
from shapely.geometry import Polygon

ID = "1289150702"
DECK, SHARE = 0.85, (0.24, 0.76)  # the deck's height; where the two rows of posts stand
PRICES = (482.6, 130.2)  # the foot of the price sign
OFFICE = ((503.4, 144.4), (497.0, 138.3))  # the end wall of the shop, from the plan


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
    white, band = looks.paint("#e6e6e1", "metal"), looks.paint("#2257a3", "metal")
    yellow, red = looks.paint("#e8b92e", "metal"), looks.paint("#b8322b", "metal")
    grey, stone = looks.paint("#b9bcb9", "metal"), looks.material("concrete", "#a9a69c")
    top, foot = b["body"][0][1], min(p.z(*q) for q in ring)
    m.prism(ring, top - DECK, top, white, bottom=True)
    rim = [
        at(s, t) for s, t in ((-0.006, -0.009), (1.006, -0.009), (1.006, 1.009), (-0.006, 1.009))
    ]
    with m.inferred(lambda mat: True):
        m.prism(rim, top - DECK * 0.62, top + 0.02, band, bottom=True)
        m.prism(rim, top - DECK * 0.78, top - DECK * 0.62, yellow, bottom=True)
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
        price_sign(m, p, white, band, yellow, grey)
        office_sign(m, p, white, red)


def price_sign(m, p, white, blue, yellow, grey):
    """A tall board on two posts, its broad sides along the street of the pumps."""
    x, y = PRICES
    z, u = p.z(x, y), (math.sqrt(0.5), math.sqrt(0.5))
    for e in (-0.7, 0.7):
        m.box((x + u[0] * e, y + u[1] * e), u, (0.16, 0.16), z - 0.2, z + 3.0, grey)
    m.box(PRICES, u, (1.9, 0.3), z + 3.0, z + 6.4, blue, True)
    m.box(PRICES, u, (1.94, 0.34), z + 5.2, z + 5.32, yellow)
    for k in range(3):  # the fields of the prices, without a number: nobody read one
        m.box(PRICES, u, (1.5, 0.34), z + 3.25 + 0.62 * k, z + 3.7 + 0.62 * k, white)


def office_sign(m, p, white, red):
    """A board over the window of the office end."""
    (x0, y0), (x1, y1) = OFFICE
    d = math.hypot(x1 - x0, y1 - y0)
    u = ((x1 - x0) / d, (y1 - y0) / d)
    out = (u[1], -u[0])  # away from the shop
    x, y = (x0 + x1) / 2 + out[0] * 0.08, (y0 + y1) / 2 + out[1] * 0.08
    z = p.z(x, y)
    m.box((x, y), u, (3.4, 0.16), z + 2.62, z + 3.32, red)
    m.box((x, y), u, (3.0, 0.2), z + 2.76, z + 3.18, white)
