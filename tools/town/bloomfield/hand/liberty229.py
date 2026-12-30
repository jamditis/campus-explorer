"""229 Liberty Street, one of the college's houses: cream boards with green-grey trim, a hipped roof
with a small hipped dormer, a sunroom wing of two floors to the west, and a gabled hood on posts
over a red door.

Roofs and places are from the 2023 scan. The hood, the door and the window beside it are on a
photograph by the university (autumn 2025); the rest of the front was seen in street-level imagery,
October 2026, by eye. UNVERIFIED: the other sides, the sizes of windows.
"""

import garden
from houseparts import dormer, gable, gabled, hipped, win
from quad import Frame
from woodhouse import STONE, House, area, clear, door, materials, rows

ID = "786603379"
MATS, PORCH = materials("#efead6", "#8fb3a6", "#66686a", "#a5231f")
WHITE = PORCH["white"]
FLOOR, EAVE = 40.95, 46.9
MAIN, WING, REAR = (3.0, 15.6, 0.4, 9.6), (0.8, 10.2, 7.6, 13.6), (15.6, 17.3, 3.5, 6.1)
BACK = (10.2, 15.4, 9.6, 12.8)
ROOM, BAY = (1.6, 3.0, 2.3, 7.6), (0.5, 3.0, 0.1, 2.3)
HOOD = (0.1, 1.6, 3.35, 6.1)
UP, DOWN = (44.6, 46.1), (41.75, 43.2)


def frame(m=None):
    return Frame(m, (126.178, -109.307), 84.15)


def footprint():
    return area(frame(), MAIN, WING, REAR, BACK, ROOM, BAY, HOOD, (-1.4, 0.1, 3.6, 5.9))


def plaza():
    return area(frame(), (-6.0, -1.35, 3.9, 5.6))


def building(m, ground):
    f = frame(m)
    h = House(f, MATS, 38.9, 40.65, EAVE)
    h.block(MAIN, {0: [win(s, 0.95, *UP) for s in (4.4, 7.6)]}, skip=(1, 2, 3))
    five = [win(0.75 + 0.9 * k, 0.72, *z) for k in range(6) for z in ((44.4, 46.1), (41.5, 43.2))]
    h.block(WING, {0: five}, skip=(1, 2, 3))
    room = h.block(ROOM, {0: [win(0.72, 0.85, 41.55, 43.15)]}, 43.95, skip=(1, 2, 3))[0]
    door(room, 3.35, FLOOR, 1.0, 2.1, light=False)
    fan = [(-0.3, 1.72), (0.3, 1.72), (0.22, 1.9), (0, 1.98), (-0.22, 1.9)]
    room.m.poly([room.at(3.35 + s, FLOOR + z, 0.078) for s, z in fan], MATS["glass"])
    room.slab(1.85, 2.35, 41.9, 42.5, 0.1, "case")  # the letter box
    h.block(
        BAY, {0: [win(0.45 + 0.65 * k, 0.52, 41.6, 43.1) for k in range(3)]}, 43.85, skip=(2, 3)
    )
    h.boards((3.0, 2.3), (0.5, 2.3), (), 43.85)
    roof, trim = MATS["roof"], MATS["trim"]
    f.solid(BAY[0] - 0.25, 3.0, BAY[2] - 0.25, BAY[3] + 0.2, 43.85, 44.02, trim, True)
    f.face([(1.3, 2.2, 43.97), (1.3, 7.6, 43.97), (3.0, 7.6, 44.45), (3.0, 2.2, 44.45)], roof)
    f.solid(1.3, 3.0, 2.2, 7.6, 43.8, 43.96, trim, True)
    hood(f, h, ground)
    with m.inferred():
        h.block(MAIN, {1: rows((2.4, 5.6, 9.8), DOWN, UP), 2: rows((1.4, 7.8), DOWN, UP),
                       3: rows((2.0, 4.2), DOWN, UP)}, skip=(0,))  # fmt: skip
        h.block(WING, {3: rows((1.2, 3.0, 4.8, 6.6, 8.4), DOWN, UP), 2: rows((4.2,), DOWN, UP)},
                skip=(0, 1))  # fmt: skip
        h.block(
            BACK, {2: rows((1.6,), DOWN, UP), 3: rows((1.4, 3.6), DOWN, UP)}, 46.45, skip=(0, 1)
        )
        f.solid(10.2, 15.6, 9.6, 13.0, 46.45, 46.65, MATS["trim"], True)
        h.boards((0.8, 7.6), (3.0, 7.6), rows((1.1,), UP))
        h.block(REAR, {2: rows((1.3,), DOWN, UP, (47.2, 48.4))}, 49.1, skip=(0,))
        hipped(f, (13.0, REAR[1], *REAR[2:]), 0.3, 49.1, 49.75, roof, trim, 0.15)
    hipped(f, MAIN, 0.5, EAVE, 50.4, roof, trim, 0.2)
    hipped(f, (WING[0], WING[1], 6.4, WING[3]), 0.4, EAVE, 48.15, roof, trim, 0.2)
    dormer(f, (3.9, 5.0), 1.7, 47.6, 48.9, 49.6, 3.0, (-1, 0), MATS, panes=2)


def hood(f, h, ground):
    """A gabled hood on white posts, wide grey steps up to the red door."""
    e0, e1, n0, n1 = HOOD
    trim, roof = MATS["trim"], MATS["roof"]
    foot = ground(*f.at(-1.4, 4.7))
    f.solid(e0, e1, n0, n1, foot - 0.4, FLOOR, STONE)
    count = max(2, round((FLOOR - foot) / 0.17))
    for k in range(1, count):
        z = FLOOR - (FLOOR - foot) * k / count
        f.solid(e0 - 0.32 * k, e0 - 0.32 * (k - 1), n0 + 0.2, n1 - 0.2, foot - 0.4, z, STONE)
    for n in (n0 + 0.15, n1 - 0.15):
        f.solid(e0 + 0.08, e0 + 0.26, n - 0.09, n + 0.09, FLOOR, 43.35, trim)
        f.solid(e0 + 0.03, e0 + 0.31, n - 0.14, n + 0.14, 43.23, 43.35, trim, True)
        f.solid(e0 + 0.1, e1, n - 0.07, n + 0.07, 43.35, 43.65, trim, True)
    f.solid(e0 + 0.05, e0 + 0.28, n0, n1, 43.35, 43.65, trim, True)
    f.solid(e0, e1 + 0.2, n0 - 0.05, n1 + 0.05, 43.65, 43.72, trim, True)
    gable(f, (e0 + 0.1, n1), (e0 + 0.1, n0), 43.7, 44.75, MATS, "wall")
    gabled(f, (e0 + 0.1, 3.0, n0, n1), 0.2, 43.72, 44.9, roof, trim, "e", 0.14, 0.2)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    for e, n, r in ((0.6, 6.9, 0.5), (-0.1, 8.6, 0.5), (-0.1, 10.0, 0.55), (-0.1, 11.6, 0.5),
                    (-0.2, 1.2, 0.5)):  # fmt: skip
        spot = f.at(e, n)
        garden.bush(m, spot, p.z(*spot), r, r * 1.5)
    tones = [("wood", f"trim_{c}", f"#{c}") for c in ("c0392b", "e3c75a", "b8506e")]
    garden.flowers(m, [f.at(-0.9 - 0.25 * (k % 2), 7.4 + 0.33 * k) for k in range(18)], p.z, tones)
