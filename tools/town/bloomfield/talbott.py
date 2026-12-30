"""Talbott Hall on the lawn of Bloomfield's campus: a limestone front of five tall bays between
piers under a flat plain top, and a plain brick wing on either side; behind them the roof stands in
two levels. Broad steps lead up to the front between two planted banks. Toward Austin Place it is
another house: four rows of white windows in orange-brown brick over a pale plaster base.

Places and heights are from the 2023 scan and the 2020 aerial. The front is measured on "Geo Talbot
Hall BC jeh.jpg" of Wikimedia Commons (17 March 2010, CC0), taken square to it: with the scale of
the scan's width of the front, the wings on it are as high as in the scan. The Austin Place side,
the drive side, the banner, the seats, the roses and the trees are as seen by eye in October 2026:
the order and the kinds are known, the sizes in between are set to fit the scan's height and length.
UNVERIFIED: the banner's words (plain strokes stand for them), the south side toward Schweitzer
Hall, and the rails' ends. The bins and the rest of the planting are those of the university's
photographs of 2023 and 2024.
"""

import math

import garden
import windows
from collegehall import BLACK, STEP, TRIM
from facade import Wall
from letters import write
from library import LAWN, UNIT
from looks import material
from quad import LOW, T_BANKS, T_RAMP, T_RING, T_STEP, T_TERRACE, sides, talbott, well
from shapely.geometry import box
from shapely.ops import unary_union
from shapes import cdt
from signs import plate
from techcenter import GLASS, STEEL

BRICK = material("brick", "#ab6d53")
STONE = ("concrete", "wall_bbb8b0", "#bbb8b0")
SHADE = ("concrete", "trim_928f87", "#928f87")  # what the weather has darkened
FRAME = ("metal", "trim_b9c4c6", "#b9c4c6")
INK = ("metal", "trim_3b3a37", "#3b3a37")
MAPLE = ("leaf", "flower_5b2f33", "#5b2f33")  # the red shrub on the south bank
GOLD = ("metal", "trim_b98a2e", "#b98a2e")
CUT = ("concrete", "trim_a7a49b", "#a7a49b")  # letters cut in the stone, in its own colour
BANNER, PALE = ("plaster", "trim_8c2230", "#8c2230"), ("plaster", "trim_efefea", "#efefea")
PLASTER = ("plaster", "wall_e2dfd6", "#e2dfd6")
STAINS = [("plaster", "wall_d6d2c8", "#d6d2c8"), ("plaster", "wall_cbc6ba", "#cbc6ba")]
SOLDIER = material("brick", "#9a5e47")  # the bricks that stand upright
EDGE = ("metal", "trim_8d9290", "#8d9290")
DUCT = ("metal", "trim_dfe1df", "#dfe1df")
DOOR_GREY = ("metal", "trim_878c8f", "#878c8f")
SIGN_BLUE = ("metal", "trim_1f55a8", "#1f55a8")
IVY = [("leaf", "flower_47602f", "#47602f"), ("leaf", "flower_5d7439", "#5d7439")]
ROSES = [("leaf", "flower_c01f33", "#c01f33"), ("leaf", "flower_a5182b", "#a5182b")]
MATS = {"wall": BRICK, "stone": STONE, "shade": SHADE, "frame": FRAME, "glass": GLASS,
        "ink": INK, "trim": TRIM, "banner": BANNER, "pale": PALE, "cut": CUT, "gold": GOLD,
        "base": PLASTER, "band": SOLDIER, "edge": EDGE, "duct": DUCT, "grey": DOOR_GREY,
        "blue": SIGN_BLUE, "white": windows.LIGHT, "stain0": STAINS[0], "stain1": STAINS[1],
        "ivy0": IVY[0], "ivy1": IVY[1]}  # fmt: skip
