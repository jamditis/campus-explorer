"""Houses of the Glen Ridge district with what their National Register entries tell and a look
cannot say: pent roofs and an arched board on a gable, a fan over the steps, polygonal dormers,
porches with a round or a polygonal end, a diamond window. The houses themselves are those of their
looks (looks/-4_1.json, looks/-5_0.json). One house and a church hall that the plan's edge cuts get
the frame of the aerial. UNVERIFIED: the sizes of all these parts."""

import json
import math
from pathlib import Path

import houses
import looks
import porches
import sides
from facade import Wall
from forms import column, openings, turned
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

TABLE = looks.table(Path(__file__).parents[1])
EDGE = {  # where the plan's edge cuts the outline: a corner and the direction of x, from the aerial
    "s-715_35": ([-716.6, 25.2], [0.65, 0.76]),
    "s-709_133": ([-702.2, 119.2], [0.65, 0.76]),
}
# pent roofs: (part, side, height); arch: (part, side); fan: (side, at, height, out); recess: how
# far
# the ground floor stands back under the main roof, with the look's porch in it; cornice: the dormer
# that has one; screen: the part that is a screened porch; room: the enclosed part of a porch is a
# part of the look, with windows and no door of its own; corner: the front porch carried back
# to the wing (x0, x1, y0, y1, its roof); down: the garage doors that lie lower
MORE = {
    "s-553_186": {"pent": [(0, "e", 5.75)], "pediment": [("e", 3.6, 2.0, 2.85, 2.85)]},
    "s-589_217": {"pent": [(0, "e", 6.3)]},
    "s-614_235": {"pent": [(0, "s", 6.4), (0, "n", 6.4)], "dormer": [(6.2, 5.2, 1.45, 7.6, 10.5)]},
    "s-572_202": {
        "dormer": [(4.6, 13.6, 1.35, 7.4, 9.7), (12.4, 6.6, 1.2, 7.6, 10.0)],
        "gable": (2.75, 6.4, 9.0, 4.8),
        "screen": 2,
    },
    "s-579_284": {"recess": 2.2, "cornice": 0},
    "s-657_76": {"recess": 2.3},
    "s-516_555": {"modillions": True},
    "s-655_50": {"down": [0.25, 0.75]},
    "s-665_33": {"down": [0.256, 0.744]},
    "s-534_244": {"arch": [(1, "w")]},
    "s-555_263": {"fan": ("e", 5.8, 3.0, 2.78), "room": True},
    "s-642_1": {"pediment": [("w", 3.4, 2.5, 3.55, 3.15, 0.24)]},
    "s-651_155": {"corner": (3.0, 10.0, 10.6, 14.0, 3.9)},
    "s-700_15": {"round": (17.0, 12.0, 2.1, 12, 3.4)},
    "s-667_91": {"round": (13.8, 3.6, 2.7, 8, 3.3)},
    "1427130807": {"fan": ("w", 24.4, 2.82, 0.04)},
    "s-715_35": {},
    "s-709_133": {},
}
IDS = set(MORE)
HALL = [(-716.0, 146.0), (-704.2, 135.2), (-711.5, 126.8), (-720.4, 118.0), (-720.4, 141.5)]
PLAN = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
ROWS = {b["id"]: b for b in PLAN if b["id"] in IDS}


def row(b):
    """A plan row, in the aerial's frame where the plan's edge has bent it."""
    if b["id"] in EDGE:
        at, turn = EDGE[b["id"]]
        k = math.hypot(*turn)
        return b | {"at": at, "turn": [t / k for t in turn]}
    return b


def ground(b):
    (x, y), (ux, uy) = b["at"], b["turn"]
    out = Polygon()
    for x0, x1, y0, y1, *_ in TABLE[b["id"]]["parts"]:
        r = box(x0, y0, x1, y1).buffer(-0.45, join_style="mitre").exterior.coords
        out |= Polygon([(x + ux * s - uy * t, y + uy * s + ux * t) for s, t in r])
    return out


def footprint():
    out = Polygon(HALL).buffer(-0.2)
    for b in ROWS.values():
        out |= ground(row(b))
    return out


