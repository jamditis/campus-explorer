"""The Georgian Revival house with three bays and three dormers: the kit's house from its look
(looks/1_0.json), with the barrel-shaped hood over its centre door and the white balustrade on the
flat roof
of its side wing, which a photograph in the nomination of 1977 shows and a look cannot say.
UNVERIFIED: the
measures of both, the bars of the balustrade."""

import math
from pathlib import Path

import houses
import looks
from shapely.geometry import Point

ID = "1289161169"
DOOR, HALF, OUT, Z, RISE, N = (
    6.45,
    1.45,
    1.65,
    2.95,
    0.75,
    10,
)  # by x of the frame; metres over the ground


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    h = houses.House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Point(b["at"])))
    with m.inferred():
        hood(h)
        rail(h)


def hood(h):
    wall = h.parts[0].y1 - houses.OVER
    out = h.parts[0].y1 + OUT

    def arc(r):
        return [
            (
                DOOR + (HALF - r) * math.cos(math.pi * k / N),  # noqa: E731
                # fmt: skip
                Z + (RISE - r) * math.sin(math.pi * k / N),
            )
            for k in range(N + 1)
        ]

    outer, inner = arc(0.0), arc(0.16)
    for (a, za), (c, zc), (d, zd), (e, ze) in zip(outer, outer[1:], inner, inner[1:], strict=False):
        h.face([(a, wall, za), (a, out, za), (c, out, zc), (c, wall, zc)], "roof")
        h.face([(a, out, za), (d, out, zd), (e, out, ze), (c, out, zc)], "trim")
        h.face([(d, out, zd), (d, out - 0.12, zd), (e, out - 0.12, ze), (e, out, ze)], "trim")
    h.face([(x, out - 0.12, z) for x, z in inner], "wall")


def rail(h):
    wing = h.parts[2]
    x0, x1, y0, y1, z = wing.x0 + 0.1, wing.x1, wing.y0 + 0.1, wing.y1 - 0.1, h.low + wing.low
    trim = h.mats["trim"]
    for a, b, along, way in (((x0, y1), (x1, y1), h.u, 0), ((x0, y0), (x0, y1), h.v, 1),
                             ((x0, y0), (x1, y0), h.u, 0)):  # fmt: skip
        long, mid = b[way] - a[way], ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for lo, hi in ((0.12, 0.18), (0.74, 0.82)):
            h.m.box(h.xy(*mid), along, (long / 2, 0.03), z + lo, z + hi, trim, bottom=True)
        n = round(long / 0.3)
        for k in range(n + 1):
            q = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            r = 0.06 if k in (0, n) else 0.02
            h.m.box(h.xy(*q), along, (r, r), z, z + (0.92 if k in (0, n) else 0.76), trim)