GRILLE = ("metal", "trim_84878a", "#84878a")
# two dense narrow trees, one before each brick wing, as high as the roof; the last: their ground
T_TREES = [(130.4, -170.6, 7.2, 1.9, 2, 41.6), (130.4, -186.6, 7.2, 1.9, 2, 41.8)]
STREET_TREE = (155.1, -179.1, 13.0, 4.6)  # before the middle of the Austin Place side
FLOOR, ROOF, WINGS, HIGH = 41.98, 47.82, 48.05, 48.62  # the landing, the roof, the walls' tops
FRONT, PLAIN, SIDES = 7, (5, 9), (6, 8)  # walls of T_RING: the stone front, the wings, its ends
HIGH_ROOF, HIGH_TOP, LOW_TOP = 48.76, 48.98, 48.05  # the roof toward the street, the walls' tops
BAYS = [(0.65, 1.98), (2.58, 3.9), (4.52, 6.45), (7.07, 8.39), (8.99, 10.3)]  # along the front
SILL, HEAD, CAPITAL, BARS = 42.8, 46.88, 46.54, (44.16, 45.51)
PLINTH, BAND = 42.95, 43.2  # the plaster's top, the top of the upright bricks over it
# the Austin Place side, from the south: the middles of the windows. The upper row is (middle, half
# as wide); the last one is blanked out.
LARGE = [(2.5, 1.0), (5.1, 1.0), (8.3, 1.0), (10.45, 0.55), (11.75, 0.55), (13.05, 0.55),
         (14.9, 1.0), (17.5, 1.0), (20.1, 1.0)]  # fmt: skip
TALL_ONE = (21.75, 22.7, 44.15, 46.75)
DOUBLE = 4  # over the window of the base that is twice as wide
PIPE = [(6.7, 49.2), (6.7, 41.35), (5.9, 40.7), (3.6, 40.55), (3.3, 40.25), (3.3, 39.3)]
NORTH, SOUTH = (T_STEP, 24.503), (T_STEP, 1.291)  # where the roof steps up, on both ends
SHAFT = (17.72, 18.85, 1.05, 2.2, 49.75)  # the chimney at the south corner
DOOR = (5.0, 6.0, 44.12)  # its sides and head


def bank(f, across, rows, ground):
    """A planted slope from the walk up to the wall, as measured; its outer edges meet the lawn."""
    pts = []
    for n, *heights in rows:
        level = [ground(*f.at(e, n)) - 0.02 for e in across]
        out = n in (rows[0][0], rows[-1][0]) and not 6 < n < 18  # the other ends stand at the steps
        z = level if out else [level[0], *heights[1:]]
        pts.append([(e, n, h) for e, h in zip(across, z, strict=True)])
    for low, high in zip(pts, pts[1:], strict=False):
        for a, b, c, d in zip(low, low[1:], high[1:], high, strict=False):
            f.face([a, b, c], LAWN)
            f.face([a, c, d], LAWN)


def glazing(w, a, b, z0, z1, bars, depth):
    """Glass in light metal, with an upright near each side, as in all five bays."""
    w.flat(a, b, z0, z1, "glass", -depth)
    out, wide = 0.04 - depth, b - a
    for s, t in ((a, a + 0.06), (b - 0.06, b), (a + wide * 0.23, a + wide * 0.23 + 0.05),
                 (b - wide * 0.23 - 0.05, b - wide * 0.23)):  # fmt: skip
        w.flat(s, t, z0, z1, "frame", out)
    for z, y in ((z0, z0 + 0.06), (z1 - 0.06, z1), *((q - 0.03, q + 0.03) for q in bars)):
        w.flat(a, b, z, y, "frame", out)


def banner(w):
    """One long dark red banner across all five openings at half height, before the piers."""
    a, b, z0, z1 = 0.25, w.len - 0.25, 44.4, 45.55
    w.slab(a, b, z0, z1, 0.1, "banner", back=0.07)
    w.flat(a, b, z0, z1, "banner", 0.069)
    with w.m.inferred():  # strokes that look like capitals from afar, and say nothing
        s, k = a + 0.75, 0
        for count in (7, 4, 6, 5):
            for _ in range(count):
                for q in (s, s + 0.2):
                    w.flat(q, q + 0.065, z0 + 0.33, z1 - 0.33, "pale", 0.106)
                z = (z1 - 0.4, (z0 + z1) / 2, z0 + 0.33)[k * 5 % 3]
                w.flat(s + 0.065, s + 0.2, z, z + 0.07, "pale", 0.106)
                s, k = s + 0.365, k + 1
            s += 0.27


