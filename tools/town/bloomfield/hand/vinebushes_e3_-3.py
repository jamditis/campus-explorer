"""One house by the dead end of Vine Street: the kit's house from its look (looks/3_-3.json), with
the clipped round bushes seen before its front in the street (view of 2018), which a look cannot
say. UNVERIFIED: their number, sizes and exact places."""

from pathlib import Path

import garden
import houses
import looks
from facade import Wall
from shapely.geometry import Point

ID = "1202455480"
ROUND = [(k, 0.85, 0.42, 0.8) for k in (0.08, 0.24, 0.4, 0.56)]  # share, metres out, radius, height


def build(m, p):
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    b = looks.shaped(next(b for b in p.d["buildings"] if b["id"] == ID), known)
    h = houses.House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Point(b["at"])))
    with m.inferred():
        a, c = h.main.side(h.side_named("front"))
        w = Wall(h.m, h.xy(*a), h.xy(*c), h.mats)
        for at, out, r, high in ROUND:
            q = w.at(w.len * at, 0, out)[:2]
            garden.bush(m, q, p.z(*q) - 0.05, r, high)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
