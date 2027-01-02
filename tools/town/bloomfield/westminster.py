"""Westminster Arts Center on Franklin Street: two old church buildings of rough brown stone, with
round ends under cones of tile, and a low house between them.

Where each part stands and how high it goes is from the 2023 scan and the 2020 aerial. The walls
and windows of the south, east and west sides are from the photographs that looks.json names and as
seen by eye in October 2026: the stone, the tiles, the dark leaded glass, the gables with their wide
windows, Westminster Hall's arched porch, its balcony, chimneys, outside stair, doors, banner, board
and fence, the trees and the drive. The flat tops of the hall's round ends lie lower than in the
scan, because from the street the cones look low and small. UNVERIFIED: the windows of the north
side, the depth of the low wing under the balcony, and the exact places and sizes of the stair, the
doors and the fence. The theatre's doors, the turret, the porch on Franklin Street and the tower are
in theatre.py."""

import math

import garden
import signs
import theatre
from facade import Wall
from forms import turned
from letters import write
from library import LAWN
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt
from theatre import DECK, IRON, LOW, MATS, RIDGE, SHADE, STONE, STONE_TOP, TILE, TRIM

ID = "1288160285"
PORCH = "s130_-284"  # the scan has the small porch on the south path as a house of its own
OUT = 0.35  # how far the roof stands out over the wall
STEPS = 10  # sides of a round end
PULL = 1.6

GUTTER = ("metal", "gutter_5f4a3d", "#5f4a3d")

BAND = (1.3, 5.2, 6.5)  # the row of square windows under the eaves of both round ends; not arched
RECT = (1.1, 1.9, 4.2)  # the tall windows of the hall's low wing; not arched
TALL = (1.6, 2.1, 7.2)  # an arched window: how wide, its foot, its head
MIDDLE = (1.2, 2.0, 5.4)
SMALL = (1.0, 1.7, 4.1)

# the wings: (from, to, half as wide, eaves, ridge at the start, at the end, round?, window, sure)
WINGS = [
    ((115.0, -276.5), (107.7, -273.6), 6.7, 7.0, 14.4, 14.6, True, BAND, True),
    ((115.0, -276.5), (122.5, -279.5), 6.5, 7.0, 14.4, 13.8, True, BAND, True),
    ((115.0, -276.5), (118.6, -268.0), 6.4, 7.0, 14.4, 14.4, True, MIDDLE, False),
    ((115.0, -276.2), (110.9, -287.0), 7.0, 7.0, 14.6, 14.6, False, (2.0, 2.0, 5.6), True),
    ((148.0, -261.0), (141.0, -261.3), 7.4, 9.7, 15.4, 14.9, True, TALL, False),
    ((153.0, -260.0), (158.6, -259.8), 7.4, 9.7, 15.4, 13.6, True, TALL, True),
    ((152.0, -262.0), (152.2, -279.0), 5.8, 9.5, 15.1, 13.0, True, SMALL, True),
]
HALL = 9.0  # wings with eaves over this are Westminster Hall's: a smooth cornice, a short eave
# hipped roofs: (middle, half length, half width, how it is turned, eaves, ridge, half ridge)
HIPS = [
    ((149.2, -260.2), 10.4, 8.1, 1.5, 9.7, 17.4, 3.8),
    ((129.2, -263.4), 6.2, 4.2, -73.0, 6.2, 9.1, 3.2),
    ((160.7, -279.4), 2.4, 2.8, 0.0, 3.7, 6.2, 0.1),
]
# flat roofs: (x0, x1, y0, y1, top, with a balustrade, sure)
FLATS = [
    (141.6, 148.0, -278.3, -267.0, 9.0, True, True),
    (156.0, 162.4, -276.6, -266.0, 9.0, True, True),
    (156.8, 159.4, -283.2, -276.0, 5.2, True, True),
    (147.1, 157.6, -286.3, -279.0, 5.2, True, True),  # the low wing with the balcony on it
    (128.6, 131.6, -283.6, -280.4, 4.1, True, True),
    (131.0, 139.0, -257.8, -252.6, 3.9, False, False),
    (122.0, 127.0, -264.5, -257.6, 3.9, False, False),
]
# small gables: (outer middle, way out, half as wide, eaves, top, how deep, window, radius of the
# piers, sure)
GABLES = [
    ((162.75, -271.6), (1, 0), 2.0, 9.0, 12.2, 6.0, (1.6, 5.6, 8.6), 0.42, True),
    ((141.25, -273.6), (-1, 0), 2.0, 9.0, 12.2, 6.0, (1.6, 5.6, 8.6), 0.42, True),
    ((103.03, -278.71), (-0.667, -0.745), 2.05, 7.7, 10.1, 4.5, (2.4, 2.1, 6.6), 0.32, True),
    ((108.8, -266.7), (-0.087, 0.997), 1.9, 7.7, 9.9, 4.5, (1.9, 2.1, 6.6), 0.3, False),
    ((120.6, -285.9), (-0.371, -0.929), 2.35, 7.2, 10.3, 5.0, (3.0, 2.0, 6.5), 0.32, True),
    ((124.1, -272.9), (0.371, 0.929), 1.7, 7.2, 9.9, 4.5, (1.2, 2.2, 6.2), 0.3, True),
]
CHIMNEYS = [((141.5, -267.9), 0.62, 14.2), ((141.9, -270.7), 0.42, 13.2)]
PORTAL = (141.2, 147.1, -285.2, -278.2)  # the hall's entrance porch
STAIR = (163.1, 164.15, -275.4, -274.1, -269.2, 3.7)  # x, y of its landing, its foot, its height
END = (158.6, -259.8)  # the middle of the hall's round end toward Austin Place
ISLAND = Point(131.5, -293.2).buffer(4.9, 24) & box(120, -292.1, 140, -280)
# the row of very big trees between the walk and the road
TREES = [(142.6, -291.7, 19.5, 6.2, "PinOak"), (151.4, -291.5, 18.0, 5.8, "LondonPlane"),
         (160.2, -291.3, 20.0, 6.4, "PinOak")]  # fmt: skip
