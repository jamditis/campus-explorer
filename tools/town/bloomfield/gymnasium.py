"""Bloomfield's gymnasium: a high brick hall with a flat roof and a low wing along its east side.

Places and heights are from the 2023 scan and the 2020 aerial. UNVERIFIED: the brick's colour,
windows and doors, which no photograph shows.
"""

from collegehall import BLACK, STEP
from library import UNIT, flat
from quad import LOW, Frame, rim, sides
from shapely.ops import unary_union

ID = "786603381"
WIDE, WING, LONG = 21.4, 27.25, 37.8
ROOF, EAST, TOP = 47.2, 47.6, 48.1  # the hall's roof falls to the west
LANDING = (22.9, 27.2, LONG - 0.05, 40.4)
DOOR = 40.3
MACHINES = [(22.9, 25.7, 25.2, 29.2, 47.95), (23.4, 26.3, 20.1, 22.0, 46.1),
            (23.2, 25.7, 12.1, 16.1, 48.0), (22.0, 23.0, 24.6, 29.8, 45.9),
            (22.0, 23.3, 11.6, 16.8, 45.9)]  # fmt: skip


def frame(m=None):
    return Frame(m, (310.45, -189.02), -4.81)


def footprint():
    f = frame()
    e0, e1, n0, n1 = LANDING
    return unary_union([f.ring(flat(0, WING, 0, LONG)), f.ring(flat(e0, e1, n0, n1 + 0.9))])


def build(m, p):
    f = frame(m)
    ring = flat(0, WIDE, 0, LONG)
    f.walls(ring, (LOW, 44.4, ROOF), (None, 0.8), None, 4.2, (2.4, 1.6), skip=(1,), panes=(4, 2))
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        rim(f, a, b, ROOF, TOP)
    west = ROOF + 0.05
    f.face([(0, 0, west), (WIDE, 0, EAST), (WIDE, LONG, EAST), (0, LONG, west)], BLACK)
    f.solid(9.9, 11.4, 2.6, 5.3, 47.2, 49.0, UNIT)
    ring = flat(WIDE, WING, 0, LONG)
    doors = [(2, 3.0, 1.0, DOOR + 0.02, 42.6)]
    f.walls(ring, (LOW, DOOR, 44.45), (None, 1.2), 44.95, 4.2, (1.6, 1.2), doors, skip=(3,))
    f.flats([(WIDE, WING, 0, LONG)], 44.45, BLACK)
    for *area, top in MACHINES:
        f.solid(*area, 44.4, top, UNIT)
    e0, e1, n0, n1 = LANDING
    f.solid(e0, e1, n0, n1, LOW, DOOR, STEP)
    low = p.z(*f.at((e0 + e1) / 2, n1 + 1.2))
    for k in range(1, 4):
        n = n1 + 0.3 * (k - 1)
        f.solid(e0, e1, n - 0.05, n + 0.3, LOW, DOOR - k * (DOOR - low) / 4, STEP)
    ends = [((e1, n1), (e1, n0), (1, 0, 0)), ((e0, n1), (e0, n0), (-1, 0, 0))]
    sides(f, [(*end, DOOR, DOOR) for end in ends], p.z)
