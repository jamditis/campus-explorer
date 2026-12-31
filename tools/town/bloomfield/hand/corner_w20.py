"""Seven buildings of the square -2_0, each the kit's as its look says it (looks/-2_0.json), with
what a look cannot say: the blue chimney outside the gable of a gambrel house on Clark Street; the
the broad chimney with its dark cap and the lattice under the
porch of a house on Park Street; and on Bloomfield Avenue the white cornice and the cream board
with an oval on it of the red house, and the signboard, the white pier and the pale panel of the
garage beside it with its grey corner, the steel
door and its ramp; the mesh of a chain fence on the corner of Park Street; dark clipped hedges;
the white chimney and the evergreens of a
house with two gables.
From the street photographs of August 2018 that the looks name. The trade of the garage is
the map's; strokes stand for words that nobody read. UNVERIFIED: how far each stands out, and the
shaft of the blue chimney below the trees that hide it."""

import json
import math
from pathlib import Path

import build as town
import garden
import houses
import letters
import looks
import porches
from shapely.geometry import Point, Polygon

BLUE, YELLOW, RED, GARAGE = "s-267_30", "1289202473", "1289202477", "1289202475"
TAN, BROWN = "s-188_151", "s-296_24"
TWIN = "s-310_20"
DOG = (  # a sitting dog in dark paint, metres from the middle of the oval, each part convex
    ((-0.16, -0.3), (0.12, -0.3), (0.1, -0.05), (0.02, 0.12), (-0.08, 0.1), (-0.17, -0.12)),
    ((-0.05, 0.08), (0.03, 0.08), (0.2, 0.12), (0.2, 0.18), (0.08, 0.27), (-0.03, 0.27),
     (-0.08, 0.18)),
    ((-0.08, 0.27), (-0.12, 0.08), (-0.05, 0.06), (0.0, 0.27)),
    ((-0.16, -0.3), (-0.28, -0.22), (-0.26, -0.17), (-0.13, -0.23)),
)  # fmt: skip
IDS = (BLUE, YELLOW, RED, GARAGE, TAN, BROWN, TWIN)
PALE = ("metal", "trim_e9ebe6", "#e9ebe6")


def plaza():
    """The paved path from the pavement to the red house's right door, seen in the street, October
    2026. UNVERIFIED: how wide it is and how it bends."""
    rows = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
    b = next(q for q in rows if q["id"] == RED)
    (x, y), (ux, uy) = b["at"], b["turn"]
    ring = [(0.6, 1.1), (0.6, 2.7), (-9.6, 2.7), (-9.6, 1.1)]
    return Polygon([(x + ux * a - uy * c, y + uy * a + ux * c) for a, c in ring])


def build(m, p):
    rows, table = {b["id"]: b for b in p.d["buildings"]}, looks.table(Path(__file__).parents[1])
    for key, draw in ((BLUE, blue), (YELLOW, yellow), (RED, red), (GARAGE, garage),
                      (TAN, tan), (BROWN, brown), (TWIN, twin)):  # fmt: skip
        if key in rows:
            draw(m, p, rows[key], table[key])


def home(m, p, b, known):
    """The kit's house without its chimneys, and those [(x, y, top)]."""
    road, row = p.shape("road"), looks.shaped(b, known)
    stacks = row.get("chimneys", [])
    row = {k: v for k, v in row.items() if k != "chimneys"}
    h = houses.House(m, row, looks.home_mats(row, known), p.z,
                     lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, known).__contains__):
        h.build(2)
    return h, stacks


def wall(h, name, at, mats):
    """The wall that one sees at the share `at` of a side, and the metres along it to there."""
    s = h.side_named(name)
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * at
    q = h.owner(s, t, 1)
    a, b = q.side(s)
    return houses.Wall(h.m, h.xy(*a), h.xy(*b), h.mats | mats), t - h.line(q, s)[0], q


