"""Two shops of brown-tan brick on Ward Street and the low shop of the fuel station beside them:
each the kit's block as its look says it (looks/-2_-2.json), with what a look cannot say. Seen in
the street, October 2026: the stone lozenge and squares in the stepped parapets, the stair tower
set back at the right end of the taller shop, its brick chimney, the advertising board on its
frame, the slanted bands of ribbed siding over the station shop's glass with stripes on its sign.
Seen from above in Google Earth, by eye, December 2026, and on the 2020 aerial: the
machines on the roofs.
UNVERIFIED: the size of the lift box and of the chimney, how far the tower lies back, how the
board's frame is made, how steep the slanted bands are. The signs say what the house
is, not its name."""

import math
from pathlib import Path

import build as kit
import fronts
import letters
import looks
from facade import Wall
from shapely.geometry import Polygon

TALL, LOW, STATION = "1238417706", "1238417703", "1238417704"
IDS = {TALL, LOW, STATION}
STONE = looks.paint("#e4dfd2")
UNIT = looks.paint("#a4a8a8", "metal")
IRON = looks.paint("#44474a", "metal")
BACK = 0.9  # how far the stair tower stands behind the front
TOWER_HIGH = 8.2
NAME = (("LITTLE PREP", 1), ("ACADEMY", 0))  # of 1238417703, read in the street, October 2026


def build(m, p):
    all_ = {b["id"]: b for b in p.d["buildings"]}
    known = looks.table(Path(__file__).parents[1])
    for key, draw in ((TALL, tall), (LOW, low), (STATION, station)):
        if key in all_:
            draw(m, p, all_, all_[key], known[key])


def oriented(ring):
    ring = [tuple(q) for q in ring]
    ring = ring[:-1] if ring[0] == ring[-1] else ring
    return ring if Polygon(ring).exterior.is_ccw else ring[::-1]


def block(m, p, all_, b, known, ring, top, more=()):
    """The kit's block on `ring`; returns its walls as the look's sides have them."""
    b = b | {"body": [[ring, b["low"] + top]]}
    b["look"] = looks.of(b, known)
    ground = Polygon(ring)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != b["id"]]  # fmt: skip
    near = [q for q in [*near, *more] if q[0].distance(ground) < 2]
    road = p.shape("road")
    kit.block(m, p, b, known, b["look"], near, road, 2)
    front = kit.heading(b, known, road)
    return fronts.Block(m, [*ring, ring[0]], b["low"], b["low"] + top, known, {}, front)


def side(m, block_, name, mats):
    """The longest wall of a side."""
    a, c, *_ = max((q for q in block_.walls if q[2] == name), key=lambda q: q[4] - q[3])
    return Wall(m, a, c, mats)


def lozenge(w, at, z, half=0.24, tall_=0.3):
    s, line = w.len * at, ((0, -1), (1, 0), (0, 1), (-1, 0))
    w.m.poly([w.at(s + half * a, z + tall_ * c, 0.04) for a, c in line], w.mats["stone"])


def stones(w, z, apart):
    """A lozenge in the middle of the parapet and a small square at each side of it."""
    lozenge(w, 0.5, z)
    for s in (w.len / 2 - apart, w.len / 2 + apart):
        w.flat(s - 0.13, s + 0.13, z - 0.13, z + 0.13, "stone", 0.04)


def machines(m, spots, roof, u):
    for x, y in spots:
        m.box((x, y), u, (0.75, 0.55), roof - 0.05, roof + 1.0, UNIT)