FIR = ("leaf", "flower_33502f", "#33502f")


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
    arch = window not in (BAND, RECT)
    holes = [(s - wide / 2, s + wide / 2, LOW + foot, LOW + head) for s in middles]
    split = LOW + min(head + 0.3, top)
    w.row(LOW - 0.5, split, holes, 2, 0.25, "pane", arch)
    w.flat(0, w.len, split, LOW + top, "wall")
    w.slab(-0.1, w.len + 0.1, LOW - 0.5, LOW + 0.7, 0.1, "wall")
    for s0, s1, z, _ in holes:
        w.slab(s0 - 0.12, s1 + 0.12, z - 0.18, z, 0.1, "band")
    for hole in holes if window is BAND else ():  # thick short posts between them
        for s in (hole[0] - 0.12, hole[1] + 0.12):
            w.slab(s - 0.12, s + 0.12, LOW + foot, LOW + head, 0.08, "band")
    for k, hole in enumerate(holes):
        theatre.leads(w, *hole, -0.22, arch, round(a[0] * 7 + a[1] * 13) + k)
    return w


def ridges(m, *lines):
    """Raised tiles on the edges of a roof, each from point to point."""
    for p, q in lines:
        theatre.beam(m, (*p[:2], p[2] + 0.02), (*q[:2], q[2] + 0.02), 0.09, RIDGE)