def blue(m, p, b, known):
    h, stacks = home(m, p, b, known)
    paint, pale = looks.material("brick", known["wall"][1]), looks.material("brick", "#c9c5ba")
    for x, y, top in stacks:
        foot = h.ground(*h.xy(x, y)) - h.low - 0.3
        for half, z0, z1 in (((0.34, 0.62), foot, 4.2), ((0.3, 0.46), 4.2, 8.7)):
            with m.inferred(lambda mat, z0=z0: z0 < 0):
                m.box(h.xy(x, y), h.u, half, h.low + z0, h.low + z1, paint)
        # the stub over the roof is pale: seen from above in Google Earth, by eye, December 2026
        m.box(h.xy(x, y), h.u, (0.3, 0.46), h.low + 8.7, h.low + top, pale, True)
        m.box(h.xy(x, y), h.u, (0.36, 0.52), h.low + top - 0.3, h.low + top - 0.12, pale, True)
    entry(h, known)
    for d in known["dormers"]:
        timbered(h, d)


def entry(h, known):
    """The small opening with cut corners round the door, and white flower boxes under the triple
    window: seen in the street, October 2026. UNVERIFIED: how wide the opening is; it is drawn as
    a shadow on the wall, not as a room."""
    lo, hi = h.extent[h.head]
    dark = looks.paint("#27405a")
    box, green, bloom = (looks.paint(c) for c in ("#f3f2ed", "#4f6b35", "#c65a72"))
    w, c, _ = wall(h, "front", (h.groups[0][0] - lo) / (hi - lo), {"dark": dark, "box": box})
    z = h.low + h.base
    a, b, d, top = 0.62, 0.95, 0.35, z + 2.62
    for e, f in ((c - b, c - a), (c + a, c + b)):
        w.flat(e, f, z, top - d, "dark", 0.012)
    ring = [(c - b, top - d), (c - b, z + 2.24), (c + b, z + 2.24), (c + b, top - d),
            (c + b - d, top), (c - b + d, top)]  # fmt: skip
    h.m.poly([w.at(*q, 0.012) for q in ring], dark)
    at = known["windows"]["front"]["1"][2][0]
    w, c, _ = wall(h, "front", at, {"box": box, "green": green, "bloom": bloom})
    w.slab(c - 1.4, c + 1.4, z + 0.42, z + 0.68, 0.3, "box", back=0.04)
    w.slab(c - 1.33, c + 1.33, z + 0.68, z + 0.8, 0.26, "green", back=0.08)
    for k in range(9):
        s = c - 1.2 + 0.3 * k
        w.slab(s - 0.07, s + 0.07, z + 0.76, z + 0.89, 0.24, "bloom", back=0.1)


def timbered(h, d):
    """White boards that spread like a fan from the foot of a dormer's gable, seen in the street,
    October 2026. UNVERIFIED: how many, and the tone of the field behind them."""
    x0, x1, _, y1, _, top = h.dormer_row(d)
    q, wide = h.main, x1 - x0
    w = houses.Wall(
        h.m,
        h.xy(x1, y1),
        h.xy(x0, y1),
        h.mats
        | {
            "beam": looks.paint("#f7f6f2"),
            "field": looks.paint("#b3cee2"),
            "shutter": looks.paint("#4b4f55", "wood"),
        },
    )
    foot, eaves = h.low + q.z(x0, y1) - 0.05, h.low + top - wide * 0.3
    peak, b = h.low + top, 0.07
    with h.m.inferred():
        for s in (0.09, wide - 0.09):
            w.slab(s - b, s + b, foot, eaves, 0.05, "beam")
        for s in (wide / 2 - 0.95, wide / 2 + 0.6):  # dark grey, beside its one window
            w.slab(s, s + 0.35, foot + 0.4, eaves - 0.25, 0.05, "shutter")
        w.slab(0.02, wide - 0.02, eaves - 0.08, eaves + 0.08, 0.045, "beam")
        c, rise, half = wide / 2, peak - eaves - 0.1, wide / 2 - 0.12
        field = [
            w.at(c - half, eaves, 0.03),
            w.at(c + half, eaves, 0.03),
            w.at(c, eaves + rise, 0.03),
        ]
        h.m.poly(field, w.mats["field"])
        for k in range(1, 8):
            t = math.pi * k / 8
            far = 1 / (abs(math.cos(t)) / half + math.sin(t) / rise)  # to the slope of the gable
            u, n = (math.cos(t), math.sin(t)), (-math.sin(t) * 0.045, math.cos(t) * 0.045)
            e = [(c + u[0] * d + n[0] * q, eaves + 0.06 + u[1] * d + n[1] * q)
                 for d, q in ((0.12, -1), (far, -1), (far, 1), (0.12, 1))]  # fmt: skip
            h.m.poly([w.at(*q, 0.05) for q in e], w.mats["beam"])


