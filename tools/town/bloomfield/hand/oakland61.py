"""61 Oakland Avenue, one of the college's houses: a small white house, its gable to the street,
with a door in the middle under a plain white head, four steps with black rails, and round shrubs.

Roofs and places are from the 2023 scan; the front was seen in street-level imagery, October 2026,
by eye. UNVERIFIED: the back and the sides, the sizes and the number of the windows.
"""

import garden
from houseparts import gabled, rod, win
from quad import Frame
from woodhouse import IRON, STONE, House, area, clear, door, materials, rows

ID = "1288467566"
MATS, _ = materials("#eeede6", "#f3f2ec", "#5c5a56", "#39424c")
FLOOR, EAVE, RIDGE = 40.2, 45.85, 48.0
MAIN, REAR, LEAN = (0.4, 9.5, 0.4, 7.6), (9.5, 14.8, 2.5, 7.4), (9.5, 14.8, 0.6, 2.5)
DOWN, UP = (41.05, 42.5), (43.75, 45.05)


def frame(m=None):
    return Frame(m, (304.78, -250.36), -4.17)


def footprint():
    return area(frame(), MAIN, REAR, LEAN, (-1.3, 0.4, 3.0, 5.0))


def plaza():
    return area(frame(), (-6.0, -1.25, 3.3, 4.7))


def building(m, ground):
    f = frame(m)
    h = House(f, MATS, 38.6, 40.0, EAVE)
    mid = (MAIN[3] - MAIN[2]) / 2
    wins = [*rows((1.45, 5.75), DOWN, UP, wide=0.95), win(mid, 0.8, *UP), win(mid, 0.6, 46.2, 47.0)]
    w = h.block(MAIN, {0: wins}, tops={0: [(mid, RIDGE - 0.12)]}, skip=(1, 2, 3))[0]
    door(w, mid, FLOOR, 1.0, 2.15)
    for s in (mid - 0.75, mid + 0.6):
        w.slab(s, s + 0.15, FLOOR, 42.4, 0.09, "case")
    w.slab(mid - 0.9, mid + 0.9, 42.4, 42.75, 0.16, "case")
    w.slab(mid - 0.98, mid + 0.98, 42.75, 42.85, 0.24, "case")
    with m.inferred():
        sides = {1: rows((1.8, 4.6, 7.2), DOWN, UP), 3: rows((1.8, 4.6, 7.2), DOWN, UP)}
        h.block(MAIN, {**sides, 2: rows((3.6,), UP)}, tops={2: [(mid, RIDGE - 0.12)]}, skip=(0,))
        h.block(REAR, {2: rows((1.3, 3.5), DOWN), 3: rows((1.6, 3.8), DOWN)}, 44.65,
                {2: [(2.45, 45.8)]}, skip=(0, 1))  # fmt: skip
        h.block(LEAN, {1: rows((1.6, 3.8), DOWN)}, 42.9, skip=(0, 3))
        h.boards((9.5, 2.5), (14.8, 2.5), (), 44.65, low=42.8)
    roof, trim = MATS["roof"], MATS["trim"]
    gabled(f, MAIN, 0.35, EAVE, RIDGE, roof, trim, "e", 0.18, 0.35)
    gabled(f, REAR, 0.3, 44.65, 45.9, roof, trim, "e", 0.16, 0.3)
    f.solid(LEAN[0], LEAN[1] + 0.2, LEAN[2] - 0.2, LEAN[3], 42.9, 43.05, trim, True)
    # the chimney off the middle, that the record of 1977 speaks of
    f.solid(5.6, 6.2, 5.0, 5.6, 46.4, 49.0, ("brick", "wall_brick_7d4c3d", "#7d4c3d"))
    f.solid(5.54, 6.26, 4.94, 5.66, 48.85, 49.0, STONE)
    n0, n1 = 3.15, 4.85  # the steps
    foot = ground(*f.at(-1.2, 4.0))
    f.solid(-0.35, 0.4, n0, n1, foot - 0.4, FLOOR, STONE)
    for k in range(1, 4):
        z = FLOOR - (FLOOR - foot) * k / 4
        f.solid(-0.35 - 0.3 * k, -0.05 - 0.3 * k, n0, n1, foot - 0.4, z, STONE)
    for n in (n0 + 0.06, n1 - 0.06):
        rod(f, (-1.2, n, foot + 1.0), (-0.3, n, FLOOR + 0.9), 0.02, IRON)
        rod(f, (-0.3, n, FLOOR + 0.9), (0.4, n, FLOOR + 0.9), 0.02, IRON)
        for e, z in ((-1.2, foot), (-0.3, FLOOR)):
            f.solid(
                e - 0.02, e + 0.02, n - 0.02, n + 0.02, z - 0.2, z + (1.0 if e < -1 else 0.9), IRON
            )


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    for n, r in ((0.9, 0.65), (2.2, 0.6), (5.8, 0.6), (7.1, 0.65)):
        spot = f.at(-0.45, n)
        garden.bush(m, spot, p.z(*spot), r, r * 1.45)
