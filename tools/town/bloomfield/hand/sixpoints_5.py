"""Nine buildings round the Six Points that one look cannot say, because each is of several bodies
or
because the plan takes a flat-roofed shop for a house: First Baptist Church (wing, crossed gables,
tower, two stair turrets), two shop blocks on Broad Street and Bloomfield Avenue, five old shops,
and
a hall whose high windows stand over a lower wing.

Where each body stands and how high it goes is from the 2023 scan and the 2020 aerial. The strips
that
the scan's fit gave them from their taller neighbours are left out. The looks are in
looks/0_-3.json.

The church is of 1912; the NJDEP survey records granite in random-course ashlar, a corner tower of a
large footprint and lancet openings with stained glass. So its own openings are pointed here (Lancet
below; the kit has round heads only). The tower, the low turret with the red door beside it and the
south gable are as the parish's own photograph shows them (firstbaptistbloomfield.org). UNVERIFIED
for the church: the sizes, the pattern and the colours of the glass, the wing's square windows and
the back. UNVERIFIED for the others: every material, window and door, what no
photograph that their looks name shows."""

import json
import math
from pathlib import Path

import build as town
import fronts
import houses
import letters
import looks
import sides
from facade import Wall
from openings import Face, pointed
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry import box as rect
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

CHURCH, HALL, SHOP = "1238387530", "1238387535", "1238387532"
# an old house with a shop built out to the street: the parts of the house (None: the scan's), the
# shop's outline in the house's frame, its top
SHOPS = {
    SHOP: (None, (0.4, 9.0, 23.4, 30.0), 4.7),
    "1238387533": ([[0, 8.5, 0, 12.5, "ridge_x", 6.4, 0.75]], (0.3, 8.0, 12.2, 17.2), 4.6),
    "1238387534": ([[0.3, 9.2, 3.0, 15.7, "ridge_x", 6.2, 0.8],
                    [0.3, 3.7, 9.4, 15.8, "ridge_y", 6.2, 1.35],
                    [5.8, 9.2, 9.4, 15.8, "ridge_y", 6.2, 1.35],
                    [3.8, 9.2, 0.3, 3.0, "flat", 4.0, 0]], (0.6, 9.2, 15.4, 19.0), 4.7),
}  # fmt: skip
IDS = (CHURCH, HALL, *SHOPS, "786603394", "786603395", "786603404", "786603405")
FILE = Path(__file__).parent.parent / "looks" / "0_-3.json"

# the flat bodies: building -> [(outline, top over its ground, what differs from its look)]
PLAIN = {"shops": [], "windows": {}, "cornices": [{"kind": "cap"}], "bands": [], "pilasters": [],
         "parapets": [], "floors": 1}  # fmt: skip
BARE = {k: [] for k in ("front", "right", "back", "left")}
FLATS = {
    "786603394": [
        ([(4.62, -360.93), (7.94, -338.2), (-0.95, -336.91), (-4.29, -359.63)], 8.46, {}),
        ([(4.62, -360.93), (26.1, -364.07), (29.45, -341.33), (7.94, -338.2)], 5.4,
         PLAIN | {"windows": BARE}),
    ],
    "786603395": [
        ([(-4.29, -359.65), (5.75, -377.96), (36.68, -388.45), (41.06, -375.13), (29.65, -371.97),
          (31.3, -364.9), (26.12, -364.09)], 4.82, {}),
        ([(29.65, -371.97), (41.06, -375.13), (49.67, -348.94), (37.13, -344.99)], 8.6,
         PLAIN | {"floors": 2, "windows": BARE | {"right": {"1": [[0.3, "door"], [0.6, "garage"]],
                                                            "2": "5 sash"}}}),
        ([(26.12, -364.09), (31.3, -364.9), (37.13, -344.99), (29.47, -341.31)], 4.82,
         PLAIN | {"windows": BARE}),
    ],
    "786603404": [  # to the party wall: the map lets it run into its neighbour
        ([(46.32, -453.0), (64.74, -443.21), (60.5, -435.49),
          (57.12, -437.35), (57.36, -437.79), (53.29, -440.02), (53.05, -439.59), (42.22, -445.54)],
         7.0, {"cornices": []}),
    ],
    "786603405": [(None, 7.4, {})],
}  # fmt: skip
# the church in its own frame: the two bodies of the wing, the two gables that cross, the flat ones
# (rooms by the tower, links between turret and gable, the tower) and the turrets' middles
WING = [[0, 8, 0, 26.2, "ridge_y", 7.0, 0.42], [8, 26, 1.4, 25.6, "ridge_x", 6.66, 0.32]]
CROSS = [[27.5, 42.5, 1.6, 25.0, "ridge_y", 8.2, 0.72], [25, 45, 6.0, 20.6, "ridge_x", 8.2, 0.74]]
ROOMS = [(41.5, 46.6, 17.4, 22.8)]
# the low turret between the south gable and the tower, with the red door in its slanting face
PORCH = [(41.5, 4.6), (43.6, 4.6), (46.9, 7.6), (46.9, 10.6), (41.5, 10.6)]
LINKS = [(24.2, 28.3, 0.9, 6.4), (25.5, 28.0, 20.2, 23.2)]
TOWER = (42.2, 49, 10.5, 17.4)
TURRETS = [(23.6, 2.9, "front"), (23.6, 23.9, "back")]

