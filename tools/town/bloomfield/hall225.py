"""225 Liberty Hall: two wings of red brick, and between them on the east side, from the outside in,
two bays of rough stone with a tall strip of glass in each, a cream front, and a curved lobby of
glass between brick piers.

The outline and the top are the plan's (2023 scan). The east side is measured on a photograph of
https://inside.montclair.edu/campus-life-and-recreation/residence-life/residence-halls, its camera
fitted to the wings' corners. UNVERIFIED: the depth of the lobby, all other sides and the roof.
"""

import garden
from collegehall import STEP
from facade import Wall
from letters import write
from library import UNIT
from looks import material
from quad import Frame
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from techcenter import GLASS

ID = "786603378"
BRICK = material("brick", "#a9503f")
PIER = material("brick", "#8c4a3c")
STONE = ("square_block", "wall_cbc3b1", "#cbc3b1")
CREAM = material("stucco", "#dccda5")
WHITE = ("plaster", "trim_d5d6c8", "#d5d6c8")
GREEN = ("metal", "trim_24463d", "#24463d")
ROOF = ("concrete", "roof_929195", "#929195")
STEEL = ("metal", "trim_9aa2a2", "#9aa2a2")
MATS = {"wall": BRICK, "pier": PIER, "stone": STONE, "cream": CREAM, "trim": WHITE, "glass": GLASS,
        "frame": GREEN, "steel": STEEL}  # fmt: skip
LOW, TOP, DECK = 38.6, 55.26, 54.5
WINDOWS = [(42.15, 44.0), (45.1, 46.7), (48.05, 49.7), (51.05, 52.65)]  # foot and head, each floor
BANDS = (44.41, 53.2)
# the plan in the frame of the east side: s to the north along it, d into the building
WEST = [(36.73, 0.0), (36.73, 15.55), (26.84, 15.55), (26.84, 12.55), (7.65, 12.55), (7.65, 15.58),
        (0.0, 15.58), (0.0, 0.0)]  # fmt: skip
SOUTH, NORTH = 8.64, 27.32  # the wings' corners at the court
BAY, BACK = 1.9, 2.9  # how far the stone bays and the cream front stand back
STONES = (11.6, 24.4)  # the inner ends of the stone bays
EAST = [(0.0, 0.0), (SOUTH, 0.0), (SOUTH, BAY), (STONES[0], BAY), (STONES[0], BACK),
        (STONES[1], BACK), (STONES[1], BAY), (NORTH, BAY), (NORTH, 0.0), (36.73, 0.0)]  # fmt: skip
MIDDLE, HALF = 18.2, 7.1  # of the lobby
PANES = [(-6.6, -5.75), (-5.15, -4.35), (-3.75, -2.95), (-2.3, -1.5), (-0.98, 0.98), (1.5, 2.3),
         (2.95, 3.75), (4.35, 5.15), (5.75, 6.6)]  # fmt: skip
STREET = [2.2, 5.0, 7.79, 10.58, 13.38]  # the windows toward Liberty Street, from the west
ENTRY = 0.95  # half the width of the door under the middle ones, on the path's line in the aerial
FLOOR, SILL, HEAD, CROWN = 40.0, 40.75, 44.1, 44.75


def frame(m=None):
    return Frame(m, (145.32, -107.03), 85.484)


def front(s):
    """The lobby's curved front: how far into the building it stands at s."""
    return 0.6 - 1.2 * (1 - ((s - MIDDLE) / HALF) ** 2)


def curve(out=0.0):
    return [(MIDDLE + t * HALF, front(MIDDLE + t * HALF) - out)
            for t in (k / 7 for k in range(-7, 8))]  # fmt: skip


def footprint():
    f = frame()
    lobby = Polygon([f.at(*p) for p in [*curve(), (MIDDLE + HALF, 3), (MIDDLE - HALF, 3)]])
    return unary_union([f.ring([*EAST, *WEST[1:-1]]), lobby]).buffer(0)


def plaza():
    """The walk along the east side and the paths from both doors."""
    f = frame()
    walk, path = box(-1.0, -4.1, 34.0, -2.6), box(MIDDLE - 1.2, -9.5, MIDDLE + 1.2, -0.4)
    south = box(-6.4, 6.2, 0.1, 9.8)  # from the door to Liberty Street, on the aerial
    parts = (walk, path, south)
    return unary_union([Polygon([f.at(*p) for p in q.exterior.coords]) for q in parts])


def window(w, s, z0, z1, wide, out=0.0, pair=True, grille=True):
    """Dark green sashes, one or two side by side, over a grille for the air."""
    s0, s1, o = s - wide / 2, s + wide / 2, out - 0.12
    at, put = w.at, lambda mat, *p: w.m.poly(list(p), w.mats[mat])
    put("frame", at(s0, z0, out), at(s0, z0, o), at(s0, z1, o), at(s0, z1, out))
    put("frame", at(s1, z0, o), at(s1, z0, out), at(s1, z1, out), at(s1, z1, o))
    put("frame", at(s0, z1, o), at(s1, z1, o), at(s1, z1, out), at(s0, z1, out))
    w.flat(s0, s1, z0, z1, "glass", o)
    o += 0.03
    foot = z0 + (0.36 if grille else 0.08)
    mid = (foot + z1) / 2
    bars = [(s0, s0 + 0.08, z0, z1), (s1 - 0.08, s1, z0, z1), (s0, s1, z0, foot),
            (s0, s1, z1 - 0.08, z1), (s0, s1, mid - 0.04, mid + 0.04)]  # fmt: skip
    if pair:
        bars.append((s - 0.07, s + 0.07, z0, z1))
    for b in bars:
        w.flat(*b, "frame", o)
    w.slab(s0 - 0.08, s1 + 0.08, z0 - 0.1, z0, out + 0.06, "trim")


