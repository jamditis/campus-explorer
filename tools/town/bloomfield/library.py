"""The library of Bloomfield's campus: two brick storeys over a basement, a ring of steep metal roof
round a flat one, three cross gables with raised copings, a round dormer over the street door and a
tower on the corner.

Every place and height is from the 2023 scan and the 2020 aerial; the roof's colour is the aerial's.
UNVERIFIED: windows, doors, rails, the piers of the portal and the brick, which no photograph shows.
"""

import math

import windows
from collegehall import BLACK, MATS, STEP, TRIM, bar
from facade import Wall, bays_of
from looks import material
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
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

BRICK = material("brick", "#8e5442")
ROOF = ("metal", "roof_9ba79d", "#9ba79d")
UNIT = ("metal", "duct_c3cbc8", "#c3cbc8")
LAWN = ("grass", "city_lawn", "#4b5d2c")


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
    return unary_union([Polygon([at(*p) for p in flat(*q)])
                        for q in ((26.2, 34.5, 22.6, 31.0), (26.4, 29.0, 30.9, 38.6))])  # fmt: skip


def solid(m, e0, e1, n0, n1, z0, z1, mat, bottom=False):
    m.prism([at(*p) for p in flat(e0, e1, n0, n1)], z0, z1, mat, bottom)


def face(m, pts, mat):
    m.poly([(*at(e, n), z) for e, n, z in pts], mat)


def edges():
    return zip(RING, RING[1:] + RING[:1], strict=True)


def walls(m):
    for i, (a, b) in enumerate(edges()):
        w = Wall(m, at(*a), at(*b), {**MATS, "wall": BRICK})
        middles = bays_of(w.len, 3.4)[0] if w.len > 2.5 else []
        door = i == STREET - 1
        s = DORMER[1] - a[1]  # the door's middle along its wall
        with m.inferred():
            for z0, z1, foot, head in ((FOOT, DOOR, 38.6, 39.4), (DOOR, UPPER, 41.6, 43.8),
                                       (UPPER, DECK + 0.1, 45.8, 47.9)):  # fmt: skip
                holes = [(q - 0.8, q + 0.8, foot, head) for q in middles]
                if z0 == FOOT:  # the basement shows only in the sunken area
                    holes = holes if b == (6.9, 39.3) else []
                front = []
                if door and z0 != FOOT:
                    holes = [h for h in holes if h[1] < s - 3.0 or h[0] > s + 3.0]
                    if z0 == DOOR:
                        front = [(s - 1.9, s + 1.9, DOOR + 0.02, 43.6)]
                    else:
                        holes = sorted([*holes, (s - 1.6, s + 1.6, 46.1, 48.2)])
                windows.row(w, z0, z1, holes, front, (2, 4), z0 > FOOT)
        w.slab(0, w.len, DOOR - 0.15, DOOR + 0.05, 0.05, "band")
        w.slab(0, w.len, UPPER - 0.1, UPPER + 0.1, 0.05, "band")
        if not {a, b} <= {(e, n) for e in TOWER[:2] for n in TOWER[2:]}:
            bar(m, at(*a), at(*b), 0.22, DECK - 0.3, RIM, TRIM, 0.1)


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
        with m.inferred():
            p, q = (n + (a - n) * 0.8, n + (b - n) * 0.8)
            face(m, [(e + 0.03, p, 49.8), (e + 0.03, q, 49.8), (e + 0.03, q, y - 0.35),
                     (e + 0.03, p, z - 0.35)], GLASS)  # fmt: skip
    for s, z in (arch[0], arch[-1]):
        f = [(e, s, DECK), (e, s, z), (back(z), s, z), (back(DECK), s, DECK)]
        face(m, f if s < n else f[::-1], BRICK)


def tower(m):
    ring = flat(*TOWER)
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        w = Wall(m, at(*a), at(*b), {**MATS, "wall": BRICK})
        with m.inferred():
            w.row(
                DECK,
                CORNICE,
                [(w.len / 2 - 0.8, w.len / 2 + 0.8, 50.4, 52.4)],
                2,
                0.15,
                "sash",
                True,
            )
        bar(m, at(*a), at(*b), 0.25, CORNICE - 0.4, CORNICE + 0.03, TRIM, 0.12)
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
    solid(m, 22.7, 23.95, 22.3, 30.1, 45.2, 45.85, TRIM, True)
    with m.inferred():
        for n in (22.6, 29.8):
            solid(m, 23.3, 23.9, n - 0.3, n + 0.3, FOOT, 45.25, BRICK)
    solid(m, e0, e1, n0, n1, FOOT, DOOR, STEP)
    low = z(*at(26.6, (n0 + n1) / 2))
    count = 6
    for k in range(1, count):
        a = e1 + (k - 1) * 0.24
        solid(m, a, a + 0.24, n0, n1, FOOT, DOOR - k * (DOOR - low) / count, STEP)
    for a, b, c, d in BED:
        solid(m, a, b, c, d, FOOT, 40.2, TRIM)
        solid(m, a, b - 0.22, c + (0.22 if c < -2 else 0), d, 40.1, 40.24, LAWN)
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
