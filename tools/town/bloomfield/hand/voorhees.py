"""Voorhees Hall (about 1870), the college's cream wooden house on Franklin Street: a deep eave on
paired brackets that swings up in a round gable over the middle, round-headed windows with blue
shutters, a wide porch on six posts, and a smaller porch on the north side.

Places, eaves and ridges are from the 2023 scan. The front and the north side are measured on the
college's photographs and a walk filmed in 2024, with the scan's lengths as their scale.
UNVERIFIED: the south side and the back.
"""

import math

import garden
import kerbside
import letters
from facade import Wall
from houseparts import balustrade, barrel, clad, hipped, pitch, porch, stairs, win
from quad import Frame
from shapely.ops import unary_union
from techcenter import GLASS

ID = "786595797"
WHITE = ("plaster", "trim_f0ede2", "#f0ede2")
BROWN = ("wood", "trim_4a2b27", "#4a2b27")
TAN = ("wood", "trim_9a7a5e", "#9a7a5e")
OAK = ("wood", "trim_b07850", "#b07850")
AMBER = ("metal", "trim_c9a24a", "#c9a24a")
IRON = ("metal", "trim_232527", "#232527")
ROOF = ("shingle", "roof_54524f", "#54524f")
PIER = ("brick", "wall_brick_7d4c3d", "#7d4c3d")
MATS = {"wall": ("siding", "wall_siding_f2f0ea", "#f2f0ea"), "case": WHITE, "sash": WHITE,
        "glass": GLASS, "trim": WHITE, "shutter": ("wood", "trim_44647f", "#44647f"),
        "slat": ("wood", "trim_38556e", "#38556e"), "brown": BROWN, "oak": OAK, "amber": AMBER,
        "iron": IRON, "base": PIER}  # fmt: skip
PORCH = {"post": WHITE, "rail": BROWN, "white": WHITE, "floor": TAN, "roof": ROOF, "trim": WHITE,
         "pier": PIER, "dark": IRON}  # fmt: skip
LOW, FLOOR, EAVE, RIDGE = 39.0, 40.75, 48.0, 49.25
# the main house, the taller part behind it to the north, the wing behind to the south
E0, E1, N0, N1 = 1.15, 9.5, 0.05, 11.65
MID, HALF = 5.85, 2.65  # the round gable
BEHIND, WING = (8.0, 12.3, 5.6, 11.7), (9.4, 15.0, 0.1, 5.7)
FRONT, SIDE = (-0.95, E0, 0.3, 11.4), (4.4, 7.6, N1, 13.35)  # the two porches
STEPS = (4.45, 7.25)
POSTS = (0.45, 4.0, 7.7, 11.25)
UP, DOWN = (44.05, 45.65), (41.15, 43.15)


def frame(m=None):
    return Frame(m, (87.08, -241.09), 25.47)


def rect(f, e0, e1, n0, n1):
    return f.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])


def footprint():
    f = frame()
    parts = [(E0, E1, N0, N1), BEHIND, WING, FRONT, SIDE, (-2.4, -0.9, *STEPS)]
    return unary_union([rect(f, *q) for q in parts]).buffer(0)


def plaza():
    f = frame()
    return unary_union([rect(f, -9.5, -2.3, 4.9, 6.8), rect(f, 0.5, 4.5, 13.6, 14.9)])


def building(m, ground):
    f = frame(m)
    front(f)
    with m.inferred():
        back(f)
    north(f)
    roofs(f)
    porch(f, FRONT, FLOOR, 43.55, POSTS, PORCH, ground, STEPS, 0.35, 0.42, 0.085,
          brackets=BROWN)  # fmt: skip
    inlays(f)
    lamps(f)
    entry(f, ground)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    for n, r, high in ((2.9, 1.3, 2.3), (0.2, 1.35, 2.4), (8.7, 0.9, 1.5), (10.3, 1.0, 1.7),
                       (12.2, 1.15, 2.1), (14.0, 1.0, 1.6)):  # fmt: skip
        spot = f.at(-2.1, n)  # large round yews
        garden.bush(m, spot, p.z(*spot), r, high)
    with m.inferred():  # UNVERIFIED: the places of the meter and of the pole with its solar panel
        kerbside.put(p, "meter_station", f.at(-12.0, 9.0))
        x, y, z = kerbside.pole(m, p, f.at(-12.0, 1.5), high=7.0)
        m.box((x + 0.2, y - 0.2), (1.0, 0.0), (0.3, 0.3), z + 4.4, z + 4.44,
              ("metal", "roof_1d2430", "#1d2430"), True)  # fmt: skip


def pairs(s, z, wide=0.62, gap=0.84, rise=0.16, shut=True):
    """Two round-headed windows side by side with a shutter outside each."""
    return [win(s - gap / 2, wide, *z, rise=rise, shut="l" if shut else ""),
            win(s + gap / 2, wide, *z, rise=rise, shut="r" if shut else "")]  # fmt: skip