def wall(f, a, b, mat, top, columns=(), wide=1.85, floors=WINDOWS, bands=BANDS, crown=0.18,
         door=None):  # fmt: skip
    """A wall from a to b with the same windows on `floors` in every column; the lowest floor has
    none over the `door`."""
    w = Wall(f.m, f.at(*a), f.at(*b), MATS)
    z = LOW
    for k, (z0, z1) in enumerate(floors if columns else []):
        holes = [(s - wide / 2, s + wide / 2) for s in columns if k or s != door]
        w.flat(0, w.len, z, z0, mat)
        s = 0.0
        for s0, s1 in holes:
            w.flat(s, s0, z0, z1, mat)
            window(w, (s0 + s1) / 2, z0, z1, wide, pair=wide > 1.2)
            s = s1
        w.flat(s, w.len, z0, z1, mat)
        z = z1
    w.flat(0, w.len, z, top, mat)
    for q in bands:
        w.slab(0, w.len, q - 0.1, q + 0.16, 0.06, "trim")
    w.slab(0, w.len, top - 0.02, top + crown, 0.1, "trim", back=-0.35)
    return w


def stone_bay(f, a, b, glass):
    """Rough stone with thin courses of brick, and a strip of glass in green bars, as high."""
    w = Wall(f.m, f.at(*a), f.at(*b), MATS)
    top, g0, g1 = 55.2, glass - 0.48, glass + 0.48
    w.flat(0, g0, LOW, top, "stone")
    w.flat(g1, w.len, LOW, top, "stone")
    w.flat(g0, g1, 54.0, top, "stone")
    w.flat(g0, g1, LOW, 40.0, "frame")
    w.flat(g0, g1, 40.0, 54.0, "glass", -0.08)
    for s in (g0 + 0.04, glass, g1 - 0.04):
        w.slab(s - 0.035, s + 0.035, 40.0, 54.0, 0.0, "frame", back=-0.08, under=False)
    for z in (40.0, 42.2, 44.4, 46.9, 49.9, 52.2, 53.94):
        w.flat(g0, g1, z, z + 0.08, "frame", -0.04)
    for z in (42.0, 44.5, 47.4, 50.4, 53.0):
        for s0, s1 in ((0, g0), (g1, w.len)):
            w.flat(s0, s1, z, z + 0.2, "pier", 0.012)
    w.slab(-0.2, w.len + 0.2, top, top + 0.4, 0.25, "trim", back=-0.35)


def lobby(f):
    m = f.m
    points = curve()
    for (a, da), (b, db) in zip(points, points[1:], strict=False):
        w = Wall(m, f.at(a, da), f.at(b, db), MATS)
        w.slab(0, w.len, HEAD, HEAD + 0.22, 0.12, "trim", ends=False)
        w.slab(0, w.len, HEAD + 0.22, HEAD + 0.42, 0.24, "trim", ends=False)
        w.slab(0, w.len, HEAD + 0.42, CROWN, 0.4, "trim", ends=False, back=-0.3)
        f.face([(a, da, CROWN - 0.05), (b, db, CROWN - 0.05), (b, BACK, CROWN - 0.05),
                (a, BACK, CROWN - 0.05)], ROOF)  # fmt: skip
    edges = [-HALF, *(e for p in PANES for e in p), HALF]
    for k, (a, b) in enumerate(zip(edges, edges[1:], strict=False)):
        a, b = MIDDLE + a, MIDDLE + b
        w = Wall(m, f.at(a, front(a)), f.at(b, front(b)), MATS)
        if k != 9:  # all but the door
            w.flat(0, w.len, LOW, SILL, "stone", 0.1)
            w.slab(0, w.len, SILL - 0.12, SILL, 0.16, "trim", ends=False, back=-0.1)
        if k % 2 == 0:  # a pier
            w.slab(0, w.len, SILL, HEAD, 0.08, "pier", back=-0.25, under=False)
            continue
        door = k == 9
        foot = FLOOR if door else SILL
        w.flat(0, w.len, foot, HEAD, "glass", -0.1)
        for s in (0.04, w.len - 0.04):
            w.flat(s - 0.04, s + 0.04, foot, HEAD, "frame", -0.07)
        for z in (HEAD - 0.08, *((42.25, 40.02) if door else (43.1, SILL, SILL + 0.7))):
            w.flat(0, w.len, z, z + 0.08, "frame", -0.07)
        if door:
            for s in (w.len / 2, w.len / 2 - 0.86, w.len / 2 + 0.86):
                w.flat(s - 0.07, s + 0.07, FLOOR, 42.25, "frame", -0.06)
            w.flat(0, w.len, 41.0, 41.1, "frame", -0.06)
            w.slab(-0.15, w.len + 0.15, 42.22, 42.5, 0.75, "steel", back=-0.05)
            w.flat(0, w.len, 42.5, 42.85, "frame", -0.05)
            write(w, "225", 0.36, w.len / 2, 42.52, "steel", 0.6)
    f.solid(MIDDLE - 1.2, MIDDLE + 1.2, -1.0, 0.1, LOW, FLOOR - 0.02, STEP)


