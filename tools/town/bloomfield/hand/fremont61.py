"""61 Fremont Street (about 1900), one of the college's houses: white, two floors under one broad
roof with a gable in its middle, and a low porch with white rails that goes round the east corner.

Roofs and places are from the 2023 scan; the front was seen in street-level imagery, October 2026,
by eye, behind its evergreens. UNVERIFIED: the back and the sides, the sizes of windows and doors.
"""

import garden
from houseparts import gabled, peaked, porch, turned, win
from quad import Frame
from woodhouse import House, area, clear, door, materials, rows

ID = "1288467575"
MATS, PORCH = materials("#efeee6", "#f4f3ec", "#4f4d4b", "#39424c")
FLOOR, EAVE, RIDGE = 40.75, 47.15, 52.05
MAIN, REAR, BACK = (2.4, 12.9, 1.4, 11.4), (9.0, 13.6, 1.4, 6.4), (12.9, 15.4, 3.8, 9.9)
UP, DOWN = (44.6, 46.1), (41.6, 43.1)


def frame(m=None):
    return Frame(m, (202.869, -276.436), 96.24)


def footprint():
    return area(frame(), MAIN, REAR, BACK, (0.0, 2.4, 0.0, 11.4), (2.4, 6.6, 0.0, 1.4),
                (-1.6, 0.0, 5.0, 6.7))  # fmt: skip


def plaza():
    return area(frame(), (-7.0, -1.55, 5.2, 6.5))


def building(m, ground):
    f = frame(m)
    h = House(f, MATS, 38.8, 40.5, EAVE)
    wins = [win(s, 0.95, *UP) for s in (1.5, 3.8, 6.2, 8.5)]
    wins += [win(s, 1.0, *DOWN) for s in (1.5, 3.7, 8.3)]
    w = h.block(MAIN, {0: wins}, skip=(1, 2, 3))[0]
    door(w, 5.6, FLOOR)
    pair = [win(1.7, 1.7, 48.35, 49.55, pair=True)]
    peaked(f, 2.75, 7.4, (4.8, 8.2), (47.2, 49.3, 51.0), MATS, pair, out=0.35)
    roof, trim = MATS["roof"], MATS["trim"]
    with m.inferred():
        top = [((MAIN[1] - MAIN[0]) / 2, RIDGE - 0.15)]
        sides = [*rows((2.0, 5.2, 8.4), DOWN, UP), *rows((4.5, 6.1), (48.6, 49.9))]
        h.block(MAIN, {1: sides, 3: sides}, tops={1: top, 3: top}, skip=(0, 2))
        h.block(MAIN, {2: rows((8.6,), DOWN, UP)}, skip=(0, 1, 3))
        peak = {2: [((REAR[3] - REAR[2]) / 2, 50.8)]}
        h.block(REAR, {2: rows((1.3, 3.7), UP)}, tops=peak, skip=(0,))
        h.block(BACK, {2: rows((1.6, 4.4), DOWN), 3: rows((1.2,), DOWN)}, 46.7, skip=(0,))
        f.solid(BACK[0], BACK[1] + 0.25, BACK[2] - 0.25, BACK[3] + 0.25, 46.7, 46.9, trim, True)
    gabled(f, MAIN, 0.5, EAVE, RIDGE, roof, trim, "n", 0.2, 0.45)
    gabled(f, REAR, 0.4, EAVE, 50.95, roof, trim, "e", 0.2, 0.4)
    f.solid(6.6, 7.3, 6.0, 6.8, 51.0, 53.2, ("brick", "wall_brick_7d4c3d", "#7d4c3d"))
    porch(f, (0.0, 2.4, 0.0, 11.4), FLOOR, 43.3, (0.25, 2.6, 5.0, 6.7, 9.0, 11.15), PORCH, ground,
          (5.05, 6.65), 0.4, 0.4, 0.09, ends=(False, True))  # fmt: skip
    porch(turned(f, 1), (0.0, 1.4, -6.6, -2.4), FLOOR, 43.3, (-6.35, -4.4), PORCH, ground, None,
          0.4, 0.4, 0.09, ends=(True, False))  # fmt: skip
    for n in (0.25, 2.6, 5.0, 6.7, 9.0, 11.15):  # brackets under the porch's low roof
        for way in (-1, 1):
            f.solid(0.08, 0.16, n + way * 0.09, n + way * 0.32, 43.0, 43.12, trim, True)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    green = garden.BODY
    for n, r, high in ((1.2, 0.95, 4.6), (3.2, 0.85, 3.8), (9.3, 0.9, 4.2)):  # the evergreens
        spot = f.at(-1.9, n)
        garden.cypress(m, spot, p.z(*spot), r, high, green)