# a hole for a pointed opening: the kit leaves it square and bare, lancet() closes it
LANCET = {"lancet": True, "head": "none"}
GLASS = {
    k: ("glass", f"window_{c[1:]}", c)
    for k, c in {
        "blue": "#39475a",  # by day, from outside: dark, with little of their colours
        "ruby": "#4b3738",
        "amber": "#6a5f4c",
        "green": "#42524b",
        "pale": "#4a4a40",
    }.items()
}


def shop_ring(b):
    """The outline of the shop before an old house."""
    at, u = b["at"], b["turn"]
    x0, x1, y0, y1 = SHOPS[b["id"]][1]
    return [(at[0] + u[0] * x - u[1] * y, at[1] + u[1] * x + u[0] * y)
            for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]  # fmt: skip


def footprint():
    """The ground under the walls as they are drawn here, not under the map's outline."""
    rows = {
        b["id"]: b for b in json.loads((FILE.parent.parent / "plan.json").read_text())["buildings"]
    }
    table = json.loads(FILE.read_text())
    parts = [[*q[:4], "flat", 0, 0] for q in (*WING, *CROSS)]
    parts += [
        [a - 0.35, b + 0.35, c - 0.35, d + 0.35, "flat", 0, 0]
        for a, b, c, d in (*ROOMS, (41.5, 46.9, 4.6, 10.6), *LINKS, TOWER)
    ]
    parts += [[x - 2.0, x + 2.0, y - 2.0, y + 2.0, "flat", 0, 0] for x, y, _ in TURRETS]
    made = [
        town.footprint(rows[CHURCH] | {"parts": parts}),
        *(
            town.footprint(
                rows[k] | {"parts": [[*q[:4], 9, 9, 0] for q in v[0]]} if v[0] else rows[k]
            )
            for k, v in SHOPS.items()
        ),
        *(Polygon(shop_ring(rows[k])).buffer(-0.1) for k in SHOPS),
        town.footprint(rows[HALL] | {"parts": table[HALL]["parts"]}),
    ]
    for k, bodies in FLATS.items():
        made.append(
            unary_union([Polygon(r or rows[k]["body"][0][0]).buffer(0) for r, *_ in bodies]).buffer(
                -0.1
            )
        )
    return unary_union(made)


def flat(m, p, b, ring, top, known, near, road, detail):
    """One body with a flat roof, from the ground up."""
    ring = [*ring, ring[0]]
    row = {k: v for k, v in b.items() if k not in ("parts", "body", "says")}
    row["body"] = [[ring, b["low"] + top]]
    town.block(m, p, row, known, looks.of(row, known), near, road, detail)


def home(m, p, b, parts, known, road, detail):
    """One body with sloping roofs, in the building's own frame."""
    row = {k: v for k, v in b.items() if k not in ("dormers", "chimneys", "says")}
    known = known | {"parts": parts, "porches": known.get("porches", [{"kind": "none"}])}
    row = looks.shaped(row, known)
    h = houses.House(
        m, row, looks.home_mats(row, known), p.z, lambda x, y: road.distance(Point(x, y))
    )
    with m.inferred():
        h.build(detail)
    return h