def front(f):
    s = lambda n: N1 - n  # noqa: E731
    r = (HALF**2 + 1.2**2) / 2.4
    arc = lambda q: EAVE + math.sqrt(max(0, r * r - (q - MID) ** 2)) - (r - 1.2) - 0.24  # noqa: E731
    spots = [MID - HALF + 0.1 + (2 * HALF - 0.2) * k / 12 for k in range(13)]
    top = [(s(n), max(arc(n), 47.9)) for n in spots]
    wins = [*pairs(s(9.35), UP), *pairs(s(2.45), UP), win(s(6.0), 0.85, *UP, rise=0.2, shut="lr"),
            *pairs(s(5.9), (47.1, 47.95), 0.48, 0.66, 0.2)]  # fmt: skip
    for n in (9.35, 2.45):
        wins += [win(s(n) - 0.42, 0.66, *DOWN, shut="l"), win(s(n) + 0.42, 0.66, *DOWN, shut="r")]
    w = clad(f, (E0, N1), (E0, N0), MATS, [(LOW, 40.4, "base"), (40.4, 47.85, "wall")], wins, top)
    # the double door with its lattice panes, the light over it
    a, b = s(5.85) - 0.95, s(5.85) + 0.95
    w.slab(a - 0.16, b + 0.16, FLOOR, 43.45, 0.05, "case")
    w.slab(a, b, FLOOR, 42.95, 0.07, "oak")
    w.flat(a + 0.03, b - 0.03, 43.05, 43.32, "amber", 0.062)
    for c in (a + 0.06, (a + b) / 2 + 0.03):
        q = [(0.1, 41.75), (0.25, 41.6), (0.64, 41.6), (0.79, 41.75), (0.79, 42.6), (0.64, 42.78),
             (0.25, 42.78), (0.1, 42.6)]  # fmt: skip
        w.m.poly([w.at(c + x, z, 0.076) for x, z in q], AMBER)
        w.slab(c + 0.12, c + 0.77, 40.95, 41.45, 0.085, "oak")
        for k in range(-3, 5):  # the crossed bars
            for way in (-1, 1):
                pts = [(0.12 + (0.0 if way > 0 else 0.65), 41.65 + k * 0.22),
                       (0.12 + (0.65 if way > 0 else 0.0), 41.65 + k * 0.22 + 0.65)]  # fmt: skip
                bar(w, c, pts, (0.12, 0.77, 41.62, 42.76))
    w.slab((a + b) / 2 - 0.02, (a + b) / 2 + 0.02, FLOOR, 42.95, 0.08, "brown")
    for c in (-0.1, 0.1):  # the two handles
        w.slab((a + b) / 2 + c - 0.02, (a + b) / 2 + c + 0.02, 41.3, 41.62, 0.12, "iron")
    sign, k = b + 0.2, 0.62  # a white board with a brown edge, between the door and the shutter
    for d, out, mat in ((0.03, 0.045, "brown"), (0.0, 0.055, "case")):
        x = [(-d, -d), (1.4 + d, -d), (1.4 + d, 0.47 + d), (1.1, 0.47 + d),
             (0.7, 0.67 + d), (0.3, 0.47 + d), (-d, 0.47 + d)]  # fmt: skip
        w.m.poly([w.at(sign + q * k, 42.02 + z * k, out) for q, z in x], w.mats[mat])
    letters.write(w, "VOORHEES HALL", 0.13 * k, sign + 0.7 * k, 42.02 + 0.22 * k, "iron", 0.062)
    w.flat(sign + 0.35 * k, sign + 1.05 * k, 42.02 + 0.1 * k, 42.02 + 0.14 * k, "brown", 0.062)
    teeth(w, 0.05, s(MID) - HALF, 47.72)
    teeth(w, s(MID) + HALF, w.len - 0.05, 47.72)
    corners(w)
    brackets(w, [s(n) for n in (11.0, 9.05, 2.7, 0.75)], EAVE - 0.24)
    w.slab(s(MID) - 0.07, s(MID) + 0.07, 48.42, 48.92, 0.4, "brown", under=True)


def teeth(w, a, b, z, out=0.06):
    """A brown strip whose lower edge is cut in small points."""
    n = max(1, round((b - a) / 0.13))
    step = (b - a) / n
    w.flat(a, b, z + 0.05, z + 0.13, "brown", out)
    for k in range(n):
        s = a + step * k
        w.m.poly([w.at(s, z + 0.05, out), w.at(s + step / 2, z - 0.02, out),
                  w.at(s + step, z + 0.05, out)], w.mats["brown"])  # fmt: skip


