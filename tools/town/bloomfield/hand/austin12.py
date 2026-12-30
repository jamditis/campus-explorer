"""12 Austin Place (early 1900s), the college's Center for Career Development: a cream house under a
grey hipped roof, one large gabled dormer to the street with a half-round window, and a porch across
the front with a small gable over its steps.

Roofs and places are from the 2023 scan. The front was seen in street-level imagery, October 2026,
by eye: its forms and colours are from there, its sizes are fitted to the scan. UNVERIFIED: the
other sides, and the sizes of windows and doors.
"""

import math

import garden
from houseparts import clad, gable, gabled, hipped, peaked, porch, turned, win
from quad import Frame
from shapely.geometry import Point
from shapely.ops import unary_union
from techcenter import GLASS

ID = "786595800"
CREAM = ("plaster", "trim_f3efe2", "#f3efe2")
WHITE = ("plaster", "trim_f1f0ea", "#f1f0ea")
ROOF = ("shingle", "roof_76787a", "#76787a")
STONE = ("concrete", "trim_a19c92", "#a19c92")
BRICK = ("brick", "wall_brick_7d4c3d", "#7d4c3d")
MATS = {"wall": ("siding", "wall_siding_eee8d5", "#eee8d5"), "case": CREAM, "sash": WHITE,
        "glass": GLASS, "trim": CREAM, "roof": ROOF, "base": STONE,
        "door": ("wood", "trim_4a3527", "#4a3527"),
        "scale": ("siding", "wall_siding_e6dfca", "#e6dfca")}  # fmt: skip
PORCH = {"post": CREAM, "rail": CREAM, "white": WHITE, "floor": STONE, "roof": ROOF, "trim": CREAM,
         "pier": BRICK, "dark": ("metal", "trim_2e2c2a", "#2e2c2a")}  # fmt: skip
LOW, FLOOR, EAVE = 39.0, 40.75, 46.35
E0, E1, N0, N1 = 1.7, 11.9, 0.0, 8.0  # e from the street to the west, n to the south
DORMER = (1.35, 2.35, 6.25, 46.6, 50.3)
FRONT, STEPS = (-0.65, E0, 0.0, 7.9), (0.45, 2.0)
UP, DOWN = (44.25, 45.75), (41.3, 42.95)


def frame(m=None):
    return Frame(m, (158.47, -228.75), 187.78)


def rect(f, e0, e1, n0, n1):
    return f.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])


def footprint():
    f = frame()
    parts = [(E0, E1, N0, N1), FRONT, (-2.1, -0.6, *STEPS)]
    return unary_union([rect(f, *q) for q in parts]).buffer(0)


def plaza():
    return rect(frame(), -7.5, -2.05, 0.5, 1.95)


def boards(f, a, b, wins, high=EAVE - 0.1, top=None):
    w = clad(f, a, b, MATS, [(LOW, 40.45, "base"), (40.45, high, "wall")], wins, top)
    for s in (0, w.len - 0.14):
        w.slab(s, s + 0.14, 40.45, high, 0.03, "case")
    w.slab(0, w.len, high - 0.25, high, 0.05, "case")
    return w


def building(m, ground):
    f = frame(m)
    s = lambda n: N1 - n  # noqa: E731
    door = s(1.3)
    wins = [win(s(n), 0.95, *UP) for n in (6.2, 2.0)]
    wins += [win(s(5.4), 1.9, *DOWN, (1, 2), True)]
    w = boards(f, (E0, N1), (E0, N0), wins)
    w.slab(door - 0.64, door + 0.64, FLOOR, 43.05, 0.05, "case")
    w.slab(door - 0.5, door + 0.5, FLOOR, 42.9, 0.07, "door")
    w.flat(door - 0.32, door + 0.32, 41.8, 42.7, "glass", 0.075)
    dormer(f)
    with m.inferred():
        rows = [win(x, 0.9, *z) for x in (2.2, 7.6) for z in (UP, DOWN)]
        boards(f, (E0, N0), (E1, N0), rows)
        boards(f, (E1, N1), (E0, N1), rows)
        boards(f, (E1, N0), (E1, N1), [win(x, 0.9, *z) for x in (2.0, 5.8) for z in (UP, DOWN)])
        for q, edge in ((turned(f, 1), N0), (turned(f, 3), -N1)):  # the dormers on the two sides
            side = (-8.6, -5.4) if edge == N0 else (5.4, 8.6)
            peak(
                q,
                edge + 0.1,
                4.0 + edge,
                side,
                (46.4, 48.6, 50.1),
                [win(1.6, 1.4, 47.2, 48.5, (1, 2), True)],
            )
        peak(
            turned(f, 2),
            -E1 - 0.05,
            -7.0,
            (-6.0, -2.3),
            (46.4, 48.3, 50.1),
            [win(1.85, 0.9, 47.1, 48.3)],
        )
    hipped(f, (E0, E1, N0, N1), 0.65, EAVE, 50.45, ROOF, CREAM, 0.22)
    f.solid(5.0, 5.7, 5.2, 5.9, 49.3, 51.5, BRICK)
    porch(f, FRONT, FLOOR, 43.35, (0.15, 2.3, 5.05, 7.75), PORCH, ground, STEPS, 0.55, 0.3, 0.075)
    # the small gable of the porch over the steps
    e = FRONT[0] - 0.32
    gable(f, (e, 2.45), (e, 0.0), 43.35, 44.2, MATS, "scale")
    gabled(f, (e, 1.2, 0.0, 2.45), 0.22, 43.38, 44.32, ROOF, CREAM, "e", 0.14, 0.18)


def peak(q, front, back, sides, z, wins):
    peaked(q, front, back, sides, z, MATS, wins, "scale", 0.3)


def dormer(f):
    """The steep gable over the front: a pair of windows and a half-round one above."""
    e, n0, n1, foot, top = DORMER
    half = (n1 - n0) / 2
    w = clad(f, (e, n1), (e, n0), MATS, [(foot, 46.9, "scale")],
             [win(half, 1.6, 47.15, 48.45, (1, 2), True)],
             [(half, top - 0.15)])  # fmt: skip
    turns = [(math.cos(math.pi * k / 10), math.sin(math.pi * k / 10)) for k in range(11)]
    for r, out, mat in ((0.44, 0.03, "case"), (0.33, 0.045, "glass")):
        w.m.poly(
            [w.at(half + r * c, 48.86 - 0.06 * (r > 0.4) + r * s, out) for c, s in turns],
            w.mats[mat],
        )
    gabled(f, (e, 6.0, n0, n1), 0.3, foot, top, ROOF, CREAM, "e", 0.24, 0.35)
    f.solid(e, E0, n0, n1, foot - 0.12, foot, CREAM, True)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    here = footprint().buffer(0.3)
    p.d["trees"] = [t for t in p.d["trees"] if not here.contains(Point(t[:2]))]
    for n in (3.2, 5.0, 6.8):
        spot = f.at(-1.55, n)
        garden.bush(m, spot, p.z(*spot), 0.75, 1.25)
