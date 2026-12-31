"""Two shops on Bloomfield Avenue whose fronts are more than one flat wall: the low hall with a high
front like a sign board, its side wall in two steps (the plan's narrow bodies are that front), and
the block of four floors whose entrance lies far back in a plain wall. Their looks stand in
looks/0_-3.json and looks/-1_-3.json. UNVERIFIED: how high and how deep the steps are, how deep the
entrance is, the place of the grey frame on the side wall (blue before 2026). The stair house on
the block's roof is on the 2020 aerial and in the 2023 scan; a tree and the picture's
edge hide its place on the photographs of July 2018. Its material is a guess."""

import math
from pathlib import Path

import build as kit
import fronts
import looks
import sides
from facade import Wall
from shapely.geometry import Polygon

BOARD, BLOCK = "786603424", "786603423"
IDS = (BOARD, BLOCK)
STEPS = (1.0, 9.7), (2.3, 8.4)  # of the high front: how far back, how high
DEEP, HEAD, SHARE = 3.0, 3.1, (0.05, 0.92)  # of the entrance


def front(m, b, known, road, mats):
    """The wall to the street, from its left end."""
    ring = list(Polygon(b["body"][0][0]).exterior.coords)
    ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]
    x, y = kit.heading(b, known, road)
    a, c = max(zip(ring, ring[1:], strict=False),
               key=lambda e: (e[1][1] - e[0][1]) * x - (e[1][0] - e[0][0]) * y
               if math.dist(*e) > 2 and _faces(e, x, y) else 0)  # fmt: skip
    return Wall(m, a, c, mats)


def _faces(e, x, y):
    d = math.dist(*e)
    return ((e[1][1] - e[0][1]) * x - (e[1][0] - e[0][0]) * y) / d > 0.8


def board(m, p, b, known, near, road):
    mats = b["look"]["mats"] | {"blue": looks.paint("#a3a5a4", "metal")}
    w, low = front(m, b, known, road, mats), b["low"]
    at = lambda s, o: w.at(s, 0, -o)[:2]  # noqa: E731
    (back, top), (deep, step) = STEPS
    ring = [at(0, deep), at(0, 0), at(w.len, 0), at(w.len, deep), at(0, deep)]
    whole = Polygon(b["body"][0][0]).buffer(0)
    hall = whole.difference(Polygon(ring).buffer(0.02))
    hall = max(getattr(hall, "geoms", [hall]), key=lambda g: g.area)
    ends = list(hall.exterior.coords)
    bare = known | {"shops": [], "bands": [], "pilasters": [], "walls": {},
                    "windows": known["windows"] | {"front": []}}  # fmt: skip
    one, two = (Polygon(ring), low + step), (hall, low + known["top"])
    kit.block(m, p, b | {"body": [[ends, two[1]]]}, bare, b["look"], [*near, one], road, 2)
    kit.block(m, p, b | {"body": [[ring, one[1]]]}, known | {"cornices": [{"kind": "cap", "sides":
              ["left", "right", "back"]}]}, b["look"], [*near, two], road, 2)  # fmt: skip
    w.mats = mats | {"panel": looks.material(*known["walls"]["front"])}
    w.slab(0, w.len, low + step - 0.02, low + top, 0.0, "wall", back=-back, under=False)
    w.flat(0, w.len, low + 3.1, low + top, "panel", 0.02)
    w.mats |= {"rib": looks.paint("#c9cbc7", "metal"), "frame": looks.paint("#4a4d50", "metal")}
    n = round(w.len / 0.45)
    for k in range(1, n):  # the ribs of the white metal
        s = w.len * k / n
        w.slab(s - 0.02, s + 0.02, low + 3.38, low + top - 0.28, 0.045, "rib")
    n, rim = w.len, 0.28  # the frame's breadth
    for s0, s1, z0, z1 in ((0, rim, 3.1, top), (n - rim, n, 3.1, top),
                           (rim, n - rim, top - rim, top),
                           (rim, n - rim, 3.1, 3.1 + rim)):  # fmt: skip
        w.slab(s0, s1, low + z0, low + z1, 0.11, "frame")
    r = Wall(m, at(w.len, back), at(0, back), mats)
    r.flat(0, w.len, low + step - 0.02, low + top, "wall")
    w.slab(-0.05, w.len + 0.05, low + top - 0.05, low + top + 0.1, 0.06, "trim", back=-back - 0.05)
    side = Wall(m, at(0, 16.0), at(0, 0), mats)  # the frame on its left side
    side.mats["mural"] = looks.paint("#5b8a5e")
    with m.inferred():  # a green mural fills it; UNVERIFIED: what is painted there
        side.flat(1.2, 12.4, low + 1.1, low + 5.9, "mural", 0.02)
        for s0, s1, z0, z1 in ((1.0, 12.6, 0.9, 1.18), (1.0, 12.6, 5.82, 6.1),
                               (1.0, 1.28, 0.9, 6.1), (12.32, 12.6, 0.9, 6.1)):  # fmt: skip
            side.flat(s0, s1, low + z0, low + z1, "blue", 0.03)
    (x0, y0, _), (x1, y1, _) = w.at(0, 0), w.at(0, 0, 1)
    deep = max((x0 - x) * (x1 - x0) + (y0 - y) * (y1 - y0) for x, y in b["body"][0][0])
    with m.inferred():  # the tall square flue against the left wall, about its middle
        way = (w.at(1, 0)[0] - x0, w.at(1, 0)[1] - y0)
        m.box(at(-0.3, deep / 2), way, (0.3, 0.3), low - 0.3, low + 8.2, looks.paint("#e8e8e4"))


