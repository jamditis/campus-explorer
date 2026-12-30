"""Talbott Hall on the lawn of Bloomfield's campus: a limestone front of five tall bays between
piers, with the hall's name over them, and a plain brick wing on either side; behind them the roof
stands in two levels. Broad steps lead up to the front between two planted banks.

Places and heights are from the 2023 scan and the 2020 aerial. The front is measured on "Geo Talbot
Hall BC jeh.jpg" of Wikimedia Commons (17 March 2010, CC0), taken square to it: with the scale of
the scan's width of the front, the wings on it are as high as in the scan. UNVERIFIED: the other
three sides, the rails' ends, and the shrubs and tables, which are those of 2010.
"""

import garden
import windows
from collegehall import BLACK, STEP, TRIM
from facade import Wall, bays_of
from letters import write
from library import LAWN, UNIT
from looks import material
from quad import LOW, T_BANKS, T_RAMP, T_RING, T_STEP, T_TERRACE, rim, sides, talbott, well
from techcenter import GLASS, STEEL

BRICK = material("brick", "#7b5145")
STONE = ("concrete", "wall_bbb8b0", "#bbb8b0")
SHADE = ("concrete", "trim_928f87", "#928f87")  # what the weather has darkened
FRAME = ("metal", "trim_b9c4c6", "#b9c4c6")
INK = ("metal", "trim_3b3a37", "#3b3a37")
MATS = {"wall": BRICK, "stone": STONE, "shade": SHADE, "frame": FRAME, "glass": GLASS,
        "ink": INK, "trim": TRIM}  # fmt: skip
GRILLE = ("metal", "trim_84878a", "#84878a")
CYPRESS = ("wood", "trim_85852a", "#85852a")
BARBERRY = ("wood", "trim_4f3630", "#4f3630")
T_TREES = [(131.3, -172.1, 8.1, 3.3, 2, 41.9), (129.0, -185.3, 7.2, 3.3, 3, 41.7)]  # on the banks
FLOOR, ROOF, WINGS, HIGH = 41.98, 47.82, 48.05, 48.62  # the landing, the roof, the walls' tops
FRONT, PLAIN, SIDES = 7, (5, 9), (6, 8)  # walls of T_RING: the stone front, the wings, its ends
BAYS = [(0.65, 1.98), (2.58, 3.9), (4.52, 6.45), (7.07, 8.39), (8.99, 10.3)]  # along the front
SILL, HEAD, CAPITAL, BARS = 42.8, 46.88, 46.54, (44.16, 45.51)
CORNICE = (47.65, 48.0)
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


def front(w):
    """The stone front: piers with fluted capitals, five bays, the name, a cornice, a parapet."""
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
    w.flat(0, w.len, HEAD, CORNICE[0], "stone")
    write(w, "GEORGE H. TALBOTT HALL", 0.24, (3.27 + 7.68) / 2, 47.18, "ink", 0.01, bold=False,
          face="DejaVu Serif")  # fmt: skip
    low, high = CORNICE
    w.slab(-0.04, w.len + 0.04, low, low + 0.1, 0.05, "stone")
    w.flat(0, w.len, low + 0.1, low + 0.2, "stone", 0.03)
    for k in range(68):
        if k % 4 != 3:
            s = 0.1 + k * (w.len - 0.2) / 68
            w.flat(s, s + 0.07, low + 0.1, low + 0.19, "shade", 0.04)
    w.slab(-0.12, w.len + 0.12, low + 0.2, high, 0.13, "shade")
    w.flat(0, w.len, high, HIGH - 0.05, "stone")
    w.slab(-0.05, w.len + 0.05, HIGH - 0.05, HIGH, 0.05, "shade", back=-0.35)
    for k in range(1, 11):  # the joints of the parapet's stones
        s = w.len * k / 11
        w.flat(s - 0.008, s + 0.008, high, HIGH - 0.05, "shade", 0.004)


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
        else:
            middles = bays_of(w.len, 3.0)[0] if w.len > 2.4 else []
            with m.inferred():
                w.flat(0, w.len, LOW, 42.0, "wall")
                for z0, z1, foot in ((42.0, 44.9, 42.7), (44.9, ROOF, 45.7)):
                    holes = [(s - 1.05, s + 1.05, foot, foot + 1.7) for s in middles]
                    windows.row(w, z0, z1, holes, (), (3, 2), True)
            rim(f, a, b, ROOF, WINGS)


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
    high = [(T_STEP, 1.25), (18.7, 1.2), (18.5, 24.3), (T_STEP, 24.5)]
    m.prism([f.at(*p) for p in high], 47.7, 48.76, BRICK, top=False)
    f.face([(*p, 48.76) for p in high], BLACK)
    for a, b in zip(high, high[1:] + high[:1], strict=True):
        rim(f, a, b, 48.76, 48.98)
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
    """As in 2010: the golden cypress and two dark bushes on the north bank, low junipers beside
    the walk and green picnic tables before the steps."""
    f = talbott(m)
    p = f.at(-3.4, 20.4)
    garden.cypress(m, p, ground(*p) - 0.1, 1.25, 6.4, CYPRESS)
    for n in (18.6, 22.3):
        p = f.at(-3.2, n)
        garden.bush(m, p, ground(*p) - 0.1, 1.05, 1.7, BARBERRY)
    with m.inferred():
        for n in (7.6, 8.6, 9.6, 14.8, 15.8, 16.8, 17.8):
            p = f.at(-9.4, n)
            garden.bush(m, p, ground(*p) - 0.05, 0.65, 0.4)
        for n in (8.2, 16.4):
            p = f.at(-11.4, n)
            garden.table(m, p, (0.0, 1.0), ground(*p), garden.GREEN)


def build(m, p):
    build_talbott(m, p.z)
    yard(m, p.z)
    p.d["trees"] += T_TREES