def tall(m, p, all_, b, known):
    """The two-storey shop. The strip at its right end, 7 m deep, is the stair tower."""
    a, e = (-188.16, -198.55), (-175.14, -191.41)  # the ends of the front
    inner, outer = (-180.66, -185.54), (-179.03, -184.76)  # the tower's back
    d = math.dist(a, e)
    u = ((e[0] - a[0]) / d, (e[1] - a[1]) / d)
    n = (-u[1], u[0])
    s = (inner[0] - a[0]) * u[0] + (inner[1] - a[1]) * u[1]
    foot = (a[0] + u[0] * s, a[1] + u[1] * s)  # where the brick front ends
    main = [foot if tuple(q) == e else tuple(q) for q in b["body"][0][0] if tuple(q) != outer]
    main = oriented(main)
    back = lambda q: (q[0] + n[0] * BACK, q[1] + n[1] * BACK)  # noqa: E731
    tower = oriented([back(foot), back(e), outer, inner])
    high, z = known["top"], b["low"]
    body = block(m, p, all_, b, known, main, high, [(Polygon(tower), z + TOWER_HIGH)])
    w = side(m, body, "front", {"stone": STONE})
    stones(w, z + high + 0.55, 1.5)
    w.mats |= {"black": looks.paint("#1f2023"), "white": looks.paint("#f1efe9"),
               "mark": looks.paint("#d8752c")}  # fmt: skip
    mid = w.len / 2
    w.slab(mid - 3.7, mid + 3.7, z + 3.02, z + 3.78, 0.14, "black")
    letters.write(w, "EMPIRE BEAUTY SCHOOL", 0.31, mid + 0.42, z + 3.245, "white", 0.16)
    disc = [(0.27 * math.cos(k * math.pi / 8), 0.27 * math.sin(k * math.pi / 8)) for k in range(16)]
    m.poly([w.at(mid - 3.2 + x, z + 3.4 + y, 0.16) for x, y in disc], w.mats["mark"])
    w.slab(w.len * 0.015, w.len * 0.135, z - 0.6, z, 0.32, "stone")  # the step of the left door

    cream = known["walls"]["right"]
    look = {
        "front": round(math.degrees(math.atan2(-n[0], -n[1])), 1), "floors": 2,
        "levels": [0, 3.75], "wall": cream, "trim": "#ddd6c2", "heads": "none", "parapet": 0.5,
        "roof": known["roof"], "frame": "#8b8f91", "panes": [1, 1, 1, 1],
        "cornices": [{"kind": "cap", "color": "#ddd6c2", "sides": ["front", "right", "back"]}],
        "awnings": [{"from": 0, "to": 1, "z": 3.35, "kind": "slope", "color": "#6b1f2a",
                     "high": 0.75, "deep": 1.3}],
        "windows": {"front": {"1": [[0.5, "french", {"w": 1.5, "h": 2.2, "mat": "frame"}]],
                              "2": [[0.5, "picture", {"w": 1.25, "h": 2.7, "sill": 0.5}]]},
                    "right": [], "back": [], "left": []},
    }  # fmt: skip
    body = block(m, p, all_, b, look, tower, TOWER_HIGH, [(Polygon(main), z + high)])
    w = side(m, body, "front", {"frame": looks.paint("#8b8f91", "metal")})
    for k in (1, 2):  # nine panes
        x, y = w.len / 2 - 0.625 + 1.25 * k / 3, z + 4.25 + 2.7 * k / 3
        w.flat(x - 0.03, x + 0.03, z + 4.25, z + 6.95, "frame", -0.12)
        w.flat(w.len / 2 - 0.625, w.len / 2 + 0.625, y - 0.03, y + 0.03, "frame", -0.12)
    court = [foot, e, back(e), back(foot)]  # the ground before the set-back door
    m.poly([(*q, p.z(*q) + 0.02) for q in court], looks.paint("#b9b4a8"))

    roof = z + high - known.get("parapet", 0.6)
    machines(m, [(-186.8, -193.0)], roof, u)
    rear, turn = (-200.68, -173.56), (-191.44, -190.02)
    long = math.dist(rear, turn)
    v = ((turn[0] - rear[0]) / long, (turn[1] - rear[1]) / long)
    into = (-v[1], v[0])
    at = lambda t, k: (  # noqa: E731
        rear[0] + v[0] * t + into[0] * k, rear[1] + v[1] * t + into[1] * k)  # fmt: skip
    m.box(
        at(0.8, 0.65), v, (0.45, 0.35), roof - 0.1, roof + 2.0, looks.material("brick", "#74493c")
    )
    m.box(at(0.8, 0.65), v, (0.5, 0.4), roof + 2.0, roof + 2.12, UNIT, bottom=True)
    with m.inferred():
        m.box(at(11.5, 2.0), v, (1.5, 1.2), roof - 0.1, roof + 2.4,
              looks.material("stucco", "#9b9d9c"))  # fmt: skip


