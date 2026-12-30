"""The High Victorian house with a square tower at the corner of the school's street: its look
(looks/-5_1.json)
draws it; here what the kit cannot say. The front porch is open between its posts (the plan's edge
cuts the
avenue off, so the kit takes the porch for a room), and the dormers are eyebrows (Glen Ridge
nomination
1978-80). UNVERIFIED: how many eyebrows, their places and sizes."""

import math
from pathlib import Path

import houses
import looks
from shapely.geometry import Point, Polygon

ID = "s-711_209"
EYES = [("n", 11.2), ("s", 12.2)]  # side of the house's frame, middle along x
HALF, HIGH, BACK = 1.15, 0.62, 2.0


class Home(houses.House):
    def is_porch(self, p, main):
        return p.kind == "shed_w" or super().is_porch(p, main)


def eyebrow(h, s, x):
    p, way = h.main, (1 if s == "s" else -1)  # along the eaves, left to right from outside
    y = p.y0 + BACK if s == "s" else p.y1 - BACK
    foot = p.z(x, y) - 0.03
    line = [(-math.cos(math.pi * k / 10), math.sin(math.pi * k / 10) ** 1.3) for k in range(11)]

    def arc(share, out=0.0, up=0.0):
        return [
            (x + way * HALF * share * a, y - way * out, foot + up + HIGH * share * c)
            for a, c in line
        ]

    front = arc(1.0)
    h.face(front[::-1], "trim")
    h.face(arc(0.74, 0.02, 0.05)[::-1], "glass")
    h.m.box(
        h.xy(x, y - way * 0.03),
        h.u,
        (0.02, 0.02),
        h.low + foot,
        h.low + foot + HIGH * 0.78,
        h.mats["trim"],
    )
    edge = arc(1.06, 0.12)
    back = [(a, y + way * (c - foot + 0.05) / p.rise, c) for a, _, c in edge]
    for k in range(10):
        h.face([edge[k], edge[k + 1], back[k + 1], back[k]], "roof")


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known, road = looks.table(Path(__file__).parent.parent)[ID], p.shape("road")
    b = looks.shaped(b, known, known.get("year"))
    h = Home(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0]).buffer(0)))
    with m.inferred():
        for s, x in EYES:
            eyebrow(h, s, x)
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts
