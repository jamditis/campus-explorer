"""St. John's Lutheran Church on Liberty Street, beside the campus: a nave with a clerestory between
two aisles, a broad low porch before it, and the parish rooms behind.

Every roof, ridge and eave is from the 2023 scan. The front (roughcast, dark brown boards, the
pointed windows, the rose, the oak door under its hood, the steps and the ramp) is from a photograph
of 2011: patch.com/new-jersey/bloomfield/saint-john-s-lutheran-church-celebrates-its-115th-year.
UNVERIFIED: windows and doors of the other sides.
"""

import math

from facade import Wall, bays_of
from library import flat
from looks import material
from quad import WHITE, Frame
from shapely.ops import unary_union

ID = "1288159040"
STUCCO = material("stucco", "#b9a68a")
DARK = ("wood", "trim_41342e", "#41342e")
SHINGLE = ("shingle", "roof_5d5650", "#5d5650")
OAK = ("wood", "trim_6a4326", "#6a4326")
BRASS = ("metal", "trim_b8964a", "#b8964a")
IRON = ("metal", "trim_24262a", "#24262a")
TREAD = ("concrete", "trim_8b6f62", "#8b6f62")
RAMP = ("concrete", "trim_b3aea3", "#b3aea3")
GLASS = ("glass", "window", "#2b3640")
MATS = {"wall": STUCCO, "trim": DARK, "frame": DARK, "glass": GLASS, "oak": OAK, "brass": BRASS}

LOW, FLOOR = 39.0, 41.0
MID = 9.0  # the ridge of nave and porch
NAVE, NORTH, SOUTH = (5.0, 13.0), 34.4, 14.4
RIDGE, PITCH = 50.8, 0.7
AISLES = (2.2, 5.0, 45.75, 0.6), (16.1, 13.0, 46.2, 0.68)  # outer, inner wall, height there, slope
PORCH, FRONT, TOP, FALL = (2.2, 16.1), 36.1, 46.05, 0.62
STEPS, COUNT = (7.35, 10.65), 7
SLOPE = (0.55, 1.75, 23.6, 38.4)  # the ramp: west and east side, its head and foot
REST = 19.5  # the landing at its head goes on to here
HALL = (0.8, 11.7, 8.8, 14.4)
WING = (1.9, 14.3, 0.6, 7.7)
FLAT = [((12.9, 20.0, 11.9, 19.5), 44.6), ((14.2, 25.0, 8.5, 12.5), 44.65),
        ((14.2, 21.6, 0.7, 2.5), 44.45)]  # fmt: skip
LONG = (14.2, 28.9, 2.4, 8.6)


def frame(m=None):
    return Frame(m, (174.72, -172.42), -5.482)


def footprint():
    f = frame()
    rects = [(AISLES[0][0], AISLES[1][0], SOUTH, NORTH), (*PORCH, NORTH, FRONT), HALL, WING, LONG,
             (4.0, 10.0, 7.0, 9.0), (*STEPS, FRONT, FRONT + 0.6 + 0.28 * (COUNT - 1)),
             (SLOPE[0], AISLES[0][0], REST, NORTH), (*SLOPE[:2], REST, SLOPE[3]),
             *(r for r, _ in FLAT)]  # fmt: skip
    return unary_union([f.ring(flat(*r)) for r in rects])


def roof(f, pts, mat=SHINGLE, deep=0.2):
    """A roof slope with the dark boards along its edges."""
    under = [(e, n, z - deep) for e, n, z in pts]
    f.face(pts, mat)
    f.face(under, DARK, (0, 0, -1))
    ce, cn = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
    for i, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1], strict=True)):
        way = ((a[0] + b[0]) / 2 - ce, (a[1] + b[1]) / 2 - cn, 0)
        f.face([a, b, under[(i + 1) % len(pts)], under[i]], DARK, way)


def pointed(half, foot, spring, top):
    """The outline of a pointed window, anticlockwise from outside: (from its middle, height)."""
    rise = [(1, 0), (0.82, 0.42), (0.47, 0.77)]
    right = [(half * s, spring + (top - spring) * z) for s, z in rise]
    return [(-half, foot), (half, foot), *right, (0, top), *((-s, z) for s, z in right[::-1])]


def circle(half, z, n=20):
    turns = (2 * math.pi * k / n for k in range(n))
    return [(half * math.cos(t), z + half * math.sin(t)) for t in turns]