def wing(m, a, c, r, eave, start, end, is_round, window):
    hall = eave > HALL
    walls = outline(a, c, r - OUT, is_round)
    roof = outline(a, c, r - (0.15 if hall else 0.0), is_round)
    last = len(walls) - 2
    for i, (p, q) in enumerate(zip(walls, walls[1:], strict=False)):
        long = math.dist(p, q)
        if i in (0, last):
            middles = [long * k / 4 for k in (1, 3)] if long > 9 and window is not BAND else []
        elif is_round:
            middles = [long / 2] if i % 2 == 0 else []
            if window is BAND:
                middles = [long / 2]
            if window is TALL:  # three very tall ones
                middles = [long / 2] if i in (4, 6, 8) else []
        else:
            middles = [long * 0.86]
        w = side(m, p, q, eave - 0.2, window, middles)
        if hall:  # a flat smooth band under a dark gutter
            w.slab(0, long, LOW + eave - 0.95, LOW + eave - 0.2, 0.08, "band")
        if 0 < i < last and not is_round:
            slope(w, long, eave, start)
        if 0 < i < last and not is_round:  # the oval window in the gable
            for grow, out, mat in ((0.22, 0.32, "band"), (0.0, 0.36, "glass")):
                turns = [k * math.pi / 10 for k in range(20)]
                m.poly([w.at(long / 2 + (0.62 + grow) * math.cos(t),
                             LOW + 9.0 + (0.95 + grow) * math.sin(t), OUT + out - 0.3)
                        for t in turns], MATS[mat])  # fmt: skip
    eaves(m, walls, roof, LOW + eave)
    back = PULL if window is BAND else 0.0  # the cone's top stands behind the round's middle
    c = tuple(q + (p - q) * back / math.dist(a, c) for p, q in zip(a, c, strict=True))
    top0, top1 = (*a, LOW + start), (*c, LOW + end)
    rim = [(*p, LOW + eave) for p in roof]
    m.poly([rim[0], rim[1], top1], TILE)
    m.poly([rim[0], top1, top0], TILE)
    m.poly([rim[-2], rim[-1], top1], TILE)
    m.poly([rim[-1], top0, top1], TILE)
    ridges(m, (top0, top1))
    if is_round:
        for p, q in zip(rim[1:-1], rim[2:-1], strict=False):
            m.poly([p, q, top1], TILE)
    else:
        m.poly([rim[1], rim[2], top1], STONE)


def slope(w, long, eave, top):
    """The gable beside the tower: smooth stone along its two slopes, a small round-headed window
    high up, and a thick round buttress with a dome at its right end, higher than the wall."""
    for s, t in ((0.0, long / 2), (long / 2, long)):
        z0, z1 = (LOW + (eave if q in (0.0, long) else top) - 0.1 for q in (s, t))
        theatre.strip(w, (s, z0), (t, z1), 0.17, 0.1, "band")
    theatre.glazed(w, 9.35, 0.34, LOW + 8.0, LOW + 9.5, 0.03, 3)
    low = LOW - 0.5
    rows = [(0.85, low), (0.85, LOW + 0.7), (0.75, LOW + 0.8), (0.72, LOW + 8.1)]
    turned(w.m, w.at(long, 0)[:2], rows, STONE, 16)
    z = LOW + 8.1
    dome = [
        (0.72, z),
        (0.82, z + 0.08),
        (0.82, z + 0.25),
        (0.7, z + 0.6),
        (0.4, z + 0.95),
        (0, z + 1.05),
    ]
    turned(w.m, w.at(long, 0)[:2], dome, TRIM, 16)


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
    ridges(m, (w, e), (sw, w), (nw, w), (se, e), (ne, e))


def flat(m, x0, x1, y0, y1, top, railed):
    """A part with a flat roof; the old ones carry a balustrade of stone."""
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    for i in range(4):
        p, q = ring[i], ring[(i + 1) % 4]
        long = math.dist(p, q)
        middles = [long * k / 4 for k in (1, 3)] if long > 6 else [long / 2]
        window = SMALL
        if x0 == 147.1:  # the low wing: tall windows with a straight head
            window, middles = RECT, [long * (k + 0.5) / 4 for k in range(4)] if i == 0 else []
        elif top == 9.0 and x0 > 150 and i == 1:  # the stair wing, three storeys of windows
            middles = []
        w = side(m, p, q, top, window, middles)
        if top == 9.0 and x0 > 150 and i == 1:
            for s, z in ((0.75, 1.0), (0.75, 6.3)):
                theatre.glazed(w, s, 0.36, LOW + z, LOW + z + 1.7, 0.03, round(s * 9 + z))
        if not railed:
            continue
        w.slab(0, long, LOW + top - 0.25, LOW + top + 0.12, 0.12, "band")
        w.slab(0, long, LOW + top + 0.75, LOW + top + 0.95, 0.12, "band", back=0.25)
        posts = round(long / 0.42)
        for k in range(posts):
            s = (k + 0.5) * long / posts
            w.slab(s - 0.08, s + 0.08, LOW + top + 0.12, LOW + top + 0.75, 0.05, "wall", back=0.15)
    m.poly([(*p, LOW + top + (0.02 if railed else 0.0)) for p in ring], DECK)