def front(w):
    """The stone front: piers with fluted capitals, five bays, the name, a plain flat top."""
    put, at, depth = w.m.poly, w.at, 0.38
    edges = [0.0, *(s for bay in BAYS for s in bay), w.len]
    for a, b in zip(edges[::2], edges[1::2], strict=True):
        w.flat(a, b, LOW, HEAD, "stone")
        w.slab(a - 0.03, b + 0.03, HEAD - 0.06, HEAD, 0.05, "shade")
        for k in range(7):
            s = a + 0.09 + (b - a - 0.18) * k / 6
            w.flat(s - 0.018, s + 0.018, CAPITAL + 0.04, HEAD - 0.09, "shade", 0.008)
        w.flat(a, b, CAPITAL - 0.02, CAPITAL, "shade", 0.008)
    for k, (a, b) in enumerate(BAYS):
        foot = FLOOR if k == 2 else SILL
        for s, turn in ((a, 1), (b, -1)):
            ring = [at(s, foot), at(s, foot, -depth), at(s, HEAD, -depth), at(s, HEAD)]
            put(ring[::turn], STONE)
        put([at(a, HEAD, -depth), at(b, HEAD, -depth), at(b, HEAD), at(a, HEAD)], STONE)
        if k != 2:
            w.flat(a, b, LOW, SILL - 0.26, "stone")
            w.slab(a, b, SILL - 0.26, SILL, -0.02, "stone", back=-depth, ends=False)
            glazing(w, a, b, SILL, HEAD, BARS, depth)
            continue
        w.flat(a, b, LOW, FLOOR, "stone")
        glazing(w, a, b, 44.68, HEAD, (BARS[1],), depth)
        w.flat(a, b, 44.36, 44.68, "frame", 0.05 - depth)
        w.slab(a, b, 44.17, 44.38, 0.06, "frame", back=-depth, ends=False)
        w.flat(a, b, FLOOR, 44.17, "glass", -depth)
        d0, d1, top = DOOR
        for s, t, z, y in ((a, a + 0.06, FLOOR, 44.17), (b - 0.06, b, FLOOR, 44.17),
                           (a, d0, 43.0, 43.06), (d1, b, 43.0, 43.06), (a, d0, FLOOR, 42.06),
                           (d1, b, FLOOR, 42.06), (d0 - 0.05, d0, FLOOR, 44.17),
                           (d1, d1 + 0.05, FLOOR, 44.17), (a, b, top, 44.17)):  # fmt: skip
            w.flat(s, t, z, y, "frame", 0.04 - depth)
        for s, t, z, y in ((d0, d0 + 0.13, FLOOR, top), (d1 - 0.13, d1, FLOOR, top),
                           (d0, d1, FLOOR, 42.25), (d0, d1, top - 0.12, top),
                           (d0, d1, 42.96, 43.02)):  # fmt: skip
            w.flat(s, t, z, y, "frame", 0.06 - depth)
        w.slab(d0 + 0.05, d0 + 0.09, 42.8, 43.25, 0.14 - depth, "frame", back=0.06 - depth)
    banner(w)
    w.flat(0, w.len, HEAD, HIGH - 0.02, "stone")
    write(w, "GEORGE H. TALBOTT HALL", 0.24, (3.27 + 7.68) / 2, 47.18, "cut", 0.006, bold=False,
          face="DejaVu Serif")  # fmt: skip
    w.slab(0, w.len, HIGH - 0.02, HIGH, 0.0, "stone", back=-0.35, under=False)
    for k in range(1, 11):  # the joints of the upper stones
        s = w.len * k / 11
        w.flat(s - 0.006, s + 0.006, 47.7, HIGH - 0.02, "cut", 0.004)


def white(w, hole, kind, depth=0.13):
    """A window in a white frame. `kind`: 'large' (one big pane over a low row of small ones),
    'narrow' (two panes), 'double', 'many' (rows of panes) or 'blank'."""
    a, b, z0, z1 = hole
    windows.reveal(w, a, b, z0, z1, depth, "white")
    if kind == "blank":
        w.flat(a, b, z0, z1, "white", -depth)
        windows.frame(w, a, b, z0, z1, 0.03 - depth, 0.07, 1, 1, "base")
        return
    w.flat(a, b, z0, z1, "glass", -depth)
    cols, rows = {"large": (1, 1), "narrow": (1, 2), "double": (2, 2), "many": (2, 5)}[kind]
    windows.frame(w, a, b, z0, z1, 0.03 - depth, 0.07, cols, rows, "white")
    if kind == "large":
        z = z0 + (z1 - z0) * 0.27
        w.flat(a, b, z - 0.035, z + 0.035, "white", 0.03 - depth)
        for k in range(1, 4):
            s = a + (b - a) * k / 4
            w.flat(s - 0.02, s + 0.02, z0, z, "white", 0.03 - depth)


