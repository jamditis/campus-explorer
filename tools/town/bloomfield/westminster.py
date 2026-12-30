"""Westminster Arts Center on Franklin Street: two old church buildings of rough brown stone, with
round ends under cones of tile, and a low house between them.

Where each part stands and how high it goes is from the 2023 scan and the 2020 aerial. The walls
and windows of the south and east sides are from the photographs that looks.json names. UNVERIFIED:
the windows of the north and west sides. The round tower is in landmarks.py."""

import math

import garden
import signs
from facade import Wall
from forms import turned
from shapely.geometry import Polygon
from shapely.ops import unary_union

ID = "1288160285"
PORCH = "s130_-284"  # the scan has the small porch on the south path as a house of its own
LOW = 39.6  # the ground; all heights below are over it
OUT = 0.35  # how far the roof stands out over the wall
STEPS = 10  # sides of a round end

STONE = ("square_block", "wall_limestone_8e705b", "#8e705b")
TRIM = ("limestone", "stone_7c6250", "#7c6250")
TILE = ("shingle", "roof_8a5246", "#8a5246")
GUTTER = ("metal", "gutter_5f4a3d", "#5f4a3d")
PALE = ("roof", "roof_dedcd5", "#dedcd5")
MATS = {"wall": STONE, "trim": TRIM, "band": TRIM, "frame": ("wood", "trim_4a3a30", "#4a3a30"),
        "glass": ("glass", "window", "#2b3640"), "door": ("wood", "door_b98d5c", "#b98d5c"),
        "shade": ("limestone", "stone_shade", "#3f3229")}  # fmt: skip

BAND = (1.45, 5.05, 6.45)  # the row of windows under the eaves of the east end; not arched
TALL = (1.5, 2.1, 6.9)  # an arched window: how wide, its foot, its head
MIDDLE = (1.2, 2.0, 5.4)
SMALL = (1.0, 1.7, 4.1)

# the wings: (from, to, half as wide, eaves, ridge at the start, at the end, round?, window, sure)
WINGS = [
    ((115.0, -276.5), (107.5, -274.0), 6.6, 7.0, 14.4, 14.1, True, MIDDLE, False),
    ((115.0, -276.5), (122.5, -279.5), 6.5, 7.0, 14.4, 13.8, True, BAND, True),
    ((115.0, -276.5), (118.6, -268.0), 6.4, 7.0, 14.4, 14.4, True, MIDDLE, False),
    ((115.0, -276.5), (111.6, -287.2), 6.3, 7.0, 14.4, 14.4, False, (1.9, 2.1, 5.6), True),
    ((148.0, -261.0), (141.0, -261.3), 7.4, 9.7, 15.4, 14.9, True, TALL, False),
    ((153.0, -260.0), (158.6, -259.8), 7.4, 9.7, 15.4, 15.1, True, TALL, True),
    ((152.0, -262.0), (152.2, -279.0), 5.8, 9.5, 15.1, 14.8, True, SMALL, True),
]
# hipped roofs: (middle, half length, half width, how it is turned, eaves, ridge, half ridge)
HIPS = [
    ((149.2, -260.2), 10.4, 8.1, 1.5, 9.7, 17.4, 3.8),
    ((129.2, -263.4), 6.2, 4.2, -73.0, 6.2, 9.1, 3.2),
    ((144.3, -281.8), 2.9, 3.4, 0.0, 5.0, 5.9, 0.6),
    ((160.7, -279.4), 2.4, 2.8, 0.0, 3.7, 6.2, 0.1),
]
# flat roofs: (x0, x1, y0, y1, top, with a balustrade, sure)
FLATS = [
    (141.6, 148.0, -278.3, -267.0, 9.0, True, False),
    (156.0, 162.4, -276.6, -266.0, 9.0, True, True),
    (156.8, 159.4, -283.2, -276.0, 5.5, True, True),
    (108.6, 113.4, -290.6, -286.5, 5.0, True, True),
    (128.6, 131.6, -283.6, -280.4, 4.1, True, True),
    (131.0, 139.0, -257.8, -252.6, 3.9, False, False),
    (122.0, 127.0, -264.5, -257.6, 3.9, False, False),
]
# small gables: (outer middle, way out, half as wide, eaves, top, how deep, window, sure)
GABLES = [
    ((162.75, -271.4), (1, 0), 1.7, 9.0, 11.6, 6.0, (1.3, 5.6, 8.4), True),
    ((141.25, -273.0), (-1, 0), 1.7, 9.0, 11.6, 6.0, (1.3, 5.6, 8.4), False),
    ((119.1, -285.3), (-0.371, -0.929), 1.7, 7.2, 9.9, 4.5, (1.2, 2.2, 6.2), True),
    ((124.1, -272.9), (0.371, 0.929), 1.7, 7.2, 9.9, 4.5, (1.2, 2.2, 6.2), True),
]
TURRET = (105.4, -285.3)  # the small round stair beside the tower
TOWER = (107.6, -287.6)  # landmarks.py


