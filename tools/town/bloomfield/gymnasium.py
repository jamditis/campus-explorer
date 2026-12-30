"""Bloomfield's gymnasium: a high brick hall with a flat roof and a low wing along its east side.

Places and heights are from the 2023 scan and the 2020 aerial. The sides to Liberty Street and
Oakland Avenue were seen in street-level imagery, October 2021, by eye: dark brick, nearly blank,
a few tall windows with grey panels under dark glass, the steps, the long ramp with red rails, the
hedges and the large evergreen at the corner. UNVERIFIED: the sizes of the windows and of the low
block at the south end, and the other two sides, left blank.
"""

import garden
import windows
from collegehall import BLACK, MATS, STEP
from facade import Wall
from houseparts import rod
from library import UNIT, flat
from looks import material
from quad import LOW, Frame
from shapely.ops import unary_union

ID = "786603381"
WIDE, WING, LONG = 21.4, 27.25, 37.8
ROOF, EAST, TOP = 47.2, 47.6, 48.1  # the hall's roof falls to the west
LANDING = (22.9, 27.2, LONG - 0.05, 40.4)
DOOR = 40.3
MACHINES = [(22.9, 25.7, 25.2, 29.2, 47.95), (23.4, 26.3, 20.1, 22.0, 46.1),
            (23.2, 25.7, 12.1, 16.1, 48.0), (22.0, 23.0, 24.6, 29.8, 45.9),
            (22.0, 23.3, 11.6, 16.8, 45.9)]  # fmt: skip

BLOCK = (5.6, 10.2, -1.9, 0.05, 42.3)  # the low block at the south end
RAMP = (10.4, 22.95, 38.5, 40.1)  # west, east, south, north
RAILS = (0.45, 0.95)  # heights over the floor

PALE = ("metal", "trim_c9c8c1", "#c9c8c1")
PANEL = ("metal", "trim_9ea2a1", "#9ea2a1")
RED = ("metal", "trim_a8282c", "#a8282c")
LOOK = {
    **MATS,
    "wall": material("brick", "#8a5648"),
    "sash": PALE,
    "trim": PALE,
    "leaf": BLACK,
    "panel": PANEL,
}
FIR = ("wood", "trim_2c4030", "#2c4030")
TALL = (41.0, 46.3)  # foot and head of the tall windows


def frame(m=None):
    return Frame(m, (310.45, -189.02), -4.81)


def footprint():
    f = frame()
    e0, e1, n0, n1 = LANDING
    parts = [(0, WING, 0, LONG), (e0, e1, n0, n1 + 0.9), BLOCK[:4], RAMP]
    return unary_union([f.ring(flat(*q)) for q in parts]).buffer(0)


def plaza():
    f = frame()  # the walk from the foot of the ramp to the sidewalk
    return f.ring(flat(8.6, 10.45, 38.5, 45.6))


def wall(f, a, b, z0, z1, top, tall=(), small=(), doors=()):
    """A brick wall with a thin pale coping; `tall`: the middles of the tall windows."""
    w = Wall(f.m, f.at(*a), f.at(*b), LOOK)
    foot, head = TALL
    if tall:
        windows.row(w, z0, z1, [(s - 1.1, s + 1.1, foot, head) for s in tall], (), (2, 3), False)
        for s in tall:  # grey panels fill the two lower thirds
            w.flat(s - 1.05, s + 1.05, foot + 0.05, foot + (head - foot) * 2 / 3, "panel", -0.12)
    else:
        windows.row(w, z0, z1, list(small), list(doors), (2, 2), False)
    w.flat(0, w.len, z1, top - 0.14, "wall")
    w.slab(0, w.len, top - 0.14, top, 0.06, "trim", 0.35)


