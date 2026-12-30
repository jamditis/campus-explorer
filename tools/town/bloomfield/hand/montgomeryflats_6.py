"""Two apartment houses with an iron fire escape, which a look cannot say: the one of tan brick
beside the fire headquarters, on its west wall (seen at the left edge of the photograph that its
look names), and the one of brown brick on Glenwood Avenue, on its front, with the board for posters
on its side wall (street photographs of 2018 that its look names; the board is left plain). The rest
is their looks (1_-4.json, -1_-4.json). UNVERIFIED: how far from the corner the fire escapes
hang."""

from pathlib import Path

import build as kit
import fronts
import looks
from facade import Wall
from shapely.geometry import Polygon

FLATS, GLENWOOD = "1202455762", "1238387574"
IDS = (FLATS, GLENWOOD)
SPOTS = {FLATS: ("right", 4.0), GLENWOOD: ("front", 5.2)}  # wall, metres from its left end
HALF, DEEP = 2.3, 1.1  # half as wide; how far out


def escape(m, b, known, p, road):
    """A landing under the windows of each upper floor, rails, and a steep stair between two."""
    ring = list(Polygon(b["body"][0][0]).exterior.coords)
    body = fronts.Block(m, ring, b["low"], b["body"][0][1], known, b["look"]["mats"],
                        kit.heading(b, known, road))  # fmt: skip
    side, middle = SPOTS[b["id"]]
    walls = [w for w in body.walls if w[4] - w[3] > 6]
    wall = min((w for w in walls if w[2] == side), key=lambda w: w[3])
    w = Wall(m, *wall[:2], {"iron": looks.paint("#4a3029", "metal")})
    a, b_ = middle - HALF, middle + HALF
    if b["id"] == GLENWOOD:
        board(m, min((q for q in walls if q[2] == "right"), key=lambda q: q[3]), b["low"])
    first = [b["low"] + 2.3] if b["id"] == FLATS else []
    floors = [*first, *(b["low"] + z + 0.45 for z in known["levels"][1:])]
    for k, z in enumerate(floors):
        w.slab(a, b_, z, z + 0.07, DEEP, "iron")
        for h in (0.5, 0.95):
            w.slab(a, b_, z + h, z + h + 0.04, DEEP, "iron", back=DEEP - 0.04)
            for s in (a, b_ - 0.04):
                w.slab(s, s + 0.04, z + h, z + h + 0.04, DEEP, "iron")
        for i in range(12):
            s = a + (2 * HALF - 0.03) * i / 11
            w.slab(s, s + 0.03, z, z + 0.95, DEEP, "iron", back=DEEP - 0.03)
        if k:
            low = floors[k - 1] + 0.07
            s0, s1 = b_ - 0.3, a + 0.9
            for o in (0.5, 0.95):
                line = [w.at(s0, low, o), w.at(s1, z, o), w.at(s1, z + 0.18, o),
                        w.at(s0, low + 0.18, o)]  # fmt: skip
                m.poly(line, w.mats["iron"])
                m.poly(line[::-1], w.mats["iron"])
            for i in range(1, 10):
                s, t = s0 + (s1 - s0) * i / 10, low + (z - low) * i / 10 + 0.08
                w.slab(s - 0.1, s + 0.1, t, t + 0.03, 0.95, "iron", back=0.5)


def board(m, wall, low):
    """The frame for posters on the side wall, over the roof of the diner."""
    mats = {"edge": looks.paint("#d9d2bd", "metal"), "face": looks.paint("#6f6350", "metal")}
    w = Wall(m, *wall[:2], mats)
    w.slab(0.3, 6.1, low + 4.3, low + 7.1, 0.25, "edge")
    w.flat(0.5, 5.9, low + 4.5, low + 6.9, "face", 0.26)


def build(m, p):
    all_ = {b["id"]: b for b in p.d["buildings"]}
    for i in IDS:
        if i in all_:
            one(m, p, all_, i)


def one(m, p, all_, i):
    known, road = looks.table(Path(__file__).parents[1])[i], p.shape("road")
    b = all_[i] | {"look": looks.of(all_[i], known)}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != i]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, road, 2)
    with m.inferred():  # the place on the wall is a guess
        escape(m, b, known, p, road)