def block(m, p, b, known, near, road):
    look, low = b["look"], b["low"]
    mats = look["mats"] | {"door": looks.paint("#8b8478"), "iron": looks.paint("#4b4740", "metal")}
    way = kit.heading(b, known, road)
    whole = b["body"][0][1]
    ring = list(Polygon(b["body"][0][0]).exterior.coords)
    ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]
    with m.inferred(lambda mat: False):
        w0 = front(m, b, known, road, mats)
        level = max(p.z(*w0.at(s, 0)[:2]) for s in (0.0, w0.len))  # the pavement
        body = fronts.Block(m, ring, low, whole, known, mats, way)
        w = max((q for q in body.walls if q[2] == "front"), key=lambda q: q[4] - q[3])
        street = Wall(m, *w[:2], mats | {"wall": looks.material(*known["wall"])})
        for q in body.walls:
            a, e = q[:2]
            if q is w:  # over the entrance the wall begins at its head
                continue
            for s, t, party in kit.pieces(a, e, near):
                v = Wall(m, s, t, mats)
                body.piece(v, q, math.dist(a, s), min(p.z(*s), p.z(*t)) - 0.3, b["low"],
                           whole - 0.6, body.levels(whole - 0.6), party, 1, True)  # fmt: skip
        v = Wall(m, *w[:2], mats)
        body.piece(v, w, 0.0, level + HEAD, b["low"], whole - 0.6,
                   body.levels(whole - 0.6), None, 2, False)  # fmt: skip
        kit.roof(m, ring[:-1], whole - 0.6, whole, look["roof"], look["mats"]["trim"])
    n, foot = street.len, min(p.z(*w[0]), p.z(*w[1])) - 0.3
    s0, s1 = n * SHARE[0], n * SHARE[1]
    street.flat(0, s0, foot, level + HEAD, "wall")
    street.flat(s1, n, foot, level + HEAD, "wall")
    at = lambda s, o: street.at(s, 0, -o)[:2]  # noqa: E731
    floor = [*at(s0, 0), level + 0.03], [*at(s1, 0), level + 0.03]
    rear = [*at(s1, DEEP), level + 0.03], [*at(s0, DEEP), level + 0.03]
    m.poly([*floor, *rear], looks.material("concrete", "#a9a59b"))
    m.poly([(x, y, level + HEAD) for x, y, _ in (*rear, *floor)][::-1], street.mats["wall"])
    for a, e in ((at(s0, 0), at(s0, DEEP)), (at(s1, DEEP), at(s1, 0))):
        Wall(m, a, e, street.mats).flat(0, DEEP, foot, level + HEAD, "wall")
    q = Wall(m, at(s0, DEEP), at(s1, DEEP), street.mats)
    end = 0.33 * n - s0
    fronts.storefront(q, 0, end, level, level + HEAD, {"doors": [], "sill": 0.5, "head": 2.75,
                      "pane": 1.6, "frame": "#4b4740"}, 2)  # fmt: skip
    q.flat(end, q.len, level, level + HEAD, "wall")
    q.flat(end + 0.2, end + 1.3, level, level + 2.3, "iron", 0.02)
    sides.leaves(q, end + 0.28, end + 1.22, level, level + 2.22, 1, 0.04, "door", 0.14, 0.9)
    for ring, top in b["body"][1:]:  # the stair house on the roof
        m.prism([tuple(c) for c in ring[:-1]], whole - 0.6, top, looks.PLANT_MATS["wall"])


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    all_ = {b["id"]: b for b in p.d["buildings"]}
    for key, draw in ((BOARD, board), (BLOCK, block)):
        if key not in all_:
            continue
        known, b = table[key], all_[key] | {"look": looks.of(all_[key], table[key])}
        ground = Polygon(b["body"][0][0]).buffer(0)
        near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
                for k, q in all_.items() if k != key]  # fmt: skip
        near = [q for q in near if q[0].distance(ground) < 2]
        draw(m, p, b, known, near, road)