def lancet(w, mid, foot, wide, tall, look):
    """A pointed opening in a square hole that the kit left in the wall: the stones over its
    arch, its
    reveals, coloured glass in lead, stone tracery where it has several lights, a dressed surround."""  # noqa: E501
    half, deep, lights = wide / 2, 0.11, look.get("lights", 1)
    head = foot + tall
    low = look.get("low")  # the tower's arches are blunt
    spring = head - (1.08 * half if low else min((1.65 if lights > 1 else 2.0) * half, 0.62 * tall))
    hole = pointed(mid, half, foot, spring, head, 8 if lights > 1 else 5)
    shape = Polygon(hole)
    w.sheet(rect(mid - half, foot, mid + half, head).difference(shape), "wall")
    w.rim(shape, "wall", -deep, 0.0)
    w.surround(hole, 0.2 if lights > 1 else 0.14, 0.035, foot=foot)
    if look.get("door"):  # the kit's leaves stand in it
        return
    rows = look.get("rows", 0)
    if not rows:
        if look.get("louvre"):  # five thick slats of stone before the dark
            w.sheet(shape, "pale", -0.3)
            w.rim(shape, "wall", -0.3, -deep)
            for k in range(5):
                z = foot + tall * (0.06 + 0.175 * k)
                cut = shape.intersection(rect(mid - half, z + 0.08, mid + half, z + 0.1)).bounds
                w.slab(cut[0], cut[2], z, z + 0.16, 0.12, "trim", back=-0.29)
            return
        n = 4
        w.sheet(shape, "pale", -deep)
        w.bars(hole, [[(mid - half, foot + tall * k / n), (mid + half, foot + tall * k / n)] for k in range(1, n)],  # noqa: E501
               0.03, depth=deep, rim=0.05)  # fmt: skip
        return
    # each light: a border of one colour round panels of others
    one, step, panes = wide / lights, tall / rows, []
    for i in range(lights):
        x = mid - half + one * i
        for k in range(rows):
            cell = rect(
                x + 0.17 * one, foot + step * (k + 0.1), x + 0.83 * one, foot + step * (k + 0.9)
            )
            cell = cell.intersection(shape.buffer(-0.12))
            panes.append(cell)
            w.sheet(cell, ("blue", "amber", "blue", "green")[(k + i % 2 * 2) % 4], -deep)
    w.sheet(shape.difference(unary_union(panes)), "ruby", -deep)
    lead = [[(mid - half, foot + step * k), (mid + half, foot + step * k)] for k in range(1, rows)]
    w.bars(hole, lead, 0.035, depth=deep, rim=0.06)
    if lights > 1:  # posts that go on as arcs of the same sweep as the arch
        n = (len(hole) - 3) // 2
        right, left = hole[2 : 3 + n], hole[2 + n :]
        posts = []
        for i in range(1, lights):
            s = mid - half + one * i
            posts += [[(s, foot), (s, spring)], [(q - one * (lights - i), z) for q, z in right],
                      [(q + one * i, z) for q, z in left]]  # fmt: skip
        w.bars(hole, posts, 0.13, "trim", deep - 0.03, 0.09)


def lancets(m, rows, mats):
    """The pointed openings of some walls [(from, to, height of the floor, the row of the wall)]."""
    with m.inferred():
        for a, b, floor, row in rows:
            w = Face(m, a, b, mats | GLASS)
            for s, kind, more in row:
                if more.get("lancet"):
                    wide, tall, sill, _ = sides.size(kind, more)
                    lancet(w, s, floor + sill, wide, tall, more | {"door": kind in sides.DOORS})


def pointed_flat(m, p, b, ring, top, known, road):
    """flat() with pointed openings: the same walls and rows as fronts.py finds."""
    flat(m, p, b, ring, top, known, [], road, 2)
    mats = looks.of(b, known)["mats"]
    ring = list(orient(Polygon(ring)).exterior.coords)
    body = fronts.Block(
        m, ring, b["low"], b["low"] + top, known, mats, town.heading(b, known, road)
    )
    levels = body.levels(body.top - known["parapet"])
    lancets(m, [(q[0], q[1], b["low"] + z, body.row(q, n + 1, 0.0) or [])
                for q in body.walls for n, z in enumerate(levels)], mats)  # fmt: skip


def pointed_home(m, h):
    """The pointed openings on the ground floor of a body with sloping roofs."""
    rows = []
    for q in h.solids:
        for s in houses.SIDES:
            a, b = q.side(s)
            row = h.row_on(q, s, h.name_of(s), 1, h.line(q, s)[0], math.dist(a, b))
            rows.append((h.xy(*a), h.xy(*b), h.low + h.base, row))
    lancets(m, rows, h.mats)


def crenels(n, first=0):
    """The outline of battlements in `n` steps; with `first` 1 it begins and ends with a gap."""
    return [[k / n, 0.75 * ((k + j + first) % 2)] for k in range(n + 1) for j in (0, 1)][1:-1]


