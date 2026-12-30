"""Jarvie Hall (1914), the college's red brick house on Franklin Street: five windows wide with sage
shutters, a slate roof between brick gables with chimneys, three round-headed dormers, and a white
porch with a gable before the door.

Places, eaves and ridges are from the 2023 scan. The front is from a small photograph of the college
and two others that show it at an angle (the register's of 1977, the college's of Voorhees Hall).
UNVERIFIED: the back, the south side, and the sizes of the windows.
"""

import math

import garden
from houseparts import barrel, clad, gable, pillar, pitch, win
from looks import material
from quad import Frame
from shapely.ops import unary_union
from techcenter import GLASS

ID = "786595798"
WHITE = ("plaster", "trim_eeeade", "#eeeade")
STONE = ("concrete", "trim_b9b1a2", "#b9b1a2")
SLATE = ("shingle", "roof_8b958a", "#8b958a")
DARK = ("shingle", "roof_7b847b", "#7b847b")
BRICK = material("brick", "#96503f")
MATS = {"wall": BRICK, "case": WHITE, "sash": WHITE, "glass": GLASS, "trim": WHITE,
        "shutter": ("wood", "trim_b2bba9", "#b2bba9"), "slat": ("wood", "trim_9da695", "#9da695"),
        "door": ("wood", "trim_64291f", "#64291f"), "slate": DARK,
        "band": material("brick", "#884636")}  # fmt: skip
MIXED = [garden.BODY, ("", "BF_shrub_mass_light", "#6d8a45"),
         ("", "BF_shrub_mass_deep", "#35502c"), garden.BODY]  # fmt: skip
LOW, FLOOR, EAVE = 39.0, 40.35, 46.75
E0, E1, N0, N1 = 0.55, 10.6, 3.65, 17.25
MID = (N0 + N1) / 2
# the roof across the house: steep, then almost flat over the attic
LINE = [(-0.05, 46.75), (3.1, 49.75), (5.3, 50.1), (7.7, 49.85), (11.15, 46.7)]
SOUTH = (2.6, 8.7, -0.2, N0, 43.35)  # the low wing toward the church
EAST = (E1, 12.6, 7.4, 12.6)  # the gable behind, over the stair
FLAT = (E1, 15.7, 11.4, 17.25, 43.8)
PORTICO = (-1.15, 9.15, 11.75)
UP, DOWN = (44.15, 45.85), (41.25, 43.05)


def frame(m=None):
    return Frame(m, (97.66, -262.43), 23.71)


def rect(f, e0, e1, n0, n1):
    return f.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])


def footprint():
    f = frame()
    parts = [(E0, E1, N0, N1), SOUTH[:4], EAST, FLAT[:4], (-2.1, E0, *PORTICO[1:])]
    return unary_union([rect(f, *q) for q in parts]).buffer(0)


def plaza():
    f = frame()
    return rect(f, -9.5, -2.05, 9.6, 11.3)


def building(m, ground):
    f = frame(m)
    w = clad(f, (E0, N1), (E0, N0), MATS, [(LOW, EAVE - 0.3, "wall")], front_windows())
    for s, z in [(q.s, q.z1) for q in front_windows()]:  # flat arches and sills of stone
        w.slab(s - 0.62, s + 0.62, z + 0.12, z + 0.36, 0.015, "band")
    w.slab(0, w.len, 40.15, 40.27, 0.04, "case")
    door(w)
    gables(f)
    with m.inferred():
        behind(f)
    roof(f)
    portico(f, ground)


def front_windows():
    five = [1.55, 4.15, 6.8, 9.45, 12.05]
    out = [win(s, 0.98, *UP, (3, 4), shut="lr") for s in five]
    return out + [win(s, 0.98, *DOWN, (3, 4), shut="lr") for s in five if s != 6.8]


def door(w):
    s = 6.8
    w.slab(s - 1.0, s + 1.0, FLOOR, 43.1, 0.06, "case")
    w.slab(s - 0.5, s + 0.5, FLOOR, 42.55, 0.09, "door")
    for a in (s - 0.36, s + 0.06):
        for z, high in ((40.55, 0.5), (41.2, 0.5), (41.85, 0.55)):
            w.slab(a, a + 0.3, z, z + high, 0.11, "door")
    for a in (s - 0.92, s + 0.62):
        w.flat(a, a + 0.3, 40.95, 42.5, "glass", 0.065)
        for z in (41.35, 41.75, 42.15):
            w.flat(a, a + 0.3, z, z + 0.035, "sash", 0.07)
    w.flat(s - 0.5, s + 0.5, 42.65, 42.95, "glass", 0.065)