def outline(a, c, r, is_round):
    """A wing's plan, anticlockwise, open at its start `a`: along one side, round the end, back."""
    d = math.dist(a, c)
    u = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
    v = (-u[1], u[0])
    at = lambda s, t: (c[0] + u[0] * s + v[0] * t, c[1] + u[1] * s + v[1] * t)  # noqa: E731
    turns = [math.pi * (k / STEPS - 0.5) for k in range(STEPS + 1)] if is_round else []
    end = [at(r * math.cos(t), r * math.sin(t)) for t in turns] or [at(0, -r), at(0, r)]
    return [at(-d, -r), *end, at(-d, r)]


def eaves(m, inner, outer, z, closed=False):
    """The gutter board and the underside between the wall's line and the roof's edge."""
    n = len(inner)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        m.poly([(*outer[i], z - 0.2), (*outer[j], z - 0.2), (*outer[j], z), (*outer[i], z)], GUTTER)
        m.poly([(*inner[i], z - 0.2), (*inner[j], z - 0.2), (*outer[j], z - 0.2),
                (*outer[i], z - 0.2)], TRIM)  # fmt: skip


def side(m, a, b, top, window, middles):
    """A wall with arched windows at `middles`, and a base that stands out a little."""
    w = Wall(m, a, b, MATS)
    wide, foot, head = window
    arch = window is not BAND
    holes = [(s - wide / 2, s + wide / 2, LOW + foot, LOW + head) for s in middles]
    split = LOW + min(head + 0.3, top)
    w.row(LOW - 0.5, split, holes, 2, 0.25, "sash", arch)
    w.flat(0, w.len, split, LOW + top, "wall")
    w.slab(-0.1, w.len + 0.1, LOW - 0.5, LOW + 0.7, 0.1, "trim")
    for s0, s1, z, _ in holes:
        w.slab(s0 - 0.12, s1 + 0.12, z - 0.18, z, 0.1, "band")
    return w


def wing(m, a, c, r, eave, start, end, is_round, window):
    walls, roof = outline(a, c, r - OUT, is_round), outline(a, c, r, is_round)
    last = len(walls) - 2
    for i, (p, q) in enumerate(zip(walls, walls[1:], strict=False)):
        long = math.dist(p, q)
        if i in (0, last):
            middles = [long * k / 4 for k in (1, 3)] if long > 9 and window is not BAND else []
        elif is_round:
            middles = [long / 2] if i % 2 == 0 or window is BAND else []
        else:
            middles = [long * 0.72]
        w = side(m, p, q, eave - 0.2, window, middles)
        if 0 < i < last and not is_round:  # the oval window in the gable
            for grow, out, mat in ((0.22, 0.32, "band"), (0.0, 0.36, "glass")):
                turns = [k * math.pi / 10 for k in range(20)]
                m.poly([w.at(long / 2 + (0.62 + grow) * math.cos(t),
                             LOW + 9.0 + (0.95 + grow) * math.sin(t), OUT + out - 0.3)
                        for t in turns], MATS[mat])  # fmt: skip
    eaves(m, walls, roof, LOW + eave)
    top0, top1 = (*a, LOW + start), (*c, LOW + end)
    rim = [(*p, LOW + eave) for p in roof]
    m.poly([rim[0], rim[1], top1], TILE)
    m.poly([rim[0], top1, top0], TILE)
    m.poly([rim[-2], rim[-1], top1], TILE)
    m.poly([rim[-1], top0, top1], TILE)
    if is_round:
        for p, q in zip(rim[1:-1], rim[2:-1], strict=False):
            m.poly([p, q, top1], TILE)
    else:
        m.poly([rim[1], rim[2], top1], STONE)