def gable_stones(m, a, b, low, mats):
    """A gable of the church: a buttress at each corner, its wall over the roof with a coping."""
    w = Wall(m, a, b, mats)
    n, eave, rise = w.len, low + 8.2, 0.72 * w.len / 2
    for s in (0.0, n - 0.9):
        w.slab(s, s + 0.9, low - 0.3, low + 3.4, 0.75, "wall")
        w.slab(s, s + 0.9, low + 3.4, low + 7.2, 0.4, "wall")
    put, at, up = m.poly, w.at, 0.45
    for s, e in ((-0.2, n / 2), (n / 2, n + 0.2)):
        z0, z1 = (eave + rise * (1 - abs(2 * q / n - 1)) for q in (s, e))
        for o, way in ((0.06, 1), (-0.3, -1)):
            face = [at(s, z0 - 0.1, o), at(e, z1 - 0.1, o), at(e, z1 + up, o), at(s, z0 + up, o)]
            put(face[::way], w.mats["wall"])
        z0, z1 = z0 + up, z1 + up
        put([at(s, z0 + 0.12, 0.12), at(e, z1 + 0.12, 0.12), at(e, z1 + 0.12, -0.36),
             at(s, z0 + 0.12, -0.36)], w.mats["trim"])  # fmt: skip
        for o, way in ((0.12, 1), (-0.36, -1)):
            face = [at(s, z0, o), at(e, z1, o), at(e, z1 + 0.12, o), at(s, z0 + 0.12, o)]
            put(face[::way], w.mats["trim"])


def buttress(w, s0, s1, low, stages):
    """A pier against a wall in stages [(its top over the ground, how far out)], each with a slope
    of dressed stone up to the next."""
    z0 = low - 0.3
    for k, (high, out) in enumerate(stages):
        after = stages[k + 1][1] if k + 1 < len(stages) else 0.0
        z, rise = low + high, 1.5 * (out - after)
        w.slab(s0, s1, z0, z, out, "wall", under=False)
        a, e, o, i = s0 - 0.05, s1 + 0.05, out + 0.08, after
        w.slab(a, e, z, z + 0.12, o, "trim")
        z += 0.12
        w.m.poly([w.at(a, z, o), w.at(e, z, o), w.at(e, z + rise, i), w.at(a, z + rise, i)],
                 w.mats["trim"])  # fmt: skip
        for s, way in ((a, 1), (e, -1)):
            w.m.poly([w.at(s, z, i), w.at(s, z, o), w.at(s, z + rise, i)][::way], w.mats["trim"])
        z0 = z


def tower_stones(m, ring, low, mats):
    """What stands on the tower's faces: buttresses at the corners, blind slits, the church's name
    over the windows of its east face, as the parish's photograph shows them."""
    mats = mats | {"slit": looks.material("limestone", "#7d7266"), "ink": looks.paint("#e6e1d6")}
    for k, (a, e) in enumerate(zip(ring, [*ring[1:], ring[0]], strict=True)):
        w = Wall(m, a, e, mats)
        n = w.len
        for s in (0.0, n - 1.0):
            buttress(w, s, s + 1.0, low, ((4.8, 1.0), (7.4, 0.8), (10.3, 0.55), (13.3, 0.3)))
        w.flat(n / 2 - 0.18, n / 2 + 0.18, low + 7.8, low + 9.2, "slit", 0.02)
        w.slab(n / 2 - 0.45, n / 2 + 0.45, low + 9.2, low + 9.5, 0.05, "trim")
        w.slab(n / 2 - 0.3, n / 2 + 0.3, low + 7.65, low + 7.8, 0.05, "trim")
        if k == 1:
            name = "First Baptist Church"
            tall = (n - 2.5) / letters.word(name, 1.0)[1]  # between the buttresses
            letters.write(w, name, tall, n / 2, low + 6.3, "ink", 0.04)
            letters.write(w, "BLOOMFIELD", 0.7 * tall, n / 2, low + 5.9, "ink", 0.04)


def church_door(m, a, e, low, mats):
    """The stones round the red doors: a lintel, a blunt arch over a field of the wall's stone, two
    small dark lights in the leaves."""
    w = Face(m, a, e, mats | {"dark": looks.paint("#2b2624")})
    mid = w.len / 2
    hole = pointed(mid, 0.98, low, low + 2.35, low + 3.45, 8)
    w.surround(hole, 0.22, 0.1, foot=low)
    w.slab(mid - 0.98, mid + 0.98, low + 2.3, low + 2.5, 0.07, "trim")
    for s in (mid - 0.42, mid + 0.42):
        w.flat(s - 0.08, s + 0.08, low + 1.45, low + 1.9, "dark", -0.1)
    w.slab(mid - 1.25, mid + 1.25, low - 0.3, low + 0.12, 0.7, "trim")


