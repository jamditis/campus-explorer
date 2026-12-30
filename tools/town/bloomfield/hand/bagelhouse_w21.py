"""The two-storey shop of brown brick on Bloomfield Avenue: the kit's house as its look says it
(looks/-2_-1.json), with what the kit has not. Street photographs of August 2018 and the street
seen by eye in October 2026: the stepped parapet with a raised middle and its small round ornament,
the thin stone band under it, the dark red tiled pent roof over the whole ground floor, and the
blue and red sign over its left part, here with a neutral word.
UNVERIFIED: the steps' widths and heights, the sign's size."""

import math
from pathlib import Path

import build as kit
import fronts
import houses
import letters
import looks
from facade import Wall
from shapely.geometry import Point

ID = "1238417708"
STEPS = [(0, 0.1, 0.95), (0.1, 0.17, 0.75), (0.17, 0.24, 0.55), (0.24, 0.42, 0.4),
         (0.42, 0.58, 1.05), (0.58, 0.76, 0.4), (0.76, 0.83, 0.55), (0.83, 0.9, 0.75),
         (0.9, 1, 0.95)]  # fmt: skip


def build(m, p):
    b, road = next(q for q in p.d["buildings"] if q["id"] == ID), p.shape("road")
    look = looks.table(Path(__file__).parents[1])[ID]
    bare = {k: v for k, v in b.items() if k not in ("says", "usual", "given", "dormers")}
    row = looks.shaped(bare, look, 1927)
    home = houses.House(m, row, looks.home_mats(row, look), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, look).__contains__):
        home.build(p.own.detail(kit.Polygon(b["body"][0][0])))
    part = max(home.solids, key=lambda q: q.low)  # the two-storey body at the street
    mats = home.mats | {"sign": looks.paint("#2c4a86", "metal"), "ink": looks.paint("#f2f0ea"),
                        "red": looks.paint("#a8332e", "metal"),
                        "stone": looks.paint("#cfc5b0"),
                        "tile": looks.paint("#7a2f28")}  # fmt: skip
    w = Wall(m, *(home.xy(*q) for q in part.side(home.head)), mats)
    top = home.low + part.low
    for a, c, high in STEPS:
        a, c = a * w.len, c * w.len
        w.slab(a, c, top - 0.02, top + high, 0.02, "wall", back=-0.32)
        w.slab(a - 0.03, c + 0.03, top + high, top + high + 0.09, 0.07, "stone", back=-0.37)
    w.slab(0, w.len, top - 0.28, top - 0.14, 0.06, "stone")
    disc = [w.at(w.len / 2 + 0.24 * math.cos(k * math.pi / 8), top + 0.62
                 + 0.24 * math.sin(k * math.pi / 8), 0.06) for k in range(16)]  # fmt: skip
    m.poly(disc, mats["stone"])
    pent = home.low + 4.35
    fronts.cornice(w, {"kind": "tile", "high": 1.4, "deep": 0.95, "color": "#7a2f28"}, pent, 2)
    for s, way in ((-0.1, 1), (w.len + 0.1, -1)):  # its two ends
        end = [w.at(s, pent - 1.4, 0), w.at(s, pent - 1.4, 0.95), w.at(s, pent, 0)]
        m.poly(end[::way], mats["tile"])
    s = w.len * 0.2
    w.slab(s - 1.9, s + 1.9, pent - 0.75, pent + 0.05, 0.62, "sign", back=0.5)
    w.slab(s - 1.9, s + 1.9, pent - 0.75, pent - 0.63, 0.63, "red", back=0.5)
    letters.write(w, "BAGELS", 0.46, s, pent - 0.58, "ink", 0.64)