def corners(c, length, width, turn):
    """The four corners of a turned rectangle, anticlockwise from the south-west."""
    u = (math.cos(math.radians(turn)), math.sin(math.radians(turn)))
    ends = ((-length, -width), (length, -width), (length, width), (-length, width))
    return [(c[0] + u[0] * s - u[1] * t, c[1] + u[1] * s + u[0] * t) for s, t in ends]


def hip(m, c, length, width, turn, eave, ridge, half):
    roof, walls = (corners(c, length - o, width - o, turn) for o in (0.0, OUT))
    for i in range(4):
        p, q = walls[i], walls[(i + 1) % 4]
        long = math.dist(p, q)
        count = int(long // 4) if eave > 4 else 1
        window = SMALL if eave > 4.5 else (1.6, 0.9, 2.9)
        middles = [long * (k + 0.5) / count for k in range(count)]
        side(m, p, q, eave - 0.2, window, middles)
    eaves(m, walls, roof, LOW + eave, True)
    u = ((roof[1][0] - roof[0][0]) / 2 / length, (roof[1][1] - roof[0][1]) / 2 / length)
    w, e = ((c[0] + u[0] * s, c[1] + u[1] * s, LOW + ridge) for s in (-half, half))
    sw, se, ne, nw = ((*p, LOW + eave) for p in roof)
    for face in ([sw, se, e, w], [se, ne, e], [ne, nw, w, e], [nw, sw, w]):
        m.poly(face, TILE)


def flat(m, x0, x1, y0, y1, top, railed):
    """A part with a flat roof; the old ones carry a balustrade of stone."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        long = math.dist(p, q)
        middles = [long * k / 4 for k in (1, 3)] if long > 6 else [long / 2]
        w = side(m, p, q, top, SMALL, middles)
        if not railed:
            continue
        w.slab(0, long, LOW + top - 0.25, LOW + top + 0.12, 0.12, "band")
        w.slab(0, long, LOW + top + 0.75, LOW + top + 0.95, 0.12, "band", back=0.25)
        posts = round(long / 0.42)
        for k in range(posts):
            s = (k + 0.5) * long / posts
            w.slab(s - 0.08, s + 0.08, LOW + top + 0.12, LOW + top + 0.75, 0.05, "wall", back=0.15)
    m.poly([(*p, LOW + top + (0.02 if railed else 0.0)) for p in ring], PALE)


def gable(m, c, way, half, eave, top, deep, window):
    """A wall with a steep gable and an arched window, and its little roof back to the nave."""
    (nx, ny), u = way, (-way[1], way[0])
    at = lambda s, d, z: (c[0] + u[0] * s + nx * d, c[1] + u[1] * s + ny * d, LOW + z)  # noqa: E731
    w = side(m, at(-half, 0, 0)[:2], at(half, 0, 0)[:2], eave, window, [half])
    for s in (0.0, 2 * half):  # a round pier on each corner, on a corbel under the gable
        x, y, _ = w.at(s, 0)
        z = LOW + eave
        turned(
            m, (x, y), [(0.0, z - 1.5), (0.3, z - 1.0), (0.3, z + 0.6), (0.0, z + 1.1)], STONE, 10
        )
    m.poly([at(-half, 0, eave), at(half, 0, eave), at(0, 0, top)], STONE)
    for s in (-1, 1):
        e = s * half
        p = [at(e, 0, -0.5), at(e, -deep, -0.5), at(e, -deep, eave), at(e, 0, eave)]
        m.poly(p if s > 0 else p[::-1], STONE)
        q = [at(s * (half + 0.1), 0.1, eave - 0.1), at(s * (half + 0.1), -deep, eave - 0.1),
             at(0, -deep, top + 0.1), at(0, 0.1, top + 0.1)]  # fmt: skip
        m.poly(q if s > 0 else q[::-1], TILE)


def arcade(m):
    """The open walk between the two churches: three wide arches under a sloping roof of tile."""
    x0, x1, y0, y1, low, high = 129.6, 142.2, -271.2, -267.0, 4.1, 5.0
    w = Wall(m, (x0, y0), (x1, y0), MATS)
    pitch = (x1 - x0) / 3
    holes = [(pitch * (k + 0.5) - 1.6, pitch * (k + 0.5) + 1.6, LOW + 0.1, LOW + 3.4)
             for k in range(3)]  # fmt: skip
    w.row(LOW - 0.5, LOW + 3.7, holes, 2, 0.6, "shade", True)
    w.flat(0, w.len, LOW + 3.7, LOW + low, "wall")
    for a, b in (((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        side(m, a, b, high - 0.1, SMALL, [])
    e, z0, z1 = 0.35, LOW + low, LOW + high
    m.poly([(x0, y0 - e, z0), (x1, y0 - e, z0), (x1, y1, z1), (x0, y1, z1)], TILE)
    m.poly([(x0, y0 - e, z0 - 0.2), (x1, y0 - e, z0 - 0.2), (x1, y0 - e, z0), (x0, y0 - e, z0)],
           GUTTER)  # fmt: skip
    m.poly([(x0, y0, z0 - 0.2), (x1, y0, z0 - 0.2), (x1, y0 - e, z0 - 0.2),
            (x0, y0 - e, z0 - 0.2)], TRIM)  # fmt: skip


def porch(m):
    """The open porch before the east end: a small hipped roof on four piers, with steps."""
    c, turn, length, width = (129.6, -285.0), 58.8, 1.9, 1.7
    u = (math.cos(math.radians(turn)), math.sin(math.radians(turn)))
    m.box(c, u, (length, width), LOW - 0.4, LOW + 0.45, TRIM)
    for x, y in corners(c, length - 0.35, width - 0.35, turn):
        m.box((x, y), u, (0.28, 0.28), LOW + 0.45, LOW + 3.0, STONE)
    m.prism(corners(c, length, width, turn), LOW + 3.0, LOW + 3.3, TRIM, True, False)
    rim = [(*p, LOW + 3.3) for p in corners(c, length + 0.3, width + 0.3, turn)]
    m.poly(rim[::-1], TRIM)
    for k in range(4):
        m.poly([rim[k], rim[(k + 1) % 4], (*c, LOW + 4.5)], TILE)
    for k in range(3):
        at = (c[0] + u[1] * (width + 0.15 + 0.3 * k), c[1] - u[0] * (width + 0.15 + 0.3 * k))
        m.box(at, u, (1.3, 0.15), LOW - 0.4, LOW + 0.34 - 0.11 * k, TRIM)


def turret(m):
    rows = [(1.25, LOW - 0.5), (1.2, LOW + 7.6), (1.35, LOW + 7.7), (1.35, LOW + 7.9)]
    turned(m, TURRET, rows, STONE, 16)
    turned(m, TURRET, [(1.42, LOW + 7.9), (0.0, LOW + 11.4)], TILE, 16)


def portal(m):
    """The door in the foot of the tower, under a gable."""
    way = (-0.35, -0.937)
    at = lambda s, d: (TOWER[0] - way[1] * s + way[0] * d, TOWER[1] + way[0] * s + way[1] * d)  # noqa: E731
    near, half, eave = 3.3, 1.75, LOW + 4.6
    a, b, back_a, back_b = at(-half, near), at(half, near), at(-half, 0), at(half, 0)
    w = Wall(m, a, b, MATS)
    w.row(LOW - 0.5, eave, [(half - 0.95, half + 0.95, LOW + 0.9, LOW + 3.9)], 2, 0.5, "door", True)
    for p, q in ((b, back_b), (back_a, a)):
        side(m, p, q, 4.6, SMALL, [])
    peak, deep = (*at(0, near), LOW + 6.6), (*at(0, 0), LOW + 6.6)
    m.poly([(*a, eave), (*b, eave), peak], STONE)
    m.poly([(*b, eave), (*back_b, eave), deep, peak], TRIM)
    m.poly([(*back_a, eave), (*a, eave), peak, deep], TRIM)
    for k in range(5):
        m.box(at(0, near + 0.2 + 0.32 * k), (-way[1], way[0]), (1.5, 0.2), LOW - 0.4,
              LOW + 0.8 - 0.16 * k, TRIM)  # fmt: skip


def footprint():
    """The ground that the buildings cover whole."""
    shapes = [Polygon(outline(a, c, r - OUT - 0.1, bow)) for a, c, r, _, _, _, bow, *_ in WINGS]
    shapes += [Polygon(corners(c, a - 0.45, b - 0.45, t)) for c, a, b, t, *_ in HIPS]
    shapes += [Polygon([(a, c), (b, c), (b, d), (a, d)]) for a, b, c, d, *_ in FLATS]
    shapes += [Polygon([(129.7, -271.1), (142, -271.1), (142, -267.1), (129.7, -267.1)])]
    return unary_union([s.buffer(0) for s in shapes])


def corner(m, ground):
    """The college's sign on the lawn at the street corner, between shrubs and flowers."""
    x, y = 99.8, -283.9
    u, out = (0.777, -0.629), (-0.629, -0.777)
    signs.sign(
        m, ground, (x, y), u, False, ("ROBERT V. VAN FOSSAN THEATER", "WESTMINSTER ARTS CENTER")
    )
    at = lambda s, t: (x + u[0] * s + out[0] * t, y + u[1] * s + out[1] * t)  # noqa: E731
    with m.inferred():
        garden.bed(m, [at(-3.2, -0.6), at(-3.0, 1.6), at(2.5, 1.7), at(2.9, -0.3)], ground)
        dark = ("leaf", "flower_4a3236", "#4a3236")
        for s, t, r, high in ((-1.3, 1.0, 0.5, 0.65), (0.1, 1.1, 0.55, 0.65), (1.8, 1.0, 0.5, 0.6),
                              (2.3, 0.4, 0.5, 0.6)):  # fmt: skip
            garden.bush(m, at(s, t), ground(*at(s, t)), r, high, dark)
        garden.bush(m, at(-2.4, 0.7), ground(*at(-2.4, 0.7)), 0.5, 0.65)
        blade, tip = (("leaf", f"flower_{c}", f"#{c}") for c in ("6f8f3f", "8fa357"))
        garden.grass(m, at(-2.2, -0.6), ground(*at(-2.2, -0.6)), 0.75, 1.5, blade, tip)
        spots = [at(-2.6 + 0.22 * (k % 8), 1.2 + 0.15 * (k // 8)) for k in range(24)]
        garden.flowers(m, spots, ground, [("leaf", "flower_5a2f8c", "#5a2f8c")], 0.11)


def build(m, p):
    if p:
        corner(m, p.z)
    for *row, sure in WINGS:
        with m.inferred(lambda mat, sure=sure: not sure and mat[0] in ("glass", "wood")):
            wing(m, *row)
    with m.inferred(lambda mat: mat[0] in ("glass", "wood")):
        for row in HIPS:
            hip(m, *row)
    for *row, sure in FLATS:
        with m.inferred(lambda mat, sure=sure: not sure):
            flat(m, *row)
    for *row, sure in GABLES:
        with m.inferred(lambda mat, sure=sure: not sure):
            gable(m, *row)
    for part in (arcade, porch, turret, portal):
        part(m)
    top = (115.3, -276.2)
    turned(m, top, [(0.85, LOW + 13.5), (0.85, LOW + 16.6), (1.0, LOW + 16.7)], TRIM, 8)
    turned(m, top, [(1.0, LOW + 16.7), (0.0, LOW + 18.4)], TILE, 8)
    m.box((114.6, -264.4), (1.0, 0.0), (0.7, 0.55), LOW + 7.0, LOW + 15.1, STONE)