def green():
    """The outlines of the plan, which the houses do not fill to the edge, are lawn."""
    return unary_union([Polygon(b["body"][0][0]).buffer(0.6) for b in ROWS.values()])


def side_wall(h, s, part=None, out=0.0):
    """The line of a side as a Wall and the place of its beginning, in the house's own metres."""
    p = part or h.main
    a, b = p.side(s)
    away = porches.OUT[s]
    a, b = ((q[0] + away[0] * out, q[1] + away[1] * out) for q in (a, b))
    k = 0 if s in "sn" else 1
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), (lambda c: abs(c - a[k]))


def fan(w, s, z, r):
    """A half round with rays, on the wall `w`."""
    pts = [
        w.at(s + r * math.cos(t), z + r * math.sin(t), 0.02)
        for t in (math.pi * k / 10 for k in range(11))
    ]
    w.m.poly(pts, w.mats["wall"])
    sides.ring(w, s, z, r, 0.09, "door", out=0.04)
    for k in range(1, 6):
        t = math.pi * k / 6
        c, d, e = math.cos(t), math.sin(t), 0.035
        w.m.poly(
            [
                w.at(s + d * e, z - c * e, 0.04),
                w.at(s + r * c + d * e, z + r * d - c * e, 0.04),
                w.at(s + r * c - d * e, z + r * d + c * e, 0.04),
                w.at(s - d * e, z + c * e, 0.04),
            ],
            w.mats["door"],
        )


def rounded(h, x, y, r, n, high):
    """The end of a porch as a drum of `n` sides: floor, columns outside the walls, a low roof."""
    c, m, low = h.xy(x, y), h.m, h.low
    turn = math.atan2(h.u[1], h.u[0]) + math.pi / n
    disc = [
        (c[0] + r * math.cos(turn + math.tau * k / n), c[1] + r * math.sin(turn + math.tau * k / n))
        for k in range(n)
    ]
    foot = min(h.ground(*q) for q in disc) - 0.3
    m.prism(disc, foot, low + h.base - 0.1, h.mats["base"])
    m.prism(disc, low + h.base - 0.1, low + h.base + 0.01, h.mats["floor"], bottom=True)
    for q in disc:
        q = (c[0] + (q[0] - c[0]) * 0.93, c[1] + (q[1] - c[1]) * 0.93)
        d = (q[0] - h.at[0], q[1] - h.at[1])
        e = (d[0] * h.u[0] + d[1] * h.u[1], d[0] * h.v[0] + d[1] * h.v[1])
        if all(
            not (p.x0 - 0.1 < e[0] < p.x1 + 0.1 and p.y0 - 0.1 < e[1] < p.y1 + 0.1) for p in h.parts
        ) and not h.before_a_door(e):
            column(m, q, 0.13, low + h.base, low + high - 0.2, h.mats["trim"], 8)
    turned(
        m,
        c,
        [(r, low + high - 0.25), (r + 0.25, low + high - 0.2), (r + 0.25, low + high)],
        h.mats["trim"],
        n,
        turn,
    )
    m.poly([(*q, low + high - 0.24) for q in disc[::-1]], h.mats["trim"])
    turned(m, c, [(r + 0.25, low + high), (0, low + high + 0.75)], h.mats["roof"], n, turn)


def recessed(h, deep, spec):
    """The porch under the lower slope of the main roof, before the wall that stands back."""
    p, s = h.main, h.head
    x0, x1, y0, y1 = p.x0, p.x1, p.y0, p.y1
    box_ = {
        "s": (x0, x1, y0, y0 + deep),
        "n": (x0, x1, y1 - deep, y1),
        "w": (x0, x0 + deep, y0, y1),
        "e": (x1 - deep, x1, y0, y1),
    }[s]
    q = houses.Part([*box_, "flat", p.low - houses.EDGE + 0.1, 0.0])
    porches.porch(h, q, spec, {"s": "n", "n": "s", "e": "w", "w": "e"}[s])
    axis, own = (1, 0) if s in "sn" else (0, 1)
    edge, wall = h.face_of(p, s), h.wall_line(p, s)
    for end in p.side(s):  # the ends of the slope over the porch
        at = lambda k, e=end: (e[own], k) if axis else (k, e[own])  # noqa: E731
        z = p.low - houses.EDGE
        pts = [(*at(edge), z), (*at(wall), z), (*at(wall), p.z(*at(wall))), (*at(edge), p.low)]
        own_wall = sides.wall_of(h.look, "left", "gable")
        mat = h.paint(own_wall) if own_wall else h.mats["wall"]
        for r in (pts, pts[::-1]):
            h.m.poly([h.pt(*e) for e in r], mat)


