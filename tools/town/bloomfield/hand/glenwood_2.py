"""The grocer's stable by the station (NJDEP survey): its gable stands behind a parapet with a
raised middle and lower wings, which a look alone cannot say. Its look stands in
looks/-1_-3.json. UNVERIFIED: how high the parapet is."""

from pathlib import Path

import build as kit
import houses
import looks
from shapely.geometry import Point, Polygon

ID = "786603410"
DEEP, TALL = 1.2, 10.0  # of the stable's front, in metres


def stable(m, b, known, p, near, road):
    """The house behind, and before its gable a flat front of its full width."""
    says = b["says"] | {"windows": known["windows"] | {"front": []}, "pilasters": []}
    row = b | {"says": says, "parts": [[max(r[0], DEEP), *r[1:]] for r in b["parts"]]}
    home = houses.House(m, row, looks.home_mats(row, known), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, known).__contains__):
        home.build(2)
    wide = max(r[3] for r in b["parts"])
    ring = [home.xy(*q) for q in ((0, 0), (DEEP, 0), (DEEP, wide), (0, wide))]
    say = known | {"windows": {"front": known["windows"]["front"], "right": [], "left": [],
                               "back": []}}  # fmt: skip
    foot = max(p.z(*ring[0]), p.z(*ring[-1])) + 0.05  # the street climbs along it
    say["levels"] = [0, *(z + b["low"] - foot for z in known["levels"][1:])]
    flat = b | {"low": foot, "body": [[ring, b["low"] + TALL]]}
    kit.block(m, p, flat, say, b["look"], near, road, 2)


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    all_ = {b["id"]: b for b in p.d["buildings"]}
    if ID not in all_:
        return
    known, b = table[ID], all_[ID] | {"look": looks.of(all_[ID], table[ID])}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != ID]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    stable(m, b, known, p, near, road)