def spread(length, near=2.2, step=4.2):
    n = max(1, round((length - 2 * near) / step))
    return [near + (length - 2 * near) * k / n for k in range(n + 1)]


def building(m):
    f = frame(m)
    low = WINDOWS[:1]
    wall(f, EAST[0], EAST[1], "wall", TOP, [6.5], floors=low)
    wall(f, EAST[8], EAST[9], "wall", TOP, [36.73 - NORTH - 6.5], floors=low)
    wall(f, EAST[1], EAST[2], "wall", TOP, [0.95], 0.95)
    wall(f, EAST[7], EAST[8], "wall", TOP, [0.95], 0.95)
    stone_bay(f, EAST[2], EAST[3], 1.45)
    stone_bay(f, EAST[6], EAST[7], 1.75)
    for a, b in ((EAST[3], EAST[4]), (EAST[5], EAST[6])):
        w = Wall(m, f.at(*a), f.at(*b), MATS)
        w.flat(0, w.len, LOW, 55.2, "cream")
        w.slab(0, w.len, 55.2, 55.6, 0.25, "trim", back=-0.35)
    mid = MIDDLE - STONES[0]
    w = wall(f, EAST[4], EAST[5], "cream", 54.75, [mid], 1.85, WINDOWS[1:], (53.0,), 0.45)
    for z0, z1 in WINDOWS[1:]:
        for s in (mid - 4.9, mid + 5.5):  # narrow ones to both sides, on the wall
            w.flat(s - 0.47, s + 0.47, z0, z1, "frame", 0.02)
            w.flat(s - 0.38, s + 0.38, z0 + 0.36, (z0 + z1) / 2 + 0.1, "glass", 0.03)
            w.flat(s - 0.38, s + 0.38, (z0 + z1) / 2 + 0.18, z1 - 0.08, "glass", 0.03)
    with m.inferred():
        lobby(f)
        for a, b in zip(WEST, WEST[1:], strict=False):
            length = Polygon([f.at(*a), f.at(*b), f.at(*b)]).length / 2
            if length > 0.1:
                south = a[0] == b[0] == 0.0
                columns = STREET if south else spread(length) if length > 4 else ()
                wall(f, a, b, "wall", TOP, columns, door=STREET[2] if south else None)
        f.flats([(0, SOUTH, 0, 15.5), (NORTH, 36.7, 0, 15.5), (SOUTH, NORTH, BAY, 12.55)], DECK,
                ROOF)  # fmt: skip
        for s0, s1, d0, d1, top in ((11.8, 14.6, 6.4, 8.2, 56.0), (17.5, 19.2, 4.0, 9.5, 55.9),
                                    (22.0, 23.5, 8.0, 10.0, 55.6), (4.0, 6.0, 9.0, 12.0, 55.5),
                                    (30.0, 31.4, 4.0, 5.5, 55.7)):  # fmt: skip
            f.solid(s0, s1, d0, d1, DECK, top, UNIT)
        # the door to Liberty Street
        deep = WEST[-2][1] - STREET[2]
        door = Wall(m, f.at(-0.03, deep + ENTRY), f.at(-0.03, deep - ENTRY), MATS)
        door.flat(0, door.len, LOW, 42.2, "frame")
        for s in (ENTRY - 0.42, ENTRY + 0.42):
            door.flat(s - 0.34, s + 0.34, 40.2, 42.05, "glass", 0.02)
        door.slab(-0.3, door.len + 0.3, 42.2, 42.42, 1.2, "steel")


def yard(m, ground):
    """Clipped bushes along the front, lamps, a bench and a bin, as on the photograph."""
    f = frame(m)
    at = lambda s, out: (f.at(s, -out), ground(*f.at(s, -out)))  # noqa: E731
    for s in (3.6, 4.8, 6.0, 7.2, 28.6, 29.9, 31.2):
        garden.bush(m, *at(s, 0.9), 0.62, 0.95)
    for s in (11.6, 12.7, 13.8, 14.9, 16.0, 20.5, 21.6, 22.7, 23.8, 24.9):
        garden.bush(m, *at(s, 0.75 - front(s)), 0.6, 0.9)
    for s in (14.9, 21.4):
        garden.lamp(m, *at(s, 4.4))
    (a, z), (b, _) = at(24.6, 4.6), at(26.4, 4.6)
    garden.bench(m, a, b, z, garden.GREY, 1)
    garden.bin_(m, *at(16.5, 2.3))


def build(m, p):
    building(m)
    yard(m, p.z)