def yellow(m, p, b, known):
    h, stacks = home(m, p, b, known)
    brick, cap = looks.material("brick", "#8c4a3a"), looks.paint("#3a3634")
    for x, y, top in stacks:
        c, q = h.xy(x, y), h.main
        m.box(c, h.u, (0.36, 0.52), h.low + q.z(x, y) - 0.6, h.low + top - 0.42, brick)
        m.box(c, h.u, (0.42, 0.58), h.low + top - 0.42, h.low + top - 0.1, brick, True)
        m.box(c, h.u, (0.48, 0.64), h.low + top - 0.1, h.low + top, cap, True)
    # the panel of white laths under the four windows
    white, dark = looks.paint(known["trim"]), looks.paint("#4b4f4d")
    w, _, _ = wall(h, "front", 0.36, {"lath": white, "dark": dark})
    foot = min(h.ground(*w.at(k, 0)[:2]) for k in (0.5, 4.2)) + 0.06
    a, e, z1 = 0.45, 4.4, h.low + h.base - 0.06
    if z1 - foot > 0.2:
        w.flat(a, e, foot, z1, "dark", 0.02)
        high, wide, n = z1 - foot, 0.035, int((e - a) / 0.16)
        for k in range(-int(high / 0.16) - 1, n + 1):
            for way in (1, -1):
                s0 = a + 0.16 * k if way > 0 else e - 0.16 * k
                line = []  # a lath at 45 degrees, cut at the panel's ends
                for d0 in (0.0, high):
                    line.append((s0 + way * d0, foot + d0))
                (x0, y0), (x1, y1) = line
                for lim, sign in ((a, 1), (e, -1)):
                    if (x0 - lim) * sign < 0:
                        x0, y0 = lim, y0 + abs(lim - x0)
                    if (x1 - lim) * sign < 0:
                        x1, y1 = lim, y1 - abs(lim - x1)
                if y1 - y0 < 0.03:
                    continue
                pts = [w.at(x0, y0 - wide, 0.03), w.at(x1, y1 - wide, 0.03),
                       w.at(x1, y1 + wide, 0.03), w.at(x0, y0 + wide, 0.03)]  # fmt: skip
                m.poly(pts if way > 0 else pts[::-1], white)
        for z in (foot - 0.03, z1 - 0.03):
            w.slab(a - 0.06, e + 0.06, z, z + 0.08, 0.05, "lath")
        for s in (a - 0.06, e - 0.02):
            w.slab(s, s + 0.08, foot, z1, 0.05, "lath")
    grey = garden.leafy(looks.paint("#8b9a80"))
    with m.inferred():  # clipped round, before the laths: a photograph of August 2018
        for s in (0.7, 1.65, 2.6, 3.5):
            at = w.at(s, 0, 0.75)[:2]
            garden.bush(m, at, p.z(*at) - 0.15, 0.52, 0.95, grey, 0)


