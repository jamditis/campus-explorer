"""Two old brick buildings by the station whose fronts a look alone cannot say (NJDEP survey): the
grocer's stable, whose gable stands behind a parapet with a raised middle and lower wings, and a
walk-up with a fire escape. Their looks stand in looks/-1_-3.json. UNVERIFIED: how high the
parapet is, on which side of the bay the fire escape hangs, and its form."""

from pathlib import Path

import build as kit
import fronts
import houses
import looks
from facade import Wall
from shapely.geometry import Point, Polygon

STABLE, WALKUP = "786603410", "1238417722"
IDS = (STABLE, WALKUP)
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


def escape(m, b, known, p, road):
    """Landings before the windows right of the bay, a ladder between two, rails."""
    front = kit.heading(b, known, road)
    ring = list(Polygon(b["body"][0][0]).exterior.coords)
    body = fronts.Block(m, ring, b["low"], b["body"][0][1], known, b["look"]["mats"], front)
    wall = max((w for w in body.walls if w[2] == "front"), key=lambda w: w[4] - w[3])
    w = Wall(m, *wall[:2], {"iron": looks.paint("#26282a", "metal")})
    mid, half, deep = w.len * 0.83, 1.35, 1.0
    floors = [b["low"] + z + 0.5 for z in body.levels(body.top - 0.6)[1:]]
    for k, z in enumerate(floors):
        w.slab(mid - half, mid + half, z, z + 0.07, deep, "iron")
        for h in (0.5, 0.95):
            w.slab(mid - half, mid + half, z + h, z + h + 0.04, deep, "iron", back=deep - 0.04)
            for s in (mid - half, mid + half - 0.04):
                w.slab(s, s + 0.04, z + h, z + h + 0.04, deep, "iron")
        for i in range(10):
            s = mid - half + (2 * half - 0.03) * i / 9
            w.slab(s, s + 0.03, z, z + 0.95, deep, "iron", back=deep - 0.03)
        if k:  # the steep stair from the landing under this one
            low, way = floors[k - 1] + 0.07, 1 if k % 2 else -1
            s0, s1 = mid - way * 1.1, mid + way * 0.75
            for o in (0.45, 0.85):
                line = [w.at(s0, low, o), w.at(s1, z, o), w.at(s1, z + 0.18, o),
                        w.at(s0, low + 0.18, o)]  # fmt: skip
                m.poly(line, w.mats["iron"])
                m.poly(line[::-1], w.mats["iron"])
            for i in range(1, 9):
                s, t = s0 + (s1 - s0) * i / 9, low + (z - low) * i / 9 + 0.08
                w.slab(s - 0.09, s + 0.09, t, t + 0.03, 0.85, "iron", back=0.45)


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    all_ = {b["id"]: b for b in p.d["buildings"]}
    for key in IDS:
        if key not in all_:
            continue
        known, b = table[key], all_[key] | {"look": looks.of(all_[key], table[key])}
        ground = Polygon(b["body"][0][0]).buffer(0)
        near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
                for k, q in all_.items() if k != key]  # fmt: skip
        near = [q for q in near if q[0].distance(ground) < 2]
        if key == STABLE:
            stable(m, b, known, p, near, road)
        else:
            kit.block(m, p, b, known, b["look"], near, road, 2)
            with m.inferred(lambda mat: True):
                escape(m, b, known, p, road)