def gable(m, c, way, half, eave, top, deep, window, pier):
    """A wall with a steep gable and an arched window, and its little roof back to the nave."""
    (nx, ny), u = way, (-way[1], way[0])
    at = lambda s, d, z: (c[0] + u[0] * s + nx * d, c[1] + u[1] * s + ny * d, LOW + z)  # noqa: E731
    w = side(m, at(-half, 0, 0)[:2], at(half, 0, 0)[:2], eave, window, [half])
    for s in (0.0, 2 * half):  # a round pier on each corner, on a corbel, that ends in a cone
        x, y, _ = w.at(s, 0)
        z, r = LOW + eave, pier
        turned(m, (x, y), [(0.0, z - 1.5), (r, z - 1.0), (r, z + 0.75)], STONE, 12)
        rows = [(r, z + 0.75), (r + 0.06, z + 0.8), (r + 0.06, z + 0.92), (r * 0.5, z + 1.45),
                (0.0, z + 1.6)]  # fmt: skip
        turned(m, (x, y), rows, TRIM, 12)
    tip = (half, LOW + top)
    for p, q in (((0.0, LOW + eave), tip), (tip, (2 * half, LOW + eave))):
        theatre.strip(w, p, q, 0.15, 0.13, "band")
    theatre.knob(m, w.at(half, 0, -0.1)[:2], LOW + top + 0.05, 0.22)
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
    """The small deep porch before the round end toward the court: a hipped roof of tile on thick
    piers with dark openings between them, and steps."""
    c, turn, length, width = (129.6, -285.0), 58.8, 2.1, 1.9
    u = (math.cos(math.radians(turn)), math.sin(math.radians(turn)))
    floor = LOW + 0.45
    m.box(c, u, (length, width), LOW - 0.4, floor, TRIM)
    ring = corners(c, length - 0.1, width - 0.1, turn)
    for k in range(4):
        w = Wall(m, ring[k], ring[(k + 1) % 4], MATS)
        foot = floor if k == 0 else floor + 0.85
        mid, half = w.len / 2, w.len / 2 - 1.05
        hole = (mid - half, mid + half, foot, LOW + 2.75)
        w.flat(0, hole[0], floor, LOW + 3.1, "wall")
        w.flat(hole[1], w.len, floor, LOW + 3.1, "wall")
        w.flat(*hole[:2], floor, foot, "wall")
        w.flat(*hole[:2], hole[3], LOW + 3.1, "wall")
        w.opening(*hole, 0.65, "pane")
        w.flat(*hole, "shade", -0.64)
        w.slab(hole[0] - 0.1, hole[1] + 0.1, hole[3], hole[3] + 0.3, 0.06, "band")
    m.prism(corners(c, length, width, turn), LOW + 3.1, LOW + 3.3, TRIM, True, False)
    rim = [(*p, LOW + 3.3) for p in corners(c, length + 0.3, width + 0.3, turn)]
    m.poly(rim[::-1], TRIM)
    top = (*c, LOW + 4.6)
    for k in range(4):
        m.poly([rim[k], rim[(k + 1) % 4], top], TILE)
    ridges(m, *((p, top) for p in rim))
    for k in range(3):
        at = (c[0] + u[1] * (width + 0.15 + 0.3 * k), c[1] - u[0] * (width + 0.15 + 0.3 * k))
        m.box(at, u, (1.3, 0.15), LOW - 0.4, LOW + 0.34 - 0.11 * k, TRIM)


