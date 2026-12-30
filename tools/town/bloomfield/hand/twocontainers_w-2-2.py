"""Two steel containers side by side in the yard on Ward Street, which the plan holds as one low
building: on the 2020 aerial two long flat roofs, one cream and one grey-white, each 12.2 by 2.4 m,
and 2.6 m high in the scan of 2023. UNVERIFIED: that they are steel containers (no photograph shows
their sides), the colours of the sides, and which end has the doors."""

import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "s-194_-193"
FOOT, U, V = (-189.3, -198.3), (-0.879, -0.477), (-0.477, 0.879)  # its street corner by the shop
WIDE, LONG, HIGH = 2.44, 12.19, 2.59
TONES = ("#c9c8be", "#cfc3a0")
BAR = looks.paint("#8d8f8c", "metal")


def spot(s, t):
    return FOOT[0] + U[0] * s + V[0] * t, FOOT[1] + U[1] * s + V[1] * t


def footprint():
    """Nothing: the yard goes on under them."""
    return Polygon()


def build(m, p):
    for k, tone in enumerate(TONES):
        s = k * (WIDE + 0.1)
        ring = [spot(s, 0), spot(s, LONG), spot(s + WIDE, LONG), spot(s + WIDE, 0)]
        if not Polygon(ring).exterior.is_ccw:
            ring.reverse()
        low = min(p.z(*q) for q in ring) + 0.02
        skin, edge = looks.paint(tone, "ribbed"), looks.paint(tone, "metal")
        m.poly([(*q, low + HIGH) for q in ring], edge)
        with m.inferred():
            for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
                w = Wall(m, a, b, {"wall": skin, "edge": edge, "bar": BAR})
                w.flat(0, w.len, low, low + HIGH, "wall")
                for c, d in ((0, 0.14), (w.len - 0.14, w.len)):
                    w.flat(c, d, low, low + HIGH, "edge", 0.03)
                for z in (low, low + HIGH - 0.14):
                    w.flat(0, w.len, z, z + 0.14, "edge", 0.03)
                if w.len < 3 and (a[1] + b[1]) / 2 < FOOT[1] + 2:  # the doors, to the street
                    w.flat(w.len / 2 - 0.02, w.len / 2 + 0.02, low, low + HIGH, "bar", 0.04)
                    for c in (0.45, 0.95, 1.49, 1.99):
                        w.slab(c - 0.02, c + 0.02, low + 0.1, low + HIGH - 0.1, 0.07, "bar")
