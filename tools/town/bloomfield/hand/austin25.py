"""25 Austin Place (about 1885), one of the college's wooden houses: a steep roof along the street
with a steeper gable before it, a window of three lights with an arch in the gable, a bay under it,
and a porch along the front and round the south corner.

Roofs and places are from the 2023 scan. The front is measured on the register's photograph of 1977;
its colours, the round-ended shingles, posts and rails were seen in street-level imagery, October
2026, by eye. UNVERIFIED: the back and the north side.
"""

import garden
from houseparts import bay, clad, gabled, peaked, porch, scales, turned, win
from quad import Frame
from shapely.geometry import Point
from shapely.ops import unary_union
from techcenter import GLASS

ID = "1288467570"
CREAM = ("plaster", "trim_f1ead2", "#f1ead2")
WHITE = ("plaster", "trim_f1f0ea", "#f1f0ea")
ROOF = ("shingle", "roof_3f3f41", "#3f3f41")
STONE = ("concrete", "trim_a19c92", "#a19c92")
DOOR = ("wood", "trim_4a3527", "#4a3527")
YELLOW = "#ebdfa6"
MATS = {"wall": ("siding", "wall_siding_ebdfa6", YELLOW), "case": CREAM, "sash": WHITE,
        "glass": GLASS, "trim": CREAM, "roof": ROOF, "base": STONE, "door": DOOR,
        "scale": ("plaster", "wall_scale_ebdfa6", YELLOW)}  # fmt: skip
SKIN = {"scale": scales(MATS["scale"], ("plaster", "wall_scale_b9ad7c", "#b9ad7c"))}
PORCH = {"post": CREAM, "rail": CREAM, "white": WHITE, "floor": STONE, "roof": ROOF, "trim": CREAM,
         "pier": STONE, "dark": ("metal", "trim_2e2c2a", "#2e2c2a")}  # fmt: skip
CHIMNEY = ("brick", "wall_brick_7d4c3d", "#7d4c3d")
LOW, FLOOR, EAVE, RIDGE = 39.4, 41.0, 47.35, 53.6
E0, E1, N0, N1 = 1.85, 15.05, 0.8, 10.0
GABLE = (0.95, 1.2, 7.2, 47.0, 52.95)  # its front, its sides, its foot and ridge
FRONT, SIDE = (-0.75, E0, -1.6, 9.9), (-1.6, N0, -6.3, -E0)
REAR, LEAN = (E1, 17.0, 4.2, 8.7), (E1, 17.7, 8.7, 10.0)
UP, DOWN = (44.75, 46.35), (41.5, 43.2)


def frame(m=None):
    return Frame(m, (181.27, -185.84), -5.34)


def rect(f, e0, e1, n0, n1):
    return f.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])


def footprint():
    f = frame()
    parts = [(E0, E1, N0, N1), FRONT, (E0, 6.3, -1.6, N0), REAR, LEAN, (-1.9, -0.7, 7.3, 9.4)]
    return unary_union([rect(f, *q) for q in parts]).buffer(0)


def plaza():
    return rect(frame(), -8.0, -1.85, 7.5, 9.2)


def boards(f, a, b, wins, high=EAVE - 0.1, top=None):
    w = clad(f, a, b, MATS, [(LOW, 40.75, "base"), (40.75, high, "wall")], wins, top)
    for s in (0, w.len - 0.14):
        w.slab(s, s + 0.14, 40.75, high - 0.1, 0.03, "case")
    w.slab(0, w.len, high - 0.3, high, 0.05, "case")
    return w


def building(m, ground):
    f = frame(m)
    s = lambda n: N1 - n  # noqa: E731
    door = s(8.35)
    wins = [win(s(8.6), 0.95, *UP), win(s(5.9), 1.0, *DOWN), win(s(2.6), 1.0, *DOWN)]
    w = boards(f, (E0, N1), (E0, N0), wins)
    w.slab(door - 0.62, door + 0.62, FLOOR, 43.25, 0.05, "case")
    w.slab(door - 0.48, door + 0.48, FLOOR, 43.1, 0.07, "door")
    w.flat(door - 0.3, door + 0.3, 42.0, 42.9, "glass", 0.075)
    ring = [(E0, 5.95), (1.15, 5.2), (1.15, 3.2), (E0, 2.45)]
    one = [win(0.51, 0.62, *UP)]
    bay(f, ring, [(44.1, 46.95, "wall")], MATS, [one, [win(1.0, 1.35, *UP)], one])
    gable(f)
    peaked(f, 2.75, 5.6, (8.2, 9.8), (48.2, 49.95, 51.0), MATS, [win(0.8, 0.72, 48.55, 49.75)],
           out=0.22)  # fmt: skip
    with m.inferred():
        behind(f)
    gabled(f, (E0, E1, N0, N1), 0.6, EAVE, RIDGE, ROOF, CREAM, "n", 0.22, 0.4)
    f.solid(8.9, 9.6, 6.6, 7.3, 52.6, 54.6, CHIMNEY)
    porch(f, FRONT, FLOOR, 43.6, (-1.3, 1.5, 4.3, 7.1, 9.65), PORCH, ground, (7.4, 9.35), 0.6, 0.3,
          0.08, ends=(False, True), columns=True)  # fmt: skip
    porch(turned(f, 1), SIDE, FLOOR, 43.6, (-6.05, -3.4, -0.9), PORCH, ground, None, 0.6, 0.3, 0.08,
          ends=(True, False), columns=True)  # fmt: skip