def gables(f):
    """The brick ends: the wall follows the roof, a chimney stands on each side of its flat top."""
    pts = [(E0, 47.3), *((e, z - 0.02) for e, z in LINE[1:4]), (E1, 47.18)]
    for n, a, b in ((N1, E1, E0), (N0, E0, E1)):
        s = lambda e, a=a: abs(e - a)  # noqa: E731
        line = pts[::-1] if a < b else pts
        top = [(s(e), z) for e, z in line]
        wins = [win(s(e), 0.95, *z, (3, 4), shut="lr") for e in (2.6, 8.4) for z in (UP, DOWN)]
        wins += [win(s(5.4), 0.95, 47.55, 48.75, (3, 3), rise=0.25)]
        if a < b:
            wins = [q for q in wins if q.z0 > 43.5]
        clad(f, (a, n), (b, n), MATS, [(LOW, EAVE - 0.1, "wall")], wins, top)
        way = 1 if n == N1 else -1
        inner = sorted((n - way * 0.7, n + way * 0.04))
        for e0, e1 in ((2.75, 4.1), (6.9, 8.25)):
            f.solid(e0, e1, *inner, 48.6, 51.3, BRICK)
            f.solid(
                e0 - 0.06, e1 + 0.06, inner[0] - 0.06, inner[1] + 0.06, 51.05, 51.2, BRICK, True
            )
        f.solid(4.05, 6.95, *inner, 49.6, 50.55, BRICK)
        for e0, e1 in ((-0.1, 0.9), (10.2, 11.2)):  # the cornice turns the corner
            f.solid(e0, e1, *sorted((n, n + way * 0.12)), EAVE - 0.42, EAVE - 0.05, WHITE, True)


def roof(f):
    for a, b in zip(LINE, LINE[1:], strict=False):
        low, high = (a, b) if a[1] < b[1] else (b, a)
        pitch(f, low, high, N0 - 0.06, N1 + 0.06, SLATE, WHITE, 0.16)
    for e0, e1 in ((-0.02, E0), (E1, 11.12)):
        f.solid(e0, e1, N0, N1, EAVE - 0.26, EAVE - 0.1, WHITE, True)
        inner = (e0 + 0.22, e1) if e0 < 1 else (e0, e1 - 0.22)
        f.solid(*inner, N0, N1, EAVE - 0.5, EAVE - 0.26, WHITE, True)
    for n in (6.9, MID, 14.0):
        dormer(f, n)


def dormer(f, n, e0=1.0, half=0.62):
    """A white dormer whose window and roof are round at the top."""
    foot, spring = 47.7, 48.75
    e1 = 3.6
    w = clad(f, (e0, n + half), (e0, n - half), MATS, [(foot, spring, "case")],
             [win(half, 0.72, 47.95, 49.0, (2, 4), rise=0.24)])  # fmt: skip
    under = barrel(f, e0 - 0.14, e1, n, half + 0.12, spring - 0.05, 0.68, SLATE, WHITE, 0.1)
    spots = [n + half - 2 * half * k / 10 for k in range(11)]
    w.m.poly([(*f.at(e0, q), z) for q, z in
              [(n + half, spring - 0.02), (n - half, spring - 0.02),
               *((q, max(spring, under(q))) for q in spots[::-1])]], WHITE)  # fmt: skip
    arch = win(half, 0.72, 47.95, 49.0)
    turns = [(math.cos(math.pi * k / 10), math.sin(math.pi * k / 10)) for k in range(11)]
    for r, up, out, mat in ((0.46, 0.4, 0.03, WHITE), (0.36, 0.3, 0.045, GLASS)):
        w.m.poly([w.at(arch.s + r * c, 48.98 + up * s, out) for c, s in turns], mat)
    for q, r in (((e1, n + half), (e0, n + half)), ((e0, n - half), (e1, n - half))):
        clad(f, q, r, MATS, [(foot, spring, "slate")])


def portico(f, ground):
    e0, n0, n1 = PORTICO
    mid = (n0 + n1) / 2
    f.solid(e0, E0, n0, n1, LOW, FLOOR, STONE)
    foot = ground(*f.at(e0 - 1.0, mid))
    rise = (FLOOR - foot) / 4
    for k in range(1, 4):
        e = e0 - 0.32 * (k - 1)
        f.solid(e - 0.32, e, n0 + 0.2, n1 - 0.2, LOW, FLOOR - k * rise, STONE)
    for n in (n0 + 0.2, n1 - 0.2):
        for e in (e0 + 0.2, E0 - 0.06):
            pillar(f, (e, n), 0.1, FLOOR, 42.75, WHITE)
        f.solid(e0 + 0.08, E0, n - 0.1, n + 0.1, 42.75, 43.0, WHITE, True)
    f.solid(e0 + 0.08, e0 + 0.28, n0 + 0.1, n1 - 0.1, 42.75, 43.0, WHITE, True)
    f.solid(e0 - 0.12, E0, n0 - 0.12, n1 + 0.12, 43.0, 43.1, WHITE, True)
    gable(f, (e0 + 0.04, n1 - 0.02), (e0 + 0.04, n0 + 0.02), 43.1, 43.85, MATS, "case")
    for low, way in ((n0 - 0.2, -1), (n1 + 0.2, 1)):
        top = [(e0 - 0.2, low, 43.05), (E0, low, 43.05), (E0, mid, 44.02), (e0 - 0.2, mid, 44.02)]
        f.face(top, SLATE, (0, way, 2))
        f.face([(e, n, z - 0.12) for e, n, z in top], WHITE, (0, 0, -1))
        f.face([top[0], top[3], (e0 - 0.2, mid, 43.9), (e0 - 0.2, low, 42.93)], WHITE, (-1, 0, 0))
        f.face([top[0], top[1], (E0, low, 42.93), (e0 - 0.2, low, 42.93)], WHITE, (0, way, 0))