def inlays(f):
    """The brown strips let into the posts of the porch, and the cut strip over its beam."""
    e = FRONT[0] + 0.035
    face = Wall(f.m, f.at(e, FRONT[3]), f.at(e, FRONT[2]), MATS)
    for n in POSTS:
        s = FRONT[3] - n
        face.slab(s - 0.03, s + 0.03, 41.55, 42.85, 0.015, "brown")
        face.slab(s - 0.03, s + 0.03, FLOOR + 0.12, FLOOR + 0.58, 0.05, "brown")
    teeth(face, 0.1, face.len - 0.1, 43.33, 0.03)


def bar(w, c, pts, area):
    (x0, z0), (x1, z1) = pts
    a, b, low, high = area
    if min(z0, z1) < low:
        t = (low - z0) / (z1 - z0)
        x0, z0 = x0 + (x1 - x0) * t, low
    if z1 > high:
        t = (high - z0) / (z1 - z0)
        x1, z1 = x0 + (x1 - x0) * t, high
    if z1 - z0 < 0.03 or z0 >= high:
        return
    d = 0.009
    q = [(x0 - d, z0), (x0 + d, z0), (x1 + d, z1), (x1 - d, z1)]
    w.m.poly([w.at(c + x, z, 0.08) for x, z in q], IRON)
    assert a < b


def corners(w):
    """White boards at the corners, the frieze with its row of small blocks."""
    for a in (0, w.len - 0.18):
        w.slab(a, a + 0.18, 40.4, 47.5, 0.03, "case")


def brackets(w, places, z, high=0.5, out=0.5):
    """Pairs of brown brackets under the eave."""
    for s in places:
        for a in (s - 0.24, s + 0.1):
            w.slab(a, a + 0.14, z - high * 0.45, z, out, "brown")
            w.slab(a, a + 0.14, z - high, z - high * 0.45, out * 0.55, "brown")


def north(f):
    """The gable to the north, with a pair of windows in it, and the small porch's door."""
    a, b = (E1, N1), (E0, N1)
    s = lambda e: E1 - e  # noqa: E731
    wins = [win(s(2.7), 0.8, *DOWN, rise=0.2), win(s(2.7), 0.8, *UP, rise=0.2),
            win(s(6.9), 0.8, *UP, rise=0.2), win(s(6.9), 0.7, *DOWN, rise=0.2),
            *pairs(s(5.3), (47.0, 47.9), 0.42, 0.58, 0.18, False)]  # fmt: skip
    top = [(s(5.3), RIDGE - 0.15)]
    w = clad(f, a, b, MATS, [(LOW, 40.4, "base"), (40.4, 47.85, "wall")], wins, top)
    corners(w)
    brackets(w, [s(1.75), s(8.8)], EAVE - 0.3)
    d = s(5.4)
    w.slab(d - 0.62, d + 0.62, FLOOR, 43.15, 0.05, "case")
    w.slab(d - 0.48, d + 0.48, FLOOR, 42.95, 0.07, "oak")
    for x in (-0.36, 0.06):
        for z, high in ((40.95, 0.7), (41.8, 0.95)):
            w.slab(d + x, d + x + 0.3, z, z + high, 0.085, "oak")


def back(f):
    field = [(LOW, 40.4, "base"), (40.4, 47.85, "wall")]
    s = lambda e: e - E0  # noqa: E731
    wins = [win(s(e), 0.8, *z, rise=0.2) for e in (2.9, 7.2) for z in (UP, DOWN)]
    wins += pairs(s(5.3), (47.0, 47.9), 0.42, 0.58, 0.18, False)
    w = clad(f, (E0, N0), (E1, N0), MATS, field, wins, [(s(5.3), RIDGE - 0.15)])
    corners(w)
    brackets(w, [s(1.75), s(8.8)], EAVE - 0.3)
    clad(f, (E1, N0), (E1, 5.7), MATS, field)
    a, b, c, d = BEHIND
    field = [(LOW, 40.4, "base"), (40.4, 49.3, "wall")]
    rows = lambda *q: [win(x, 0.8, *z, rise=0.2) for x in q for z in (UP, DOWN)]  # noqa: E731
    clad(f, (b, c), (b, d), MATS, field, rows(1.6, 4.4))
    clad(f, (b, d), (a, d), MATS, field, rows(1.4))
    clad(f, (a, d), (a, c), MATS, [(47.0, 49.3, "wall")])
    clad(f, (a, c), (b, c), MATS, field)
    a, b, c, d = WING
    field = [(LOW, 40.4, "base"), (40.4, 46.6, "wall")]
    two = [win(x, 0.8, *z) for x in (1.6, 4.0) for z in ((44.0, 45.5), (41.2, 42.9))]
    top = [((d - c) / 2, 47.8)]
    clad(f, (a, c), (b, c), MATS, field, two)
    clad(f, (b, c), (b, d), MATS, field, two, top)
    clad(f, (b, d), (a, d), MATS, field, two[:2])


