"""The low workshop on Farrand Street: the kit's house as its look says it (looks/-2_-1.json), its
flat front roofs white and the shallow roof behind them dark, as on the aerial of 2020; the kit has
one colour for all roofs of a house. Its black walls and the long pent roof on brown posts are the
look's, and it has a white downpipe
(seen in the street, view of 2018). UNVERIFIED: where the pipe is."""

from pathlib import Path

import build as kit
import houses
import looks
from facade import Wall
from shapely.geometry import Point

ID = "s-300_-48"


class Two(houses.House):
    def roof(self, p):
        mats = self.mats
        if p.kind == "flat":
            self.mats = mats | {"roof": looks.paint("#dedfdb")}
        super().roof(p)
        self.mats = mats


def build(m, p):
    b, road = next(q for q in p.d["buildings"] if q["id"] == ID), p.shape("road")
    look = looks.table(Path(__file__).parents[1])[ID]
    row = looks.shaped({k: v for k, v in b.items() if k != "dormers"}, look, 1920)
    home = Two(m, row, looks.home_mats(row, look), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(row, look).__contains__):
        home.build(p.own.detail(kit.Polygon(b["body"][0][0])))
    s, part = home.head, max(home.solids, key=lambda q: q.x1 - q.x0)
    w = Wall(m, *(home.xy(*q) for q in part.side(s)), {"pipe": looks.paint("#eef0ee", "metal")})
    at = w.len * 0.41
    foot = p.z(*w.at(at, 0, 0.15)[:2])
    with m.inferred():
        w.slab(at - 0.05, at + 0.05, foot, home.low + 3.0, 0.12, "pipe")
