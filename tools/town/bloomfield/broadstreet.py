"""Broad Street from Park Avenue to the north edge of the map: no wooden poles and no wires, but
grey steel lamps with banners; the masts of the signals at Belleville Avenue; the signs, one by one
with their words; the hedges, the round shrubs and the board of the offices on the west side; the
high school's sign with its screen, its flagpole, its bench and its bronze tiger. All seen in the
street, December 2026; every place within about 4 m along the street.

A place here is (s, v): metres along the street's line (streetlines.Way, which runs north), and
metres to the west (v > 0) or east (v < 0) of it. UNVERIFIED: the kinds of the trees but for the
pine and the cedar; what the banners show; the lamps on the east side north of the junction."""

import math

import furniture
import garden
import looks
import streetlines
from letters import word, write
from parkavenue import facing, panel
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

WAY = streetlines.Way("Broad Street")
FROM, TO = 360, 741  # what stands along this run is all named here
JUNCTION = (51.9, 360.5)
CURB = {  # metres from the line to the curb: [(s, metres)]
    1: [(360, 8.2), (456, 8.3), (462, 9.2), (480, 6.0), (522, 5.8), (738, 7.4)],
    -1: [(360, 6.9), (432, 7.2), (456, 7.1), (462, 9.6), (474, 9.4), (480, 8.4), (522, 9.0),
         (570, 7.6),
         (738, 7.5)],
}  # fmt: skip
# strips of grass at the west curb
GRASS = [(400, 420), (426, 449), (554, 577), (583, 596), (613, 627), (636, 648), (658, 677)]
PAVED = [(480, 548, 5.0, 17.0)]  # the walk runs from the curb to the walls of the shops
TREES = [  # (s, v), kind, height, crown
    ((649.7, 10.3), "WhitePine", 10.5, 4.6),  # a flat-topped cedar
    ((640.3, -12.1), "WhitePine", 13.0, 4.2),
    ((421.7, 9.1), "PinOak", 12.5, 4.4),
    ((409.1, 9.0), "PinOak", 15.3, 4.7),
    ((395.0, 8.8), "PinOak", 13.0, 4.4),
]
BARE = ["HoneyLocust", "PinOak", "RedMaple", "LondonPlane"]
LAMPS = [  # (s, side), banner, the plate of a small solar panel
    ((640, 1), "dark", True), ((582, 1), "dark", True), ((518, 1), "dark", False),
    ((457, 1), "red", False), ((378, 1), "red", False),
    ((600, -1), "dark", False), ((557, -1), "dark", False), ((443, -1), "red", False),
    ((398, -1), "red", False),
]  # fmt: skip
MASTS = [((455.0, 8.3), (455.0, 0.0)), ((465.5, 15.0), (474.0, 14.6)), ((481.5, -9.6), (481.5, 0))]
SHRUBS = [  # kind, (s, v), scale
    # before the two apartment houses beside their drive
    *(("shrub_low", (s, 10.6), 1.1) for s in (614, 616, 618, 620, 622, 624, 641, 643, 645.5)),
    ("shrub_round", (631.5, 12.4), 1.5), ("shrub_round", (653, 12.6), 1.9),
    ("arborvitae", (612.5, 11.8), 0.62),
    # before the tall one
    ("shrub_tall", (605.6, 11.6), 2.1), ("shrub_low", (610, 10.7), 1.1),
    *(("arborvitae", (s, 11.8), 0.6) for s in (594.4, 595.6, 596.8)),
    # before the offices: pampas grass and clipped balls
    *(("hydrangea", (s, 10.6), 1.35) for s in (590.4, 591.9, 593.2)),
    *(("shrub_round", (s, 11.4), 1.15) for s in (572.6, 574.1, 575.6, 577.2, 580.4, 582.0, 586.6)),
    # round the board of the car park
    *(("shrub_round", (s, 12.9), 0.7) for s in (554.2, 555.4, 562.2, 563.6)),
    # the lawn of the school
    ("shrub_round", (462.4, 18.4), 2.0), ("shrub_round", (459.6, 20.4), 2.6),
    ("shrub_round", (454.6, 18.6), 1.9), ("shrub_low", (456.0, 15.4), 1.5),
]  # fmt: skip
HEDGES = [  # from, to (s, v), height
    ((615, 12.6), (627, 12.6), 0.9), ((641, 12.8), (650, 12.8), 0.9),
    ((602, 11.2), (603.6, 11.2), 0.9), ((607.6, 11.8), (611, 11.8), 0.9),
    ((436, 13.4), (450.5, 13.4), 1.0),
]  # fmt: skip
NO_CARS = [(1, 365, 452), (-1, 365, 440), (1, 478, 497)]  # nobody parks there
PROPS = [  # kind, (s, metres behind the west curb)
    ("sign_no_parking", (622, 0.6)), ("sign_no_parking", (614, 0.6)),
    ("sign_school", (561.5, 0.7)), ("hydrant_yellow", (415, 0.8)),
    ("mailbox_street", (391, 0.9)), ("cart_bin", (380.4, 1.2)),
]  # fmt: skip
WHITE, RED, BLUE, INK = "#ecebe6", "#a8272c", "#2c5a94", "#1d1e1f"
YELLOW, ORANGE, GREEN, GOLD = "#e0b429", "#d8822c", "#2f6b44", "#d9b45a"
SIGNS = [  # (s, metres behind the west curb), plates from the top: foot, height, width, colour,
    # words [(text, height of its capitals, over the plate's foot, ink)]
    ((552.5, 0.7), [
        (2.75, 0.62, 0.62, BLUE, [("H", 0.34, 0.2, WHITE)]),
        (2.27, 0.44, 0.32, WHITE, [("NO", 0.07, 0.3, RED), ("PARKING", 0.05, 0.2, RED)]),
        (1.78, 0.45, 0.32, WHITE, [("TWO", 0.05, 0.33, GREEN), ("HOUR", 0.05, 0.24, GREEN),
                                   ("PARKING", 0.045, 0.15, GREEN)])]),
    ((531, 0.7), [
        (2.4, 0.62, 0.62, WHITE, [("DO NOT", 0.1, 0.44, RED), ("BLOCK", 0.12, 0.26, RED),
                                  ("DRIVEWAY", 0.07, 0.1, RED)]),
        (1.9, 0.45, 0.32, WHITE, [("ONE", 0.06, 0.32, GREEN), ("HOUR", 0.06, 0.22, GREEN),
                                  ("PARKING", 0.045, 0.12, GREEN)])]),
    ((514, 0.7), [
        (2.4, 0.5, 0.4, WHITE, [("ONE", 0.07, 0.36, GREEN), ("HOUR", 0.07, 0.24, GREEN),
                                ("PARKING", 0.055, 0.12, GREEN)])]),
    ((501.6, 0.6), [
        (3.15, 0.5, 0.52, BLUE, [("506", 0.19, 0.16, GOLD)]),
        (2.8, 0.32, 0.5, BLUE, [("<->", 0.16, 0.09, GOLD)]),
        (1.86, 0.9, 0.62, WHITE, [("NO LEFT", 0.075, 0.78, INK), ("TURN", 0.075, 0.67, INK),
                                  ("OVER", 0.06, 0.2, INK), ("11'-8\"", 0.11, 0.05, INK)])]),
    ((489.4, 0.6), [
        (3.0, 0.66, 0.6, BLUE, [("H", 0.34, 0.22, WHITE)]),
        (1.75, 1.1, 0.42, WHITE, [("Bus Stop", 0.055, 0.56, BLUE), ("mybus", 0.06, 0.08, RED)])]),
    ((483.2, 0.7), [
        (2.3, 0.3, 0.55, YELLOW, []),
        (1.55, 0.7, 0.66, WHITE, [("IT'S THE LAW", 0.045, 0.6, RED),
                                  ("MOTORISTS MUST", 0.04, 0.5, INK), ("STOP", 0.12, 0.31, RED),
                                  ("FOR PEDESTRIANS", 0.04, 0.2, INK),
                                  ("IN CROSSWALK", 0.04, 0.1, INK)])]),
    ((434, 0.8), [
        (2.95, 0.3, 0.6, BLUE, [("SOUTH", 0.13, 0.09, GOLD)]),
        (2.28, 0.6, 0.62, BLUE, [("509", 0.22, 0.2, GOLD)])]),
    ((402, 0.9), [(2.2, 0.72, 0.62, WHITE, [])]),
    *(((s, 0.7), [
        (2.45, 0.46, 0.31, WHITE, [("NO", 0.07, 0.33, RED), ("PARKING", 0.05, 0.22, RED),
                                   ("ANY TIME", 0.04, 0.1, RED)]),
        (1.9, 0.5, 0.34, YELLOW, [("STOP", 0.07, 0.37, INK), ("DROP", 0.07, 0.24, INK),
                                  ("& GO", 0.07, 0.1, INK)])]) for s in (425, 394, 366)),
]  # fmt: skip
BARS = [((501.6, 0.6), 2.37), ((402, 0.9), 2.58)]  # rings of red with a bar: no turn