def dormer_cornice(h, spec):
    """The cornice of a gable dormer: a level one with dentils and a bracket at each end, and the
    boards along the gable."""
    x0, x1, y0, y1, s, top = h.dormer_row(spec)
    p = houses.Part([x0, x1, y0, y1, "flat", top, 0])
    p.over = dict.fromkeys(houses.SIDES, 0.0)
    w = Wall(h.m, h.xy(*p.side(s)[0]), h.xy(*p.side(s)[1]), h.mats)
    z, n = h.low + top - 0.3 * w.len, round(w.len / 0.24)
    w.slab(-0.25, w.len + 0.25, z + 0.06, z + 0.24, 0.34, "trim")
    w.slab(-0.1, w.len + 0.1, z - 0.08, z + 0.06, 0.08, "trim")
    for k in range(n):
        t = w.len * (k + 0.5) / n
        w.slab(t - 0.065, t + 0.065, z - 0.08, z + 0.06, 0.2, "trim")
    for t in (0.0, w.len - 0.2):
        w.slab(t, t + 0.2, z - 0.35, z + 0.06, 0.3, "trim")
        w.slab(t + 0.02, t + 0.18, z - 0.62, z - 0.35, 0.16, "trim")
    m, up = w.len / 2, 0.3 * w.len
    for a, sign in ((-0.25, 1), (w.len + 0.25, -1)):  # the rakes, in front of the gable
        lift = 0.6 * 0.25
        q = [(a, z - lift + 0.24), (m, z + up - 0.02), (m, z + up + 0.2), (a, z - lift + 0.46)]
        r = q if sign > 0 else q[::-1]
        w.m.poly([w.at(*e, 0.3) for e in r], h.mats["trim"])
        over = [w.at(*q[3], 0.3), w.at(*q[2], 0.3), w.at(*q[2], -0.3), w.at(*q[3], -0.3)]
        w.m.poly(over if sign > 0 else over[::-1], h.mats["roof"])
        under = [w.at(*q[0], -0.05), w.at(*q[1], -0.05), w.at(*q[1], 0.3), w.at(*q[0], 0.3)]
        w.m.poly(under if sign > 0 else under[::-1], h.mats["trim"])


def edges(p, inset):
    """The sides of a roof as lines `inset` metres within its edge."""
    q = houses.Part([p.x0, p.x1, p.y0, p.y1, "flat", p.low, 0])
    q.over = dict.fromkeys(houses.SIDES, inset)
    return {s: q.side(s) for s in houses.SIDES}


def screen(h, p):
    """The dark frames of fly screens between the posts of a porch on its open sides."""
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}[h.head]
    mats = h.mats | {"screen": looks.paint("#3d423f", "metal")}
    for s, (a, b) in edges(p, 0.37).items():
        if s == back:
            continue
        w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
        z, n = h.low + h.base, max(2, round(w.len / 0.8))
        tops = [h.low + p.z(*e) - 0.3 for e in (a, b)]
        for k in range(n + 1):
            t = min(max(w.len * k / n, 0.03), w.len - 0.03)
            if s == h.head and any(
                abs(t - (c - h.sign(s) * (a[0] if s in "sn" else a[1]))) < 0.5
                for c in h.doors.values()
            ):
                continue
            top = tops[0] + (tops[1] - tops[0]) * t / w.len
            for out in (0.02, -0.02):
                r = [
                    w.at(t - 0.02, z, out),
                    w.at(t + 0.02, z, out),
                    w.at(t + 0.02, top, out),
                    w.at(t - 0.02, top, out),
                ]
                w.m.poly(r if out > 0 else r[::-1], mats["screen"])
        if s == h.head:
            w.slab(0, w.len, tops[0] - 0.05, tops[0], 0.02, "screen", back=-0.02)
            w.slab(0, w.len, z + 2.1, z + 2.14, 0.02, "screen", back=-0.02)