def red(m, p, b, known):
    h, stacks = home(m, p, b, known)
    for x, y, top in stacks:
        h.chimney(x, y, top)
    up = known["windows"]["front"]["2"]
    w, s, _ = wall(h, "front", (up[0][0] + up[1][0]) / 2, {
        "board": looks.paint("#d9d2ac"), "rim": looks.paint("#e9e3c4"),
        "oval": looks.paint("#e2b79a"), "ink": looks.paint("#5a2f2a")})  # fmt: skip
    z = h.low + h.base + h.storey(h.main)
    w.slab(-0.12, w.len, z - 0.2, z - 0.02, 0.16, "trim")
    low_part, _, _ = wall(h, "front", 0.85, {})
    low_part.slab(0, low_part.len + 0.12, z - 0.2, z - 0.02, 0.16, "trim")
    lo, hi = h.extent[h.head]
    for t, _ in h.groups:  # the shutters beside the doors
        v, c, _ = wall(h, "front", (t - lo) / (hi - lo), {})
        for e in (c - 0.98, c + 0.62):
            v.slab(e, e + 0.36, h.low + h.base + 0.05, h.low + h.base + 2.15, 0.05, "shutter")
    nook(h, known)
    v, c, _ = wall(h, "front", known["windows"]["front"]["1"][1][0], {})
    foot = h.low + h.base + 0.02  # the small iron rail before the glazed door in the middle
    for q in (foot, foot + 0.9):
        v.slab(c - 0.62, c + 0.62, q, q + 0.04, 0.22, "iron", back=0.18)
    for k in range(10):
        q = c - 0.62 + 1.22 * k / 9
        v.slab(q, q + 0.02, foot, foot + 0.9, 0.21, "iron", back=0.19)
    for q in (c - 0.62, c + 0.6):
        for g in (foot, foot + 0.9):
            v.slab(q, q + 0.02, g, g + 0.04, 0.2, "iron")
    with m.inferred():  # clipped, low, between the left door and the path
        garden.hedge(m, w.at(0.9, 0, 5.0)[:2], w.at(w.len - 1.2, 0, 5.0)[:2], p.z, 0.7, 0.7)
    a, e, z0, z1 = s - 1.7, s + 1.7, z + 0.1, z + 0.62
    w.slab(a, e, z0, z1, 0.06, "board")
    for q in (z0, z1 - 0.07):
        w.slab(a - 0.04, e + 0.04, q, q + 0.07, 0.09, "rim")
    for size, out, mat in ((1.0, 0.1, "rim"), (0.86, 0.11, "oval")):
        m.poly([w.at(s + 0.42 * size * math.cos(k * math.tau / 20),
                     z0 + 0.42 + 0.5 * size * math.sin(k * math.tau / 20), out)
                for k in range(20)], w.mats[mat])  # fmt: skip
    for part in DOG:  # the name on the board: nobody has read it
        m.poly([w.at(s + x, z0 + 0.42 + y, 0.12) for x, y in part], w.mats["ink"])


def nook(h, known):
    """The right wall of the red house: brown brick on the low block in front, round its one window,
    and further back a low glazed box with white frames under a small red pent roof: seen in the
    street, October 2026. UNVERIFIED: the sizes of the box."""
    at, brick = known["windows"]["right"]["1"][0][0], looks.material(*known["walls"]["front.1"])
    w, c, _ = wall(h, "right", at, {"brick": brick})
    z0, z1 = h.low + h.base, h.low + 3.3
    a, b = c - 0.62, c + 0.62
    for s0, s1, q0, q1 in ((0, a, z0, z1), (b, w.len, z0, z1), (a, b, z0, z0 + 0.66),
                           (a, b, z0 + 2.42, z1)):  # fmt: skip
        w.flat(s0, s1, q0, q1, "brick", 0.015)
    w, c, _ = wall(h, "right", 0.72, {"wall": looks.material("siding", "#efeeea"),
                                      "roof": looks.paint("#8a2f30")})  # fmt: skip
    w.mats.pop("shutter", None)
    spec = {"wide": 2.4, "deep": 0.8, "shape": "square", "roof": "hip", "rise": 0.45,
            "windows": "picture"}  # fmt: skip
    foot = h.ground(*w.at(c, 0, 0.8)[:2]) - 0.3
    z0 = h.low + h.base
    with h.m.inferred():
        porches.bay_window(w, c, z0, z0 + 2.5, spec, h.look | {"panes": [1, 1, 1, 1]}, 2, 1, foot)


