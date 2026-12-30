"""The library of Bloomfield's campus: two brick storeys over a basement, a ring of steep metal roof
round a flat one, three cross gables with raised copings, a round dormer over the street door and a
tower on the corner.

Every place and height is from the 2023 scan and the 2020 aerial. The sides to Oakland Avenue and
Liberty Street were seen in street-level imagery, October 2021 and October 2026, by eye: orange-red
brick, dark green windows with many panes in wide pairs, pale stone round those of the gable bays,
the dormer full of small panes, the brick portal with its deep lintel. UNVERIFIED: the other two
sides, and the sizes of windows and doors.
"""

import math
from types import SimpleNamespace

import garden
import windows
from collegehall import BLACK, MATS, STEP, TRIM, bar
from facade import Wall, bays_of
from forms import turned
from houseparts import rod
from looks import material
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from signs import plate
from techcenter import GLASS, STEEL

ID = "786603393"
# the frame: e to the east, n to the north, from the corner of the map's outline
O, E, N = (251.45, -186.55), (0.99637, -0.08511), (0.08511, 0.99637)  # noqa: E741
# the walls, anticlockwise from the south-west corner
RING = [(-0.45, -0.5), (14.0, -0.5), (14.0, -1.75), (23.0, -1.75), (23.0, -0.5), (23.9, -0.5),
        (23.9, 8.2), (22.8, 8.2), (22.8, 33.4), (23.9, 33.4), (23.9, 39.3), (18.0, 39.3),
        (18.0, 38.3), (15.5, 38.3), (15.5, 39.3), (6.9, 39.3), (6.9, 38.3),
        (-0.45, 38.3)]  # fmt: skip
TOWER = (18.0, 23.9, 33.4, 39.3)  # west, east, south, north
FOOT, DOOR, UPPER, DECK, RIM, RIDGE = 37.4, 40.65, 44.9, 49.12, 49.7, 53.25
OUT, IN = (0.5, 21.9, 0.5, 37.4), (4.0, 18.4, 4.0, 33.9)  # foot and top of the ring of slopes
HALF = 3.45  # half the width of a cross gable
SPIRE, CORNICE = (21.0, 36.4), 53.6
DORMER, WIDE = (21.6, 26.4), 3.2  # its front's middle, half its width
STREET = 8  # the wall from RING[8] to RING[9] is the tower's; RING[7] to RING[8] has the door
LANDING = (22.75, 25.1, 23.4, 29.6)
BED = [(22.75, 24.9, 8.2, 23.4), (23.85, 24.9, -0.5, 8.2), (22.95, 24.9, -2.1, -0.5)]
AREA = (6.9, 15.0, 39.3, 40.45)  # the sunken area before the basement
MACHINES = [
    (5.1, 7.7, 13.1, 22.2, 51.8),
    (5.1, 7.6, 23.0, 31.0, 51.45),
    (12.6, 15.3, 15.5, 25.3, 51.75),
]

BRICK = material("brick", "#cd8261")
ROOF = ("metal", "roof_b4bbb4", "#b4bbb4")
GREEN = ("metal", "trim_2f6b66", "#2f6b66")

LINTEL = ("concrete", "lintel_b7a297", "#b7a297")
STONE = ("concrete", "trim_e2dccd", "#e2dccd")
WHITE = ("plaster", "trim_efeee9", "#efeee9")
UNIT = ("metal", "duct_c3cbc8", "#c3cbc8")
LAWN = ("grass", "city_lawn", "#4b5d2c")
LOOK = {
    **MATS,
    "wall": BRICK,
    "sash": GREEN,
    "stone": STONE,
    "trim": STONE,
    "leaf": GREEN,
    "lintel": LINTEL,
    "white": WHITE,
}
GABLES = (2, 5, 14)  # walls under a gable: a group of two by two in stone
SEEN = (4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15)  # walls to the two streets


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def flat(e0, e1, n0, n1):
    return [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]


def footprint():
    parts = [RING, flat(*LANDING), flat(25.0, 26.3, *LANDING[2:]), flat(*AREA)]
    parts += [flat(*b) for b in BED]
    return unary_union([Polygon([at(*p) for p in q]) for q in parts]).buffer(0)


def plaza():
    """The paving from the steps to the sidewalk, and its arm to the north."""
    parts = ((26.2, 34.5, 22.6, 31.0), (26.4, 29.0, 30.9, 38.6))
    whole = unary_union([Polygon([at(*p) for p in flat(*q)]) for q in parts])
    return whole.difference(SIGN_LAWN)


