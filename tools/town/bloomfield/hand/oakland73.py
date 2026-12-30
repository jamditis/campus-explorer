"""73 Oakland Avenue (about 1870), one of the college's houses: a pale yellow Italianate front with
wide eaves on brackets, arched windows with blue-grey shutters, a red door and a porch with square
blue-grey posts that goes round the north corner.

Roofs and places are from the 2023 scan; the front was seen in street-level imagery, November 2024,
by eye. UNVERIFIED: the back and the south side, the sizes of windows and doors.
"""

import garden
from houseparts import gabled, pitch, porch, turned, win
from quad import Frame
from woodhouse import House, area, clear, door, materials, rows

ID = "786603387"
BLUE = "#7d8c9c"
MATS, PORCH = materials("#eee0ac", "#8494a3", "#58585a", "#9c2620", shut=BLUE, post=BLUE)
CREAM = ("plaster", "trim_f1ead6", "#f1ead6")
MATS["case"], PORCH["rail"] = CREAM, CREAM
TRIM = MATS["trim"]
FLOOR, EAVE = 40.85, 48.05
FRONT, REAR, LEAN = (1.9, 8.0, 0.3, 7.8), (8.0, 13.8, 0.3, 10.2), (13.8, 15.5, 2.0, 8.3)
DOWN, UP = (41.75, 43.2), (44.95, 46.35)


def frame(m=None):
    return Frame(m, (309.89, -203.75), -3.33)


def footprint():
    return area(frame(), FRONT, REAR, LEAN, (0.0, 1.9, 0.0, 10.3), (1.9, 8.0, 7.8, 10.3),
                (-1.6, 0.0, 4.6, 6.2))  # fmt: skip


def plaza():
    return area(frame(), (-7.5, -1.55, 4.75, 6.05))


def building(m, ground):
    f = frame(m)
    h = House(f, MATS, 38.6, 40.5, EAVE)
    arch = {"rise": 0.2, "shut": "lr"}
    mid = (FRONT[3] - FRONT[2]) / 2
    front = [win(s, 0.8, *UP, **arch) for s in (1.35, mid, 6.15)]
    front += [win(mid + k, 0.55, 48.3, 49.15, rise=0.24) for k in (-0.36, 0.36)]
    front += [win(s, 0.95, 41.3, 43.1) for s in (4.75, 6.35)]
    w = h.block(FRONT, {0: front}, tops={0: [(mid, 50.0)]}, skip=(1, 2, 3))[0]
    door(w, 2.35, FLOOR)
    gabled(f, (FRONT[0], 11.0, *FRONT[2:]), 0.75, EAVE, 50.15, MATS["roof"], TRIM, "e", 0.2, 0.75)
    e = FRONT[0]  # brackets under the wide eaves, and a frieze
    w.slab(0, w.len, EAVE - 0.4, EAVE - 0.05, 0.07, "trim")
    for n in (0.55, 2.1, 6.0, 7.55):
        z = 49.75 - abs(n - 4.05) * 0.56
        f.solid(e - 0.55, e, n - 0.07, n + 0.07, z - 0.28, z - 0.02, TRIM, True)
        f.solid(e - 0.28, e, n - 0.07, n + 0.07, z - 0.6, z - 0.28, TRIM, True)
    with m.inferred():
        h.block(FRONT, {1: rows((1.6, 4.4), DOWN, UP), 3: rows((1.7, 4.4), DOWN, UP)}, skip=(0, 2))
        for wall, places in ((1, (1.6, 4.2)), (2, (2.0, 7.9)), (3, (1.6, 4.2))):
            top = {} if wall == 2 else {wall: [(3.0, 50.0)]}
            h.block(REAR, {wall: rows(places, DOWN, UP)}, tops=top,
                    skip=[k for k in range(4) if k != wall])  # fmt: skip
        h.boards((8.0, 10.2), (8.0, 7.8), rows((1.2,), UP))
        h.block(LEAN, {2: rows((1.6, 4.6), (41.4, 42.8))}, 43.45, skip=(0,))
        for n in (1.0, 3.3, 5.6):
            f.solid(n + 1.9, n + 2.02, -0.25, 0.3, EAVE - 0.5, EAVE - 0.1, TRIM, True)
    gabled(f, REAR, 0.55, EAVE, 50.1, MATS["roof"], TRIM, "n", 0.2, 0.5)
    pitch(f, (LEAN[1] + 0.25, 43.45), (LEAN[0], 43.95), LEAN[2] - 0.2, LEAN[3] + 0.2, MATS["roof"],
          TRIM, 0.15)  # fmt: skip
    f.solid(5.0, 5.7, 1.0, 1.7, 48.0, 51.0, ("brick", "wall_brick_7d4c3d", "#7d4c3d"))
    porch(f, (0.0, 1.9, 0.0, 10.3), FLOOR, 43.55, (0.25, 2.5, 4.55, 6.25, 8.2, 10.05), PORCH,
          ground, (4.65, 6.15), 0.5, 0.35, 0.09, ends=(True, False))  # fmt: skip
    porch(turned(f, 3), (-10.3, -7.8, 1.9, 8.0), FLOOR, 43.55, (4.3, 7.75), PORCH, ground, None,
          0.5, 0.35, 0.09, ends=(False, True))  # fmt: skip


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    # the tall clipped hedge between this house and the next, from the scan
    garden.hedge(m, f.at(-6.0, 12.3), f.at(4.6, 12.3), p.z, 1.6, 2.8)
    for n in (1.2, 3.0, 8.0, 9.4):
        spot = f.at(-0.75, n)
        garden.bush(m, spot, p.z(*spot), 0.55, 0.8)