def edge(side, s):
    """Metres from the street's line to its curb on one side."""
    row = CURB[side]
    for (a, v), (b, w) in zip(row, row[1:], strict=False):
        if s <= b:
            return v + (w - v) * max(0.0, (s - a) / (b - a))
    return row[-1][1]


def band(s0, s1, v0, v1):
    """The ground between `v0` and `v1` metres behind the west curb."""
    n = max(1, round((s1 - s0) / 5))
    row = [s0 + (s1 - s0) * k / n for k in range(n + 1)]
    off = [edge(1, s) for s in row]
    ring = [WAY.at(s, e + v0) for s, e in zip(row, off, strict=True)]
    ring += [WAY.at(s, e + v1) for s, e in reversed(list(zip(row, off, strict=True)))]
    return Polygon(ring).buffer(0)


def redraw(d):
    """The ground layers `d` with the strips of grass at the curb and the walk before the shops."""
    if not d["road"].intersects(Point(WAY.at(500, 0)).buffer(150)):
        return d
    road = d["road"] | d["yellow"] | d["white"]
    walk = unary_union([Polygon([WAY.at(a, v0), WAY.at(b, v0), WAY.at(b, v1), WAY.at(a, v1)])
                        for a, b, v0, v1 in PAVED])  # fmt: skip
    walk = walk.difference(road) & d["lawn"]
    d["lawn"], d["pave"] = d["lawn"].difference(walk), d["pave"] | walk
    green = unary_union([band(a, b, 0.0, 1.35) for a, b in GRASS]) & d["pave"]
    d["pave"], d["lawn"] = d["pave"].difference(green), d["lawn"] | green
    return d