def green():
    """The piece of lawn before the steps, with the library's sign on it, and the edge beside the
    paving."""
    return SIGN_LAWN | Polygon([at(*p) for p in flat(26.4, 34.3, 21.0, 22.7)])


SIGN_LAWN = Polygon([at(*p) for p in ((29.6, 26.6), (31.0, 24.0), (34.3, 24.0), (34.3, 29.4))])


def board(m, z):
    """LIBRARY on a white board between two posts, on the piece of lawn before the steps."""
    a, b = at(31.6, 25.3), at(31.6, 27.2)
    low = min(z(*a), z(*b))
    for p in (a, b):
        m.box(p, N, (0.07, 0.07), low - 0.2, low + 1.85, WHITE)
        m.box(p, N, (0.095, 0.095), low + 1.85, low + 1.9, WHITE, True)
        ball = ((0.0, 1.9), (0.075, 1.96), (0.075, 2.02), (0.0, 2.08))
        turned(m, p, [(r, low + h) for r, h in ball], WHITE, 8)
    for p, q in ((a, b), (b, a)):
        w = Wall(m, p, q, LOOK)
        mid = w.len / 2
        plate(w, mid, low + 1.05, ("LIBRARY",), w.len - 0.24, 0.8, 0.19)


def solid(m, e0, e1, n0, n1, z0, z1, mat, bottom=False):
    m.prism([at(*p) for p in flat(e0, e1, n0, n1)], z0, z1, mat, bottom)


def face(m, pts, mat):
    m.poly([(*at(e, n), z) for e, n, z in pts], mat)


def edges():
    return zip(RING, RING[1:] + RING[:1], strict=True)


def framed(w, s0, s1, z0, z1):
    """Pale stone round a group of windows."""
    for a, b, c, d in ((s0 - 0.4, s0, z0 - 0.35, z1 + 0.4), (s1, s1 + 0.4, z0 - 0.35, z1 + 0.4),
                       (s0, s1, z1, z1 + 0.4), (s0, s1, z0 - 0.35, z0)):  # fmt: skip
        w.flat(a, b, c, d, "stone", 0.05)
        w.slab(a, b, d - 0.02, d, 0.05, "stone")
    w.slab(s0 - 0.45, s1 + 0.45, z0 - 0.4, z0 - 0.3, 0.12, "stone")


def pairs(w, holes):
    """The thick post in the middle of each wide window."""
    for a, b, z0, z1 in holes:
        w.flat((a + b) / 2 - 0.07, (a + b) / 2 + 0.07, z0, z1, "sash", -0.09)


def walls(m):
    for i, (a, b) in enumerate(edges()):
        if i in SEEN:
            side(m, i, a, b)
        else:
            with m.inferred():
                side(m, i, a, b)


