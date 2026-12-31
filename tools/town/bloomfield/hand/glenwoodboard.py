"""Three buildings on Glenwood Avenue that the kit builds from their looks (-1_-4.json), each with
what a look cannot say: the board for posters on the side wall of the brown brick apartment house
(street photographs of 2018 that its look names; the board is left plain) and the two metal flues
up its rear part; the ivy on the bare side wall of the cream house; the round black sign, the bench
and the green sign pole of the corner diner (seen in the street in October 2026). UNVERIFIED: all
sizes, how far the ivy goes, the exact places of flues, pole and bench."""

import math
import random
from pathlib import Path

import build as kit
import fronts
import houses
import looks
from facade import Wall
from shapely.geometry import Point, Polygon

FLATS, CREAM, DINER = IDS = ("1238387574", "1238387575", "1238387565")


def flats(m, p, b, known, all_):
    road = p.shape("road")
    b = b | {"look": looks.of(b, known)}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != FLATS]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, road, 2)
    ring = list(Polygon(b["body"][0][0]).exterior.coords)
    body = fronts.Block(m, ring, b["low"], b["body"][0][1], known, b["look"]["mats"],
                        kit.heading(b, known, road))  # fmt: skip
    side = [w for w in body.walls if w[2] == "right"]
    wall, low = min((w for w in side if w[4] - w[3] > 6), key=lambda w: w[3]), b["low"]
    mats = {"edge": looks.paint("#d9d2bd", "metal"), "face": looks.paint("#6f6350", "metal")}
    w = Wall(m, *wall[:2], mats)
    w.slab(0.3, 6.1, low + 4.3, low + 7.1, 0.25, "edge")
    w.flat(0.5, 5.9, low + 4.5, low + 6.9, "face", 0.26)
    with m.inferred():
        long = [w for w in side if w[4] - w[3] > 5]
        w = Wall(m, *max(long, key=lambda w: w[4])[:2], mats)
        for s in (w.len - 1.0, w.len - 1.7):  # bright flues from the kitchens to over the roof
            c = w.at(s, 0, 0.19)[:2]
            m.box(c, w.u, (0.2, 0.2), low - 0.3, b["body"][0][1] + 1.0,
                  looks.paint("#b9bcbd", "metal"), bottom=True)  # fmt: skip


def house(m, p, b, known):
    road = p.shape("road")
    h = houses.House(m, b, looks.home_mats(b, known), p.z,
                     lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0]).buffer(0)))
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts
    return h


def wall_of(h, name, part=0):
    a, b = h.parts[part].side(h.side_named(name))
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats)


def ivy(h):
    """Leaves over the side wall above the roof of the shop beside it, clear of its windows."""
    w, draw = wall_of(h, "left"), random.Random(575)
    greens = [looks.paint(c, "grass") for c in ("#68854a", "#5a7540", "#7a9656")]
    foot, top, step = h.low + 3.4, h.low + h.parts[0].low - 0.5, 0.26
    wave = [draw.uniform(0.5, 1.0) for _ in range(int(w.len / 1.6) + 2)]
    lo, hi = h.extent[h.side_named("left")]
    t0 = h.line(h.parts[0], h.side_named("left"))[0]
    pane = lo + (hi - lo) * 0.4 - t0  # the windows near the back, one over the other
    for i in range(int((w.len - 0.4) / step)):
        t = 0.2 + i * step
        k = int(t / 1.6)
        reach = (top - foot) * (wave[k] + (wave[k + 1] - wave[k]) * (t / 1.6 - k))
        for j in range(int(reach / step)):
            s, z = t + draw.uniform(-0.12, 0.12), foot + j * step + draw.uniform(-0.12, 0.12)
            if abs(s - pane) < 0.95 or draw.random() < 0.05:
                continue
            turn, r = draw.uniform(0, 1.6), draw.uniform(0.24, 0.34)
            ring = [(s + r * math.cos(turn + math.pi * n / 2),
                     z + r * math.sin(turn + math.pi * n / 2)) for n in range(4)]  # fmt: skip
            out = draw.uniform(0.05, 0.12)
            ring = [(min(max(u, 0.0), w.len), v) for u, v in ring]
            h.m.poly([w.at(u, v, out) for u, v in ring], draw.choice(greens))


def diner(h):
    m, p = h.m, h.ground
    w = wall_of(h, "front", 1)  # the small gable over the door
    black, green = looks.paint("#1b1c1d", "metal"), looks.paint("#2f5a3f", "metal")
    turn = [math.tau * k / 18 for k in range(18)]
    s, z = w.len / 2, h.low + h.parts[1].low + 0.4
    m.poly([w.at(s + 0.3 * math.cos(t), z + 0.3 * math.sin(t), 0.08) for t in turn], black)
    w = wall_of(h, "front")
    c = w.at(w.len + 0.5, 0, 0.5)[:2]
    foot = p(*c)
    m.box(c, w.u, (0.1, 0.1), foot - 0.3, foot + 5.6, green)
    m.box(c, w.u, (0.9, 0.14), foot + 5.0, foot + 6.3, green, bottom=True)
    w, wood = wall_of(h, "left"), looks.paint("#5b4636")
    c = w.at(w.len * 0.5, 0, 0.55)[:2]
    foot = p(*c)
    m.box(c, w.u, (2.6, 0.2), foot + 0.42, foot + 0.48, wood, bottom=True)
    for t in (-2.3, 0.0, 2.3):
        q = w.at(w.len * 0.5 + t, 0, 0.55)[:2]
        m.box(q, w.u, (0.04, 0.17), p(*q) - 0.1, foot + 0.43, black)


def build(m, p):
    all_, table = {b["id"]: b for b in p.d["buildings"]}, looks.table(Path(__file__).parents[1])
    if FLATS in all_:
        flats(m, p, all_[FLATS], table[FLATS], all_)
    for name, more in ((CREAM, ivy), (DINER, diner)):
        if name in all_:
            b = looks.shaped(all_[name], table[name], table[name].get("year"))
            h = house(m, p, b, table[name])
            with m.inferred():
                more(h)