def build(m, p):
    f = frame(m)
    sw, se, ne, nw = flat(0, WIDE, 0, LONG)
    wall(f, ne, nw, LOW, ROOF, TOP, tall=(WIDE - 9.6, WIDE - 4.0))
    wall(f, nw, sw, LOW, ROOF, TOP, tall=(6.0, 12.6, 19.2, 25.8))
    with f.m.inferred():
        wall(f, sw, se, LOW, ROOF, TOP)
        wall(f, se, ne, 44.4, ROOF, TOP)
    west = ROOF + 0.05
    f.face([(0, 0, west), (WIDE, 0, EAST), (WIDE, LONG, EAST), (0, LONG, west)], BLACK)
    f.solid(9.9, 11.4, 2.6, 5.3, 47.2, 49.0, UNIT)
    sw, se, ne, nw = flat(WIDE, WING, 0, LONG)
    wall(f, ne, nw, LOW, 44.45, 44.95, doors=[(1.6, 4.4, DOOR + 0.02, 42.6)])
    with f.m.inferred():
        wall(f, sw, se, LOW, 44.45, 44.95)
        wall(f, se, ne, LOW, 44.45, 44.95)
    f.flats([(WIDE, WING, 0, LONG)], 44.45, BLACK)
    block(f)
    for *area, top in MACHINES:
        f.solid(*area, 44.4, top, UNIT)
    e0, e1, n0, n1 = LANDING
    f.solid(e0, e1, n0, n1, LOW, DOOR, STEP)
    low = p.z(*f.at((e0 + e1) / 2, n1 + 1.2))
    for k in range(1, 4):
        n = n1 + 0.3 * (k - 1)
        f.solid(e0, e1, n - 0.05, n + 0.3, LOW, DOOR - k * (DOOR - low) / 4, STEP)
    foot = n1 + 0.9
    for e in (e0 + 1.6, e1 - 0.05):  # red rails beside the steps and round the landing
        rail(f, (e, n1, DOOR), (e, foot, low), 1)
    rail(f, (e1 - 0.05, n0 + 0.1, DOOR), (e1 - 0.05, n1, DOOR), 2)
    rail(f, (e0, n1 - 0.05, DOOR), (e0 + 1.6, n1 - 0.05, DOOR), 1)
    ramp(f, p)


def rail(f, a, b, count):
    """Two red bars from a to b, a post at each end and `count` - 1 between."""
    for up in RAILS:
        rod(f, (*a[:2], a[2] + up), (*b[:2], b[2] + up), 0.025, RED)
    for k in range(count + 1):
        e, n, z = (a[i] + (b[i] - a[i]) * k / count for i in range(3))
        f.solid(e - 0.03, e + 0.03, n - 0.03, n + 0.03, z - 0.3, z + RAILS[1] + 0.02, RED)


def ramp(f, p):
    e0, e1, n0, n1 = RAMP
    low = p.z(*f.at(e0, (n0 + n1) / 2)) + 0.03
    f.face([(e0, n0, low), (e1, n0, DOOR), (e1, n1, DOOR), (e0, n1, low)], STEP)
    for n, way in ((n0, -1), (n1, 1)):
        f.face([(e0, n, LOW), (e1, n, LOW), (e1, n, DOOR), (e0, n, low)], STEP, (0, way, 0))
        n -= 0.07 * way
        rail(f, (e0 + 0.05, n, low), (e1, n, DOOR), 8)


def block(f):
    e0, e1, n0, n1, top = BLOCK
    sw, se, ne, nw = flat(e0, e1, n0, n1)
    wall(f, nw, sw, LOW, top - 0.3, top, small=[(0.6, 1.4, 40.9, 41.7)])
    with f.m.inferred():
        wall(f, sw, se, LOW, top - 0.3, top)
        wall(f, se, ne, LOW, top - 0.3, top)
    f.flats([(e0, e1, n0, n1)], top - 0.25, BLACK)


def surround(m, p):
    """Hedges at the walls to the streets and the large evergreen at the corner."""
    f = frame(m)
    spot = f.at(-6.2, 28.6)
    p.d["trees"] = [t for t in p.d["trees"] if abs(t[0] - spot[0]) + abs(t[1] - spot[1]) > 2]
    garden.cypress(m, f.at(-5.4, 32.5), p.z(*f.at(-5.4, 32.5)), 4.4, 13.6, FIR, 28, 34)
    for a, b in (((-0.9, 1.0), (-0.9, 27.0)), ((0.6, 38.6), (8.2, 38.6))):
        garden.hedge(m, f.at(*a), f.at(*b), p.z, 0.8, 0.95)