def panel(w, s, outer, inner, mat="glass"):
    """A window or a door on the wall `w` at `s`: a dark frame, and what stands in it."""
    at, m, dark = w.at, w.m, w.mats["frame"]
    for i in range(len(outer)):
        (a, za), (b, zb) = outer[i], outer[(i + 1) % len(outer)]
        (c, zc), (d, zd) = inner[(i + 1) % len(outer)], inner[i]
        m.poly([at(s + a, za, 0.1), at(s + b, zb, 0.1), at(s + c, zc, 0.1), at(s + d, zd, 0.1)],
               dark)  # fmt: skip
        m.poly([at(s + a, za), at(s + b, zb), at(s + b, zb, 0.1), at(s + a, za, 0.1)], dark)
        m.poly([at(s + d, zd, 0.1), at(s + c, zc, 0.1), at(s + c, zc, 0.03), at(s + d, zd, 0.03)],
               dark)  # fmt: skip
    m.poly([at(s + a, z, 0.03) for a, z in inner], w.mats[mat])


def lancet(w, s, half, foot, spring, top, mat="glass"):
    outer = pointed(half + 0.12, foot - 0.12, spring, top + 0.17)
    panel(w, s, outer, pointed(half, foot, spring, top), mat)


def beam(f, a, b, half, tall, mat):
    """A bar from a to b (e, n, height of its top), `half` its width."""
    d = math.dist(a[:2], b[:2])
    x, y = -(b[1] - a[1]) / d * half, (b[0] - a[0]) / d * half
    p = [(q[0] + k * x, q[1] + k * y, q[2] - t) for q in (a, b) for t in (0, tall) for k in (1, -1)]
    f.face([p[0], p[1], p[5], p[4]], mat)
    f.face([p[2], p[3], p[7], p[6]], mat, (0, 0, -1))
    f.face([p[0], p[2], p[6], p[4]], mat, (x, y, 0))
    f.face([p[1], p[3], p[7], p[5]], mat, (-x, -y, 0))


def rail(f, a, b, gap=1.4):
    """An iron rail over the line from a to b (e, n, height of what it stands on)."""
    count = max(1, round(math.dist(a, b) / gap))
    for k in range(count + 1):
        e, n, z = (a[i] + (b[i] - a[i]) * k / count for i in range(3))
        f.solid(e - 0.02, e + 0.02, n - 0.02, n + 0.02, z - 0.1, z + 0.92, IRON)
    for up in (0.95, 0.5):
        beam(f, (*a[:2], a[2] + up), (*b[:2], b[2] + up), 0.025, 0.05, IRON)


def side(f, a, b, top, holes=None, bay=3.2):
    """A wall up to `top`; `holes`: (half as wide, foot, head) of a row of plain windows."""
    w = Wall(f.m, f.at(*a), f.at(*b), MATS)
    rows = []
    if holes and w.len > 2.4:
        half, foot, head = holes
        rows = [(s - half, s + half, foot, head) for s in bays_of(w.len, bay)[0]]
    with f.m.inferred(lambda _: bool(rows)):
        w.row(LOW, top, rows, 2, 0.12, "sash")
    return w


def rows(f, a, b, bay, *window):
    """A row of pointed windows on a wall that stands already."""
    w = Wall(f.m, f.at(*a), f.at(*b), MATS)
    with f.m.inferred():
        for s in bays_of(w.len, bay)[0]:
            lancet(w, s, *window)


def nave(f):
    def z(e):
        return RIDGE - PITCH * abs(e - MID)

    (w, e), eave = NAVE, 4.4
    for k in (-1, 1):
        x, low, s, n = MID + k * eave, z(MID + eave), SOUTH - 0.3, NORTH + 0.6
        roof(f, [(MID, s, RIDGE), (MID, n, RIDGE), (x, n, low), (x, s, low)])  # fmt: skip
    for n, way in ((NORTH, (0, 1, 0)), (SOUTH, (0, -1, 0))):
        f.face([(w, n, LOW), (e, n, LOW), (e, n, z(e)), (MID, n, RIDGE), (w, n, z(w))], STUCCO, way)
    for a, b, k in (((w, NORTH), (w, SOUTH), 0), ((e, SOUTH), (e, NORTH), 1)):
        f.face([(*a, 44), (*b, 44), (*b, z(e)), (*a, z(e))], STUCCO, (2 * k - 1, 0, 0))
        rows(f, a, b, 3.3, 0.36, 46.6, 47.1, 47.55)
    front = Wall(f.m, f.at(e, NORTH), f.at(w, NORTH), MATS)
    for s in (-1.3, 1.3):
        lancet(front, e - MID + s, 0.5, 45.9, 47.4, 48.35)
    panel(front, e - MID, circle(1.0, 49.05), circle(0.83, 49.05))
    for k in range(6):  # the tracery of the rose
        t = math.pi * k / 3
        c, s = math.cos(t), math.sin(t)
        pts = [(0.03 * s, -0.03 * c), (0.8 * c + 0.03 * s, 0.8 * s - 0.03 * c),
               (0.8 * c - 0.03 * s, 0.8 * s + 0.03 * c), (-0.03 * s, 0.03 * c)]  # fmt: skip
        f.m.poly([front.at(e - MID + a, 49.05 + b, 0.06) for a, b in pts], DARK)