def pierced(w, z0, z1, holes, mat="wall"):
    """The wall from z0 to z1 with its windows [((a, b, foot, head), kind)]."""
    skin = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], {**w.mats, "wall": w.mats[mat]})
    shape = box(0, z0, w.len, z1).difference(
        unary_union([box(a, c, b, d) for (a, b, c, d), _ in holes])
    )
    for t in cdt(shape):
        w.m.poly([w.at(*q) for q in t], w.mats[mat])
    for hole, kind in holes:
        white(skin, hole, kind)


def side(m, a, b, top, roof):
    """A wall that ends in a thin metal edge, with its inner face over the roof."""
    w = Wall(m, a, b, MATS)
    back = Wall(m, w.at(w.len, 0, -0.25)[:2], w.at(0, 0, -0.25)[:2], MATS)
    back.flat(0, w.len, roof, top - 0.08, "wall")
    w.slab(-0.03, w.len + 0.03, top - 0.08, top, 0.035, "edge", back=-0.28)
    return w


def upright(w, s0=0.0, s1=None):
    """The band of upright bricks over the plaster, with its joints."""
    s1 = s1 or w.len
    w.slab(s0, s1, PLINTH, BAND, 0.02, "band", ends=False)
    count = round((s1 - s0) / 0.22)
    for k in range(1, count):
        s = s0 + (s1 - s0) * k / count
        w.flat(s - 0.008, s + 0.008, PLINTH, BAND, "stain1", 0.024)


def stains(w, spots, foot):
    """Long pale runs of dirt down the plaster: (middle, wide, from, how long)."""
    for k, (s, wide, z, long) in enumerate(spots):
        low = max(foot, z - long)
        ring = [(s - wide * 0.2, low), (s + wide * 0.25, low + 0.15), (s + wide / 2, z),
                (s - wide / 2, z)]  # fmt: skip
        w.m.poly([w.at(q, h, 0.004) for q, h in ring], MATS[f"stain{k % 2}"])


def creeper(w, s, foot, high, wide, count):
    """A climbing plant flat on the wall: leaves that thin out toward its top."""
    for k in range(count):
        t = (k + 0.5) / count
        z = foot + high * t**1.25
        q = s + wide / 2 * (1 - 0.65 * t) * math.sin(k * 2.39996) * (0.35 + 0.65 * (k * 7 % 10) / 9)
        r, turn = 0.085 + 0.045 * math.sin(k * 1.7), k * 1.3
        out = 0.03 + 0.05 * (k * 3 % 5) / 5
        ring = [w.at(q + r * math.cos(turn + j * math.pi / 2), z + r * math.sin(turn + j * 1.5708),
                     out + 0.02 * (-1) ** j) for j in range(4)]  # fmt: skip
        w.m.poly(ring, IVY[k % 2])


def pipe(w, path, shift, r, out):
    """A round pipe on the wall along the points (s, z), `shift` beside them, `out` before it."""
    rings, sides_ = [], 10
    for k, p in enumerate(path):
        ways = []
        for a, b in ((k - 1, k), (k, k + 1)):
            if 0 <= a and b < len(path):
                d = math.dist(path[a], path[b])
                ways.append(((path[b][0] - path[a][0]) / d, (path[b][1] - path[a][1]) / d))
        u, v = ways[0], ways[-1]
        n = (-(u[1] + v[1]), u[0] + v[0])
        size = math.hypot(*n)
        n = (n[0] / size, n[1] / size)
        grow = 1 / (n[0] * -u[1] + n[1] * u[0])
        ring = []
        for j in range(sides_):
            t = 2 * math.pi * j / sides_
            d = (shift + r * math.cos(t)) * grow
            ring.append(w.at(p[0] + n[0] * d, p[1] + n[1] * d, out + r * math.sin(t)))
        rings.append(ring)
    for low, high in zip(rings, rings[1:], strict=False):
        for j in range(sides_):
            i = (j + 1) % sides_
            w.m.poly([low[j], low[i], high[i], high[j]], DUCT)
    w.m.poly(rings[0][::-1], DUCT)


