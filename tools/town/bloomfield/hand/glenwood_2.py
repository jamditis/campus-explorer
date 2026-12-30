"""Old brick buildings by the station whose fronts a look alone cannot say (NJDEP survey): the
grocer's stable, whose gable stands behind a parapet with a raised middle and lower wings, three
walk-ups with a fire escape, which hang as photographs in the township's plan of 2008 show them (the
looks name it), with the yellow arches and the balls of the two alike, and the arch on the shop
house beside them. Their looks stand in looks/-1_-3.json. UNVERIFIED: how high the stable's parapet
is, how the rails of the fire escapes are made, over which window the green awning hangs."""

import math
from pathlib import Path

import build as kit
import fronts
import houses
import looks
from facade import Wall
from openings import Face
from shapely.geometry import Point, Polygon

STABLE, WALKUP, ARCHED = "786603410", "1238417722", "1238417721"
TWINS = "1238417716", "1238417717"
# where a fire escape hangs: share of the front, half its width, how far out, its colour
HANGS = {
    WALKUP: (0.5, 3.1, 1.6, "#4f7466"),
    TWINS[0]: (0.62, 2.4, 1.0, "#26282a"),
    TWINS[1]: (0.63, 2.2, 1.0, "#26282a"),
}
IDS = (STABLE, WALKUP, ARCHED, *TWINS)
DEEP, TALL = 1.2, 10.0  # of the stable's front, in metres


def stable(m, b, known, p, near, road):
    """The house behind, and before its gable a flat front of its full width."""
    says = b["says"] | {"windows": known["windows"] | {"front": []}, "pilasters": []}
    row = b | {"says": says, "parts": [[max(r[0], DEEP), *r[1:]] for r in b["parts"]]}
    home = houses.House(m, row, looks.home_mats(row, known), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, known).__contains__):
        home.build(2)
    wide = max(r[3] for r in b["parts"])
    ring = [home.xy(*q) for q in ((0, 0), (DEEP, 0), (DEEP, wide), (0, wide))]
    say = known | {"windows": {"front": known["windows"]["front"], "right": [], "left": [],
                               "back": []}}  # fmt: skip
    foot = max(p.z(*ring[0]), p.z(*ring[-1])) + 0.05  # the street climbs along it
    say["levels"] = [0, *(z + b["low"] - foot for z in known["levels"][1:])]
    flat = b | {"low": foot, "body": [[ring, b["low"] + TALL]]}
    kit.block(m, p, flat, say, b["look"], near, road, 2)
    w, z = Wall(m, ring[3], ring[0], {"box": looks.paint("#2b2a28")}), b["low"] + known["levels"][1]
    row = [q[0] for q in known["windows"]["front"]["+"]]
    for a, e in zip(row[::2], row[1::2], strict=True):  # flowers under each pair of windows
        w.slab(wide * a - 0.5, wide * e + 0.5, z + 0.32, z + 0.57, 0.25, "box")


def front_of(m, b, known, road):
    """The levels of its floors and its longest wall to the street."""
    ring = list(Polygon(b["body"][0][0]).exterior.coords)
    front, mats = kit.heading(b, known, road), b["look"]["mats"]
    body = fronts.Block(m, ring, b["low"], b["body"][0][1], known, mats, front)
    wall = max((w for w in body.walls if w[2] == "front"), key=lambda w: w[4] - w[3])
    return body.levels(body.top - known.get("parapet", 0.6)), Face(m, *wall[:2], mats)


def bow(mid, half, z, foot, rise):
    """A stone over a window: level below, its upper edge a flat arch."""
    n = 10
    top = [(mid + half * (1 - 2 * k / n), z + foot + rise * (1 - (1 - 2 * k / n) ** 2))
           for k in range(n + 1)]  # fmt: skip
    return Polygon([(mid - half, z), (mid + half, z), *top])


def arched(m, b, known, road):
    """The stone arch over its middle windows, the green awning over one of the others."""
    levels, w = front_of(m, b, known, road)
    head = b["low"] + levels[1] + 2.65
    w.mats = w.mats | {"stone": looks.paint("#c4b595")}
    w.raised(bow(w.len / 2, 1.3, head + 0.04, 0.12, 0.45), "stone", 0.07)
    q = known["windows"]["front"]["2"][5][0]
    part = Wall(m, w.at(w.len * q - 0.65, 0)[:2], w.at(w.len * q + 0.65, 0)[:2], w.mats)
    with m.inferred():
        fronts.shade(part, {"color": "#2f6b4a", "deep": 0.6, "high": 0.55}, 0, head + 0.1, 0)


