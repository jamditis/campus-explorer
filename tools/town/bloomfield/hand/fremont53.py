"""53 Fremont Street (about 1890), one of the college's houses: a round corner tower under a tall
pointed roof, a gable to the street with an arched window between two small ones, and a porch closed
in with white windows, a small pediment over its open end.

Roofs and places are from the 2023 scan; the front is from the college's small photograph and
street-level imagery, October 2026, by eye. UNVERIFIED: the other sides, the sizes of windows.
"""

import math

import garden
from forms import turned as lathe
from houseparts import clad, gable, gabled, porch, win
from quad import Frame
from shapely.geometry import Point
from woodhouse import House, area, clear, door, materials, rows

ID = "1288467577"
BRICK = ("brick", "wall_brick_8a5a48", "#8a5a48")
MATS, PORCH = materials("#e8e6de", "#f3f1ea", "#777a7d", "#3a2c24", base=BRICK)
WALL, TRIM, ROOF = MATS["wall"], MATS["trim"], MATS["roof"]
FLOOR, EAVE = 40.95, 47.35
FRONT, CROSS, WING = (2.0, 7.3, 0.9, 7.4), (3.2, 11.4, 0.9, 11.4), (11.4, 15.3, 2.6, 11.4)
LOW = (15.3, 17.6, 6.3, 11.4)
TOWER, R = (3.4, 10.6), 1.75
UP, DOWN = (44.75, 46.3), (41.8, 43.3)


def frame(m=None):
    return Frame(m, (239.745, -271.744), 96.39)


def footprint():
    f = frame()
    parts = area(f, FRONT, CROSS, WING, LOW, (-0.2, 2.0, 0.0, 8.9), (2.0, 3.2, 7.4, 8.9),
                 (-1.8, -0.2, 6.7, 8.4))  # fmt: skip
    return parts.union(Point(f.at(*TOWER)).buffer(R))


def plaza():
    return area(frame(), (-7.0, -1.75, 6.9, 8.2))


def building(m, ground):
    f = frame(m)
    h = House(f, MATS, 38.9, 40.7, EAVE)
    wide = FRONT[3] - FRONT[2]
    wins = [win(s, 0.9, *UP) for s in (1.7, 4.8)]
    wins += [win(wide / 2, 0.72, 48.0, 49.1, rise=0.36)]
    wins += [win(wide / 2 + k, 0.5, 48.05, 48.9) for k in (-0.95, 0.95)]
    h.block(FRONT, {0: wins}, tops={0: [(wide / 2, 50.75)]}, skip=(1, 2, 3))
    f.solid(FRONT[0] - 0.35, FRONT[0], FRONT[2] - 0.3, FRONT[3] + 0.3, 47.15, 47.35, TRIM, True)
    h.block(CROSS, {0: [win(3.1, 0.7, 45.0, 45.9), win(2.6, 0.9, *DOWN)]}, skip=(1, 2, 3))
    tower(f)
    with m.inferred():
        top = [((CROSS[1] - CROSS[0]) / 2, 51.75)]
        h.block(CROSS, {1: [*rows((2.2, 5.8), DOWN, UP), *rows((3.3, 4.9), (48.6, 50.0))],
                        2: rows((1.0,), UP),
                        3: [*rows((4.2, 6.6), DOWN, UP), *rows((4.1,), (48.6, 50.0))]},
                tops={1: top, 3: top}, skip=(0,))  # fmt: skip
        h.boards((2.0, 0.9), (3.2, 0.9))
        h.boards((3.2, 7.4), (2.0, 7.4))
        n = (WING[3] - WING[2]) / 2
        h.block(WING, {1: rows((2.0,), DOWN, UP), 2: rows((2.0, 6.8), DOWN, UP),
                       3: rows((2.0,), DOWN, UP)}, tops={2: [(n, 49.75)]}, skip=(0,))  # fmt: skip
        h.block(LOW, {2: rows((1.4, 3.6), DOWN)}, 44.3, skip=(0,))
        f.solid(LOW[0], LOW[1] + 0.2, LOW[2] - 0.2, LOW[3] + 0.2, 44.3, 44.5, TRIM, True)
    gabled(f, CROSS, 0.45, EAVE, 51.9, ROOF, TRIM, "n", 0.2, 0.4)
    gabled(f, (FRONT[0], 8.0, *FRONT[2:]), 0.4, EAVE, 50.9, ROOF, TRIM, "e", 0.2, 0.45)
    gabled(f, (9.0, WING[1], *WING[2:]), 0.4, EAVE, 49.95, ROOF, TRIM, "e", 0.2, 0.4)
    f.solid(6.4, 7.1, 2.2, 2.9, 49.5, 52.9, BRICK)
    with m.inferred():  # there are more than one; the scan shows only the first
        f.solid(13.7, 14.3, 6.7, 7.3, 48.8, 51.6, BRICK)
    sunroom(f, h, ground)