def aisle(f, out, inn, high, slope):
    k = 1 if out > inn else -1
    low, edge = high - slope * abs(out - inn), out + 0.35 * k
    foot, n = low - 0.35 * slope, NORTH + 0.3
    roof(f, [(inn, SOUTH, high), (inn, n, high), (edge, n, foot), (edge, SOUTH, foot)])
    a, b = (out, SOUTH), (out, NORTH)
    side(f, *((a, b) if k > 0 else (b, a)), low)
    south = 19.6 if k > 0 else 21.8  # behind it: the parish rooms, the door of the ramp
    a, b = (out, south), (out, NORTH)
    rows(f, *((a, b) if k > 0 else (b, a)), 3.2, 0.42, 42.1, 42.9, 43.4)
    for n, way in ((NORTH, (0, 1, 0)), (SOUTH, (0, -1, 0))):
        f.face([(out, n, LOW), (inn, n, LOW), (inn, n, high), (out, n, low)], STUCCO, way)


def porch(f, ground):
    (w, e), n = PORCH, FRONT

    def z(x):
        return TOP - FALL * abs(x - MID)

    for k, x in ((-1, w - 0.4), (1, e + 0.4)):
        roof(f, [(MID, NORTH, TOP), (MID, n + 0.4, TOP), (x, n + 0.4, z(x)), (x, NORTH, z(x))])
        f.face([(x - 0.4 * k, NORTH, LOW), (x - 0.4 * k, n, LOW), (x - 0.4 * k, n, z(x - 0.4 * k)),
                (x - 0.4 * k, NORTH, z(x - 0.4 * k))], STUCCO, (k, 0, 0))  # fmt: skip
    f.face([(w, n, LOW), (e, n, LOW), (e, n, z(e)), (MID, n, TOP), (w, n, z(w))], STUCCO, (0, 1, 0))
    front = Wall(f.m, f.at(e, n), f.at(w, n), MATS)
    s = e - MID
    for d in (-2.25, 2.25):
        lancet(front, s + d, 0.55, 42.0, 42.95, 43.7)
    lancet(front, s, 0.74, FLOOR + 0.05, 42.6, 43.45, "oak")
    front.flat(s - 0.012, s + 0.012, FLOOR + 0.05, 43.4, "trim", 0.035)
    for up in (0.4, 1.1, 1.8):
        for a in (-0.7, 0.2):
            front.flat(s + a, s + a + 0.5, FLOOR + up, FLOOR + up + 0.05, "brass", 0.04)
    hood(f, n)
    a, b = STEPS
    f.solid(a, b, n, n + 0.6, LOW, FLOOR, TREAD)
    foot = n + 0.6 + 0.28 * (COUNT - 1)
    low = ground(*f.at(MID, foot + 0.2))
    for k in range(1, COUNT):
        y = n + 0.6 + 0.28 * (k - 1)
        f.solid(a, b, y, y + 0.28, LOW, FLOOR - k * (FLOOR - low) / COUNT, TREAD)
    for x in (a + 0.06, b - 0.06):
        rail(f, (x, n + 0.1, FLOOR), (x, n + 0.6, FLOOR), 0.5)
        rail(f, (x, n + 0.6, FLOOR), (x, foot, low + 0.1), 0.8)


def hood(f, n):
    """The gabled hood over the door, arched below, on two brackets."""
    half, out, top, low = 1.8, 1.1, 44.6, 43.5
    for k in (-1, 1):
        roof(f, [(MID, n, top), (MID, n + out, top), (MID + k * half, n + out, low),
                 (MID + k * half, n, low)], deep=0.14)  # fmt: skip
        x = MID + k * (half - 0.3)
        f.solid(x - 0.07, x + 0.07, n, n + 0.14, 42.35, 43.45, DARK)
        beam(f, (x, n + 0.05, 42.6), (x, n + out - 0.15, 43.5), 0.06, 0.14, DARK)
    xs = [-1.45 + 2.9 * k / 8 for k in range(9)]
    for a, b in zip(xs, xs[1:], strict=False):
        up = [top - 0.12 - (top - low) * abs(x) / half for x in (a, b)]
        arch = [43.3 + 0.75 * math.sqrt(max(0, 1 - (x / 1.45) ** 2)) for x in (a, b)]
        y, foot = n + out - 0.12, [min(*z) for z in zip(arch, up, strict=True)]
        pts = [
            (MID + a, y, foot[0]),
            (MID + b, y, foot[1]),
            (MID + b, y, up[1]),
            (MID + a, y, up[0]),
        ]
        f.face(pts, DARK, (0, 1, 0))
        f.face(pts, DARK, (0, -1, 0))