def church(m, p, b, known, road):
    at, u = b["at"], b["turn"]
    xy = lambda x, y: (at[0] + u[0] * x - u[1] * y, at[1] + u[1] * x + u[0] * y)  # noqa: E731
    box = lambda x0, x1, y0, y1: [xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]  # noqa: E731
    trim = known["trim"]
    base = {k: known[k] for k in ("wall", "trim", "roof", "door", "frame", "base")} | {
        # fmt: skip
        "front": "sw",
        "heads": "stone",
        "src": known["src"],
        "unverified": known["unverified"],
    }
    # the parish wing
    pane = {"w": 1.15, "h": 1.35}
    ends, long = (), (9.6, 12.1, 14.6, 17.1, 19.6)  # x of the windows; none at the corner
    share = lambda x: (x - 0.35) / 25.3  # noqa: E731
    row = [[share(x), "sash", pane] for x in (*ends, *long)]
    low = [
        [share(x), "double", {"h": 2.0}] if x == 14.6 else [share(x), "sash", pane]
        for x in (*ends, *long)
    ]
    rear = [[1 - k, kind, more] for k, kind, more in row]
    side = ["brick", "#a55a40"]
    wing = {"storeys": 3, "panes": [2, 2, 2, 2], "walls": {"left": side, "back": side},
            "bays": [{"side": "front", "at": share(4.0), "wide": 3.4, "deep": 0.35,
            "floors": [1, 3],
                      "shape": "square", "roof": "flat", "windows": "triple",
                      "wall": ["limestone", trim]}],
            "porches": [{"kind": "open", "side": "front", "at": share(14.6), "wide": 3.4,
                         "deep": 1.6, "roof": "gable", "posts": "pier", "steps": 2}],
            "windows": {
        "front": {"1": low, "+": row}, "back": {"+": rear}, "right": BARE["right"],
        "left": {"+": 6, "attic": []}}}  # fmt: skip
    home(m, p, b, WING, base | wing, road, 2)
    # the church itself: two gables that cross
    side = LANCET | {"w": 0.8, "h": 3.6, "sill": 2.1, "rows": 5}
    great = LANCET | {"w": 3.7, "h": 5.6, "sill": 1.6, "lights": 5, "rows": 8}
    face = {
        "1": [[0.25, "picture", side], [0.5, "picture", great], [0.75, "picture", side]],
        "attic": [],
    }
    body = home(m, p, b, CROSS,
         base | {"storeys": 1, "windows": {"front": face, "back": face, "right": BARE["right"],
                                          "left": BARE["left"]}}, road, 2)  # fmt: skip
    pointed_home(m, body)
    for a, e in (((27.85, 1.95), (42.15, 1.95)), ((42.15, 24.65), (27.85, 24.65))):
        gable_stones(m, xy(*a), xy(*e), b["low"], body.mats)
    # low rooms on both sides of the tower, the tower, the stair turrets
    mine = base | {
        "roof": "#55565a",
        "cornices": [{"kind": "cap", "sides": list(BARE)}],
        "parapet": 0.7,
        "frame": "#e4e0d8",
    }
    slit = LANCET | {"w": 0.7, "h": 1.9}
    for room in ROOMS:
        pointed_flat(
            m,
            p,
            b,
            box(*room),
            6.4,
            mine
            | {
                "floors": 1,
                "windows": {
                    # fmt: skip
                    k: [[0.5, "picture", LANCET | {"w": 1.1, "h": 2.7, "sill": 1.6, "rows": 4}]]
                    for k in ("front", "right", "back")
                },
            },
            road,
        )
    for link, mid, way in zip(LINKS, (0.57, 0.46), ("front", "back"), strict=True):
        pointed_flat(m, p, b, box(*link), 4.6, mine | {"floors": 1, "parapet": 0.4, "windows": BARE | {  # noqa: E501
            way: {"1": [[mid, "picture", slit | {"sill": 1.6}]]}}}, road)  # fmt: skip
    crown = crenels(7)
    pointed_flat(m, p, b, [xy(*q) for q in PORCH], 8.6, mine | {
        "levels": [0, 4.5], "parapet": 0.5,
        "windows": BARE | {"front": {
            "1": [[0.802, "double", {"w": 1.7, "h": 2.3, "head": "none"}]],
            "2": [[0.802, "picture", LANCET | {"w": 1.0, "h": 1.5, "sill": 0.7, "lights": 2,
                                              "low": True, "rows": 2}]]}},
        "bands": [{"z": 7.7, "color": trim, "high": 0.2, "out": 0.08,
                   "sides": ["front", "right"]}],
        "cornices": [], "parapets": [{"line": crenels(7, 1), "sides": ["front"]},
                                     {"line": crenels(3, 1), "sides": ["right"]}]},
                 road)  # fmt: skip
    bell = [
        [0.33, "picture", LANCET | {"w": 1.15, "h": 2.6, "sill": 1.3, "louvre": True, "low": True}],
        [0.67, "picture", LANCET | {"w": 1.15, "h": 2.6, "sill": 1.3, "louvre": True, "low": True}],
    ]
    ring = [[0.5, "picture", slit]]
    pair = LANCET | {"w": 1.35, "h": 3.0, "sill": 1.6, "lights": 2, "rows": 4, "low": True}
    low_pair = [[0.31, "picture", pair], [0.69, "picture", pair]]
    tower = mine | {"levels": [0, 5.6, 11.2], "parapet": 0.9,
                    "windows": {k: {"1": low_pair, "2": [], "3": bell} for k in BARE},
                    "bands": [{"z": z, "color": trim, "high": 0.3, "out": 0.1, "sides": list(BARE)}
                              for z in (0.6, 10.9, 15.9)],
                    "cornices": [], "parapets": [{"line": crown, "sides": list(BARE)}]}  # fmt: skip
    pointed_flat(m, p, b, box(*TOWER), 17.0, tower, road)
    mats = looks.of(b, mine)["mats"]
    with m.inferred(lambda mat: "ink" not in mat[1]):
        tower_stones(m, box(*TOWER), b["low"], mats)
        church_door(m, xy(*PORCH[1]), xy(*PORCH[2]), b["low"], mats | {
            "door": looks.paint(known["door"])})  # fmt: skip
    square = math.degrees(math.atan2(u[1], -u[0]))  # the way the front looks, to the degree
    for x, y, way in TURRETS:
        r, k, q = (
            2.3,
            0.94,
            1.0,
        )  # the slanting faces lean to the sides: the front is one face, its middle true
        eight = [(r, -k), (r, k), (q, r), (-q, r), (-r, k), (-r, -k), (-q, -r), (q, -r)]
        door = [[0.5, "door", LANCET | {"h": 2.7, "w": 1.05}]] if way == "front" else ring
        pointed_flat(
            m,
            p,
            b,
            [xy(x + i, y + j) for i, j in eight],
            9.6,
            mine
            | {
                # fmt: skip
                "floors": 2,
                "front": square,
                "roof": "#b9b7b0",
                "windows": BARE | {way: {"1": door, "2": ring}},
            },
            road,
        )