def behind(f):
    rows = lambda *q: [win(x, 0.95, *z, (3, 4)) for x in q for z in (UP, DOWN)]  # noqa: E731
    clad(f, (E1, N0), (E1, N1), MATS, [(LOW, EAVE - 0.3, "wall")], rows(1.4, 2.9)[:4])
    e0, e1, n0, n1 = EAST
    field = [(LOW, 48.1, "wall")]
    clad(f, (e0, n0), (e1, n0), MATS, field)
    clad(f, (e1, n0), (e1, n1), MATS, field, [win(2.6, 1.1, 44.3, 46.4, (3, 6), rise=0.3)],
         [(2.6, 49.75)])  # fmt: skip
    clad(f, (e1, n1), (e0, n1), MATS, field)
    mid = (n0 + n1) / 2
    for low, way in ((n0 - 0.2, -1), (n1 + 0.2, 1)):
        top = [(7.6, low, 48.0), (e1 + 0.2, low, 48.0), (e1 + 0.2, mid, 49.85), (7.6, mid, 49.85)]
        f.face(top, SLATE, (0, way, 2))
        f.face([(e, n, z - 0.15) for e, n, z in top], WHITE, (0, 0, -1))
        f.face([top[1], top[2], (e1 + 0.2, mid, 49.7), (e1 + 0.2, low, 47.85)], WHITE, (1, 0, 0))
        f.face([top[0], top[1], (e1 + 0.2, low, 47.85), (7.6, low, 47.85)], WHITE, (0, way, 0))
    for e0, e1, n0, n1, top in (SOUTH, FLAT):
        ring = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            long = abs(a[0] - b[0]) + abs(a[1] - b[1])
            wins = [win(long * q, 0.95, 41.2, 42.8, (3, 4)) for q in (0.28, 0.72)]
            clad(f, a, b, MATS, [(LOW, top - 0.15, "wall")], wins if long > 3.9 else wins[:0])
        f.solid(e0 - 0.15, e1 + 0.15, n0 - 0.15, n1 + 0.15, top - 0.2, top, WHITE, True)
        f.face([(*q, top + 0.01) for q in ring], DARK)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    for k in range(18):  # a dense border of mixed shrubs, some in red bloom, up to the sills
        n = 4.1 + 0.42 * k + (3.3 if k > 10 else 0.0)
        spot = f.at(-0.55 - 0.4 * (k % 2), n)
        high = 1.45 + 0.35 * math.sin(k * 2.3)
        garden.bush(m, spot, p.z(*spot), 0.55, high * (0.6 if k % 2 else 1.0),
                    MIXED[k * 5 % 4])  # fmt: skip
    spots = [f.at(-1.4, 4.3 + 0.84 * k + (3.3 if k > 5 else 0.0)) for k in range(9)]
    garden.flowers(m, spots, lambda x, y: p.z(x, y) + 0.3, [garden.SCARLET], 0.26)
    row = [f.at(-0.4 + 0.95 * k, -1.4) for k in range(8)]  # clipped low, toward the arts center
    for spot in row:
        garden.bush(m, spot, p.z(*spot), 0.5, 0.75)
    kind = p.d["kinds"].index
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], f.at(-6.0, 0.0)) > 9]
    for e, n, high, r, name in ((-4.6, -2.6, 9.0, 3.6, "RedMaple"),
                                (-5.4, 13.8, 6.5, 3.6, "RedMaple"),
                                (-5.0, 6.2, 4.6, 1.3, "HoneyLocust")):  # fmt: skip
        p.d["trees"].append([*f.at(e, n), high, r, kind(name)])
    spot = f.at(4.0, -3.2)  # the slim evergreen at the drive
    garden.cypress(m, spot, p.z(*spot), 0.75, 5.6, garden.BODY)