def grown(d):
    """Bare trees all along the street, but for one pine and one cedar."""
    kinds = d["kinds"]
    rows = [(WAY.at(*q), *more) for q, *more in TREES]
    if any(k not in kinds for _, k, *_ in rows) or any(k not in kinds for k in BARE):
        return
    near = WAY.path([(FROM, 0), (TO - 1, 0)]).buffer(30)
    free = [WAY.at(s, side * (edge(side, s) + 0.7)) for (s, side), *_ in LAMPS]
    free += [WAY.at(*a) for a, _ in MASTS]
    lane = WAY.path([(FROM, 0), (TO - 1, 0)]).buffer(5.5)
    out = []
    for t in d["trees"]:
        spot = Point(t[:2])
        if (any(math.dist(t[:2], q) < 2.6 for q, *_ in rows) or lane.contains(spot)
                or any(math.dist(t[:2], q) < 3.2 for q in free)):  # fmt: skip
            continue
        if kinds[t[4]] in ("NorwaySpruce", "WhitePine") and near.contains(Point(t[:2])):
            t = [*t[:4], kinds.index(BARE[round(t[0] + t[1]) % 4]), *t[5:]]
        out.append(t)
    d["trees"] = out + [[*q, high, crown, kinds.index(k)] for q, k, high, crown in rows]


