"""The board for posters on the side wall of the brown brick apartment house on Glenwood Avenue,
over the roof of the diner (street photographs of 2018 that its look names; the board is left
plain). The rest is its look (-1_-4.json)."""

from pathlib import Path

import build as kit
import fronts
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "1238387574"


def build(m, p):
    all_ = {b["id"]: b for b in p.d["buildings"]}
    if ID not in all_:
        return
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    b = all_[ID] | {"look": looks.of(all_[ID], known)}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != ID]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, road, 2)
    ring = list(Polygon(b["body"][0][0]).exterior.coords)
    body = fronts.Block(m, ring, b["low"], b["body"][0][1], known, b["look"]["mats"],
                        kit.heading(b, known, road))  # fmt: skip
    side = [w for w in body.walls if w[2] == "right" and w[4] - w[3] > 6]
    wall, low = min(side, key=lambda w: w[3]), b["low"]
    mats = {"edge": looks.paint("#d9d2bd", "metal"), "face": looks.paint("#6f6350", "metal")}
    w = Wall(m, *wall[:2], mats)
    w.slab(0.3, 6.1, low + 4.3, low + 7.1, 0.25, "edge")
    w.flat(0.5, 5.9, low + 4.5, low + 6.9, "face", 0.26)