def gable(f):
    """The steep gable over the bay, with its window of three lights."""
    e, n0, n1, foot, top = GABLE
    half = (n1 - n0) / 2
    wins = [win(half, 0.85, 48.25, 49.55, rise=0.42)]
    wins += [win(half + way * 0.92, 0.6, 48.25, 49.3) for way in (-1, 1)]
    w = clad(f, (e, n1), (e, n0), MATS, [(foot, foot + 0.05, "scale")], wins, [(half, top - 0.15)],
             SKIN)  # fmt: skip
    w.slab(half - 1.5, half + 1.5, 48.0, 48.16, 0.16, "case")
    w.slab(half - 0.08, half + 0.08, 50.0, 50.35, 0.12, "case")
    for a, b in ((half - 1.4, half - 0.55), (half + 0.55, half + 1.4)):
        w.slab(a, b, 49.42, 49.52, 0.1, "case")
    gabled(f, (e, 8.0, n0, n1), 0.28, foot, top, ROOF, CREAM, "e", 0.26, 0.32)
    f.solid(e, E0, n0, n1, foot - 0.12, foot, CREAM, True)
    f.solid(e - 0.05, e + 0.12, n0 - 0.05, n1 + 0.05, foot - 0.3, foot, CREAM, True)
    for n in (n0 + 0.12, n1 - 0.12):  # the consoles at its corners
        for k, z in enumerate((46.45, 46.2, 45.95)):
            f.solid(e + 0.05 + 0.24 * k, E0, n - 0.12, n + 0.12, z, z + 0.25, CREAM, True)


def behind(f):
    tall = lambda *q: [win(x, 0.9, *z) for x in q for z in (UP, DOWN)]  # noqa: E731
    top = [((E1 - E0) / 2, RIDGE - 0.15)]
    attic = [win((E1 - E0) / 2 + k, 0.85, 48.6, 50.1) for k in (-0.8, 0.8)]
    boards(f, (E0, N0), (E1, N0), [*tall(3.2, 6.2, 10.2), *attic], top=top)
    boards(f, (E1, N1), (E0, N1), [*tall(2.8, 6.6, 10.4), *attic], top=top)
    boards(f, (E1, N0), (E1, N1), tall(1.7))
    e0, e1, n0, n1 = REAR
    boards(f, (e0, n0), (e1, n0), [], 50.3)
    boards(f, (e1, n0), (e1, n1), [*tall(1.2, 3.3), win(2.25, 0.9, 48.2, 49.7)], 50.3,
           [((n1 - n0) / 2, 52.6)])  # fmt: skip
    boards(f, (e1, n1), (e0, n1), [], 50.3)
    gabled(f, (9.0, e1, n0, n1), 0.35, 50.3, 52.8, ROOF, CREAM, "e", 0.2, 0.35)
    e0, e1, n0, n1 = LEAN
    boards(f, (e1, n0), (e1, n1), [], 43.6)
    boards(f, (e1, n1), (e0, n1), [win(1.3, 0.8, 41.6, 43.0)], 43.6)
    boards(f, (REAR[1], n0), (e1, n0), [], 43.6)
    f.solid(e0, e1 + 0.2, n0, n1 + 0.2, 43.6, 43.85, CREAM, True)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    here = footprint().buffer(0.4)
    p.d["trees"] = [t for t in p.d["trees"] if not here.contains(Point(t[:2]))]
    for n, r, high in ((-0.6, 0.8, 1.2), (1.4, 0.75, 1.0), (3.3, 0.85, 1.3), (5.3, 0.75, 1.0)):
        spot = f.at(-1.8, n)
        garden.bush(m, spot, p.z(*spot), r, high)