def portal(m):
    """Westminster Hall's entrance on the Fremont Street side: two big round arches, one to the
    street and one to the court, under a low hipped roof of tile, with broad steps."""
    x0, x1, y0, y1 = PORTAL
    floor, top, deep = LOW + 0.85, LOW + 4.9, 0.55
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    m.poly([(*p, floor) for p in ring], STONE_TOP)
    m.poly([(*p, top - 0.4) for p in ring[::-1]], SHADE)
    front, east = Wall(m, ring[0], ring[1], MATS), Wall(m, ring[1], ring[2], MATS)
    court = Wall(m, ring[3], ring[0], MATS)
    theatre.pierced(front, LOW - 0.5, top, [(front.len / 2, 1.65, floor, floor + 3.2)], deep)
    theatre.pierced(court, LOW - 0.5, top, [(3.6, 1.45, floor, floor + 3.0)], deep)
    east.flat(0, east.len, LOW - 0.5, top, "wall")
    for a, b in ((ring[2], ring[1]), (ring[3], ring[2])):  # inside, and the doors at the back
        w = Wall(m, a, b, MATS)
        w.flat(0, w.len, floor, top, "wall", 0.02)
        if a == ring[3]:
            for k in (0, 1):
                s = w.len / 2 - 0.95 + k * 0.95
                w.slab(s + 0.03, s + 0.92, floor, floor + 2.3, 0.08, "door")
                w.flat(s + 0.2, s + 0.75, floor + 1.0, floor + 2.05, "glass", 0.085)
    out = [(x0 - 0.3, y0 - 0.3), (x1 + 0.1, y0 - 0.3), (x1 + 0.1, y1), (x0 - 0.3, y1)]
    m.prism(out, top, top + 0.22, GUTTER, True, False)
    tips = [(144.1, -282.0, top + 1.3), (144.1, y1, top + 1.3)]
    a, b, c, d = ((*p, top + 0.22) for p in out)
    for face in ([a, b, tips[0]], [b, c, tips[1], tips[0]], [d, a, tips[0], tips[1]]):
        m.poly(face, TILE)
    ridges(m, (a, tips[0]), (b, tips[0]), tips)
    for k in range(6):  # broad steps to the street, fewer to the court
        m.box((144.2, y0 - 0.17 - 0.33 * k), (1.0, 0.0), (2.75, 0.17), LOW - 0.6,
              floor - 0.14 * k - 0.02, STONE_TOP if k % 2 else TRIM)  # fmt: skip
    for k in range(5):
        m.box((x0 - 0.15 - 0.3 * k, y1 - 3.6), (0.0, 1.0), (1.9, 0.15), LOW - 0.6,
              floor - 0.16 * k - 0.02, STONE_TOP if k % 2 else TRIM)  # fmt: skip
    theatre.pier(m, (x0 - 0.35, y0 - 0.7), 0.3, LOW - 0.6, LOW + 0.9)
    theatre.handrail(m, (146.3, y0 - 0.1, floor), (146.3, y0 - 1.9, LOW + 0.05))


def chimneys(m):
    """The tall square chimneys of stone left of the hall's gable."""
    for c, half, top in CHIMNEYS:
        z = LOW + top
        m.box(c, (1.0, 0.0), (half, half), LOW + 5.0, z - 0.75, STONE)
        for dx in (-1, 1):  # an open crown on four posts
            for dy in (-1, 1):
                at = (c[0] + dx * half * 0.7, c[1] + dy * half * 0.7)
                m.box(at, (1.0, 0.0), (half * 0.3, half * 0.3), z - 0.75, z - 0.25, STONE)
        m.box(c, (1.0, 0.0), (half * 0.5, half * 0.5), z - 0.75, z - 0.25, SHADE)
        m.box(c, (1.0, 0.0), (half + 0.08, half + 0.08), z - 0.25, z, TRIM, True)


