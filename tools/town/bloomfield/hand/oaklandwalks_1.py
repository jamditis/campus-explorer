"""Four houses of Fremont Street and Oakland Avenue: the kit's houses from their looks
(looks/1_-2.json), with what stands before them and a look cannot say: clipped cones (CONES), a red
brick walk and two red chairs (CHAIRS), dark red shutters at its upper windows, which are dormers
(SHUTTERS); a closed porch has none. Two of the scan's trees get their kind: the huge pine east of
SHUTTERS (PINE) and the big maple before CHAIRS (MAPLE). Seen in the street, October 2026.
UNVERIFIED: the sizes, how many cones, where the chairs stand, which windows have the shutters,
which of the scan's trees are the pine and the maple, and the kind of either."""

import math
from pathlib import Path

import garden
import houses
import looks
from facade import Wall
from shapely.geometry import Point

CHAIRS, SHUTTERS = "1288467565", "1289132275"
CONES = {  # shares of the front; metres before the wall, radius, height
    "1288467579": ((0.05, 0.14, 0.23, 0.32, 0.4, 0.56, 0.64, 0.73, 0.82, 0.91), 1.3, 0.5, 1.7),
    "1288467578": ((0.32, 0.5, 0.68, 0.86), 3.5, 0.45, 1.6),
}
IDS = {CHAIRS, SHUTTERS, *CONES}
PINE, MAPLE = (233.8, -312.2), (297.0, -266.0)
RED = looks.paint("#a8332f")


def shutters(h, d, windows):
    """Two beside the windows of a dormer, whose windows are the kit's (houses.dormer)."""
    x0, x1, y0, y1, s, top = d
    p = next(q for q in h.parts if q.x0 <= (x0 + x1) / 2 <= q.x1 and q.y0 <= (y0 + y1) / 2 <= q.y1)
    front = houses.Part([x0, x1, y0, y1, "flat", 0.0, 0.0])
    front.over = dict.fromkeys("senw", 0.0)
    a, b = front.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    each = min(0.9, (w.len - 0.4) / windows - 0.2)
    half = (windows * each + (windows - 1) * 0.25) / 2 + 0.1
    head = h.low + top - 0.47
    foot = max(h.low + min(p.z(*a), p.z(*b)) + 0.2, head - 1.3)
    for e in (w.len / 2 - half - 0.38, w.len / 2 + half):
        w.slab(e, e + 0.38, foot, head, 0.05, "shutter")


def chair(m, w, p, s, out):
    """A garden chair that looks at the street: four legs, a seat, a back, two arms."""
    c = w.at(s, 0, out)[:2]
    z, along = p.z(*c), (w.at(1, 0)[0] - w.at(0, 0)[0], w.at(1, 0)[1] - w.at(0, 0)[1])
    for ds, do, half, deep, z0, z1 in (
        (0, 0, 0.27, 0.26, 0.36, 0.42), (0, -0.26, 0.27, 0.03, 0.42, 0.95),
        (-0.3, 0, 0.04, 0.28, 0.6, 0.65), (0.3, 0, 0.04, 0.28, 0.6, 0.65),
        (-0.3, 0.24, 0.03, 0.03, -0.1, 0.6), (0.3, 0.24, 0.03, 0.03, -0.1, 0.6),
        (-0.3, -0.24, 0.03, 0.03, -0.1, 0.6), (0.3, -0.24, 0.03, 0.03, -0.1, 0.6),
    ):  # fmt: skip
        m.box(w.at(s + ds, 0, out + do)[:2], along, (half, deep), z + z0, z + z1, RED, bottom=True)


def build(m, p):
    from hand_brickwalks_2 import walk
    from hand_frontyards_s import Yard
    from hand_stateyards_s import front

    for at, kind in ((PINE, "WhitePine"), (MAPLE, "RedMaple")):
        for t in p.d["trees"] if kind in p.d["kinds"] else ():
            if math.dist(t[:2], at) < 1.0:
                t[4] = p.d["kinds"].index(kind)
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        me, known = b["id"], table[b["id"]]
        b = looks.shaped(b, known)
        h = Yard(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        if h.doorway:
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
        w, _ = front(h)
        with m.inferred():
            if me == SHUTTERS:
                for d in known["dormers"]:
                    if d["side"] == "front":
                        shutters(h, h.dormer_row(d), d["windows"])
                continue
            if me == CHAIRS:
                walk(m, p, h, 1.2)
                for at in (0.45, 0.6):
                    chair(m, w, p, w.len * at, 0.9)
                continue
            places, out, r, high = CONES[me]
            for at in places:
                c = w.at(w.len * at, 0, out)[:2]
                garden.cypress(m, c, p.z(*c) - 0.05, r, high, garden.HEDGE)
