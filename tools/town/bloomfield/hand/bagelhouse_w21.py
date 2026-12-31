"""Two shops: the small one of red-brown brick before a stucco house, with its stepped parapet and
a pattern of diamonds (seen in the street, October 2026); and the two-storey shop of brown brick
on Bloomfield Avenue: the kit's house as its look says it (looks/-2_-1.json), with what the kit
has not. Street photographs of August 2018 and the street seen by eye in October 2026: the stepped
parapet with a raised middle and its small round ornament, the thin stone band under it, the dark
red tiled pent roof over the whole ground floor, and the blue and red sign over its left part,
here with a neutral word. On the bow-shaped rear roof five grey air units near its right edge
(seen from above in Google Earth, by eye, December 2026).
UNVERIFIED: the steps' widths and heights, the sign's size, the units' size."""

import math
from pathlib import Path

import build as kit
import fronts
import houses
import letters
import looks
from facade import Wall
from shapely.geometry import Point

ID, SMALL = IDS = ("1238417708", "1238417710")
STEPS = [(0, 0.3, 0.35), (0.3, 0.38, 0.55), (0.38, 0.44, 0.8), (0.44, 0.56, 1.05),
         (0.56, 0.62, 0.8), (0.62, 0.7, 0.55), (0.7, 1, 0.35)]  # fmt: skip


class Dark(houses.House):
    """A house whose flat roofs are black."""

    def roof(self, p):
        mats = self.mats
        if p.kind == "flat":
            self.mats = mats | {"roof": looks.paint("#343536")}
        super().roof(p)
        self.mats = mats


def build(m, p):
    all_ = {b["id"]: b for b in p.d["buildings"]}
    if ID in all_:
        large(m, p, all_[ID])
    if SMALL in all_:
        small(m, p, all_[SMALL])


def small(m, p, b):
    """The low shop before a stucco house: a stepped parapet and a diamond of light bricks."""
    road, look = p.shape("road"), looks.table(Path(__file__).parents[1])[SMALL]
    row = looks.shaped({k: v for k, v in b.items() if k != "dormers"}, look, 1900)
    home = Dark(m, row, looks.home_mats(row, look), p.z,
                lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, look).__contains__):
        home.build(p.own.detail(kit.Polygon(b["body"][0][0])))
    part = max(home.solids, key=lambda q: q.x1)
    mats = {"wall": looks.material("brick", "#74483a"), "stone": looks.paint("#b9ab97")}
    w = Wall(m, *(home.xy(*q) for q in part.side(home.head)), mats)
    top = home.low + part.low
    with m.inferred():  # how wide and high the steps are
        for a, c, high in ((0, 0.2, 0.3), (0.2, 0.35, 0.55), (0.35, 0.65, 0.85),
                           (0.65, 0.8, 0.55), (0.8, 1, 0.3)):  # fmt: skip
            w.slab(a * w.len, c * w.len, top - 0.02, top + high, 0.02, "wall", back=-0.3)
            w.slab(a * w.len, c * w.len, top + high, top + high + 0.07, 0.05, "stone", back=-0.34)
        for at in (0.25, 0.5, 0.75):
            s, z = at * w.len, top - 0.25
            for r, mat, out in ((0.38, "stone", 0.03), (0.28, "wall", 0.04)):
                m.poly([w.at(s, z - r, out), w.at(s + r, z, out), w.at(s, z + r, out),
                        w.at(s - r, z, out)], mats[mat])  # fmt: skip


def large(m, p, b):
    road = p.shape("road")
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
    with m.inferred():
        for k in range(5):  # on the rear roof
            at, z = home.xy(2.5 + 2.9 * k, 18.6), home.low + 5.1
            m.box(at, home.u, (0.6, 0.45), z, z + 1.9, looks.paint("#a4a8aa", "metal"))