def street(f):
    """The Austin Place side: four rows of windows, the twin duct and the chimney."""
    w = side(f.m, f.at(*T_RING[3]), f.at(*T_RING[4]), HIGH_TOP, HIGH_ROOF)
    last = len(LARGE) - 1
    upper = [((s - h, s + h, 45.85, 47.95), "blank" if k == last else "large")
             for k, (s, h) in enumerate(LARGE)]  # fmt: skip
    small = [(s + d, 0.34) for s, h in LARGE for d in ((-0.58, 0.58) if h > 0.9 else (0,))]
    second = [((s - h, s + h, 43.6, 44.95), "narrow") for s, h in small]
    pierced(w, BAND, HIGH_TOP - 0.08, [*upper, *second, (TALL_ONE, "narrow")])
    middle = LARGE[DOUBLE][0]
    third = [((s - h, s + h, 41.3, 42.5), "narrow") for s, h in small if s != middle]
    third.append(((middle - 0.55, middle + 0.55, 41.3, 42.5), "double"))
    cellar = [((s - 0.5, s + 0.5, 39.5, 40.4), "double") for s, _ in LARGE]
    pierced(w, LOW, PLINTH, [*third, *cellar], "base")
    upright(w)
    runs = [(s + 0.3 * math.sin(k * 2.1), 0.08 + 0.05 * (k % 3), 41.28, 0.5 + 0.35 * (k % 3))
            for k, (s, _) in enumerate(small)]  # fmt: skip
    runs += [(1.35 + 1.32 * k, 0.1 + 0.07 * (k % 3), PLINTH, 0.7 + 0.45 * (k % 4))
             for k in range(17) if all(abs(1.35 + 1.32 * k - s) > h + 0.2 for s, h in small)
             and abs(1.35 + 1.32 * k - middle) > 0.8]  # fmt: skip
    stains(w, runs, 39.6)
    for s, high, wide, count in ((1.7, 2.6, 1.0, 110), (9.55, 3.2, 1.1, 150), (16.2, 2.3, 0.9, 90),
                                 (21.4, 3.4, 1.3, 170)):  # fmt: skip
        creeper(w, s, 39.75, high, wide, count)
    for shift in (-0.2, 0.2):
        pipe(w, PIPE, shift, 0.17, 0.22)
    for z in (42.1, 44.6, 46.9, 48.6):
        w.slab(6.25, 7.15, z, z + 0.07, 0.42, "grey", back=0.0)
    w.slab(6.28, 7.12, 49.05, 49.4, 0.42, "duct", back=-0.6)
    e0, e1, n0, n1, top = SHAFT
    f.solid(e0, e1, n0, n1, LOW, top - 0.12, BRICK)
    f.solid(e0 - 0.05, e1 + 0.05, n0 - 0.05, n1 + 0.05, top - 0.12, top, EDGE, True)


def across_(m, a, b, high):
    """An end of the hall: its lower part toward the lawn or its higher one toward the street."""
    return side(m, a, b, *((HIGH_TOP, HIGH_ROOF) if high else (LOW_TOP, ROOF)))


def drive_side(f):
    """The side toward the drive: two columns of narrow windows, a grey door at the street corner,
    three very tall windows of the hall farther back."""
    m = f.m
    w = across_(m, f.at(18.5, 24.3), f.at(*NORTH), True)
    door = (0.45, 1.5, 39.95, 42.05)
    narrow = [((s - 0.36, s + 0.36, z0, z1), "narrow") for s in (4.1, 7.0)
              for z0, z1 in ((43.75, 45.35), (46.1, 47.7))]  # fmt: skip
    pierced(w, BAND, HIGH_TOP - 0.08, narrow)
    pierced(w, LOW, PLINTH, [], "base")
    upright(w)
    a, b, z0, z1 = door
    w.slab(a - 0.08, b + 0.08, z0 - 0.3, z1 + 0.08, 0.03, "frame")
    w.slab(a, b, z0, z1, 0.05, "grey")
    w.slab(b - 0.16, b - 0.06, z0 + 0.95, z0 + 1.05, 0.12, "edge", back=0.05)
    w.slab(a - 0.3, b + 0.3, z1 + 0.25, z1 + 0.34, 1.0, "edge")  # a flat hood
    w.slab(1.95, 2.25, 41.25, 41.55, 0.02, "blue")
    wheelchair(w, 2.1, 41.4)
    board(w, 1.15, 43.35)
    stains(w, [(3.0, 0.16, PLINTH, 1.6), (5.2, 0.1, PLINTH, 0.9), (6.4, 0.2, PLINTH, 1.9),
               (8.6, 0.13, PLINTH, 1.2)], 40.3)  # fmt: skip
    w = across_(m, f.at(*NORTH), f.at(*T_RING[5]), False)
    pierced(w, 42.5, LOW_TOP - 0.08, [((s - 0.55, s + 0.55, 43.0, 47.1), "many")
                                      for s in (1.9, 4.7, 7.5)])  # fmt: skip
    for s in (1.9, 4.7, 7.5):
        w.slab(s - 0.65, s + 0.65, 42.88, 43.0, 0.05, "stone")
    w.flat(0, w.len, LOW, 42.5, "stone")