def side(m, i, a, b):
    w = Wall(m, at(*a), at(*b), LOOK)
    tower = {a, b} <= {(e, n) for e in TOWER[:2] for n in TOWER[2:]}
    middles = bays_of(w.len, 3.9)[0] if w.len > 3.6 else []
    half = 1.25
    if i in GABLES:
        middles, half = [w.len / 2 - 1.55, w.len / 2 + 1.55], 1.3
    elif tower:
        middles, half = [w.len / 2] if w.len > 3 else [], 1.45
    door = i == STREET - 1
    s = DORMER[1] - a[1]  # the door's middle along its wall
    for z0, z1, foot, head in ((FOOT, DOOR, 38.6, 39.4), (DOOR, UPPER, 41.55, 43.9),
                               (UPPER, DECK + 0.1, 45.75, 48.1)):  # fmt: skip
        holes = [(q - half, q + half, foot, head) for q in middles]
        if z0 == FOOT:  # the basement shows only in the sunken area
            holes = holes if b == (6.9, 39.3) else []
        if door and z0 != FOOT:  # pairs of narrow windows, one alone beside the tower
            narrow = [q + d for q in (4.9, 11.9) for d in (-0.85, 0.85)] + [s + 5.35]
            holes = [(q - 0.6, q + 0.6, foot, head) for q in narrow]
            front = [(s - 1.9, s + 1.9, DOOR + 0.02, 43.4)] if z0 == DOOR else []
            if z0 == UPPER:  # three wider ones over the portal
                holes += [(s + d - 0.85, s + d + 0.85, foot, head) for d in (-2.3, 0.0, 2.3)]
                holes.sort()
            windows.row(w, z0, z1, holes, front, (2, 4), True)
            for a1, b1, _, h in holes:
                w.slab(a1 - 0.12, b1 + 0.12, h, h + 0.24, 0.03, "lintel")
                if b1 - a1 > 1.5:
                    w.flat((a1 + b1) / 2 - 0.05, (a1 + b1) / 2 + 0.05, foot, h, "sash", -0.09)
            continue
        front = []
        if z0 == FOOT:
            windows.row(w, z0, z1, holes, front, (4, 1), False)
            continue
        windows.row(w, z0, z1, holes, front, (6, 4), i not in GABLES)
        pairs(w, holes)
        if i in GABLES:
            framed(w, holes[0][0], holes[1][1], foot, head)
            w.flat(holes[0][1], holes[1][0], foot, head, "stone", 0.05)
    if door:  # the band stops at the portal
        w.slab(0, s - 3.65, UPPER - 0.14, UPPER + 0.14, 0.05, "stone")
        w.slab(s + 3.65, w.len, UPPER - 0.14, UPPER + 0.14, 0.05, "stone")
    else:
        w.slab(0, w.len, UPPER - 0.14, UPPER + 0.14, 0.05, "stone")
    if tower and w.len > 3:  # stone from the foot to the cornice on both sides of its windows
        for side in (-1, 1):
            q = w.len / 2 + side * 1.75
            w.slab(q - 0.25, q + 0.25, DOOR - 0.35, DECK - 0.05, 0.06, "stone")
            w.slab(q - 0.25, q + 0.25, DECK + 0.2, CORNICE - 0.4, 0.06, "stone")
        for z in (43.9, 48.1):
            w.slab(w.len / 2 - 1.5, w.len / 2 + 1.5, z, z + 0.45, 0.04, "lintel")
        w.slab(0, w.len, FOOT, DOOR - 0.35, 0.05, "stone")
    w.flat(0, w.len, DOOR - 0.35, DOOR - 0.1, "stone", 0.02)
    if not tower:
        bar(m, at(*a), at(*b), 0.22, DECK - 0.3, RIM, STONE, 0.1)


def slopes(m):
    """The flat roof and the ring of steep roof round it."""
    rim = Polygon(RING)
    for e0, e1, n0, n1 in ((-0.45, 22.8, -0.5, 38.3), (6.9, 15.5, 38.3, 39.3),
                           (14.0, 23.0, -1.75, -0.5), (22.8, 23.9, -0.5, 8.2)):  # fmt: skip
        assert rim.buffer(0.01).contains(box(e0, n0, e1, n1))
        face(m, [(*p, DECK) for p in flat(e0, e1, n0, n1)], BLACK)
    out, top = flat(*OUT), flat(*IN)
    for k in range(4):
        a, b, c, d = out[k], out[k - 3], top[k - 3], top[k]
        face(m, [(*a, DECK), (*b, DECK), (*c, RIDGE), (*d, RIDGE)], ROOF)
        face(m, [(*c, DECK), (*d, DECK), (*d, RIDGE), (*c, RIDGE)], ROOF)
    for e0, e1, n0, n1, top in MACHINES:
        solid(m, e0, e1, n0, n1, DECK, top, UNIT)


def gable(m, foot, way, long):
    """A cross gable with its wall at `foot`, that runs back `long` along `way`."""
    side = (way[1], -way[0])

    def put(s, d, z):
        return (foot[0] + side[0] * s + way[0] * d, foot[1] + side[1] * s + way[1] * d, z)

    for s in (-HALF, HALF):
        f = [put(s, 0.3, DECK), put(s, long, DECK), put(0, long, RIDGE), put(0, 0.3, RIDGE)]
        face(m, f if s > 0 else f[::-1], ROOF)
    wide, high = HALF + 0.45, RIDGE + 0.55
    f = [(-wide, RIM - 0.1), (0, high), (wide, RIM - 0.1)]
    face(m, [put(s, 0.5, z) for s, z in f], BRICK)
    face(m, [put(s, 0.0, z) for s, z in f[::-1]], BRICK)
    for (s, z), (t, y) in zip(f, f[1:], strict=False):
        rim = [(s, z - 0.12), (t, y - 0.12), (t, y + 0.06), (s, z + 0.06)]
        face(m, [put(p, 0.56, q) for p, q in rim[::-1]], TRIM)
        face(m, [put(p, -0.06, q) for p, q in rim], TRIM)
        top = [(t, -0.06, y), (t, 0.56, y), (s, 0.56, z), (s, -0.06, z)]
        face(m, [put(p, d, q + 0.06) for p, d, q in top], TRIM)