def hall(m, p, b, known, road, detail):
    """The hall as its look says it; its white front stands as a thick gable over the roof, a round
    ventilator behind it, a side box that is grey over its whole height above the ground floor and a
    small grey panel over it (photographs of August 2018, the box's height from the scan).
    UNVERIFIED: the sizes."""
    h = home(m, p, b, known["parts"], known, road, detail)
    grey, white = looks.paint("#8f918e"), looks.paint("#e6e8e8")
    mats = h.mats | {"board": grey, "fascia": looks.paint("#2e3032", "metal"), "cap": white}
    w = Wall(m, h.xy(32, 12.5), h.xy(18, 12.5), mats)
    w.slab(0.0, 5.0, h.low + 2.6, h.low + 2.9, 0.12, "fascia")
    with m.inferred():
        w.flat(6.0, 7.2, h.low + 7.5, h.low + 9.0, "trim", 0.03)
        w.flat(6.1, 7.1, h.low + 7.6, h.low + 8.9, "board", 0.045)
    x0, x1, y0, y1, _, top, _ = next(q for q in known["parts"] if q[:4] == [18, 27, 12.5, 16.2])
    for a, e in (((x1, y0), (x1, y1)), ((x1, y1), (x0, y1))):
        w = Wall(m, h.xy(*a), h.xy(*e), mats)
        w.flat(0, w.len, h.low + 2.6, h.low + top, "board", 0.03)
    x0, x1, y0, y1, _, eave, rise = known["parts"][0]
    f = Face(m, h.xy(x1 - 0.3, y0 + 0.3), h.xy(x1 - 0.3, y1 - 0.3), mats)
    n, eave, deep, up = f.len, h.low + eave, 2.0, 0.65
    gable = Polygon([(0, eave - 0.6), (n, eave - 0.6), (n, eave + up),
                     (n / 2, eave + up + rise * n / 2), (0, eave + up)])  # fmt: skip
    f.raised(gable, "wall", 0.12, -deep)
    for s, e, z0, z1 in ((-0.12, n / 2, 0.0, 1.0), (n / 2, n + 0.12, 1.0, 0.0)):
        z0, z1 = (eave + up + rise * n / 2 * z for z in (z0, z1))
        o, i = 0.2, -deep - 0.08
        m.poly([f.at(s, z0 + 0.12, o), f.at(e, z1 + 0.12, o), f.at(e, z1 + 0.12, i),
                f.at(s, z0 + 0.12, i)], mats["cap"])  # fmt: skip
        for q, way in ((o, 1), (i, -1)):
            m.poly([f.at(s, z0 - 0.05, q), f.at(e, z1 - 0.05, q), f.at(e, z1 + 0.12, q),
                    f.at(s, z0 + 0.12, q)][::way], mats["cap"])  # fmt: skip
    for s in (0.0, n - 0.7):
        f.slab(s, s + 0.7, h.low - 0.2, eave - 0.1, 0.14, "wall")
    f.slab(0.0, n, eave - 0.35, eave - 0.1, 0.22, "trim")
    x, y = f.at(n - 0.3, 0, -deep - 1.0)[:2]  # the ventilator at the eave
    with m.inferred():
        for r, z0, z1, mat in ((0.3, -0.3, 0.55, "fascia"), (0.4, 0.55, 0.7, "fascia")):
            m.prism([(x + r * math.cos(math.tau * k / 10), y + r * math.sin(math.tau * k / 10))
                     for k in range(10)], eave + z0, eave + z1, mats[mat], bottom=True)  # fmt: skip