def wheelchair(w, s, z):
    """The white sign for wheelchairs on its blue plate."""
    ring = [(s + 0.065 * math.cos(t), z - 0.05 + 0.065 * math.sin(t))
            for t in (2 * math.pi * k / 12 for k in range(12))]  # fmt: skip
    w.m.poly([w.at(*q, 0.024) for q in ring], PALE)
    inner = [(s + (q - s) * 0.6, z - 0.05 + (h - z + 0.05) * 0.6) for q, h in ring]
    w.m.poly([w.at(*q, 0.026) for q in inner], SIGN_BLUE)
    w.flat(s - 0.03, s - 0.005, z - 0.03, z + 0.07, "pale", 0.028)
    w.flat(s - 0.03, s + 0.07, z - 0.035, z - 0.012, "pale", 0.028)
    w.flat(s - 0.035, s, z + 0.08, z + 0.115, "pale", 0.028)


def board(w, s, z):
    """A whitewashed board with a curved head; nothing on it can be read."""
    arc = [(0.6 * math.cos(t), 0.42 + 0.2 * math.sin(t))
           for t in (math.pi * k / 10 for k in range(11))]  # fmt: skip
    ring = [(-0.6, 0.0), (0.6, 0.0), *arc]
    w.m.poly([w.at(s + x, z + y, 0.05) for x, y in ring], PALE)
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1], strict=True):
        w.m.poly([w.at(s + a, z + b, 0.0), w.at(s + c, z + d, 0.0), w.at(s + c, z + d, 0.05),
                  w.at(s + a, z + b, 0.05)], EDGE)  # fmt: skip


def south_side(f):
    """The side toward Schweitzer Hall, which nobody has seen: drawn like the drive side."""
    m = f.m
    with m.inferred():
        w = across_(m, f.at(*T_RING[0]), f.at(*T_RING[1]), False)
        pierced(w, 42.5, LOW_TOP - 0.08, [((s - 0.55, s + 0.55, 43.0, 47.1), "many")
                                          for s in (2.2, 5.4)])  # fmt: skip
        w.flat(0, w.len, LOW, 42.5, "stone")
        for a, b in ((T_RING[1], T_RING[2]), (T_RING[2], SOUTH)):
            w = across_(m, f.at(*a), f.at(*b), False)
            w.flat(0, w.len, 42.5, LOW_TOP - 0.08, "wall")
            w.flat(0, w.len, LOW, 42.5, "stone")
        w = across_(m, f.at(*SOUTH), f.at(*T_RING[3]), True)
        narrow = [((s - 0.36, s + 0.36, z0, z1), "narrow") for s in (2.6, 5.6)
                  for z0, z1 in ((43.75, 45.35), (46.1, 47.7))]  # fmt: skip
        pierced(w, BAND, HIGH_TOP - 0.08, narrow)
        pierced(w, LOW, PLINTH, [], "base")
        upright(w)
        w = across_(m, f.at(*NORTH), f.at(*SOUTH), True)  # the step between the two roofs
        w.flat(0, w.len, ROOF - 0.1, HIGH_TOP - 0.08, "wall")


def walls(f):
    m = f.m
    for i, (a, b) in enumerate(zip(T_RING, T_RING[1:] + T_RING[:1], strict=True)):
        w = Wall(m, f.at(*a), f.at(*b), MATS)
        if i == FRONT:
            front(w)
            back = Wall(m, w.at(w.len, 0, -0.35)[:2], w.at(0, 0, -0.35)[:2], MATS)
            back.flat(0, back.len, ROOF, HIGH, "stone")
        elif i in SIDES:
            w.flat(0, w.len, LOW, HIGH, "stone")
            other = Wall(m, w.at(w.len, 0, -0.35)[:2], w.at(0, 0, -0.35)[:2], MATS)
            other.flat(0, w.len, ROOF, HIGH, "stone")
            ends = [
                w.at(0, HIGH),
                w.at(w.len, HIGH),
                w.at(w.len, HIGH, -0.35),
                w.at(0, HIGH, -0.35),
            ]
            m.poly(ends, STONE)
        elif i in PLAIN:
            w.flat(0, w.len, LOW, 42.5, "stone", 0.02)
            w.slab(0, w.len, 42.4, 42.5, 0.04, "stone")
            w.flat(0, w.len, 42.5, 47.5, "wall")
            w.slab(0, w.len, 47.5, WINGS - 0.05, 0.03, "stone", back=-0.3)
            w.slab(-0.03, w.len + 0.03, WINGS - 0.05, WINGS, 0.06, "shade", back=-0.33)
    street(f)
    drive_side(f)
    south_side(f)