def garage(m, p, b, known):
    look, me = looks.of(b, known), Polygon(b["body"][0][0]).buffer(0)
    near = [(q, r["body"][0][1]) for r in p.d["buildings"] if r["id"] != GARAGE
            for q in [Polygon(r["body"][0][0]).buffer(0)] if q.distance(me) < 2]  # fmt: skip
    town.block(m, p, b, known, look, near, p.shape("road"), 2)
    ring, low = b["body"][0][0], b["low"]
    # the look's front is two walls side by side: the one to the north-west, 5.4 m of its 16, and
    # the one along the avenue, from the corner to the red house
    nw, a, c = ring[1], ring[2], ring[3]
    w = houses.Wall(m, a, c, look["mats"] | {
        "garage": looks.paint(known["garage"], "metal"),
        "steel": looks.paint(known["door"], "metal"), "red": looks.paint("#a3323c", "metal"),
        "grey": looks.material("brick", "#8f9390"), "wood": looks.paint("#8a7358", "wood"),
        "white": looks.paint("#d9dcd8"),
        "board": PALE, "line": looks.paint("#8f938c", "metal"),
        "ink": looks.paint("#5d6462", "metal")})  # fmt: skip
    foot = min(p.z(*a), p.z(*c)) - 0.2
    (_, _, more), (s0, _, more0), (s1, _, more1) = known["windows"]["front"]["1"]
    s0, s1 = 16.02 * s0 - 5.405 + more0["w"] / 2, 16.02 * s1 - 5.405 - more1["w"] / 2
    w.slab(s0 + 0.03, s1 - 0.03, foot, low + 3.18, 0.05, "white")
    # the corner toward Park Street: grey painted brick, one steel door over a wooden ramp
    w.flat(0.0, 1.38, foot, low + 3.2, "grey", 0.012)
    w.slab(0.12, 1.22, low + 0.18, low + 2.32, 0.03, "line")
    w.flat(0.18, 1.16, low + 0.2, low + 2.26, "steel", 0.04)
    w.flat(1.02, 1.08, low + 1.15, low + 1.3, "ink", 0.05)
    g0, g1 = (p.z(*w.at(0.67, 0, o)[:2]) for o in (0.6, 2.0))
    top = [w.at(0.08, low + 0.2), w.at(0.08, low + 0.2, 0.6), w.at(1.26, low + 0.2, 0.6),
           w.at(1.26, low + 0.2)]  # fmt: skip
    m.poly(top, w.mats["wood"])
    m.poly([w.at(0.08, low + 0.2, 0.6), w.at(0.08, g1 + 0.02, 2.0), w.at(1.26, g1 + 0.02, 2.0),
            w.at(1.26, low + 0.2, 0.6)], w.mats["wood"])  # fmt: skip
    for s, turn in ((0.08, 1), (1.26, -1)):
        line = [w.at(s, foot), w.at(s, g0 - 0.1, 0.6), w.at(s, g1, 2.0), w.at(s, low + 0.2, 0.6),
                w.at(s, low + 0.2)]  # fmt: skip
        m.poly(line[::turn], w.mats["wood"])
    side = houses.Wall(m, nw, a, w.mats)  # its second bay, next to the corner
    c0 = 16.02 * known["windows"]["front"]["1"][0][0]
    c0, c1 = c0 - more["w"] / 2 - 0.05, c0 + more["w"] / 2 + 0.05
    for s0, s1, z0 in ((0, c0, foot), (c0, c1, low + more["h"] + 0.05), (c1, 4.42, foot),
                       (4.42, 6.33, low + 2.78), (6.33, side.len, foot)):  # fmt: skip
        side.flat(s0, s1, z0, low + 3.2, "grey", 0.012)
    yard(m, p, houses.Wall(m, ring[4], ring[0], w.mats), low, foot)
    side.flat(4.5, 6.25, foot, low + 2.7, "garage", 0.02)
    for q in (4.42, 6.25):
        side.slab(q, q + 0.08, foot, low + 2.78, 0.05, "line")
    side.slab(4.42, 6.33, low + 2.7, low + 2.78, 0.05, "line")
    for z in (0.7, 1.35, 2.0):
        side.flat(4.5, 6.25, low + z, low + z + 0.025, "ink", 0.03)
    # the dark shingled slope round the head of the walls
    tile, line = ("shingle", "roof_3b3d40", "#3b3d40"), ring[:4]
    normals = [houses.Wall(m, *e, {}).n for e in zip(line, line[1:], strict=False)]
    edge = []
    for k, q in enumerate(line):
        n0, n1 = normals[max(k - 1, 0)], normals[min(k, len(normals) - 1)]
        c = 0.55 / (1 + n0[0] * n1[0] + n0[1] * n1[1])
        edge.append((q[0] + (n0[0] + n1[0]) * c, q[1] + (n0[1] + n1[1]) * c))
    z0, z1 = low + 3.32, low + 4.42
    for (q, r), (e, f) in zip(zip(line, line[1:], strict=False),
                              zip(edge, edge[1:], strict=False), strict=True):  # fmt: skip
        m.poly([(*e, z0), (*f, z0), (*r, z1), (*q, z1)], tile)
        m.poly([(*e, z0 - 0.14), (*f, z0 - 0.14), (*f, z0), (*e, z0)], w.mats["red"])
        m.poly([(*q, z0 - 0.14), (*r, z0 - 0.14), (*f, z0 - 0.14), (*e, z0 - 0.14)],
               w.mats["white"])  # fmt: skip
    m.poly([(*line[-1], z0 - 0.14), (*line[-1], z1), (*edge[-1], z0), (*edge[-1], z0 - 0.14)][::-1],
           w.mats["white"])  # fmt: skip
    s = w.len * 0.53
    w.slab(s - 1.5, s + 1.5, low + 3.14, low + 4.36, 0.62, "board")
    with m.inferred():
        letters.fill(w, s - 1.4, s + 1.4, low + 3.92, low + 4.26, "ink", 0.635, "AUTO REPAIR", 0.75)
        for z in (3.6, 3.3):
            letters.strokes(w, s - 1.4, s + 1.4, low + z, low + z + 0.24, "ink", 0.635, 0.75)
    w.flat(s - 1.5, s + 1.5, low + 3.16, low + 3.24, "ink", 0.625)