def alike(m, b, known, road):
    """Over each pair of windows a flat arch of the yellow brick of the corners with a pale
    keystone; on the parapet balls on small blocks."""
    levels, w = front_of(m, b, known, road)
    w.mats = w.mats | {"yellow": looks.material("brick", "#dcc07c"),
                       "stone": looks.paint("#d8cba6")}  # fmt: skip
    for z in levels[1:]:
        head = b["low"] + z + 2.5
        for at, kind, _ in known["windows"]["front"]["+"]:
            if kind == "pair":
                w.raised(bow(w.len * at, 1.3, head, 0.3, 0.16), "yellow", 0.05)
                w.slab(w.len * at - 0.14, w.len * at + 0.14, head, head + 0.54, 0.09, "stone")
    top, mat = b["body"][0][1], w.mats["stone"]
    for k in range(5):
        s = 0.35 + (w.len - 0.7) * k / 4
        w.slab(s - 0.15, s + 0.15, top + 0.08, top + 0.3, 0.02, "stone", back=-0.28)
        w.flat(s - 0.15, s + 0.15, top + 0.08, top + 0.3, "stone", -0.28)
        x, y, _ = w.at(s, 0, -0.13)
        for (r0, z0), (r1, z1) in ((((0.06, 0.3)), (0.15, 0.42)), ((0.15, 0.42), (0.12, 0.54)),
                                   ((0.12, 0.54), (0.01, 0.62))):  # fmt: skip
            for i in range(8):
                c, d = (math.tau * j / 8 for j in (i, i + 1))
                m.poly([(x + r * math.cos(t), y + r * math.sin(t), top + z)
                        for r, z, t in ((r0, z0, c), (r0, z0, d), (r1, z1, d), (r1, z1, c))], mat)  # fmt: skip


def escape(m, b, known, p, road):
    """Landings before the windows of the upper floors, a ladder between two, rails."""
    front = kit.heading(b, known, road)
    ring = list(Polygon(b["body"][0][0]).exterior.coords)
    body = fronts.Block(m, ring, b["low"], b["body"][0][1], known, b["look"]["mats"], front)
    wall = max((w for w in body.walls if w[2] == "front"), key=lambda w: w[4] - w[3])
    share, half, deep, color = HANGS[b["id"]]
    w = Wall(m, *wall[:2], {"iron": looks.paint(color, "metal")})
    mid = w.len * share
    floors = [b["low"] + z + 0.5 for z in body.levels(body.top - 0.6)[1:]]
    for k, z in enumerate(floors):
        w.slab(mid - half, mid + half, z, z + 0.07, deep, "iron")
        for h in (0.5, 0.95):
            w.slab(mid - half, mid + half, z + h, z + h + 0.04, deep, "iron", back=deep - 0.04)
            for s in (mid - half, mid + half - 0.04):
                w.slab(s, s + 0.04, z + h, z + h + 0.04, deep, "iron")
        n = round(half * 7)
        for i in range(n + 1):
            s = mid - half + (2 * half - 0.03) * i / n
            w.slab(s, s + 0.03, z, z + 0.95, deep, "iron", back=deep - 0.03)
        if k:  # the steep stair from the landing under this one
            low, way = floors[k - 1] + 0.07, 1 if k % 2 else -1
            s0, s1 = mid - way * 1.1, mid + way * 0.75
            for o in (deep - 0.55, deep - 0.15):
                line = [w.at(s0, low, o), w.at(s1, z, o), w.at(s1, z + 0.18, o),
                        w.at(s0, low + 0.18, o)]  # fmt: skip
                m.poly(line, w.mats["iron"])
                m.poly(line[::-1], w.mats["iron"])
            for i in range(1, 9):
                s, t = s0 + (s1 - s0) * i / 9, low + (z - low) * i / 9 + 0.08
                w.slab(s - 0.09, s + 0.09, t, t + 0.03, deep - 0.15, "iron", back=deep - 0.55)


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    all_ = {b["id"]: b for b in p.d["buildings"]}
    for key in IDS:
        if key not in all_:
            continue
        known, b = table[key], all_[key] | {"look": looks.of(all_[key], table[key])}
        ground = Polygon(b["body"][0][0]).buffer(0)
        near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
                for k, q in all_.items() if k != key]  # fmt: skip
        near = [q for q in near if q[0].distance(ground) < 2]
        if key == STABLE:
            stable(m, b, known, p, near, road)
        else:
            kit.block(m, p, b, known, b["look"], near, road, 2)
            if key == ARCHED:
                arched(m, b, known, road)
                continue
            if key in TWINS:
                alike(m, b, known, road)
            if key == TWINS[1]:  # the brick of its shop goes on round the corner
                ring = list(Polygon(b["body"][0][0]).exterior.coords)
                corner = front_of(m, b, known, road)[1].at(front_of(m, b, known, road)[1].len, 0)
                side = min((Wall(m, s, e, b["look"]["mats"] | {
                    "pink": looks.material("brick", "#9a6a58")}) for s, e in zip(ring, ring[1:],
                    strict=False)), key=lambda w: math.dist(w.at(0, 0)[:2], corner[:2]))  # fmt: skip
                for s, e in ((0.0, 0.45), (1.25, 1.6)):
                    side.slab(s, e, b["low"] - 0.3, b["low"] + 3.7, 0.05, "pink")
                side.slab(0.45, 1.25, b["low"] - 0.3, b["low"] + 0.8, 0.05, "pink")
                side.slab(0.45, 1.25, b["low"] + 3.0, b["low"] + 3.7, 0.05, "pink")
            with m.inferred(lambda mat: True):
                escape(m, b, known, p, road)