def steps(f, ground):
    """The landing, seven steps with a low wall on either side, and the rails."""
    e0, e1, n0, n1 = T_TERRACE
    f.solid(e0, e1 + 0.05, n0, n1, LOW, FLOOR, STEP)
    low = ground(*f.at(e0 - 2, (n0 + n1) / 2))
    count, tread = 8, 0.24
    for k in range(1, count):
        e = e0 - (k - 1) * tread
        f.solid(e - 0.25, e, n0, n1, LOW, FLOOR - k * (FLOOR - low) / count, STEP)
    foot = e0 - (count - 1) * tread
    for n in (n0, n1 - 0.5):
        f.solid(foot, e1 - 0.02, n, n + 0.5, LOW, FLOOR + 0.27, STONE)
    with f.m.inferred():
        for n in (n0 + 0.62, 10.9, 13.4, n1 - 0.62):  # rails: at both walls, and beside the door
            for up in (0.9, 0.5) if 9 < n < 15 else (0.9,):
                a, b = (e0 + 0.5, n, FLOOR + up), (foot + 0.1, n, low + up)
                slope(f, a, b)
            for e, z in (
                (e0 + 0.5, FLOOR),
                ((e0 + foot) / 2, (FLOOR + low) / 2),
                (foot + 0.1, low),
            ):
                f.solid(e - 0.022, e + 0.022, n - 0.022, n + 0.022, z - 0.3, z + 0.92, STEEL)


def slope(f, a, b, half=0.022):
    """A square bar from a down to b, which lie in one line across the steps."""
    (e, n, z), (d, _, y) = a, b
    f.face([(e, n - half, z), (e, n + half, z), (d, n + half, y), (d, n - half, y)], STEEL)
    for s, way in ((-half, -1), (half, 1)):
        f.face([(e, n + s, z), (d, n + s, y), (d, n + s, y - 0.045), (e, n + s, z - 0.045)], STEEL,
               (0, way, 0))  # fmt: skip


def build_talbott(m, ground):
    f = talbott(m)
    walls(f)
    f.flats([(-2.3, T_STEP, 6.7, 17.6), (-0.3, T_STEP, 17.6, 24.5), (-0.1, T_STEP, 0.1, 6.7)],
            ROOF, BLACK)  # fmt: skip
    f.face([(*p, HIGH_ROOF) for p in (SOUTH, T_RING[3], T_RING[4], NORTH)], BLACK)
    for e0, e1, n0, n1, top in (
        (10.9, 13.4, 10.4, 13.2, 50.65),
        (7.6, 10.9, 12.0, 12.8, 49.7), (13.4, 15.0, 12.2, 13.2, 49.5), (7.4, 8.1, 2.4, 6.0, 49.0),
    ):  # fmt: skip
        f.solid(e0, e1, n0, n1, 47.8, top, UNIT)
    for e0, e1, n in ((3.1, 5.6, 4.5), (3.1, 5.7, 19.9)):  # the two that show over the wings
        f.solid(e0, e1, n - 0.85, n + 0.85, 47.8, 49.85, UNIT)
        f.solid(e0 - 0.03, e0, n - 0.55, n + 0.7, 48.0, 49.72, GRILLE)
        f.solid(e0 - 0.25, e0, n + 0.55, n + 0.95, 48.3, 49.5, UNIT)
    for n in (6.9, 17.4):  # lamps on the front's corners
        f.solid(-2.4, -2.0, n - 0.2, n + 0.2, HIGH, HIGH + 0.32, INK)
    steps(f, ground)
    for b in T_BANKS:
        bank(f, *b, ground)
    foot = [(-2.0, n) for n in (6.7, 5, 2, 0)]  # south of the terrace the bank ends at a wall
    with m.inferred():  # its material is a guess
        for (e, a), (_, b), za, zb in zip(foot, foot[1:], (41.98, 41.9, 41.75), (41.9, 41.75, 41.0),
                                          strict=False):  # fmt: skip
            f.face([(e, a, LOW), (e, b, LOW), (e, b, zb), (e, a, za)], STEP, (1, 0, 0))
    sides(f, well(f, T_RAMP, 38.8, 1.0)[:2], ground)