def extras(m, key, low):
    """What photographs of 2018-19 show beside the looks: the orange canopy at the corner of
    786603395, the round tile on 786603404, the small hipped roof behind 786603394."""
    if key == "786603395":
        w = Wall(
            m,
            (-4.29, -359.65),
            (5.75, -377.96),
            {"tile": ("rooftile", "roof_cf7a45", "#cf7a45"), "dark": looks.paint("#27304a")},
        )
        a, b, z0, z1, o = w.len - 3.2, w.len + 1.0, low + 3.05, low + 4.35, 1.5
        put, at = m.poly, w.at
        put([at(a, z0, o), at(b, z0, o), at(b - 1.3, z1, 0.15), at(a + 1.0, z1, 0.15)],
            w.mats["tile"])  # fmt: skip
        put([at(a, z0, 0), at(a, z0, o), at(a + 1.0, z1, 0.15), at(a + 1.0, z1, 0)],
            w.mats["tile"])  # fmt: skip
        put([at(b, z0, o), at(b, z0, -2.6), at(b - 1.3, z1, -2.6), at(b - 1.3, z1, 0.15)],
            w.mats["tile"])  # fmt: skip
        w.slab(a, b, z0 - 0.35, z0, o, "dark", back=-0.05)
    if key == "786603404":
        ring = FLATS[key][0][0]
        w = Wall(m, ring[-1], ring[0], {"red": looks.paint("#8a3b33")})
        spot = [(w.len / 2 + 0.42 * math.cos(math.tau * k / 12),
                 low + 6.35 + 0.42 * math.sin(math.tau * k / 12)) for k in range(12)]  # fmt: skip
        m.poly([w.at(*q, 0.05) for q in spot], w.mats["red"])
    if key == "786603394":
        roof = ("shingle", "roof_4b4a48", "#4b4a48")
        (ax, ay), (bx, by) = (4.3, -354.5), (5.4, -347.0)
        ux, uy = 0.99, -0.145
        base = [(ax, ay), (ax - 6 * ux, ay - 6 * uy), (bx - 6 * ux, by - 6 * uy), (bx, by)]
        cx, cy = (sum(q[k] for q in base) / 4 for k in (0, 1))
        ring = list(orient(Polygon(base)).exterior.coords)[:-1]
        top = [(cx + (x - cx) * 0.3, cy + (y - cy) * 0.3, low + 9.7) for x, y in ring]
        for k in range(4):
            j = (k + 1) % 4
            m.poly([(*ring[k], low + 7.9), (*ring[j], low + 7.9), top[j], top[k]], roof)
        m.poly(top, roof)