def ramp(f, ground):
    w, e, head, foot = SLOPE
    low = ground(*f.at((w + e) / 2, foot + 0.2)) + 0.02
    ends = [(REST, FLOOR), (head, FLOOR), (foot, low)]
    for (a, za), (b, zb) in zip(ends, ends[1:], strict=False):
        f.face([(w, a, za), (e, a, za), (e, b, zb), (w, b, zb)], RAMP)
        for x, k in ((w, -1), (e, 1)):
            f.face([(x, a, LOW), (x, b, LOW), (x, b, zb), (x, a, za)], RAMP, (k, 0, 0))
        rail(f, (w + 0.05, a, za), (w + 0.05, b, zb))
    f.face([(w, REST, LOW), (e, REST, LOW), (e, REST, FLOOR), (w, REST, FLOOR)], RAMP, (0, -1, 0))
    rail(f, (e - 0.05, NORTH + 0.4, low + (FLOOR - low) * (foot - NORTH - 0.4) / (foot - head)),
         (e - 0.05, foot, low))  # fmt: skip
    wall = AISLES[0][0]
    f.solid(e, wall, REST, NORTH, LOW, ground(*f.at(e, 30)) + 0.1, RAMP)
    f.solid(e, wall, REST, REST + 2.2, LOW, FLOOR, RAMP)
    with f.m.inferred():
        west = Wall(f.m, f.at(wall, NORTH), f.at(wall, REST), MATS)
        lancet(west, west.len - 1.1, 0.5, FLOOR + 0.05, 42.6, 43.1, "oak")


def rooms(f):
    """The parish rooms: a hipped hall, a gabled wing and flat roofs behind the nave."""
    window = (0.5, 41.8, 43.3)
    for rect, top in ((HALL, 45.15), (WING, 45.1)):
        ring = flat(*rect)
        for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
            side(f, a, b, top, window)
    w, e, s, n = HALL[0] - 0.35, HALL[1] + 0.35, HALL[2] - 0.35, HALL[3] + 0.35
    low, top, mid = 45.1, 48.25, (s + n) / 2
    a, b = (w + 3.7, mid, top), (e - 3.7, mid, top)
    corner = [(w, s, low), (e, s, low), (e, n, low), (w, n, low)]
    for pts in ([corner[0], corner[1], b, a], [corner[2], corner[3], a, b],
                [corner[1], corner[2], b], [corner[3], corner[0], a]):  # fmt: skip
        roof(f, pts)
    w, e, s, n = WING
    mid, top = 4.3, 48.75
    for y, z in ((s - 0.35, 44.9), (n + 0.35, 45.0)):
        roof(f, [(w - 0.3, mid, top), (e + 0.3, mid, top), (e + 0.3, y, z), (w - 0.3, y, z)])
    for x, k in ((w, -1), (e, 1)):
        f.face([(x, s, 45.1), (x, n, 45.1), (x, mid, top - 0.1)], STUCCO, (k, 0, 0))
    for k in (-1, 1):  # the ridge that joins the two
        roof(
            f, [(7, 5.4, 47.45), (7, 11, 47.45), (7 + 3.4 * k, 11, 45.2), (7 + 3.4 * k, 5.4, 45.2)]
        )
    f.solid(4.0, 10.0, 7.5, 9.0, LOW, 45.3, STUCCO)
    for rect, top in (*FLAT, (LONG, 44.85)):
        ring = flat(*rect)
        for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
            side(f, a, b, top, window)
        if rect != LONG:
            f.flats([rect], top, WHITE)
    w, e, s, n = LONG
    for y in (s, n):
        roof(f, [(w, 5.6, 45.35), (e + 0.2, 5.6, 45.35), (e + 0.2, y, 44.9), (w, y, 44.9)], WHITE)
    f.face([(e, s, 44.8), (e, n, 44.8), (e, 5.6, 45.25)], STUCCO, (1, 0, 0))


def build(m, p):
    f = frame(m)
    nave(f)
    for row in AISLES:
        aisle(f, *row)
    porch(f, p.z)
    ramp(f, p.z)
    rooms(f)
