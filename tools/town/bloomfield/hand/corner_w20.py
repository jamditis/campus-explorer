"""Four buildings of the square -2_0, each the kit's as its look says it (looks/-2_0.json), with
what a look cannot say: the blue chimney outside the gable of a gambrel house on Clark Street; the
yellow shutters of a gable window, the broad chimney with its dark cap and the lattice under the
porch of a house on Park Street; and on Bloomfield Avenue the white cornice and the cream board
with an oval on it of the red house, and the signboard, the white pier and the pale panel of the
garage beside it. From the street photographs of August 2018 that the looks name; the boards have
no names on them. UNVERIFIED: how far each stands out, and the shaft of the blue chimney below the
trees that hide it."""

import math
from pathlib import Path

import build as town
import houses
import looks
from shapely.geometry import Point, Polygon

BLUE, YELLOW, RED, GARAGE = "s-267_30", "1289202473", "1289202477", "1289202475"
IDS = (BLUE, YELLOW, RED, GARAGE)
PALE = ("metal", "trim_e9ebe6", "#e9ebe6")


def build(m, p):
    rows, table = {b["id"]: b for b in p.d["buildings"]}, looks.table(Path(__file__).parents[1])
    for key, draw in ((BLUE, blue), (YELLOW, yellow), (RED, red), (GARAGE, garage)):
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
    paint = looks.material("brick", known["wall"][1])
    for x, y, top in stacks:
        foot = h.ground(*h.xy(x, y)) - h.low - 0.3
        for half, z0, z1 in (((0.34, 0.62), foot, 4.2), ((0.3, 0.46), 4.2, top)):
            with m.inferred(lambda mat, z0=z0: z0 < 0):
                m.box(h.xy(x, y), h.u, half, h.low + z0, h.low + z1, paint)
        m.box(h.xy(x, y), h.u, (0.36, 0.52), h.low + top - 0.3, h.low + top - 0.12, paint, True)
    for d in known["dormers"]:
        timbered(h, d)


def timbered(h, d):
    """Dark timbers on the white face of a gabled dormer. Seen in the street, October 2026: half
    timbered, white. UNVERIFIED: their number, places and colour."""
    x0, x1, _, y1, _, top = h.dormer_row(d)
    q, wide = h.main, x1 - x0
    w = houses.Wall(h.m, h.xy(x1, y1), h.xy(x0, y1), h.mats | {"beam": looks.paint("#4a3a30")})
    foot, eaves = h.low + q.z(x0, y1) - 0.05, h.low + top - wide * 0.3
    peak, b = h.low + top, 0.07
    with h.m.inferred():
        for s in (0.09, wide - 0.09):
            w.slab(s - b, s + b, foot, eaves, 0.04, "beam")
        w.slab(0.02, wide - 0.02, eaves - 0.08, eaves + 0.08, 0.045, "beam")
        for k in (-0.22, 0.0, 0.22):
            high = eaves + (peak - eaves) * (1 - abs(k) * 2) - 0.1
            w.slab(wide * (0.5 + k) - b, wide * (0.5 + k) + b, eaves, high, 0.04, "beam")


def yellow(m, p, b, known):
    h, stacks = home(m, p, b, known)
    brick, cap = looks.material("brick", "#8c4a3a"), looks.paint("#3a3634")
    for x, y, top in stacks:
        c, q = h.xy(x, y), h.main
        m.box(c, h.u, (0.36, 0.52), h.low + q.z(x, y) - 0.6, h.low + top - 0.42, brick)
        m.box(c, h.u, (0.42, 0.58), h.low + top - 0.42, h.low + top - 0.1, brick, True)
        m.box(c, h.u, (0.48, 0.64), h.low + top - 0.1, h.low + top, cap, True)
    at, _, more = known["windows"]["front"]["attic"][0]
    tint = {"shutter": ("wood", "trim_" + more["shutters"][1:], more["shutters"])}
    lo, hi = h.extent[h.head]
    q, s = h.main, h.head
    w = houses.Wall(m, *(h.xy(*e) for e in q.side(s)), h.mats | tint)
    c, z = lo + (hi - lo) * at - h.line(q, s)[0], h.low + q.low + more["sill"]
    half = more.get("w", 0.75) / 2 + 0.12
    for e in (c - half - 0.36, c + half):
        w.slab(e, e + 0.36, z - 0.05, z + more["h"] + 0.05, 0.06, "shutter")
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