def roof_sign(m, b):
    """The board on steel legs on the roof of 786603406, across the avenue, without its words
    (photographs of July 2018 and March 2019). UNVERIFIED: its size."""
    ring, top = b["body"][0]
    x, y = min(ring, key=lambda q: q[0] * 0.887 + q[1] * 0.462)[:2]  # the corner by the avenue
    c = Polygon(ring).centroid
    d = math.dist((x, y), (c.x, c.y))
    u = ((c.x - x) / d, (c.y - y) / d)
    a, e = ((x + u[0] * t, y + u[1] * t) for t in (1.2, 7.2))
    w = Wall(m, a, e, {"board": looks.paint("#dfe3d6", "metal"), "edge": looks.paint("#3f6b58"),
                       "iron": looks.paint("#2b2c2e", "metal")})  # fmt: skip
    n = w.len
    for s in (0.4, n / 2, n - 0.4):
        w.slab(s - 0.06, s + 0.06, top - 0.8, top + 1.0, 0.06, "iron", back=-0.06)
    w.slab(0, n, top + 0.9, top + 2.9, 0.15, "edge", back=-0.15)
    r = Wall(m, e, a, w.mats)
    for q in (w, r):
        q.flat(0.1, n - 0.1, top + 1.0, top + 2.8, "board", 0.17)


def build(m, p):
    table, road = json.loads(FILE.read_text()), p.shape("road")
    rows = {b["id"]: b for b in p.d["buildings"]}
    solid = [(Polygon(b["body"][0][0]).buffer(0), b["body"][0][1], k) for k, b in rows.items()]
    route = LineString(p.own.ROUTE)
    if "786603406" in rows:
        with m.inferred():
            roof_sign(m, rows["786603406"])
    for key in IDS:
        b = rows.get(key)
        if not b:
            continue
        known = table[key]
        if key == CHURCH:
            church(m, p, b, known, road)
            continue
        whole = Polygon(b["body"][0][0]).buffer(0)
        near = [
            (s, t) for s, t, k in solid if k != key and k not in FLATS and s.distance(whole) < 2
        ]
        for k in FLATS:  # the neighbours that stand here, as high as they are drawn
            if k in rows and k != key and Polygon(rows[k]["body"][0][0]).distance(whole) < 2:
                near += [
                    (Polygon(r or rows[k]["body"][0][0][:-1]), rows[k]["low"] + t)
                    for r, t, _ in FLATS[k]
                ]
        detail = 2 if whole.distance(route) < p.own.NEAR else 1
        if key == HALL:
            hall(m, p, b, known, road, p.own.detail(whole))
            continue
        if key in SHOPS:
            house = known["house"] | {"unverified": True}
            parts = SHOPS[key][0] or b["parts"][:1] + b["parts"][2:]
            home(m, p, b, parts, house, road, detail)
            ring = shop_ring(b)
            flat(m, p, b, ring, SHOPS[key][2], known, [], road, detail)
            if key == SHOP:  # the small black awning over its red doors
                (ax, ay), (bx, by) = ring[2], ring[3]
                w = Wall(m, *((ax + (bx - ax) * k, ay + (by - ay) * k) for k in (0.7, 0.96)), {})
                fronts.shade(w, {"color": "#1f2021", "deep": 0.9, "high": 0.55}, 0,
                             b["low"] + 3.1, 0)  # fmt: skip
            continue
        bodies = [(r or b["body"][0][0], t, q) for r, t, q in FLATS[key]]
        bodies = [(r[:-1] if r[0] == r[-1] else r, t, q) for r, t, q in bodies]
        for n, (ring, top, more) in enumerate(bodies):
            beside = [(Polygon(r), b["low"] + t) for k, (r, t, _) in enumerate(bodies) if k != n]
            flat(m, p, b, ring, top, known | more, near + beside, road, detail)
        extras(m, key, b["low"])
        if (
            key == "786603404" and known["cornices"][0]["kind"] != "cap"
        ):  # its cornice ends at the party wall, under the neighbour's
            q = known["cornices"][0]
            (ax, ay), (bx, by) = FLATS[key][0][0][-1], FLATS[key][0][0][0]
            far = ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5
            k = 1 - 0.6 * q["deep"] / far  # a cornice stands out by that much at its ends
            w = Wall(
                m, (ax, ay), (ax + (bx - ax) * k, ay + (by - ay) * k), looks.of(b, known)["mats"]
            )
            with m.inferred():
                fronts.cornice(w, q, b["low"] + 7.0, detail)