def modillions(h, p):
    """Small blocks under the flat cornice of a porch."""
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}[h.head]
    for s, (a, b) in edges(p, 0.0).items():
        if s == back:
            continue
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        z, n = h.low + p.low, round(w.len / 0.32)
        w.slab(-0.12, w.len + 0.12, z - 0.12, z + 0.04, 0.12, "trim", back=-0.1)
        w.slab(0, w.len, z - 0.45, z - 0.2, -0.2, "trim", back=-0.3)
        for k in range(n):
            t = w.len * (k + 0.5) / n
            w.slab(t - 0.06, t + 0.06, z - 0.26, z - 0.12, 0.08, "trim", back=-0.2)


def door_down(h, at):
    """A garage door drawn down to the ground where that lies lower than the floor."""
    lo, hi = h.extent[h.head]
    s = (hi - lo) * at
    a, b = h.main.side(h.head)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    half, tall, *_ = sides.size("garage", {})
    half /= 2
    foot, top = h.ground(*w.at(s, 0, 0.1)[:2]), h.low + h.base + tall
    for r in ((s - half - 0.12, s - half), (s + half, s + half + 0.12)):
        w.flat(*r, foot - 0.3, top, "trim", 0.03)
    w.flat(s - half, s + half, foot - 0.3, top, "garage", 0.02)
    for k in range(1, 4):
        z = foot + (top - foot) * k / 4
        w.flat(s - half, s + half, z - 0.012, z + 0.012, "iron", 0.03)


def corner(h, x0, x1, y0, y1, top):
    """The floor and the flat roof of the front porch (on the west), carried back between the
    gabled part and the wing to the wing's wall, open to the north."""
    m, low, base, over = h.m, h.low, h.base, houses.OVER
    ring = lambda a, b, c, d: [h.xy(*q) for q in ((a, c), (b, c), (b, d), (a, d))]  # noqa: E731
    deck = ring(x0, x1 + over, y0 - over, y1 - 0.25)
    foot = min(h.ground(*q) for q in deck) - 0.3
    m.prism(deck, foot, low + base - 0.12, h.mats["base"], top=False)
    m.prism(deck, low + base - 0.12, low + base, h.mats["floor"], bottom=True)
    m.prism(
        ring(x0, x1 + over, y0 - over, y1),
        low + top - houses.EDGE,
        low + top,
        h.mats["trim"],
        bottom=True,
        top=False,
    )
    m.poly([(*q, low + top) for q in ring(x0, x1 + over, y0 - over, y1)], h.mats["roof"])
    ends = ((x1 + over, y1 - 0.25), (x0 - 0.24, y1 - 0.25))  # its last post is the front porch's
    n = math.dist(*ends)
    porches.bay(
        h,
        ends,
        "n",
        [n * k / 3 for k in range(4)],
        (),
        base,
        lambda *_: top - 0.1,
        TABLE[h.row["id"]]["porches"][0],
    )