def heading(s):
    """The way a driver to the south looks, in degrees clockwise from north."""
    _, u = WAY.frame(s)
    return math.degrees(math.atan2(-u[0], -u[1]))


class Colors(dict):
    def __missing__(self, colour):
        self[colour] = looks.paint(colour)
        return self[colour]


def sign(m, z, q, look, plates, post="#5b5f60"):
    """A post with plates that a driver reads who looks `look`."""
    mats = Colors(back=looks.paint("#9a9d9e", "metal"))
    a = math.radians(look)
    top = max(z0 + high for z0, high, *_ in plates)
    m.box((q[0] + 0.03 * math.sin(a), q[1] + 0.03 * math.cos(a)), (math.cos(a), -math.sin(a)),
          (0.025, 0.02), z - 0.2, z + top, looks.paint(post, "metal"))  # fmt: skip
    for z0, high, wide, colour, words in plates:
        w = facing(m, q, look, wide, mats)
        panel(w, z + z0, z + z0 + high, colour)
        for text, big, foot, ink in words:
            write(w, text, big, w.len / 2, z + z0 + foot, ink, 0.05)


def ring_with_bar(m, z, q, look, r=0.21):
    w = facing(m, q, look, 0.6, Colors())
    turn = [math.tau * k / 14 for k in range(15)]
    c = w.len / 2
    out = [(c + r * math.cos(t), z + r * math.sin(t)) for t in turn]
    inner = [(c + 0.78 * r * math.cos(t), z + 0.78 * r * math.sin(t)) for t in turn]
    for a, b, e, f in zip(out, out[1:], inner[1:], inner, strict=False):
        m.poly([w.at(*k, 0.052) for k in (a, b, e, f)], w.mats[RED])
    k, t = 0.8 * r * math.sqrt(0.5), 0.02
    bar = [(c - k - t, z + k - t), (c + k - t, z - k - t), (c + k + t, z - k + t),
           (c - k + t, z + k + t)]  # fmt: skip
    m.poly([w.at(*e, 0.054) for e in bar], w.mats[RED])
    m.poly([w.at(c + x, z + y, 0.05) for x, y in ((-0.11, -0.05), (0.11, -0.05), (0.11, 0.06),
                                                  (-0.11, 0.06))], w.mats[INK])  # fmt: skip


def school_plate(m, z, q, look):
    """The yellow pentagon of a school crossing at the corner, two figures on it."""
    w = facing(m, q, look, 0.92, Colors(back=looks.paint("#9a9d9e", "metal")))
    c, z = w.len / 2, z + 2.66
    shape = [(-0.46, 0.0), (0.46, 0.0), (0.46, 0.46), (0.0, 0.92), (-0.46, 0.46)]
    m.poly([w.at(c + x, z + y, 0.05) for x, y in shape], w.mats[YELLOW])
    m.poly([w.at(c + x, z + y, 0.02) for x, y in reversed(shape)], w.mats["back"])
    for x, high in ((-0.15, 0.42), (0.13, 0.56)):
        body = [(-0.09, 0.08), (-0.03, 0.08), (0.0, high * 0.45), (0.05, 0.08), (0.1, 0.08),
                (0.06, high * 0.5), (0.09, high * 0.8), (-0.07, high * 0.8),
                (-0.06, high * 0.5)]  # fmt: skip
        for part in (body[:3] + body[7:], body[2:8]):
            m.poly([w.at(c + x + a, z + b, 0.055) for a, b in part], w.mats[INK])
        turn = [math.tau * k / 8 for k in range(8)]
        m.poly([w.at(c + x + 0.05 * math.cos(t), z + high * 0.93 + 0.05 * math.sin(t), 0.055)
                for t in turn], w.mats[INK])  # fmt: skip


