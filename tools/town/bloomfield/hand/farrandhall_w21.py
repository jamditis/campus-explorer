"""The low workshop on Farrand Street: the kit's house as its look says it (looks/-2_-1.json), its
flat front roofs white and the shallow roof behind them dark, as on the aerial of 2020; the kit
has one colour for all roofs of a house. Its black walls and the long pent roof on brown posts are
the look's, and it has a white downpipe (seen in the street, view of 2018). At its narrow north
end two white garages with a roof of their own, a row of small panes at the top of their doors
(seen in the street, October 2026). A chain-link fence with a double gate from its back corner to
the white building behind closes the yard between them (view of 2018).
UNVERIFIED: where the pipe is, how deep the garages are, the gate's place."""

import math
from pathlib import Path

import build as kit
import houses
import looks
from facade import Wall
from shapely.geometry import Point

ID = "s-300_-48"
CHAIN = [(-309.9, -60.2), (-311.6, -66.3), (-313.1, -72.0)]  # in the plan's metres


class Two(houses.House):
    def wall(self, p, s, *rest):
        old = self.mats
        if p.low < 3:  # the garages
            self.mats = old | {"wall": looks.material("siding", "#f1f1ed"),
                               "garage": looks.paint("#eeefec"),
                               "casing": looks.paint("#f4f4f0")}  # fmt: skip
        super().wall(p, s, *rest)
        self.mats = old

    def roof(self, p):
        mats = self.mats
        if p.kind == "flat":
            self.mats = mats | {"roof": looks.paint("#dedfdb")}
        elif p.low < 3:
            self.mats = mats | {"roof": looks.material("shingles", "#56504b")}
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
        panes(home)
        chain(m, p)


def panes(home):
    """The small panes at the top of the two garage doors."""
    q = min(home.solids, key=lambda k: k.low)
    s = home.side_named("back")
    w = Wall(home.m, *(home.xy(*e) for e in q.side(s)), {"glass": looks.paint("#3a4147")})
    lo, hi = home.extent[s]
    for at, _, more in home.look["windows"]["back"]["1"]:
        t = lo + (hi - lo) * at - home.line(q, s)[0]
        z = home.low + home.base + more["h"] - 0.45
        for k in range(4):
            c = t + more["w"] * ((k + 0.5) / 4 - 0.5)
            w.flat(c - 0.22, c + 0.22, z, z + 0.28, "glass", 0.01)


def chain(m, p):
    iron, high = looks.paint("#8f9496", "metal"), 2.0
    for a, b in zip(CHAIN, CHAIN[1:], strict=False):
        long = math.dist(a, b)
        u, n = ((b[0] - a[0]) / long, (b[1] - a[1]) / long), round(long / 0.5)
        for k in range(n + 1):
            c = (a[0] + u[0] * long * k / n, a[1] + u[1] * long * k / n)
            post = k % 5 == 0 or k == n
            half = (0.035, 0.035) if post else (0.008, 0.008)
            m.box(c, u, half, p.z(*c) - 0.2, p.z(*c) + high, iron)
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for h in (0.1, high / 2, high - 0.08):
            m.box(c, u, (long / 2, 0.02), p.z(*c) + h, p.z(*c) + h + 0.05, iron, bottom=True)
