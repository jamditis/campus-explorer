"""Two neighbours on Bloomfield Avenue, each the kit's as its look says it (looks/-2_-1.json) with
what a look cannot say. The white house with two gables: its red-brown brick steps with a thin dark
railing on both sides and the low hedge from them to its right end (street photographs of 2018).
The brick hall beside it: the high white panels over its walls, standing out all round but at the
back, and the glass that goes on round the corner (seen in the street, October 2026), and the dark
red words on its back wall, over the band and the large window (photograph of 3 October 2024, which
shows only the end of the words).
UNVERIFIED: how many steps, the hedge's height and distance, the first letters of the words, how
far the white panels stand out."""

import math
from pathlib import Path

import build as kit
import fronts
import houses
import letters
import looks
import porches
from facade import Wall
from shapely.geometry import Point, Polygon

HOUSE, HALL = "1238417714", "1238417713"
IDS = (HOUSE, HALL)


def build(m, p):
    all_, known = {b["id"]: b for b in p.d["buildings"]}, looks.table(Path(__file__).parents[1])
    if HOUSE in all_:
        house(m, p, all_[HOUSE], known[HOUSE])
    if HALL in all_:
        hall(m, p, all_, known[HALL])


def house(m, p, b, look):
    road = p.shape("road")
    row = looks.shaped({k: v for k, v in b.items() if k != "dormers"}, look, 1880)
    mats = looks.home_mats(row, look) | {"floor": looks.material("brick", "#8a4b3c")}
    home = houses.House(m, row, mats, p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(row, look).__contains__):
        home.build(2)
    s, green = home.head, ("grass", "hedge_4d6b3c", "#4d6b3c")
    porch = next(q for q in home.parts if q not in home.solids)
    t, half = home.groups[0]
    railing(m, home, porch, s, t, half - 0.1)
    lo, hi = home.extent[s]
    a, n = t + half + 0.4, 8
    way = 1 if s in "ne" else -1
    for k in range(n):
        c = a + (hi - a) * (k + 0.5) / n
        d = max(way * home.wall_line(home.owner(s, q, 1), s) for q in (c - 0.6, c, c + 0.6)) + 0.9
        x, y = home.sign(s) * c, way * d
        at = home.xy(*((x, y) if s in "sn" else (y, x)))
        m.box(at, home.u if s in "sn" else home.v, ((hi - a) / n / 2, 0.5), p.z(*at) - 0.2,
              p.z(*at) + 0.95 + 0.08 * (k % 3), green)  # fmt: skip


def railing(m, home, porch, s, t, half):
    """Along both ends of the steps that porches.steps lays before the porch."""
    away, iron = porches.OUT[s], looks.paint("#26282a", "metal")
    edge = {"s": porch.y0, "n": porch.y1, "w": porch.x0, "e": porch.x1}[s]
    edge -= sum(away) * 0.25  # the posts stand in from the roof's edge, and so does the floor
    floor = home.low + home.base
    for side in (-1, 1):
        c = home.sign(s) * t + side * (half - 0.05)
        spot = lambda d, c=c: home.xy(  # noqa: E731
            *((c, edge + away[1] * d) if s in "sn" else (edge + away[0] * d, c)))  # fmt: skip
        drop = floor - home.ground(*spot(0.9))
        n = max(1, min(9, math.ceil(drop / 0.19) - 1))
        long = 0.28 * n
        z = lambda d, drop=drop, long=long: floor - drop * d / (long + 0.14)  # noqa: E731
        for a, b in ((0, long), (long, 0)):  # seen from both sides
            w = Wall(m, spot(a), spot(b), {"iron": iron})
            for h in (0.12, 0.86):
                m.poly([w.at(0, z(a) + h), w.at(w.len, z(b) + h), w.at(w.len, z(b) + h + 0.05),
                        w.at(0, z(a) + h + 0.05)], iron)  # fmt: skip
        for k in range(2 * n + 1):
            d = 0.14 * k
            thick = 0.022 if k in (0, 2 * n) else 0.009
            m.box(spot(d), home.u, (thick, thick), z(d) - (0.2 if thick > 0.01 else 0),
                  z(d) + 0.9, iron)  # fmt: skip


def hall(m, p, all_, known):
    b = all_[HALL] | {"look": looks.of(all_[HALL], known)}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != HALL]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, p.shape("road"), 2)
    ring = list(ground.exterior.coords)
    if not ground.exterior.is_ccw:
        ring = ring[::-1]
    block = fronts.Block(m, ring, b["low"], b["body"][0][1], known, {},
                         fronts.sides.compass(known["front"]))  # fmt: skip
    white, top = looks.paint("#eff0ee", "metal"), b["body"][0][1]
    for s, e, name, *_ in block.walls:
        if name != "back":
            w = Wall(m, s, e, {"white": white})
            w.slab(-0.34, w.len + 0.34, b["low"] + 3.05, top + 0.12, 0.35, "white", under=True,
                   back=-0.3)  # fmt: skip
        if name != "back" and w.len < 1.3:  # the short piece at the corner: glass goes round it
            w.mats |= {"glass": looks.paint("#22282c", "metal"), "post": looks.paint("#2b2e30")}
            w.flat(0, w.len, b["low"], b["low"] + 3.05, "post", 0.02)
            w.flat(0.06, w.len - 0.06, b["low"] + 0.35, b["low"] + 2.9, "glass", 0.03)
    lo, hi = block.extent["back"]
    at, _, more = known["windows"]["back"]["1"][1]
    t = lo + (hi - lo) * at
    wall = max((q for q in block.walls if q[2] == "back" and q[3] <= t <= q[4]), key=lambda q: q[5])
    w = Wall(m, wall[0], wall[1], {"red": looks.paint("#8e2a34")})
    words, tall = "Urgent Care", 0.36
    wide = letters.word(words, tall)[1]
    s = t - wall[3] + more["w"] * 0.25 - wide / 2  # they end over the window's third quarter
    letters.write(w, words, tall, s, b["low"] + 3.75, "red", 0.05)