def yard(m, ground):
    """Flat dark green seats without backs and two bins before the steps, black seats on the
    landing, a bed of red roses on either side of the steps, the red shrub and the clipped
    hedge on the south bank, low shrubs and the gold letters on the north."""
    f = talbott(m)
    z = lambda e, n: ground(*f.at(e, n))  # noqa: E731
    for n0, n1 in ((14.7, 17.4), (7.0, 9.7)):
        garden.bench(m, f.at(-10.4, n0), f.at(-10.4, n1), z(-10.4, n0), garden.GREEN)
    garden.bin_(m, f.at(-10.5, 18.0), z(-10.5, 18.0), garden.BLUE)
    garden.bin_(m, f.at(-10.5, 6.4), z(-10.5, 6.4))
    garden.bench(m, f.at(-5.6, 16.4), f.at(-3.9, 16.4), FLOOR, garden.IRON, 1)
    garden.bench(m, f.at(-5.6, 7.9), f.at(-3.9, 7.9), FLOOR, garden.IRON, -1)
    top = lambda e, n: max(z(e, n), bank_top(e, n))  # noqa: E731
    garden.bush(m, f.at(-4.3, 0.9), top(-4.3, 0.9) - 0.15, 1.55, 1.9, MAPLE)
    for e, n, r, high in ((-4.4, 5.0, 0.8, 1.1), (-6.6, 5.6, 0.45, 0.6), (-3.0, 22.6, 0.85, 1.6),
                          (-5.75, 18.6, 0.6, 0.8), (-5.6, 20.2, 0.6, 0.75),
                          (-5.75, 21.8, 0.65, 0.8), (-5.6, 23.4, 0.6, 0.75),
                          (-6.0, 19.4, 0.4, 0.45)):  # fmt: skip
        garden.bush(m, f.at(e, n), top(e, n) - 0.1, r, high)
    garden.hedge(m, f.at(-8.0, 2.6), f.at(-8.0, -1.6), ground, 0.7, 0.65)
    on = lambda x, y: top(x - f.o[0], y - f.o[1]) + 0.03  # noqa: E731
    for n0, n1 in ((3.1, 6.6), (17.7, 21.2)):
        for e0, e1 in ((-8.85, -8.0), (-8.0, -7.0)):
            garden.bed(m, [f.at(*p) for p in ((e0, n0), (e1, n0), (e1, n1), (e0, n1))], on)
        spots = [(-8.6 + 0.42 * j, n0 + 0.3 + 0.36 * k + 0.12 * (j % 2))
                 for j in range(4) for k in range(9)]  # fmt: skip
        for e, n in spots[::3]:
            garden.bush(m, f.at(e, n), top(e, n), 0.2, 0.42)
        garden.flowers(m, [f.at(*p) for p in spots], lambda x, y: on(x, y) + 0.22, ROSES, 0.13)
    w = Wall(m, f.at(-5.0, 23.2), f.at(-5.0, 20.2), MATS)
    foot = top(-5.0, 21.7) + 0.6
    w.slab(0.2, 2.8, foot - 0.06, foot - 0.02, 0.03, "ink")
    for s in (0.3, 2.7):
        w.slab(s - 0.02, s + 0.02, foot - 1.0, foot, 0.02, "ink", back=-0.02)
    write(w, "CARLOZZI COMMONS", 0.16, 1.5, foot, "gold", 0.03, 1.05)
    w = Wall(m, f.at(-0.56, 24.6), f.at(-0.56, 23.4), MATS)  # the name on the north wing
    plate(w, 0.6, 44.15, ("STUDENT CENTER",), 1.15, 0.42, 0.075)


def bank_top(e, n):
    """How high the planted banks are at a place (0 beside them)."""
    for across, rows in T_BANKS:
        if across[0] <= e <= across[-1] and rows[0][0] <= n <= rows[-1][0]:
            i = max(k for k, q in enumerate(across[:-1]) if q <= e)
            j = max(k for k, q in enumerate(rows[:-1]) if q[0] <= n)
            s = (e - across[i]) / (across[i + 1] - across[i])
            t = (n - rows[j][0]) / (rows[j + 1][0] - rows[j][0])
            a, b = (rows[k][i + 1] * (1 - s) + rows[k][i + 2] * s for k in (j, j + 1))
            return a * (1 - t) + b * t
    return 0.0


def build(m, p):
    build_talbott(m, p.z)
    yard(m, p.z)
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], STREET_TREE[:2]) > 5]
    p.d["trees"].append([*STREET_TREE, p.d["kinds"].index("RedMaple")])
    p.d["trees"] += T_TREES