def austin(m, ground):
    """The side toward Austin Place: the outside stair, the arched door under a round banner, the
    hall's board, the small door at the right end, and the iron fence before the round end."""
    x0, x1, y0, y1, foot, high = STAIR
    wall = Wall(m, (162.4, -276.6), (162.4, -266.0), MATS)
    theatre.flat_door(wall, 1.9, 0.45, LOW + high, LOW + high + 2.1)
    wood = ("wood", "trim_7a6550", "#7a6550")
    m.box(((162.4 + x1) / 2, (y0 + y1) / 2), (1.0, 0.0), ((x1 - 162.4) / 2, (y1 - y0) / 2),
          LOW + high - 0.12, LOW + high, wood, True)  # fmt: skip
    posts = [(x, y) for x in (x0 + 0.05, x1 - 0.05) for y in (y0 + 0.05, y1 - 0.05)]
    for x, y in posts:
        m.box((x, y), (1.0, 0.0), (0.045, 0.045), LOW - 0.4, LOW + high - 0.1, IRON)
    count = 20
    low = ground(x1, foot)
    for k in range(count):
        y = y1 + (foot - y1) * (k + 0.5) / count
        z = LOW + high + (low - LOW - high) * (k + 1) / (count + 1)
        m.box(((x0 + x1) / 2, y), (1.0, 0.0), ((x1 - x0) / 2, 0.15), z - 0.04, z, wood, True)
    for x in (x0, x1):
        top, end = (x, y1, LOW + high), (x, foot, low)
        theatre.beam(m, (*top[:2], top[2] - 0.12), (*end[:2], end[2] + 0.02), 0.07)
        theatre.handrail(m, top, end)
    for a, b in (((x1, y0), (x1, y1)), ((162.45, y0), (x1, y0))):
        theatre.handrail(m, (*a, LOW + high), (*b, LOW + high))
    theatre.flat_door(wall, 8.95, 0.62, LOW + 0.15, LOW + 2.75)
    m.box((163.0, -267.65), (1.0, 0.0), (0.6, 0.95), LOW - 0.5, LOW + 0.15, TRIM)
    for r, colour, out in ((0.62, "#e6e2d3", 0.05), (0.54, "#2d7f86", 0.06)):
        turns = [2 * math.pi * k / 20 for k in range(20)]
        m.poly([wall.at(8.95 + r * math.cos(t), LOW + 4.3 + r * math.sin(t), out) for t in turns],
               ("plaster", "trim_" + colour[1:], colour))  # fmt: skip
    a, c, r, *_ = WINGS[5]
    ring = outline(a, c, r - OUT, True)
    w = Wall(m, ring[9], ring[10], MATS)
    w.slab(w.len / 2 - 1.0, w.len / 2 + 1.0, LOW + 4.4, LOW + 4.85, 0.06, "white")
    write(w, "WESTMINSTER HALL", 0.17, w.len / 2, LOW + 4.54, "iron", 0.066, 0.78)
    w = Wall(m, ring[10], ring[11], MATS)
    theatre.flat_door(w, w.len / 2, 0.5, LOW + 0.45, LOW + 2.75)
    for k in range(3):
        at = w.at(w.len / 2, 0, 0.15 + 0.3 * k)[:2]
        m.box(at, w.u, (0.85, 0.16), LOW - 0.5, LOW + 0.45 - 0.15 * k, TRIM)


def fence(m, ground):
    """A black fence of iron, a metre high, round the hall's end."""
    radius, n = 8.7, 14
    turns = [math.radians(-42 + 104 * k / n) for k in range(n + 1)]
    spots = [(END[0] + radius * math.cos(t), END[1] + radius * math.sin(t)) for t in turns]
    for x, y in spots:
        z = ground(x, y)
        m.box((x, y), (1.0, 0.0), (0.03, 0.03), z - 0.3, z + 1.08, IRON)
        turned(m, (x, y), [(0.05, z + 1.08), (0.05, z + 1.14), (0.0, z + 1.22)], IRON, 4)
    for a, b in zip(spots, spots[1:], strict=False):
        za, zb = ground(*a), ground(*b)
        for h in (0.15, 0.78, 0.98):
            theatre.beam(m, (*a, za + h), (*b, zb + h), 0.014)
        w = Wall(m, a, b, MATS)
        back = Wall(m, b, a, MATS)
        for k in range(1, 9):
            s, z = w.len * k / 9, za + (zb - za) * k / 9
            for side_, q in ((w, s), (back, w.len - s)):
                side_.flat(
                    q - 0.012, q + 0.012, z + 0.1, z + (1.05 if k % 2 else 0.98), "iron", 0.004
                )


