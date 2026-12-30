"""185 Liberty Street, one of the college's houses: a low stuccoed ground floor before a white upper
floor, a wide brown roof with an eyebrow dormer, an orange brick chimney, blue-green shutters.

Roofs and places are from the 2023 scan; the front was seen in street-level imagery, October 2016,
by eye. UNVERIFIED: the sides and the back, the number and the sizes of the windows, the door.
"""

import math

import garden
from houseparts import clad, gabled, hipped, pitch, win
from quad import Frame
from woodhouse import House, area, clear, door, materials, rows

ID = "1288467567"
MATS, _ = materials("#efeee7", "#f3f1e8", "#625348", "#5a4030", shut="#557a7c")
STUCCO = ("stucco", "wall_stucco_d8cdb4", "#d8cdb4")
ORANGE = ("brick", "wall_brick_b5653f", "#b5653f")
LOW = MATS | {"wall": STUCCO}
FLOOR, EAVE = 40.0, 47.1
FRONT, MAIN, SIDE = (0.1, 7.6, 0.0, 12.6), (7.6, 20.1, 2.0, 12.3), (7.6, 19.8, 0.4, 2.0)


def frame(m=None):
    return Frame(m, (305.636, -119.818), 84.72)


def footprint():
    return area(frame(), FRONT, MAIN, SIDE)


def plaza():
    return area(frame(), (-7.0, 0.05, 5.4, 6.8))


def building(m, ground):
    f = frame(m)
    h, low = House(f, MATS, 38.6, 39.8, EAVE), House(f, LOW, 38.6, 39.7, 43.05)
    wins = [win(s, 1.0, 40.85, 42.35, shut="lr") for s in (1.6, 4.1, 8.7, 11.1)]
    w = low.block(FRONT, {0: wins}, skip=(1, 2, 3))[0]
    door(w, 6.45, FLOOR)
    w.slab(5.6, 7.3, 42.35, 42.5, 0.5, "case")
    w = h.block(
        MAIN, {0: [win(s, 0.95, 45.0, 46.4) for s in (1.6, 4.2, 6.6, 9.0)]}, skip=(1, 2, 3)
    )[0]
    for k in range(11):  # the panels of the upper floor
        w.slab(w.len * k / 10 - 0.03, w.len * k / 10 + 0.03, 44.2, EAVE - 0.2, 0.02, "case")
    with m.inferred():
        # the low front rises to the house under its one flat slope
        for n, a, b in ((FRONT[2], 0.1, 7.6), (FRONT[3], 7.6, 0.1)):
            top = [(7.5, 44.0), (0, 43.05)] if a < b else [(7.5, 43.05), (0, 44.0)]
            base = [(38.6, 39.7, "base"), (39.7, 43.05, "wall")]
            clad(f, (a, n), (b, n), LOW, base, rows((1.8, 5.2), (40.85, 42.35)), top)
        top, wins = [(6.25, 53.0)], [*rows((2.6, 6.25, 9.9), (41.2, 42.7), (44.8, 46.3)),
                                     *rows((5.4, 7.1), (48.6, 50.0))]  # fmt: skip
        h.block(MAIN, {1: wins, 2: rows((2.0, 5.1, 8.2), (41.2, 42.7), (44.8, 46.3)), 3: wins},
                tops={1: top, 3: top}, skip=(0,))  # fmt: skip
        low.block(SIDE, {1: rows((2.5, 6, 9.5), (41.0, 42.4))}, 43.8, skip=(3,))
        for n0, n1 in ((0.0, 0.4), (12.3, 12.6)):  # behind the ends of the front
            low.boards((7.6, n0), (7.6, n1), (), 44.0)
    roof, trim = MATS["roof"], MATS["trim"]
    pitch(f, (-0.25, 43.15), (7.6, 44.25), FRONT[2] - 0.3, FRONT[3] + 0.3, roof, trim, 0.18)
    f.solid(SIDE[0] - 0.2, SIDE[1] + 0.2, SIDE[2] - 0.25, SIDE[3], 43.8, 44.0, trim, True)
    gabled(f, MAIN, 0.5, EAVE, 53.25, roof, trim, "n", 0.2, 0.4)
    # the steep tent roof over the west end of the front
    h.block((8.4, 12.2, 8.9, 12.45), {0: [win(1.75, 1.3, 47.9, 48.9, pair=True)]}, 49.2, skip=(2,))
    hipped(f, (8.4, 12.2, 8.9, 12.45), 0.35, 49.2, 52.4, roof, trim, 0.18)
    eyebrow(f, 5.2, roof, trim)
    f.solid(15.9, 18.1, 7.0, 7.7, 49.0, 53.9, ORANGE)
    f.solid(15.8, 18.2, 6.9, 7.8, 53.9, 54.05, MATS["base"])


def eyebrow(f, mid, roof, trim):
    """A low window under a wave of the roof."""
    e, z, wide, high = 9.2, 48.75, 1.7, 0.75
    line = [(mid + wide * (k / 6 - 1), z + high * (0.5 + 0.5 * math.cos(math.pi * (k / 6 - 1))))
            for k in range(13)]  # fmt: skip
    inner = [(mid + (n - mid) * 0.62, z + (h - z) * 0.72) for n, h in line]
    for out, shape, mat in ((0, line, trim), (0.02, inner, MATS["glass"])):
        for (a, p), (b, q) in zip(shape, shape[1:], strict=False):
            f.face([(e - out, a, z - 0.1), (e - out, b, z - 0.1), (e - out, b, q), (e - out, a, p)],
                   mat, (-1, 0, 0))  # fmt: skip
    for (a, p), (b, q) in zip(line, line[1:], strict=False):
        f.face([(e - 0.3, a, p + 0.05), (e - 0.3, b, q + 0.05), (e + 2.2, b, q + 0.2),
                (e + 2.2, a, p + 0.2)], roof)  # fmt: skip
        f.face([(e - 0.3, a, p - 0.05), (e - 0.3, b, q - 0.05), (e - 0.3, b, q + 0.05),
                (e - 0.3, a, p + 0.05)], trim, (-1, 0, 0))  # fmt: skip


def build(m, p):
    building(m, p.z)
    f = frame(m)
    clear(p, footprint().buffer(0.4))
    garden.hedge(m, f.at(-1.0, -2.3), f.at(12.0, -2.3), p.z, 1.3, 2.4)  # conifers to the east
    for n in (1.0, 3.0, 4.6, 7.8, 9.8, 11.6):
        spot = f.at(-0.6, n)
        garden.bush(m, spot, p.z(*spot), 0.55, 0.75)
