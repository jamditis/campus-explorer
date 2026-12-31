"""Eight houses between Monroe Place, Spruce Street and Beach Street: the kit's houses from their
looks (looks/2_0.json), with what was seen in the street (October 2026 and views of 2025) and a look
cannot say: clipped and big round bushes (BUSHES), a blue spruce and the two brown glass doors side
by side in a closed porch (SPRUCE), a chimney of white stone (STONE), a row of cone evergreens and
white lattice under the small porch (CONES, s438_152). The tree of the plan at RED, before
1289161171, is made the red maple of the street note. UNVERIFIED: the sizes and the exact places of
the bushes, the spruce and the two doors; the number, size and places of the cones (the aerial of
2020 shows only a line of green there)."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point

SPRUCE, STONE, ARCH = "1289161139", "1289161138", "1289161175"
BUSHES = {  # in the plan: east, north, radius, height
    "1289161142": [(384.0, 14.9, 1.7, 2.6), (389.2, 14.0, 1.2, 2.0), (395.5, 14.6, 1.6, 2.4)],
    "1289161144": [(344.4, 18.6, 0.65, 1.1), (346.6, 18.4, 0.65, 1.1), (348.8, 18.2, 0.65, 1.1)],
    "1289161174": [(380.4, 126.2, 1.8, 2.5), (389.6, 125.6, 1.6, 2.3)],
    "1289161175": [(396.0, 125.0, 1.1, 1.7), (403.4, 124.4, 1.2, 1.8)],
    "1289161141": [(401.2, 38.8, 1.9, 2.4), (398.2, 41.8, 0.9, 1.5)],
}
CONES = "s438_152"
ROW = [
    (433.5, 146.4),
    (436.0, 145.6),
    (438.5, 144.8),
    (441.0, 144.0),
    (443.5, 143.2),
    (446.0, 142.4),
]
IDS = {SPRUCE, STONE, CONES, *BUSHES}
RED = (350.3, 126.5)
GREEN = looks.paint("#3f5a3c")
WHITE = ("fieldstone", "#ffffff")


def twin_doors(h):
    """Two leaves with a tall glass each, over the one that the kit sets in the closed porch."""
    porch = h.closed[0]
    t, s, sign = h.groups[0][0], h.head, h.sign(h.head)
    face = {"s": porch.y0, "n": porch.y1, "w": porch.x0, "e": porch.x1}[s]
    face -= 0.25 * sum(fore.OUT[s])
    ends = [(sign * q, face) if s in "sn" else (face, sign * q) for q in (t - 1.1, t + 1.1)]
    w, z = Wall(h.m, *(h.xy(*q) for q in ends), h.mats), h.low + h.base
    w.flat(0.1, 2.1, z, z + 2.2, "trim", 0.05)
    for a in (0.19, 1.13):
        w.flat(a, a + 0.88, z + 0.02, z + 2.1, "door", 0.06)
        w.flat(a + 0.14, a + 0.74, z + 0.35, z + 1.95, "glass", 0.07)


def columns(h):
    """Two round white columns under the outer corners of the arched hood."""
    a, b = h.doorway[:2]
    way = (b[0] - a[0], b[1] - a[1])
    long = math.hypot(*way) or 1.0
    n = (way[0] / long, way[1] / long)
    for side in (-0.82, 0.82):
        x, y = a[0] + n[0] * 1.05 - n[1] * side, a[1] + n[1] * 1.05 + n[0] * side
        ring = [(x + 0.09 * math.cos(math.pi * k / 4), y + 0.09 * math.sin(math.pi * k / 4))
                for k in range(8)]  # fmt: skip
        h.m.prism(ring, h.ground(x, y) - 0.05, h.low + h.base + 2.4, h.mats["trim"])


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    for t in p.d["trees"] if "RedMaple" in p.d["kinds"] else ():
        if math.dist(t[:2], RED) < 1.0:
            t[4] = p.d["kinds"].index("RedMaple")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        me, known = b["id"], table[b["id"]]
        b = looks.shaped(b, known)
        mats = looks.home_mats(b, known)
        if me == STONE:
            mats["chimney"] = looks.material(*WHITE)
        h = houses.House(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            for x, y, r, high in BUSHES.get(me, []):
                garden.bush(m, (x, y), p.z(x, y) - 0.05, r, high)
            if me == CONES:
                from hand_stateyards_s import front, lattice

                w, _ = front(h)
                porch = known["porches"][0]
                a, b = (w.len * porch["at"] + k * porch["wide"] / 2 for k in (-1, 1))
                lattice(h, Wall(m, w.at(a, 0, 0)[:2], w.at(b, 0, 0)[:2], w.mats), porch["deep"])
                for q in ROW:
                    garden.cypress(m, q, p.z(*q) - 0.05, 0.7, 4.0, GREEN)
            if me == ARCH and h.doorway:
                columns(h)
            if me == SPRUCE:
                twin_doors(h)
                at = (402.3, 72.3)
                garden.conifer(p, at, 6.5, 1.7)
        if h.doorway:
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