def lantern(m, c):
    """The small lantern on the ridge: eight sides with two rows of louvres under a cone with a
    knob. UNVERIFIED: the count of slats."""
    z, r = LOW + 13.5, 0.85
    turned(m, c, [(r, z), (r, z + 3.1), (r + 0.15, z + 3.2)], TRIM, 8)
    turned(m, c, [(r + 0.05, z + 2.05), (r + 0.05, z + 2.17)], TRIM, 8)
    turned(m, c, [(r + 0.15, z + 3.2), (0.0, z + 4.5)], TILE, 8)
    theatre.knob(m, c, z + 4.45, 0.12)
    ring = [(c[0] + r * math.cos(k * math.pi / 4), c[1] + r * math.sin(k * math.pi / 4))
            for k in range(8)]  # fmt: skip
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        w = Wall(m, a, b, MATS)
        for foot in (z + 1.15, z + 2.27):
            s0, s1, high = 0.12, w.len - 0.12, 0.8
            w.flat(s0, s1, foot, foot + high, "shade", 0.01)
            for k in range(4):  # each slat leans out at its foot
                low = foot + 0.02 + k * high / 4
                m.poly([w.at(s0, low, 0.05), w.at(s1, low, 0.05), w.at(s1, low + 0.12, 0.015),
                        w.at(s0, low + 0.12, 0.015)], TRIM)  # fmt: skip


def footprint():
    """The ground that the buildings cover whole."""
    shapes = [Polygon(outline(a, c, r - OUT - 0.1, bow)) for a, c, r, _, _, _, bow, *_ in WINGS]
    shapes += [Polygon(corners(c, a - 0.45, b - 0.45, t)) for c, a, b, t, *_ in HIPS]
    shapes += [Polygon([(a, c), (b, c), (b, d), (a, d)]) for a, b, c, d, *_ in FLATS]
    shapes += [Polygon([(129.7, -271.1), (142, -271.1), (142, -267.1), (129.7, -267.1)])]
    shapes += [box(PORTAL[0], PORTAL[2], PORTAL[1], PORTAL[3]), box(162, -268.6, 163.6, -266.7)]
    shapes += [Polygon([*theatre.FOOT, (107.0, -286.0)]), Polygon(theatre.porch_plan())]
    return unary_union([s.buffer(0) for s in shapes])


def corner(m, ground):
    """The college's sign on the lawn at the street corner, between low shrubs."""
    x, y = 99.8, -283.9
    u, out = (0.777, -0.629), (-0.629, -0.777)
    signs.sign(
        m, ground, (x, y), u, False, ("ROBERT V. VAN FOSSAN THEATER", "WESTMINSTER ARTS CENTER"),
        both=True
    )  # fmt: skip
    at = lambda s, t: (x + u[0] * s + out[0] * t, y + u[1] * s + out[1] * t)  # noqa: E731
    with m.inferred():
        garden.bed(m, [at(-3.2, -0.6), at(-3.0, 1.6), at(2.5, 1.7), at(2.9, -0.3)], ground)
        for s, r, high in ((-1.6, 0.5, 0.7), (0.1, 0.55, 0.75), (1.7, 0.5, 0.7)):
            garden.bush(m, at(s, 1.0), ground(*at(s, 1.0)), r, high)
        for k in range(18):  # low green plants on the ground between them
            c = at(-2.7 + 0.31 * k, 1.35 - 0.3 * (k % 3))
            garden.bush(m, c, ground(*c), 0.24, 0.2 + 0.05 * (k % 2))
        blade, tip = (("leaf", f"flower_{c}", f"#{c}") for c in ("6f8f3f", "8fa357"))
        garden.grass(m, at(-2.2, -0.6), ground(*at(-2.2, -0.6)), 0.75, 1.5, blade, tip)