def banner(m, z, q, u, kind):
    """A banner beside a lamp's pole, over the walk: `u` is the way from the street."""
    dark, foot = ("#8e2236", "#8e2236") if kind == "red" else ("#2d2a38", "#8f2f36")
    for z0, z1, colour in ((3.75, 4.25, foot), (4.25, 5.5, dark)):
        ring = [(q[0] + u[0] * k, q[1] + u[1] * k, z + h)
                for k, h in ((0.12, z0), (0.82, z0), (0.82, z1), (0.12, z1))]  # fmt: skip
        m.poly(ring, looks.paint(colour))
        m.poly(ring[::-1], looks.paint(colour))


def conduit(m, z, q, u, high):
    """The cable's pipe up a lamp's pole, which the banner and the small panel are fixed to."""
    c = (q[0] + u[0] * 0.1, q[1] + u[1] * 0.1)
    m.box(c, u, (0.03, 0.03), z - 0.1, z + high, looks.paint("#8d9294", "metal"))


def solar(m, z, q, u):
    """The tilted panel of a small camera or counter on a lamp's pole."""
    c, v = (q[0] - u[0] * 0.35, q[1] - u[1] * 0.35), (-u[1], u[0])
    ring = [(c[0] + v[0] * a + u[0] * b, c[1] + v[1] * a + u[1] * b, z + 6.0 + a * 0.45)
            for a, b in ((-0.45, -0.55), (0.45, -0.55), (0.45, 0.55), (-0.45, 0.55))]  # fmt: skip
    m.poly(ring, looks.paint("#22272e", "metal"))
    m.poly(ring[::-1], looks.paint("#22272e", "metal"))


def pole(m, q, z, high, r=0.06):
    white = looks.paint("#e6e6e2", "metal")
    for a, z0, z1 in ((0.16, -0.2, 0.2), (r, 0.2, high), (0.11, high, high + 0.16)):
        m.prism(garden.ring_of(q, a), z + z0, z + z1, white)


def flag(m, q, z, u):
    """The flag in a light wind: thirteen stripes and the blue field, in three folds."""
    stripes, high, wide = 13, 1.15, 1.9
    n = (-u[1], u[0])

    def at(a, b):
        droop, sway = 0.42 * a, 0.12 * math.sin(a * 3.4)
        return (q[0] + u[0] * (0.06 + a) + n[0] * sway, q[1] + u[1] * (0.06 + a) + n[1] * sway,
                z - droop + b)  # fmt: skip

    cuts = [0.0, 0.38, 0.76, 1.3, wide]
    for k in range(stripes):
        b0, b1 = high * k / stripes, high * (k + 1) / stripes
        for a, c in zip(cuts, cuts[1:], strict=False):
            blue = k >= 6 and c <= 0.77
            mat = looks.paint("#2b3560" if blue else "#a83238" if k % 2 == 0 else "#ecebe7")
            ring = [at(a, b0), at(c, b0), at(c, b1), at(a, b1)]
            m.poly(ring, mat)
            m.poly(ring[::-1], mat)


def legacy(m, z, q, look):
    """The black board of the offices behind the car park, a gold mark over a gold word."""
    mats = Colors(back=looks.paint("#1d1f21"))
    w = facing(m, q, look, 1.9, mats)
    w.slab(0, w.len, z - 0.2, z + 2.65, 0.14, "#1d1f21", back=-0.14)
    w.flat(w.len, 0, z, z + 2.65, "#1d1f21", -0.14)
    ink = looks.paint("#b08a3e", "metal")
    for out, way in ((0.15, 1), (-0.15, -1)):
        side = w if way > 0 else facing(m, q, look + 180, 1.9, mats)
        side.mats["gold"] = ink
        write(side, "LEGACY", 0.2, side.len / 2, z + 1.35, "gold", abs(out))
        for a, b, c, d in ((-0.36, 2.45, -0.22, 1.78), (-0.36, 1.92, 0.0, 1.78),
                           (0.02, 2.2, 0.14, 1.9), (0.02, 2.2, 0.42, 2.09),
                           (0.02, 1.9, 0.36, 1.78)):  # fmt: skip
            side.flat(side.len / 2 + a, side.len / 2 + c, z + d, z + b, "gold", abs(out))