def extras(h, more):
    m, low = h.m, h.low
    if "recess" in more:
        recessed(h, more["recess"], TABLE[h.row["id"]]["porches"][0])
    if "cornice" in more:
        dormer_cornice(h, h.look["dormers"][more["cornice"]])
    if "corner" in more:
        corner(h, *more["corner"])
    if "screen" in more:
        screen(h, h.parts[more["screen"]])
    if "modillions" in more:
        modillions(h, h.parts[-1])
    if "down" in more:
        for at in more["down"]:
            door_down(h, at)
    for part, s, z in more.get("pent", []):
        w, _ = side_wall(h, s, h.parts[part])
        porches.house_roof(w, -0.3, w.len + 0.3, 0.6, low + z, "shed", 0.4)
    for s, c, wide, z, out, *slope in more.get("pediment", []):
        w, at = side_wall(h, s)
        t = at(c)
        porches.house_roof(
            w,
            t - wide / 2,
            t + wide / 2,
            out,
            low + z,
            "gable",
            wide * (slope[0] if slope else 0.36),
        )
    for part, s in more.get("arch", []):
        w, _ = side_wall(h, s, h.parts[part], houses.OVER + 0.02)
        sides.ring(w, w.len / 2, low + h.parts[part].low, w.len * 0.38, 0.2, "trim", n=12)
    if "fan" in more:
        s, c, z, out = more["fan"]
        w, at = side_wall(h, s, out=out)
        fan(w, at(c), low + z, 0.75)
    if "gable" in more:  # a gable over the porch with a window set on its corner
        x, y, top, wide = more["gable"]
        a, b = h.xy(x, y + wide / 2), h.xy(x, y - wide / 2)
        w, k = Wall(m, a, b, h.mats), wide / 2
        z = low + top - k
        porches.house_roof(w, -0.25, wide + 0.25, 0.35, z, "gable", k)
        m.poly([w.at(0, z - 1.2), w.at(wide, z - 1.2), w.at(wide, z), w.at(0, z)], h.mats["wall"])
        for end, sign in ((0, -1), (wide, 1)):
            q = [w.at(end, z - 1.2), w.at(end, z - 1.2, -k - 1), w.at(end, z, -k - 1), w.at(end, z)]
            m.poly(q if sign > 0 else q[::-1], h.mats["wall"])
        for side in (-1, 1):  # the roof back to the slope of the house
            q = [
                w.at(k + side * (k + 0.25), z, 0.35),
                w.at(k, z + k, 0.35),
                w.at(k, z + k, -4.0),
                w.at(k + side * (k + 0.25), z, -4.0),
            ]
            m.poly(q if side > 0 else q[::-1], h.mats["roof"])
        for r, mat, out in ((0.62, "trim", 0.37), (0.46, "glass", 0.385)):
            m.poly(
                [
                    w.at(k, z + 0.95 - r, out),
                    w.at(k + r, z + 0.95, out),
                    w.at(k, z + 0.95 + r, out),
                    w.at(k - r, z + 0.95, out),
                ],
                h.mats[mat],
            )
    for x, y, r, z0, z1 in more.get("dormer", []):
        c, turn = h.xy(x, y), math.atan2(h.u[1], h.u[0])
        turned(m, c, [(r, low + z0), (r, low + z1)], h.mats["wall"], 6, turn)
        openings(m, c, r, 6, low + z1 - 1.4, low + z1 - 0.2, 0.6, h.mats["glass"], turn)
        turned(
            m,
            c,
            [(r, low + z1 - 0.15), (r * 1.18, low + z1 - 0.15), (r * 1.18, low + z1)],
            h.mats["trim"],
            6,
            turn,
        )
        turned(m, c, [(r * 1.18, low + z1), (0, low + z1 + r * 1.25)], h.mats["roof"], 6, turn)
    if "round" in more:
        rounded(h, *more["round"])


def build(m, p):
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        b, known = row(b), TABLE[b["id"]]
        fx, fy = sides.compass(known["front"])

        # noqa: E731  (smaller: nearer the street)
        def near(x, y, fx=fx, fy=fy):
            return -x * fx - y * fy

        back = MORE[b["id"]].get("recess")
        if back:  # the porch is drawn by hand, and the front wall stands back under the roof
            b = b | {"says": b["says"] | {"porches": [{"kind": "none"}]}}
        h = houses.House(m, b, looks.home_mats(b, known), p.z, near)
        if "room" in MORE[b["id"]]:  # low and narrow at the street, but closed: not a porch
            h.is_porch = lambda *_: False
        if back:
            h.main.over[h.front(h.main)] = back
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        with m.inferred():
            extras(h, MORE[b["id"]])
            if b["id"] == "s-709_133":  # the white flat roof of the hall, as far as the plan goes
                top = b["low"] + 7.1
                wall, roof = h.mats["wall"], looks.paint("#d9d9d6")
                m.prism(HALL[::-1], b["low"] - 0.8, top, wall, top=False)
                m.prism([(x, y) for x, y in HALL[::-1]], top, top + 0.15, roof)
                w = Wall(m, HALL[1], HALL[0], h.mats)
                for k in range(4):
                    t = w.len * (k + 0.5) / 4
                    for z in (b["low"] + 1.4, b["low"] + 4.5):
                        sides.flat_window(w, t, z, 1.9, 1.7, known, "pair")
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
