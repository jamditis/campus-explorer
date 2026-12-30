"""Seven houses between Monroe Place, Spruce Street and Beach Street: the kit's houses from their
looks (looks/2_0.json), with what was seen in the street (October 2026 and views of 2025) and a look
cannot say: clipped and big round bushes (BUSHES), a blue spruce and the two brown glass doors side
by side in a closed porch (SPRUCE), a chimney of white stone (STONE). UNVERIFIED: the sizes and the
exact places of the bushes, the spruce and the two doors."""

from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point

SPRUCE, STONE = "1289161139", "1289161138"
BUSHES = {  # in the plan: east, north, radius, height
    "1289161142": [(384.0, 14.9, 1.7, 2.6), (389.2, 14.0, 1.2, 2.0), (395.5, 14.6, 1.6, 2.4)],
    "1289161144": [(344.4, 18.6, 0.65, 1.1), (346.6, 18.4, 0.65, 1.1), (348.8, 18.2, 0.65, 1.1)],
    "1289161174": [(380.4, 126.2, 1.8, 2.5), (389.6, 125.6, 1.6, 2.3)],
    "1289161175": [(396.0, 125.0, 1.1, 1.7), (403.4, 124.4, 1.2, 1.8)],
    "1289161141": [(401.2, 38.8, 1.9, 2.4), (398.2, 41.8, 0.9, 1.5)],
}
IDS = {SPRUCE, STONE, *BUSHES}
NEEDLES = ("grass", "spruce_6f9096", "#6f9096")
WHITE = ("fieldstone", "#d6d3ca")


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


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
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
            if me == SPRUCE:
                twin_doors(h)
                at = (402.3, 72.3)
                garden.cypress(m, at, p.z(*at) - 0.05, 1.7, 6.5, NEEDLES)
        if h.doorway:
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