def dormer(m):
    """The round dormer over the street door."""
    e, n = DORMER
    arch = [(n + WIDE * math.cos(math.pi * (1 - k / 10)), 51.1 + math.sin(math.pi * k / 10))
            for k in range(11)]  # fmt: skip
    back = lambda z: OUT[1] - (z - DECK) * (OUT[1] - IN[1]) / (RIDGE - DECK)  # noqa: E731
    for (a, z), (b, y) in zip(arch, arch[1:], strict=False):
        face(m, [(e, a, DECK), (e, b, DECK), (e, b, y), (e, a, z)], BRICK)
        face(m, [(e, a, z), (e, b, y), (back(y), b, y), (back(z), a, z)], ROOF)
        p, q = (n + (a - n) * 0.88, n + (b - n) * 0.88)
        face(m, [(e + 0.03, p, 49.8), (e + 0.03, q, 49.8), (e + 0.03, q, y - 0.3),
                 (e + 0.03, p, z - 0.3)], GLASS)  # fmt: skip
        face(m, [(e + 0.05, p, z - 0.38), (e + 0.05, q, y - 0.38), (e + 0.05, q, y - 0.28),
                 (e + 0.05, p, z - 0.28)], GREEN)  # fmt: skip
    top = lambda t: 50.8 + math.sqrt(max(0.0, 1 - (t / (WIDE * 0.88)) ** 2))  # noqa: E731
    for k in range(15):  # the bars between its small panes
        t = WIDE * 0.88 * (k / 7 - 1)
        t = max(-WIDE * 0.88 + 0.03, min(WIDE * 0.88 - 0.03, t))
        half = 0.05 if k in (5, 9) else 0.022
        p, q, x, y = n + t - half, n + t + half, e + 0.05, top(t)
        face(m, [(x, p, 49.8), (x, q, 49.8), (x, q, y), (x, p, y)], GREEN)
    for z in (49.82, 50.3, 50.78, 51.26):
        long = WIDE * 0.88 * math.sqrt(max(0.0, 1 - max(0.0, z - 50.8) ** 2))
        face(m, [(e + 0.05, n - long, z), (e + 0.05, n + long, z), (e + 0.05, n + long, z + 0.045),
                 (e + 0.05, n - long, z + 0.045)], GREEN)  # fmt: skip
    for s, z in (arch[0], arch[-1]):
        f = [(e, s, DECK), (e, s, z), (back(z), s, z), (back(DECK), s, DECK)]
        face(m, f if s < n else f[::-1], BRICK)


def tower(m):
    ring = flat(*TOWER)
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        w = Wall(m, at(*a), at(*b), LOOK)
        hole = (w.len / 2 - 1.6, w.len / 2 + 1.6, 49.9, 52.75)
        windows.row(w, DECK, CORNICE, [hole], (), (6, 5), True)
        w.slab(0, w.len, DECK - 0.05, DECK + 0.2, 0.05, "stone")
        bar(m, at(*a), at(*b), 0.25, CORNICE - 0.4, CORNICE + 0.03, STONE, 0.12)
    face(m, [(*p, CORNICE - 0.35) for p in ring], BLACK)
    (e, n), low, high = SPIRE, 2.2, 0.75
    foot = flat(e - low, e + low, n - low, n + low)
    top = flat(e - high, e + high, n - high, n + high)
    for k in range(4):
        face(m, [(*foot[k], CORNICE - 0.35), (*foot[k - 3], CORNICE - 0.35), (*top[k - 3], 59.3),
                 (*top[k], 59.3)], ROOF)  # fmt: skip
    with m.inferred():
        solid(m, e - 0.6, e + 0.6, n - 0.6, n + 0.6, 59.2, 60.45, UNIT)
    solid(m, e - 0.95, e + 0.95, n - 0.9, n + 0.9, 60.4, 60.75, ROOF, True)