def court(m, p):
    """The small lawn in the curved drive with its kerb, and the low board on two legs beside it."""
    at = lambda x, y, up: (x, y, p.z(x, y) + up)  # noqa: E731
    for x in range(126, 138):
        for y in (-292.1, -291.1, -290.1, -289.1):
            for g in cdt(piece) if (piece := ISLAND & box(x, y, x + 1, y + 1)).area > 1e-3 else ():
                m.poly([at(*q, 0.09) for q in g], LAWN)
    rim = list(ISLAND.exterior.segmentize(1.0).coords)
    if not ISLAND.exterior.is_ccw:
        rim = rim[::-1]
    kerb = ("concrete", "trim_b3aea2", "#b3aea2")
    for a, b in zip(rim, rim[1:], strict=False):
        u, d = [(b[i] - a[i]) / math.dist(a, b) for i in (0, 1)], math.dist(a, b)
        z = p.z(*a)
        m.box(
            ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), u, (d / 2 + 0.03, 0.07), z - 0.2, z + 0.12, kerb
        )
    c, z = (129.0, -291.3), p.z(129.0, -291.3)
    for x in (-0.75, 0.75):
        m.box((c[0] + x, c[1]), (1.0, 0.0), (0.05, 0.05), z - 0.2, z + 1.35, garden.GREEN)
    m.box(c, (1.0, 0.0), (0.7, 0.03), z + 0.5, z + 1.25, signs.WHITE, True)
    for h in (0.46, 1.25):
        m.box(c, (1.0, 0.0), (0.75, 0.045), z + h, z + h + 0.06, garden.GREEN, True)


def planting(m, p):
    """Broad trees along Fremont Street and none of the conifers; narrow evergreens and clipped
    hedges close to the hall's wall at the corner of Austin Place."""
    kinds, site = p.d["kinds"], box(127, -296, 172, -268)
    out = []
    for t in p.d["trees"]:
        if site.contains(Point(t[:2])):
            continue
        if math.dist(t[:2], (96.3, -288.7)) < 2 or math.dist(t[:2], (93.3, -278.5)) < 2:
            t = [*t[:4], kinds.index("HoneyLocust"), *t[5:]]  # the two before the tower
        out.append(t)
    p.d["trees"] = out + [[*row[:4], kinds.index(row[4])] for row in TREES]
    for x, y, high in ((158.9, -284.9, 5.2), (160.0, -284.1, 4.6), (164.2, -277.4, 5.4),
                       (164.3, -278.7, 4.8), (147.0, -287.6, 3.6)):  # fmt: skip
        garden.cypress(m, (x, y), p.z(x, y) - 0.1, 0.62, high, FIR, 12, 12)
    garden.hedge(m, (148.2, -287.4), (157.6, -287.4), p.z, 0.9, 0.95)
    garden.hedge(m, (164.0, -282.0), (164.0, -279.8), p.z, 0.8, 0.9)


def build(m, p):
    ground = p.z if p else lambda x, y: LOW
    if p:
        corner(m, p.z)
        court(m, p)
        fence(m, p.z)
        planting(m, p)
    for *row, sure in WINGS:
        with m.inferred(lambda mat, sure=sure: not sure and theatre.unsure(mat)):
            wing(m, *row)
    with m.inferred(theatre.unsure):
        for row in HIPS:
            hip(m, *row)
    for *row, sure in FLATS:
        with m.inferred(lambda mat, sure=sure: not sure):
            flat(m, *row)
    for *row, sure in GABLES:
        with m.inferred(lambda mat, sure=sure: not sure):
            gable(m, *row)
    for part in (arcade, porch, portal, chimneys, theatre.theatre_doors, theatre.turret,
                 theatre.franklin_porch, theatre.chimney):  # fmt: skip
        part(m)
    austin(m, ground)
    top = (115.3, -276.2)
    lantern(m, top)