def school_sign(m, z, q, look):
    """The high school's sign on its lawn: a screen under a stone beam with its name."""
    w = facing(m, q, look, 3.4, Colors(stone=looks.paint("#b9b2a4"), screen=looks.paint("#141416")))
    for s in (0.0, w.len - 0.4):
        w.slab(s, s + 0.4, z - 0.3, z + 2.35, 0.2, "stone", back=-0.2)
        w.flat(s + 0.4, s, z, z + 2.35, "stone", -0.2)
    w.slab(-0.15, w.len + 0.15, z + 2.35, z + 2.85, 0.26, "stone", back=-0.26)
    w.flat(w.len + 0.15, -0.15, z + 2.35, z + 2.85, "stone", -0.26)
    write(w, "BLOOMFIELD HIGH SCHOOL", 0.2, w.len / 2, z + 2.49, "#4a4740", 0.27, 0.95)
    w.slab(0.4, w.len - 0.4, z + 0.75, z + 2.3, 0.12, "screen", back=-0.12)
    w.flat(w.len - 0.4, 0.4, z + 0.75, z + 2.3, "screen", -0.12)
    w.flat(0.5, w.len - 0.5, z + 0.85, z + 2.2, "#c0243c", 0.13)
    write(w, "GO BENGALS", 0.22, w.len / 2, z + 1.55, WHITE, 0.14)
    write(w, "HOME OF THE", 0.12, w.len / 2, z + 1.9, WHITE, 0.14)


def bin_solar(m, z, q, look):
    """A closed bin with a panel on its head: dark sides, a blue sheet on them."""
    w = facing(m, q, look, 0.68, Colors(case=looks.paint("#3a3d3f", "metal")))
    w.slab(0, w.len, z, z + 1.3, 0.34, "case", back=-0.34)
    w.flat(w.len, 0, z, z + 1.3, "case", -0.34)
    w.slab(-0.02, w.len + 0.02, z + 1.3, z + 1.38, 0.36, "#6c7073", back=-0.36)
    w.flat(w.len + 0.02, -0.02, z + 1.3, z + 1.38, "#6c7073", -0.36)
    w.flat(0.12, 0.56, z + 0.3, z + 0.95, "#2f4f74", 0.35)
    w.flat(0.12, 0.56, z + 1.0, z + 1.16, "#d9d8d3", 0.35)


def easel(m, z, q, look):
    """The board of the cafe that stands on the walk, one face to each side."""
    for turn in (look, look + 180):
        w = facing(m, q, turn, 0.72, Colors())
        face = lambda a, b, c, d, out, mat, w=w: m.poly(  # noqa: E731
            [w.at(s, z + h, 0.3 - 0.24 * h + out) for s, h in ((a, c), (b, c), (b, d), (a, d))],
            w.mats[mat])  # fmt: skip
        face(0, 0.72, 0, 1.15, 0.0, "#232527")
        face(0.05, 0.67, 0.12, 1.1, 0.01, "#cdb9b4")
        for k in range(7):
            face(0.12, 0.45 + 0.05 * (k % 3), 0.24 + 0.1 * k, 0.27 + 0.1 * k, 0.015, "#6d3f3f")