def entrance(m, z):
    """The portal, the landing with its steps, the raised bed along the front, the sunken area."""
    e0, e1, n0, n1 = LANDING
    low, high, crown, front = 24.15, 28.65, 43.75, 23.72
    for a, b in ((22.75, low), (high, 30.05)):  # two broad piers of brick
        solid(m, 22.7, 23.85, a, b, FOOT, 45.5, BRICK)
        k = (a + b) / 2
        solid(m, 23.85, 24.0, k - 0.14, k + 0.14, 42.5, 43.25, WHITE, True)  # a lamp
        for h in (42.68, 42.9, 43.12):
            solid(m, 23.85, 24.01, k - 0.145, k + 0.145, h, h + 0.025, STEEL, True)
    half, mid, rise = (high - low) / 2, (low + high) / 2, 0.7
    arch = [(mid + half * t / 8, crown - rise * (t / 8) ** 2) for t in range(-8, 9)]
    for (a, x), (b, y) in zip(arch, arch[1:], strict=False):  # between them a shallow arch
        face(m, [(front, a, x), (front, b, y), (front, b, 45.5), (front, a, 45.5)], STONE)
        face(m, [(22.75, a, x), (22.75, b, y), (front, b, y), (front, a, x)], STONE)
        face(m, [(front + 0.03, a, x), (front + 0.03, b, y), (front + 0.03, b, y + 0.12),
                 (front + 0.03, a, x + 0.12)], TRIM)  # fmt: skip
    solid(m, 22.7, 23.9, 22.7, 30.1, 45.5, 45.62, STONE, True)
    for n in (n0 + 0.1, n1 - 0.1):  # rails beside the steps
        f = SimpleNamespace(m=m, at=at)
        low = z(*at(26.6, n))
        for up in (0.5, 0.95):
            rod(f, (e1 - 0.1, n, DOOR + up), (e1 + 1.3, n, low + up), 0.025, GREEN)
        for e, foot in ((e1 - 0.1, DOOR), (e1 + 1.3, low)):
            m.box(at(e, n), E, (0.03, 0.03), foot - 0.2, foot + 1.08, GREEN)
    solid(m, e0, e1, n0, n1, FOOT, DOOR, STEP)
    low = z(*at(26.6, (n0 + n1) / 2))
    count = 6
    for k in range(1, count):
        a = e1 + (k - 1) * 0.24
        solid(m, a, a + 0.24, n0, n1, FOOT, DOOR - k * (DOOR - low) / count, STEP)
    for a, b, c, d in BED:
        solid(m, a, b, c, d, FOOT, 40.2, TRIM)
        solid(m, a, b - 0.22, c + (0.22 if c < -2 else 0), d, 40.1, 40.24, LAWN)
    for (e, a), (_, b) in (((23.5, 8.8), (23.5, 22.2)), ((24.4, 0.4), (24.4, 7.8))):  # low hedges
        garden.hedge(m, at(e, a), at(e, b), lambda _x, _y: 40.2, 0.6, 0.65)
    a0, a1, b0, b1 = AREA
    face(m, [(*p, 37.55) for p in flat(*AREA)], STEP)
    for a, b in (((a0, b1), (a0, b0)), ((a1, b1), (a0, b1)), ((a1, b0), (a1, b1))):
        top = max(z(*at(*a)), z(*at(*b))) + 0.05
        face(m, [(*b, 37.5), (*a, 37.5), (*a, top), (*b, top)][::-1], TRIM)
        with m.inferred():
            count = max(1, round(math.dist(a, b) / 1.4))
            for k in range(count + 1):
                p = at(a[0] + (b[0] - a[0]) * k / count, a[1] + (b[1] - a[1]) * k / count)
                m.box(p, E, (0.03, 0.03), top - 0.1, top + 1.0, STEEL)
            bar(m, at(*a), at(*b), 0.03, top + 0.98, top + 1.04, STEEL)


def build(m, p):
    walls(m)
    slopes(m)
    gable(m, (18.55, -1.75), (0, 1), 5.75)
    gable(m, (23.9, 3.95), (-1, 0), 5.5)
    gable(m, (11.2, 39.3), (0, -1), 5.4)
    dormer(m)
    tower(m)
    entrance(m, p.z)


def surround(m, p):
    """Young trees along Oakland Avenue, and benches on the side to Liberty Street."""
    p.d["trees"] += [(*at(35.2, n), 6.5, 2.2, k % 4) for k, n in enumerate((2.0, 11.0, 20.0, 35.5))]
    board(m, p.z)
    for e in (8.4, 13.4):
        a, b = at(e - 0.9, 42.2), at(e + 0.9, 42.2)
        garden.bench(m, a, b, p.z(*a), garden.IRON, 1)