def low(m, p, all_, b, known):
    ring = oriented(b["body"][0][0])
    top = b["body"][0][1] - b["low"]
    body = block(m, p, all_, b, known, ring, top)
    z = b["low"]
    w = side(m, body, "front", {"stone": STONE})
    stones(w, z + top + 0.12, 1.55)
    green = [looks.paint(c) for c in ("#54734f", "#7f9a62")]
    for k in range(4):  # the green pictures in the wide shop window
        w.mats["leaf"] = green[k % 2]
        s = w.len * 0.435 + k * 0.78
        w.flat(s, s + 0.7, z + 0.75, z + 1.75, "leaf", -0.07)
    w.mats["gold"] = looks.paint("#d9b558")
    for line, up in NAME:
        letters.write(w, line, 0.13, w.len * 0.31, z + 2.46 + 0.17 * up, "gold", 1.33)
    u = body.along("front")
    roof = z + top - known.get("parapet", 0.6)
    spots = [(-179.5, -167.3), (-172.3, -170.0), (-180.0, -174.0), (-169.6, -176.3),
             (-172.5, -179.3)]  # fmt: skip
    machines(m, spots, roof, u)
    a, c, *_ = max((q for q in body.walls if q[2] == "right"), key=lambda q: q[4] - q[3])
    w = Wall(
        m,
        a,
        c,
        {
            "iron": IRON,
            "board": looks.paint("#24452f", "metal"),
            "cream": looks.paint("#ece4c8", "metal"),
            "ink": looks.paint("#2f5a3a"),
        },
    )
    foot = z + top
    w.slab(0.3, 3.3, foot + 0.3, foot + 1.55, -0.32, "board", back=-0.4)
    for line, up in NAME:
        letters.write(w, line, 0.3, 1.8, foot + 0.5 + 0.48 * up, "cream", -0.3)
    w.slab(0.6, w.len * 0.48, z + 1.0, z + 3.0, 0.08, "cream")  # the sign on the wall itself
    for line, up in NAME:
        letters.write(w, line, 0.55, 0.3 + w.len * 0.24, z + 1.2 + 0.9 * up, "ink", 0.1)
    w.slab(0.25, 3.35, foot + 0.24, foot + 0.3, -0.3, "iron", back=-0.42)
    with m.inferred():
        for s in (0.7, 1.8, 2.9):
            w.slab(s - 0.04, s + 0.04, roof - 0.05, foot + 0.3, -0.32, "iron", back=-0.4)
            q = w.at(s, 0, -1.2)[:2]
            m.box(q, u, (0.04, 0.04), roof - 0.05, foot + 0.35, IRON)
            w.slab(s - 0.03, s + 0.03, foot + 0.3, foot + 0.36, -0.36, "iron", back=-1.24)


def station(m, p, all_, b, known):
    ring = oriented(b["body"][0][0])
    top = b["body"][0][1] - b["low"]
    body = block(m, p, all_, b, known, ring, top)
    z = b["low"]
    mats = {
        "rib": looks.paint("#cbbfa6", "ribbed"),
        "cope": looks.paint("#9b7f78", "metal"),
        "edge": looks.paint("#2a2523", "metal"),
        "green": looks.paint("#3f7d4e", "metal"),
        "orange": looks.paint("#d8772f", "metal"),
        "red": looks.paint("#b23a34", "metal"),
    }
    w = side(m, body, "front", mats)
    lo, hi, deep = z + 2.95, z + top, 0.7
    for a, c in ((0.0, 0.36 * w.len), (0.64 * w.len, w.len)):
        with m.inferred():
            m.poly([w.at(a, lo, deep), w.at(c, lo, deep), w.at(c, hi), w.at(a, hi)], mats["rib"])
            for s, way in ((a, 1), (c, -1)):
                end = [w.at(s, lo), w.at(s, lo, deep), w.at(s, hi)]
                m.poly(end[::way], mats["rib"])
        w.slab(a, c, hi - 0.02, hi + 0.14, 0.12, "cope", back=-0.3)
        w.slab(a, c, lo - 0.16, lo + 0.02, deep + 0.06, "edge")
    mid, half = w.len / 2, 1.9
    for k, tone in enumerate(("green", "orange", "red")):
        w.flat(mid - half, mid + half, z + 3.22 + 0.14 * k, z + 3.33 + 0.14 * k, tone, 0.16)
    spots = [(-175.0, -156.2), (-172.4, -157.6), (-167.6, -166.4)]
    machines(m, spots, z + top - known.get("parapet", 0.6), body.along("front"))