def tiger(m, z, q, u):
    """The bronze tiger on its base of stone, walking to the north."""
    n, bronze = (-u[1], u[0]), looks.paint("#5a4a35", "metal")
    m.box(q, u, (1.15, 0.45), z - 0.2, z + 0.62, looks.paint("#a89f8d"))
    z += 0.62
    spot = lambda a, b: (q[0] + u[0] * a + n[0] * b, q[1] + u[1] * a + n[1] * b)  # noqa: E731
    for a, b in ((-0.62, -0.12), (-0.44, 0.12), (0.4, -0.12), (0.62, 0.12)):
        m.box(spot(a, b), u, (0.07, 0.06), z, z + 0.45, bronze)
    m.box(spot(-0.02, 0), u, (0.72, 0.17), z + 0.4, z + 0.78, bronze, bottom=True)
    m.box(spot(0.82, 0), u, (0.2, 0.14), z + 0.55, z + 0.88, bronze, bottom=True)
    furniture.beam(m, (*spot(-0.7, 0), z + 0.7), (*spot(-1.12, 0.05), z + 0.3), 0.035, bronze)


def bench(m, z, q, u):
    red = looks.paint("#7d2530", "metal")
    n = (-u[1], u[0])
    spot = lambda a, b: (q[0] + u[0] * a + n[0] * b, q[1] + u[1] * a + n[1] * b)  # noqa: E731
    m.box(spot(0, 0), u, (0.9, 0.22), z + 0.42, z + 0.47, red, bottom=True)
    m.box(spot(0, 0.24), u, (0.9, 0.025), z + 0.5, z + 0.9, red, bottom=True)
    for a in (-0.82, 0.82):
        m.box(spot(a, 0.02), u, (0.03, 0.24), z, z + 0.62, red)


def behind(road, q, least=0.35):
    """The spot, or the nearest one `least` metres behind the curb of the roadway."""
    at = Point(q)
    if at.distance(road) >= least:
        return q
    rim = road.intersection(at.buffer(20)).buffer(least + 0.01).boundary
    to = rim.interpolate(rim.project(at))
    return to.x, to.y


def plant(s, m, p):
    """`s`: the streets' rules (props.Streets)."""
    x, n = s.x, 0
    if x.road.distance(WAY.path([(FROM, 0), (TO - 1, 0)])) > 1:
        return 0
    inside = lambda q: p.window.contains(Point(q))  # noqa: E731
    clear = lambda q: behind(x.road, q)  # noqa: E731
    walk = lambda k, off: clear(WAY.at(k, edge(1, k) + off))  # noqa: E731

    def out(k, side=1):  # the way from the street to its side
        _, u = WAY.frame(k)
        return -u[1] * side, u[0] * side

    for (k, side), kind, panel_too in LAMPS:
        q, u = clear(WAY.at(k, side * (edge(side, k) + 0.7))), out(k, side)
        if inside(q):
            n += x.put("lamp_cobra", *q, math.atan2(-u[1], -u[0]), 0.4, always=True)
            conduit(m, p.z(*q), q, u, 6.05 if panel_too else 5.5)
            banner(m, p.z(*q), q, u, kind)
            if panel_too:
                solar(m, p.z(*q), q, u)
    for a, b in MASTS:
        q, to = clear(WAY.at(*a)), WAY.at(*b)
        if inside(q):
            turn = math.atan2(to[1] - q[1], to[0] - q[0])
            n += x.put("signal_mast", *q, turn, 0.4, always=True)
    for (k, off), plates in SIGNS:
        q = walk(k, off)
        if inside(q) and x.clear(*q, 0.1):
            sign(m, p.z(*q), q, heading(k), plates)
            x.hold(*q, 0.3)
    for (k, off), z in BARS:
        q = walk(k, off)
        if inside(q):
            ring_with_bar(m, p.z(*q) + z, q, heading(k))
    q = walk(483.2, 0.7)
    if inside(q):
        school_plate(m, p.z(*q), q, heading(483.2))
    for kind, (k, off) in PROPS:
        q, u = walk(k, off), out(k)
        if not inside(q):
            continue
        if kind == "hydrant_yellow":
            hydrant(m, p.z(*q), q)
            x.hold(*q, 0.4)
        else:
            face = math.radians(90 - heading(k)) + math.pi  # signs look at who drives south
            turn = face if kind.startswith("sign") else math.atan2(-u[1], -u[0])
            n += x.put(kind, *q, turn, 0.3)
    for side, a, b in NO_CARS:
        for k in range(a, b, 2):
            x.hold(*WAY.at(k, side * (edge(side, k) - 1.18)), 1.0)
    q = walk(600, 0.7)  # a post of concrete beside the drive
    if inside(q):
        stone = looks.paint("#a39c8e")
        z = p.z(*q)
        m.prism(garden.ring_of(q, 0.24), z - 0.2, z + 0.5, stone)
        m.prism(garden.ring_of(q, 0.11), z + 0.5, z + 1.95, stone)
        x.hold(*q, 0.4)
    q = walk(499.6, 0.8)
    if inside(q):
        bin_solar(m, p.z(*q), q, heading(499.6))
        x.hold(*q, 0.6)
    q = walk(481.8, 1.3)
    if inside(q):
        easel(m, p.z(*q), q, heading(481.8))
        x.hold(*q, 0.6)
    q = WAY.at(558.8, 13.0)
    if inside(q):
        legacy(m, p.z(*q), q, heading(558.8) + 8)
        x.hold(*q, 1.0)
    q = WAY.at(458.4, 16.6)
    if inside(q):
        school_sign(m, p.z(*q), q, 222)
        x.hold(*q, 1.6)
    q = WAY.at(448.6, 14.6)
    if inside(q):
        pole(m, q, p.z(*q), 15.5, 0.085)
        x.hold(*q, 0.4)
    q, u = WAY.at(404.5, 14.6), WAY.frame(404.5)[1]
    if inside(q):
        tiger(m, p.z(*q), q, (-u[0], -u[1]))
        x.hold(*q, 1.2)
        q = WAY.at(409.5, 13.4)
        bench(m, p.z(*q), q, u)
        x.hold(*q, 0.9)
    for a, b, high in HEDGES:
        (x0, y0), (x1, y1), k = WAY.at(*a), WAY.at(*b), high / 1.1
        c = max(1, round(math.dist((x0, y0), (x1, y1)) / (1.9 * k)))
        for i in range(c):
            q = (x0 + (x1 - x0) * (i + 0.5) / c, y0 + (y1 - y0) * (i + 0.5) / c)
            if inside(q):
                way = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
                n += x.put("hedge", *q, way, 0.3, k, always=True)
    for kind, spot, k in SHRUBS:
        q = WAY.at(*spot)
        n += inside(q) and x.put(kind, *q, spot[0], 0.35 * k, k)
    return n