def tower(f):
    """Round boards to the eaves, a band of shingles, a white room, the pointed roof."""
    c, n, m = f.at(*TOWER), 24, f.m
    band = ("shingle", "roof_8d8a82", "#8d8a82")
    base = math.radians(96.39)
    lathe(m, c, [(R, 38.9), (R, 40.7)], BRICK, n, base)
    lathe(m, c, [(R, 40.7), (R, 43.6)], WALL, n, base)
    lathe(m, c, [(R, 43.6), (R + 0.08, 43.65), (R + 0.08, 43.85), (R, 43.9)], TRIM, n, base)
    lathe(m, c, [(R, 43.9), (R, 46.7)], WALL, n, base)
    lathe(m, c, [(R, 46.7), (R + 0.16, 46.8), (R + 0.16, 46.95)], TRIM, n, base)
    lathe(m, c, [(R + 0.16, 46.95), (R, 47.6)], band, n, base)
    lathe(m, c, [(R, 47.6), (R, 49.35)], TRIM, n, base)
    lathe(m, c, [(R, 49.35), (R + 0.4, 49.45), (R + 0.4, 49.58)], TRIM, n, base)
    lathe(m, c, [(R + 0.42, 49.56), (R * 0.62, 51.0), (0.0, 53.2)], ROOF, n, base)
    lathe(m, c, [(0.05, 53.1), (0.05, 53.6), (0.0, 53.7)], TRIM, 8)
    for turn, heights in ((180, ((42.0, 43.3), (44.6, 46.2), (47.95, 49.1))),
                          (135, ((44.6, 46.2), (47.95, 49.1))),
                          (225, ((47.95, 49.1),))):  # fmt: skip
        t = math.radians(turn)
        out, across = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
        at = lambda s, r, out=out, across=across: tuple(  # noqa: E731
            TOWER[i] + out[i] * r + across[i] * s for i in (0, 1)
        )
        for z0, z1 in heights:
            for half, r, grow, mat in ((0.48, R + 0.015, 0.1, "case"), (0.37, R + 0.03, 0, "glass"),
                                       (0.37, R + 0.045, None, "sash")):  # fmt: skip
                a, b = at(half, r), at(-half, r)
                low, high = (z0 - grow, z1 + grow) if grow is not None else (
                    (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03)  # fmt: skip
                f.face([(*a, low), (*b, low), (*b, high), (*a, high)], MATS[mat], (*out, 0))
                for s, way in ((half, across), (-half, (-across[0], -across[1]))):  # its edges
                    a, b = at(s, r - 0.05), at(s, r)
                    f.face([(*a, low), (*b, low), (*b, high), (*a, high)], MATS[mat], (*way, 0))


def sunroom(f, h, ground):
    """The porch: open under its pediment at the west end, the rest closed in with windows."""
    porch(f, (-0.2, 2.0, 0.0, 8.9), FLOOR, 43.6, (6.6, 8.6), PORCH, ground, (6.75, 8.4), 0.5, 0.3,
          0.09, ends=(False, True), rail=False, skirt="")  # fmt: skip
    wins = [win(0.62 + 1.02 * k, 0.86, 41.75, 43.2) for k in range(6)]
    fields = [(38.9, 41.5, "base"), (41.5, 43.55, "case")]
    clad(f, (-0.1, 6.4), (-0.1, 0.1), MATS, fields, wins)
    clad(f, (-0.1, 0.1), (2.0, 0.1), MATS, fields, [win(1.05, 1.3, 41.75, 43.2, (2, 2))])
    clad(f, (2.0, 6.4), (-0.1, 6.4), MATS, fields, [win(1.05, 1.0, 41.05, 43.1)])
    clad(f, (2.0, 0.1), (2.0, 0.9), MATS, fields)
    inner = clad(f, (2.0, 7.4), (2.0, 6.4), MATS, [(FLOOR, 43.55, "wall")])
    door(inner, 0.5, FLOOR, 0.85)
    gable(f, (-0.45, 9.1), (-0.45, 6.2), 43.62, 44.65, MATS, "wall")
    gabled(f, (-0.45, 2.0, 6.2, 9.1), 0.15, 43.65, 44.8, ROOF, TRIM, "e", 0.12, 0.15)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    for n, r in ((0.8, 0.7), (2.4, 0.75), (4.0, 0.7), (5.4, 0.65), (9.7, 0.7), (11.2, 0.8)):
        spot = f.at(-1.0 if n < 9 else 0.9, n)
        garden.bush(m, spot, p.z(*spot), r, r * 1.35)
