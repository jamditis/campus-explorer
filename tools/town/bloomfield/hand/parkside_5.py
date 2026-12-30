"""Three apartment houses of one kind on the north side of Park Avenue: wings with courts between
them (looks/-1_1.json, -2_1.json). The front's yellow brick stops at the corner: the first metres
of the side are of brown brick, the rest of red (`front_part`, `side_front`); a white rain pipe
runs down that corner, and two small dark hoods stand on the red wall under the roof (all seen in
the street, December 2026). UNVERIFIED: the west sides, which nobody has seen, and the size of
the hoods."""

import json
import math
from pathlib import Path

import build as town
import looks
from facade import Wall
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

IDS = ("1202455744", "1202455746", "1202455745")
LOOKS = Path(__file__).parent.parent / "looks"
HOODS = (8.6, 11.6)  # metres from the front corner


def ahead(wall, way):
    """How far a wall lies along `way`."""
    (x, y), (u, v) = wall
    return ((x + u) * way[0] + (y + v) * way[1]) / 2


def hood(w, s, z):
    """A small gable of dark metal on the wall."""
    a, b, c = (w.at(*q) for q in ((s - 0.5, z, 0.0), (s + 0.5, z, 0.0), (s, z + 0.42, 0.0)))
    d, e, f = (w.at(*q) for q in ((s - 0.5, z, 0.35), (s + 0.5, z, 0.35), (s, z + 0.42, 0.35)))
    for face in ([d, e, f], [a, d, f, c], [e, b, c, f], [b, e, d, a]):
        w.m.poly(face, w.mats["hood"])


def build(m, p):
    table = {}
    for name in ("-1_1", "-2_1"):
        table |= json.loads((LOOKS / f"{name}.json").read_text())
    road = p.shape("road")
    for b in (b for b in p.d["buildings"] if b["id"] in IDS):
        known = table[b["id"]]
        ring, top = b["body"][0]
        q = list(orient(Polygon(ring)).exterior.coords)[:-1]
        turn = town.heading(b, known, road)
        walls = [(q[k - 1], q[k]) for k in range(len(q))]
        front = max((e for e in walls if math.dist(*e) > 10), key=lambda e, t=turn: ahead(e, t))
        d = math.dist(*front)
        inward = (-(front[1][1] - front[0][1]) / d, (front[1][0] - front[0][0]) / d)
        start = front[1][0] * inward[0] + front[1][1] * inward[1]
        brown = looks.material(*known["side_front"])
        red = {looks.material(*known["walls"][k]): brown for k in ("left", "right")}
        with m.parted(inward, [start + known["front_part"]], [red, {}]):
            town.block(m, p, b, known, looks.of(b, known), [], road, 2)
        east = walls[(walls.index(front) + 1) % len(walls)]
        w = Wall(m, *east, {"pipe": looks.paint("#eceae3"), "hood": looks.paint("#54423a"),
                            "stone": looks.paint("#cbb892")})  # fmt: skip
        w.slab(0.22, 0.38, b["low"] + 0.3, top - 0.5, 0.14, "pipe")
        for z in (known["levels"][0] or 1.4, known["levels"][-1]):  # the front's bands go round
            w.slab(0, known["front_part"], b["low"] + z, b["low"] + z + 0.22, 0.05, "stone")
        with m.inferred():
            for s in HOODS:
                hood(w, s, top - 1.15)
