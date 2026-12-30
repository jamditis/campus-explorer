"""The green shingled house on the corner of Franklin and Montgomery Streets: the kit's house from
its look in looks/1_-3.json, and the low brown picket fence behind the sidewalk of both streets,
which stand askew to the house so that a look cannot say it; after the street photographs that the
look names. UNVERIFIED: where the fence ends to the north, and its opening."""

import houses
import looks
from shapely.geometry import LineString, Point, Polygon

ID = "1238417718"
GATE = 17.5  # metres along it
LINE = [(204.8, -468.3), (215.5, -478.5), (224.1, -487.4), (253.0, -483.7)]


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    from hand_steakhouse_3 import pickets  # byhand.py has loaded every module by now

    known = looks.table(__file__.rsplit("/hand/", 1)[0])[ID]
    b = b | {"look": looks.of(b, known)}
    b = looks.shaped(b, known) if "says" not in b else b
    road = p.shape("road")
    h = houses.House(m, b, looks.home_mats(b, known), p.z,
                     lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0])))
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
    line = LineString(LINE)
    pickets(m, p.z, line, "#5b4a3c", 1.0, [(GATE, 0.8)])