def yard(m, p, w, low, foot):
    """The long wall that shows from Park Street: white paint that peels, and before it an old fuel
    pump and drums, seen in the street, October 2026; the pipes at its end from the street
    photograph of August 2018. UNVERIFIED: the places of all of them."""
    with m.inferred():
        for k in range(26):
            s, z = w.len * ((k * 0.618) % 1), low + 0.3 + 3.4 * ((k * k * 0.377) % 1)
            r = 0.12 + 0.2 * ((k * 0.23) % 1)
            ring = [(min(max(s + r * (1 + 0.4 * math.sin(i * 2.3 + k)) * math.cos(i * 1.047), 0),
                         w.len), z + 0.6 * r * math.sin(i * 1.047)) for i in range(6)]  # fmt: skip
            m.poly([w.at(*q, 0.008) for q in ring], looks.paint("#c4c3bb"))
        for k in range(4):
            s = w.len - 0.25 - 0.17 * k
            w.slab(s - 0.045, s + 0.045, foot, low + 5.9, 0.12, "white", back=0.03)
        at = w.at(w.len * 0.52, 0, 1.3)[:2]
        z = p.z(*at)
        m.box(at, w.u, (0.3, 0.22), z - 0.1, z + 1.35, looks.paint("#8f3a34", "metal"))
        m.box(at, w.u, (0.24, 0.23), z + 0.85, z + 1.2, w.mats["board"])
        m.box(at, w.u, (0.33, 0.25), z + 1.35, z + 1.42, w.mats["ink"])
        for k, tone in enumerate(("#3c5a78", "#4a4d4e", "#7a4a36")):
            at = w.at(w.len * 0.6 + 0.68 * k, 0, 1.0 + 0.2 * (k % 2))[:2]
            z = p.z(*at)
            ring = [(at[0] + 0.29 * math.cos(i * math.tau / 12),
                     at[1] + 0.29 * math.sin(i * math.tau / 12)) for i in range(12)]  # fmt: skip
            m.prism(ring, z - 0.1, z + 0.88, looks.paint(tone, "metal"))


def tan(m, p, b, known):
    """Its chain fence has its mesh and a post at the end of each piece."""
    h, stacks = home(m, p, b, known)
    for x, y, top in stacks:
        h.chimney(x, y, top)
    for q in known["fences"]:
        if q["kind"] == "chain":
            mesh(h, q, h.side_named(q["side"]))
    # the tan stone goes round the right side for two metres, round one window: seen in the
    # street, view of 2018
    at = known["windows"]["right"]["1"][0][0]
    w, c, _ = wall(h, "right", at, {"tan": looks.material(*known["split"][1]["wall"])})
    z0, z1 = h.low + h.base, h.low + 3.4
    a, b, end = c - 0.62, c + 0.62, max(c + 0.95, 2.2)
    for s0, s1, q0, q1 in ((0, a, z0, z1), (b, end, z0, z1), (a, b, z0, z0 + 0.65),
                           (a, b, z0 + 2.42, z1)):  # fmt: skip
        w.flat(max(s0, 0), s1, q0, q1, "tan", 0.015)