def roofs(f):
    m, out = f.m, 0.62
    drop = lambda e: RIDGE - (RIDGE - EAVE) * abs(e - 5.3) / 4.2  # noqa: E731
    lines = (E0 - out, E1 + out)
    ridge = (5.3, RIDGE)
    for n0, n1 in ((N0 - out, MID - HALF + 0.12), (MID + HALF - 0.12, N1 + out)):
        pitch(f, (lines[0], drop(lines[0])), ridge, n0, n1, ROOF, WHITE, 0.24)
    pitch(f, (E0, drop(E0)), ridge, MID - HALF, MID + HALF, ROOF, WHITE, 0.05)
    pitch(f, (lines[1], drop(lines[1])), ridge, N0 - out, N1 + out, ROOF, WHITE, 0.24)
    barrel(f, lines[0], 5.3, MID, HALF + 0.15, EAVE - 0.2, 1.42, ROOF, WHITE)
    for n in (N0, N1):  # the eaves that turn the corner at the gables
        way = -1 if n == N0 else 1
        a, b = sorted((n, n + way * out))
        for c, d in ((lines[0], 2.45), (8.1, lines[1])):
            f.solid(c, d, a, b, EAVE - 0.4, EAVE - 0.16, WHITE, True)
    with m.inferred():
        hipped(f, BEHIND, 0.45, 49.4, 50.3, ROOF, WHITE, 0.22)
        a, b, c, d = WING
        mid = (c + d) / 2
        for low in (c - 0.4, d + 0.4):
            slope(f, (a, b + 0.4), low, mid, 46.45, 47.95)
        f.solid(8.6, 9.2, 3.2, 3.8, 48.0, 50.4, PIER)


def slope(f, run, low, mid, z0, z1):
    """A slope whose ridge runs along e."""
    way = 1 if low > mid else -1
    top = [(run[0], low, z0), (run[1], low, z0), (run[1], mid, z1), (run[0], mid, z1)]
    f.face(top, ROOF, (0, way, 3))
    f.face([(e, n, z - 0.18) for e, n, z in top], WHITE, (0, 0, -1))
    f.face([(run[0], low, z0 - 0.18), (run[1], low, z0 - 0.18), *top[1::-1]], WHITE, (0, way, 0))
    f.face([(run[1], low, z0 - 0.18), (run[1], mid, z1 - 0.18), top[2], top[1]], WHITE, (1, 0, 0))


def lamps(f):
    for n in (4.55, 7.15):
        f.solid(E0 - 0.28, E0 - 0.1, n - 0.09, n + 0.09, 42.45, 42.85, IRON, True)
        f.solid(E0 - 0.22, E0, n - 0.02, n + 0.02, 42.9, 42.95, IRON, True)


def entry(f, ground):
    """The porch on the north side: four posts, a gable to the street, steps to the street."""
    e0, e1, n0, n1 = SIDE
    f.solid(e0, e1, n0, n1, LOW, FLOOR, ("concrete", "trim_a19c92", "#a19c92"))
    for e in (e0 + 0.12, e1 - 0.12):
        f.solid(e - 0.09, e + 0.09, n1 - 0.21, n1 - 0.03, FLOOR, 43.0, WHITE)
        f.solid(e - 0.14, e + 0.14, n1 - 0.26, n1 + 0.02, 42.65, 42.75, WHITE, True)
        f.solid(e - 0.05, e + 0.05, n1 - 0.025, n1 - 0.015, FLOOR + 1.0, 42.6, BROWN)
    f.solid(e0, e1, n0, n1, 43.0, 43.25, WHITE, True)
    mid = (n0 + n1) / 2 - 0.1
    a, b, top = e0 - 0.4, e1 + 0.4, 44.05
    for low in (n0 - 0.05, n1 + 0.4):
        slope(f, (a, b), low, mid, 43.35, top)
    f.face([(e0, n0, 43.2), (e0, n1, 43.2), (e0, mid, top - 0.12)], MATS["wall"], (-1, 0, 0))
    f.face([(e1, n0, 43.2), (e1, n1, 43.2), (e1, mid, top - 0.12)], MATS["wall"], (1, 0, 0))
    balustrade(f, (e0 + 0.2, n1 - 0.12), (e1 - 0.2, n1 - 0.12), FLOOR, FLOOR, BROWN, WHITE, 0.14)
    balustrade(f, (e1 - 0.12, n1 - 0.2), (e1 - 0.12, n0), FLOOR, FLOOR, BROWN, WHITE, 0.14)
    stairs(f, (e0, n0 + 0.15, n1 - 0.05), FLOOR, ground, PORCH)