def hydrant(m, z, q):
    yellow = looks.paint("#c9a227")
    for r, z0, z1 in ((0.15, -0.1, 0.06), (0.1, 0.06, 0.62), (0.13, 0.62, 0.68), (0.07, 0.68, 0.8)):
        m.prism(garden.ring_of(q, r), z + z0, z + z1, yellow)
    m.box(q, WAY.frame(415)[1], (0.2, 0.05), z + 0.42, z + 0.54, yellow, bottom=True)


def lamp_here(q):
    """Whether the lamps at a spot of the street are the ones named here."""
    return FROM - 5 < WAY.line.project(Point(q))


def without(x, rule):
    """A rule of the streets that guesses where parking signs stand, but for this street."""
    first = len(x.rows)
    rule()
    near = WAY.path([(FROM, 0), (TO - 1, 0)]).buffer(12)
    keep = [
        r
        for r in x.rows[first:]
        if r[0] not in ("sign_no_parking", "sign_parking") or not near.contains(Point(r[1:3]))
    ]
    x.rows[first:] = keep
    return len(keep)


def lettered(w, text, high, s, foot, head, mat, wide=1.0, **font):
    """`text` on cloth that slopes: `foot` and `head` are (z, metres before the wall) of the line
    under the letters and of the one over them."""
    (z0, o0), (z1, o1) = foot, head
    for t in word(text, high, **font)[0]:
        w.m.poly([w.at(s + x * wide, z0 + (z1 - z0) * y / high, o0 + (o1 - o0) * y / high)
                  for x, y in t], w.mats[mat])  # fmt: skip