def red(m, p, b, known):
    h, stacks = home(m, p, b, known)
    for x, y, top in stacks:
        h.chimney(x, y, top)
    up = known["windows"]["front"]["2"]
    w, s, _ = wall(h, "front", (up[0][0] + up[1][0]) / 2, {
        "board": looks.paint("#d9d2ac"), "rim": looks.paint("#e9e3c4"),
        "oval": looks.paint("#e2b79a")})  # fmt: skip
    z = h.low + h.base + h.storey(h.main)
    w.slab(-0.12, w.len, z - 0.2, z - 0.02, 0.16, "trim")
    a, e, z0, z1 = s - 1.7, s + 1.7, z + 0.1, z + 0.62
    w.slab(a, e, z0, z1, 0.06, "board")
    for q in (z0, z1 - 0.07):
        w.slab(a - 0.04, e + 0.04, q, q + 0.07, 0.09, "rim")
    for size, out, mat in ((1.0, 0.1, "rim"), (0.82, 0.11, "oval")):
        m.poly([w.at(s + 0.27 * size * math.cos(k * math.tau / 20),
                     z1 + 0.16 + 0.34 * size * math.sin(k * math.tau / 20), out)
                for k in range(20)], w.mats[mat])  # fmt: skip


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
        "pale": looks.paint("#c9cabf", "metal"), "white": looks.paint("#d9dcd8"),
        "board": PALE, "line": looks.paint("#8f938c", "metal"),
        "ink": looks.paint("#5d6462", "metal")})  # fmt: skip
    foot = min(p.z(*a), p.z(*c)) - 0.2
    (_, _, _), (s0, _, more0), (s1, _, more1) = known["windows"]["front"]["1"]
    s0, s1 = 16.02 * s0 - 5.405 + more0["w"] / 2, 16.02 * s1 - 5.405 - more1["w"] / 2
    w.slab(s0 + 0.03, s1 - 0.03, foot, low + 3.18, 0.05, "white")
    w.slab(0.12, 1.2, foot, low + 2.3, 0.04, "pale")
    for k in range(1, 9):
        w.flat(0.12, 1.2, low + 0.26 * k, low + 0.26 * k + 0.02, "line", 0.045)
    side = houses.Wall(m, nw, a, w.mats)  # its second bay, next to the corner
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
        m.poly([(*e, z0 - 0.14), (*f, z0 - 0.14), (*f, z0), (*e, z0)], w.mats["white"])
        m.poly([(*q, z0 - 0.14), (*r, z0 - 0.14), (*f, z0 - 0.14), (*e, z0 - 0.14)],
               w.mats["white"])  # fmt: skip
    m.poly([(*line[-1], z0 - 0.14), (*line[-1], z1), (*edge[-1], z0), (*edge[-1], z0 - 0.14)][::-1],
           w.mats["white"])  # fmt: skip
    s = w.len * 0.53
    w.slab(s - 1.5, s + 1.5, low + 3.14, low + 4.36, 0.62, "board")
    for z, half in ((3.98, 0.7), (3.72, 1.2), (3.54, 1.1), (3.36, 1.0)):  # lines, no words
        w.flat(s - half, s + half, low + z, low + z + 0.07, "ink", 0.625)
    w.flat(s - 1.5, s + 1.5, low + 3.16, low + 3.24, "ink", 0.625)