def mesh(h, spec, s):
    """Wires both ways between the rails of a chain fence of the kit (porches.fence)."""
    lo, hi = h.extent[s]
    flat, sign, out = s in "sn", h.sign(s), 1 if s in "ne" else -1
    d = h.wall_line(h.owner(s, (lo + hi) / 2, 1), s) + out * spec["out"]
    spot = lambda t: h.xy(*((sign * t, d) if flat else (d, sign * t)))  # noqa: E731
    a, b = (lo + (hi - lo) * spec[k] for k in ("from", "to"))
    gate = lo + (hi - lo) * spec["gate"] if "gate" in spec else None
    runs = [(a, b)] if gate is None else [(a, gate - 0.7), (gate + 0.7, b)]
    mat, high = h.solid("#8f9496", "chain"), spec["high"]
    along = h.u if flat else h.v
    for c, e in runs:
        z = h.ground(*spot(e))
        h.m.box(spot(e), along, (0.04, 0.04), z - 0.2, z + high, mat)
        n = max(1, round((e - c) / 2.4))
        for k in range(n):
            q0, q1 = c + (e - c) * k / n, c + (e - c) * (k + 1) / n
            z = h.ground(*spot((q0 + q1) / 2)) + 0.18
            w, tall, step = houses.Wall(h.m, spot(q0), spot(q1), {}), high - 0.3, 0.14
            for i in range(-int(tall / step), int(w.len / step) + 1):
                s0 = i * step
                x0, x1 = max(s0, 0.0), min(s0 + tall, w.len)
                if x1 - x0 < 0.05:
                    continue
                for way in (1, -1):
                    z0, z1 = (x0 - s0, x1 - s0) if way > 0 else (tall - x0 + s0, tall - x1 + s0)
                    ring = [w.at(x0, z + z0 - 0.006), w.at(x1, z + z1 - 0.006),
                            w.at(x1, z + z1 + 0.006), w.at(x0, z + z0 + 0.006)]  # fmt: skip
                    h.m.poly(ring, mat)
                    h.m.poly(ring[::-1], mat)


def brown(m, p, b, known):
    """The low hedge before its glazed porch, seen in the street, October 2026. UNVERIFIED: how
    high it is and where it ends."""
    h, stacks = home(m, p, b, known)
    for x, y, top in stacks:
        h.chimney(x, y, top)
    lo, hi = h.extent[h.head]
    w, c, _ = wall(h, "front", (h.groups[0][0] - lo) / (hi - lo), {})
    out = max(q.x1 for q in h.parts) - h.wall_line(h.main, "e") + 0.6  # before the porch
    with m.inferred():
        for e, f in ((0.2, c - 1.0), (c + 1.0, w.len - 0.2)):
            garden.hedge(m, w.at(e, 0, out)[:2], w.at(f, 0, out)[:2], p.z, 0.6, 0.65)


def twin(m, p, b, known):
    """The white stub of a chimney at the right end of the roof, seen from above in Google Earth, by
    eye, December 2026; five narrow evergreens before the porch, seen in the street, October 2026.
    UNVERIFIED: where each of them stands."""
    h, stacks = home(m, p, b, known)
    h.mats = h.mats | {"chimney": looks.material("brick", "#e4e1d8")}
    for x, y, top in stacks:
        h.chimney(x, y, top)
    w, _, _ = wall(h, "front", 0.5, {})
    with m.inferred():
        for s in (0.09, 0.25, 0.41, 0.76, 0.92):
            at = w.at(w.len * s, 0, 3.6)[:2]
            garden.bush(m, at, p.z(*at) - 0.8, 0.45, 3.0)  # a tall one begins over its foot
