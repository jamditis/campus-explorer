"""St. John's Lutheran Church on Liberty Street, beside the campus: a nave with a clerestory between
two aisles, a broad low porch before it, the chapel with a front of its own on Austin Place, a bay
with cut corners beside it, and the parish rooms behind.

Every roof, ridge and eave is from the 2023 scan. The front (roughcast, dark brown boards, the
pointed windows, the rose, the oak door under its hood, the steps and the ramp) is from a photograph
of 2011: patch.com/new-jersey/bloomfield/saint-john-s-lutheran-church-celebrates-its-115th-year.
Colours, stained glass, the side on Austin Place, the planting, the corner sign and the banner are
as seen by eye in October 2026; hedge, big bushes and the chapel's steps stand where the scan and
the 2020 aerial show them. UNVERIFIED: the pattern of the glass, the height of the two side doors,
the text of the corner sign, windows and doors of the east and south sides.
"""

import math
import random

import garden
import kerbside
from facade import Wall, bays_of
from letters import write
from library import flat
from looks import material
from openings import Face, arch
from quad import WHITE, Frame
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

ID = "1288159040"
STUCCO = material("stucco", "#d9c197")
DARK = ("wood", "trim_41342e", "#41342e")
SHINGLE = ("shingle", "roof_6e564c", "#6e564c")
OAK = ("wood", "trim_6a4326", "#6a4326")
BRASS = ("metal", "trim_b8964a", "#b8964a")
IRON = ("metal", "trim_24262a", "#24262a")
TREAD = ("concrete", "trim_b9b5ac", "#b9b5ac")
RAMP = ("concrete", "trim_b3aea3", "#b3aea3")
GLASS = ("glass", "window_blue", "#1f4a7c")
BRICK = ("brick", "wall_8f6050", "#8f6050")
PAPER = ("plaster", "trim_f1efe6", "#f1efe6")
INK = {k: ("plaster", f"trim_{c}", "#" + c) for k, c in {
    "blue": "3566b0", "deep": "24478f", "sky": "6f95c4", "ruby": "8f3038", "gold": "b89a56",
    "leaf": "3f8a58", "milk": "e8e4d4"}.items()}  # fmt: skip
MATS = {"wall": STUCCO, "trim": DARK, "frame": DARK, "glass": GLASS, "oak": OAK, "brass": BRASS,
        "clear": GLASS, "iron": IRON, "brick": BRICK, "paper": PAPER, **INK}  # fmt: skip

LOW, FLOOR = 39.0, 41.0
MID = 9.0  # the ridge of nave and porch
NAVE, NORTH, SOUTH = (5.0, 13.0), 34.4, 14.4
RIDGE, PITCH = 50.8, 0.7
AISLES = (2.2, 5.0, 45.75, 0.6), (16.1, 13.0, 46.2, 0.68)  # outer, inner wall, height there, slope
PORCH, FRONT, TOP, FALL = (2.2, 16.1), 36.1, 46.05, 0.62
STEPS, COUNT = (7.35, 10.65), 7
SLOPE = (0.55, 1.75, 23.6, 38.4)  # the ramp: west and east side, its head and foot
REST = 19.5  # the landing at its head goes on to here
HALL = [(11.7, 8.8), (11.7, 14.4), (2.4, 14.4), (0.8, 12.9), (0.8, 10.3), (2.3, 8.8)]
UP, STAIR = 41.8, (1.1, 3.35, 5.25)  # the chapel's floor; the head of its steps, south and north
WING = (1.9, 14.3, 0.6, 7.7)
FLAT = [((12.9, 20.0, 11.9, 19.5), 44.6), ((14.2, 25.0, 8.5, 12.5), 44.65),
        ((14.2, 21.6, 0.7, 2.5), 44.45)]  # fmt: skip
LONG = (14.2, 28.9, 2.4, 8.6)


def frame(m=None):
    return Frame(m, (174.72, -172.42), -5.482)


def footprint():
    f = frame()
    rects = [(AISLES[0][0], AISLES[1][0], SOUTH, NORTH), (*PORCH, NORTH, FRONT), WING, LONG,
             (4.0, 10.0, 7.0, 9.0),
             (STEPS[0] - 0.6, STEPS[1] + 0.6, FRONT, FRONT + 0.6 + 0.28 * (COUNT - 1)),
             (STAIR[0] - 0.28 * 8, WING[0], STAIR[1] - 0.2, STAIR[2] + 0.2),
             (SLOPE[0], AISLES[0][0], REST, NORTH), (*SLOPE[:2], REST, SLOPE[3]),
             *(r for r, _ in FLAT)]  # fmt: skip
    return unary_union([f.ring(HALL), *(f.ring(flat(*r)) for r in rects)])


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
    if mat == "glass":
        stain(w, s, inner)


def stain(w, s, inner, cell=(0.21, 0.27), figure=False):
    """Stained glass: small panes, mostly blue, on the glass; it shows between them and through
    each third pane, and lights up at night. `figure`: one in green, white and red stands there."""
    shape = Polygon(inner)
    x0, low, x1, high = shape.bounds
    dice = random.Random(round((w.a[0] + w.a[1] + s) * 10))
    n, rows = max(2, round((x1 - x0) / cell[0])), max(2, round((high - low) / cell[1]))
    one, tall = (x1 - x0) / n, (high - low) / rows
    for j in range(rows):
        for i in range(n):
            ink = dice.choice(("blue", "deep") * 5 + ("sky", "sky", "gold", "ruby") + ("",) * 6)
            if figure and 0 < i < n - 1:
                ink = ("leaf", "ruby", "milk", "milk")[min(3, 4 * j // max(1, rows - 1))]
            a, b = x0 + one * i, low + tall * j
            pane_ = box(a, b, a + one, b + tall).buffer(-0.012, join_style="mitre")
            pane_ = pane_.intersection(shape.buffer(-0.01, join_style="mitre"))
            if ink and pane_.geom_type == "Polygon" and pane_.area > 0.004:
                ring = list(pane_.exterior.coords)[:-1]
                ring = ring if pane_.exterior.is_ccw else ring[::-1]
                w.m.poly([w.at(s + x, z, 0.04) for x, z in ring], w.mats[ink])


def eared(w, s, half, foot, spring, top, figure=False):
    """A stained window in a wide frame of boards: a straight point with short ears at its foot."""
    wide = half + 0.17
    right = [(wide, foot - 0.17), (wide, spring - 0.05), (wide + 0.12, spring - 0.05),
             (wide + 0.12, spring + 0.12)]  # fmt: skip
    outer = [*right, (0, top + 0.3), *((-x, z) for x, z in right[::-1])]
    inner = pointed(half, foot, spring, top)
    move = lambda ring: Polygon([(s + x, z) for x, z in ring])  # noqa: E731
    w.raised(move(outer).difference(move(inner)), "trim", 0.1)
    w.m.poly([w.at(s + x, z, 0.03) for x, z in inner], w.mats["glass"])
    stain(w, s, inner, figure=figure)
    w.slab(s - wide - 0.05, s + wide + 0.05, foot - 0.25, foot - 0.17, 0.15, "trim")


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
    w = Face(f.m, f.at(*a), f.at(*b), MATS)
    for s in bays_of(w.len, bay)[0]:
        eared(w, s, *window)


def upper(f, a, b):
    """The six upright windows of the clerestory, with flat heads."""
    w = Face(f.m, f.at(*a), f.at(*b), MATS)
    for s in bays_of(w.len, 3.3)[0]:
        ring = lambda h, d: [(-h, 46.3 - d), (h, 46.3 - d), (h, 47.45 + d), (-h, 47.45 + d)]  # noqa: E731
        panel(w, s, ring(0.4, 0.07), ring(0.33, 0.0))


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
        upper(f, a, b)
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
    c = f.at(MID, NORTH + 0.45)  # a small cross of metal on an arm
    f.solid(MID - 0.02, MID + 0.02, NORTH, NORTH + 0.45, 47.2, 47.24, IRON, True)
    f.m.box(c, f.E, (0.035, 0.035), 46.75, 47.75, BRASS, True)
    f.m.box(c, f.E, (0.28, 0.035), 47.35, 47.42, BRASS, True)


def side_doors(w):
    """In the first bay a glazed door with a pointed head and a narrow window beside it; in the
    corner at the bay a plain brown door."""
    s, foot = 1.45, 40.35
    lancet(w, s, 0.46, foot, 42.1, 42.85, "clear")
    for h in (0.0, 0.8):
        w.slab(s - 0.46, s + 0.46, foot + h, foot + h + 0.14, 0.08, "oak", 0.03)
    w.slab(s - 0.04, s + 0.04, foot, 42.7, 0.08, "oak", 0.03)
    lancet(w, s + 1.05, 0.17, 41.1, 42.1, 42.5)
    s, foot = 18.9, 40.2
    w.slab(s - 0.56, s + 0.56, foot, foot + 2.2, 0.1, "trim")
    w.slab(s - 0.45, s + 0.45, foot, foot + 2.08, 0.12, "oak", 0.1)


def aisle(f, out, inn, high, slope):
    k = 1 if out > inn else -1
    low, edge = high - slope * abs(out - inn), out + 0.35 * k
    foot, n = low - 0.35 * slope, NORTH + 0.3
    roof(f, [(inn, SOUTH, high), (inn, n, high), (edge, n, foot), (edge, SOUTH, foot)])
    a, b = (out, SOUTH), (out, NORTH)
    side(f, *((a, b) if k > 0 else (b, a)), low)
    if k > 0:
        with f.m.inferred():  # south of it are the parish rooms
            rows(f, (out, 19.6), (out, NORTH), 3.2, 0.42, 42.1, 42.9, 43.4)
    else:
        w = Face(f.m, f.at(out, NORTH), f.at(out, SOUTH), MATS)
        for i in range(5):
            eared(w, 4.7 + 2.85 * i, 0.42, 42.1, 42.9, 43.4)
        side_doors(w)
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
    front = Face(f.m, f.at(e, n), f.at(w, n), MATS)
    s = e - MID
    for d in (-2.25, 2.25):
        eared(front, s + d, 0.55, 42.0, 42.95, 43.6, figure=True)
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
        f.solid(
            a - 0.09 * k, b + 0.09 * k, y, y + 0.28, LOW, FLOOR - k * (FLOOR - low) / COUNT, TREAD
        )
    for x, k in ((a + 0.06, -1), (b - 0.06, 1)):
        rail(f, (x, n + 0.1, FLOOR), (x, n + 0.6, FLOOR), 0.5)
        rail(f, (x, n + 0.6, FLOOR), (x + 0.5 * k, foot, low + 0.1), 0.8)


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
    rail(f, (e - 0.05, NORTH + 0.4, low + (FLOOR - low) * (foot - NORTH - 0.4) / (foot - head)),
         (e - 0.05, foot, low))  # fmt: skip
    wall = AISLES[0][0]
    f.solid(e, wall, REST, NORTH, LOW, ground(*f.at(e, 30)) + 0.1, RAMP)
    f.solid(e, wall, REST, REST + 2.2, LOW, FLOOR, RAMP)
    n = NORTH - 1.45  # before the glazed door
    f.solid(e - 0.02, wall, n - 0.6, n + 0.6, LOW, 40.36, RAMP)
    f.face([(w, REST, LOW), (wall, REST, LOW), (wall, REST, FLOOR), (w, REST, FLOOR)], RAMP,
           (0, -1, 0))  # fmt: skip
    down = ground(*f.at(1.2, 17.0)) + 0.06  # steps to the walk before the corner door
    for k in range(4):
        y = REST - 0.28 * (k + 1)
        f.solid(w, wall, y, y + 0.28, LOW, FLOOR - (FLOOR - down) * (k + 1) / 5, RAMP)
    f.solid(w, wall, 14.75, REST - 1.12, LOW, down, RAMP)
    rail(f, (w + 0.05, REST, FLOOR), (w + 0.05, REST - 1.12, down), 1.2)
    rail(f, (w + 0.05, REST - 1.12, down), (w + 0.05, 14.8, down))


def rooms(f):
    """The parish rooms: a hipped hall, a gabled wing and flat roofs behind the nave."""
    window = (0.5, 41.8, 43.3)
    ring = flat(*WING)
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        side(f, a, b, 45.1, window if a[0] != b[0] or a[0] > 5 else None)
    for k, (a, b) in enumerate(zip(HALL, HALL[1:] + HALL[:1], strict=True)):
        side(f, a, b, 45.15)
        if k in (2, 3, 4):  # the bay
            w = Face(f.m, f.at(*a), f.at(*b), MATS)
            eared(w, w.len / 2, 0.42, 42.1, 43.3, 43.95)
    low, a, b = 45.05, (4.5, 11.6, 48.3), (8.3, 11.6, 48.25)
    p = [(*q, low) for q in ((12.05, 8.45), (12.05, 14.75), (2.25, 14.75), (0.35, 13.05),
                             (0.35, 10.15), (2.15, 8.45))]  # fmt: skip
    for pts in ([p[0], p[1], b], [p[1], p[2], a, b], [p[2], p[3], a], [p[3], p[4], a],
                [p[4], p[5], a], [p[5], p[0], b, a]):  # fmt: skip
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


def chapel(f, ground):
    """The chapel's front on Austin Place: a double door under a small hood, steps between low walls
    edged with brick, a tall round-headed window on each side, a round one above."""
    e, s, n = WING[0], WING[2], WING[3]
    w = Face(f.m, f.at(e, n), f.at(e, s), MATS)
    c = n - 4.3
    for d in (-2.3, 2.3):
        panel(w, c + d, arch(0, 0.6, 42.13, 44.72, 8), arch(0, 0.45, 42.3, 44.57, 8))
    panel(w, c, circle(0.8, 46.35, 16), circle(0.64, 46.35, 16))
    for a, b in (((-0.3, 48.95), (c, 48.6)), ((c, 48.6), (w.len + 0.3, 44.95))):
        a = (a[0], 45.05) if a[0] < 0 else a
        board = LineString([a, b]).buffer(0.22, cap_style="flat")
        w.raised(board, "trim", 0.32, 0.2)
    w.slab(c - 0.98, c + 0.98, UP, UP + 2.3, 0.08, "trim")
    for k in (-1, 1):
        w.slab(*sorted((c + 0.02 * k, c + 0.85 * k)), UP, UP + 2.15, 0.11, "oak", 0.08)
        for up in (0.4, 1.7):
            w.flat(*sorted((c + 0.25 * k, c + 0.85 * k)), UP + up, UP + up + 0.05, "brass", 0.12)
        x = c + 1.12 * k  # the brackets of the hood and its slopes
        w.slab(x - 0.06, x + 0.06, 43.2, 44.2, 0.12, "trim")
        w.slab(x - 0.06, x + 0.06, 44.1, 44.22, 0.95, "trim")
        far = c + 1.4 * k
        top = [w.at(c, 44.95, 0), w.at(far, 44.18, 0), w.at(far, 44.18, 1.15), w.at(c, 44.95, 1.15)]
        for mat, d, way in ((SHINGLE, 0.0, k), (DARK, 0.12, -k)):
            q = [(x_, y, z - d) for x_, y, z in top]
            f.m.poly(q[::-way], mat)
        edge = [w.at(c, 44.83, 1.15), w.at(far, 44.06, 1.15), w.at(far, 44.18, 1.15),
                w.at(c, 44.95, 1.15)]  # fmt: skip
        f.m.poly(edge[::k], DARK)
    w.sheet(Polygon([(c - 1.15, 44.2), (c + 1.15, 44.2), (c, 44.84)]), "trim", 1.0)
    head, s0, s1 = STAIR
    count, foot = 9, head - 0.28 * 8
    low = ground(*f.at(foot - 0.2, 4.3))
    f.solid(head, e, s0, s1, LOW, UP, TREAD)
    for k in range(1, count):
        x = head - 0.28 * k
        f.solid(x, x + 0.28, s0, s1, LOW, UP - k * (UP - low) / count, TREAD)
    for y, side_ in ((s0, -1), (s1, 1)):
        a, b = sorted((y, y + 0.2 * side_))
        line = [(foot, low + 0.25), (head, UP + 0.12), (e, UP + 0.12)]
        for (x0, z0), (x1, z1) in zip(line, line[1:], strict=False):
            f.face([(x0, a, z0), (x1, a, z1), (x1, b, z1), (x0, b, z0)], BRICK)
            for q, way in ((a, -1), (b, 1)):
                f.face([(x0, q, LOW), (x1, q, LOW), (x1, q, z1), (x0, q, z0)], BRICK, (0, way, 0))
        f.face([(foot, a, LOW), (foot, b, LOW), (foot, b, low + 0.25), (foot, a, low + 0.25)],
               BRICK, (-1, 0, 0))  # fmt: skip
        rail(f, (foot, y, low + 0.15), (head, y, UP), 0.75)
        rail(f, (head, y, UP), (e - 0.1, y, UP), 0.7)


def lawn(f, z):
    """Grass at the foot of the chapel, where the survey's lawn ends short of the wall."""
    grass = ("grass", "city_lawn", "#4b5d2c")
    for ring in (flat(-0.6, 4.0, 7.6, 10.4), flat(0.4, 14.4, -1.4, 0.7)):
        for t in cdt(f.ring(ring).segmentize(3.0)):
            f.m.poly([(x, y, z(x, y) - 0.01) for x, y in t], grass)


def garden_(f, p):
    """Beds behind a chain, the hedge along the aisle, the corner sign, the banner."""
    m, z = f.m, p.z
    cone = ("grass", "SW_foliage_hedge_bf", "#2f4a2a")
    red = ("plaster", "trim_6e4038", "#6e4038")
    lawn(f, z)
    beds = ((2.3, 6.7), (11.3, 16.2))
    for a, b in beds:
        garden.bed(m, [f.at(*q) for q in flat(a, b, FRONT + 0.05, 39.0)], z)
        fence(f, z, [(a, FRONT + 0.4), (a, 39.0), (b, 39.0), (b, 38.6 if b < 9 else FRONT + 0.4)])
    for e, n, r, high, mat in ((13.0, 37.5, 0.95, 1.7, red), (5.2, 37.3, 0.85, 1.5, garden.BODY),
                               (-0.8, 24.3, 1.0, 2.2, garden.BODY),
                               (-0.6, 17.7, 1.0, 2.1, garden.BODY)):  # fmt: skip
        c = f.at(e, n)
        garden.bush(m, c, z(*c), r, high, mat)
    for a, b in ((33.6, 25.4), (23.2, 18.8)):
        garden.hedge(m, f.at(-0.75, a), f.at(-0.75, b), z, 1.1, 1.05)
    if getattr(p, "props", None):
        for e in (11.8, 14.6, 15.6, 3.0):
            p.props.put("shrub_low", *f.at(e, 36.9), e, 0.3, always=True)
    bloom = [("plaster", "trim_b3202c", "#b3202c")]
    spots = [f.at(e, 38.5 + 0.2 * (k % 2)) for k, e in enumerate((11.8, 12.2, 14.2, 14.6, 15, 3.4))]
    garden.flowers(m, spots, z, bloom, 0.16)
    for e, n, r, high in ((0.45, 2.2, 0.55, 2.4), (0.45, 6.4, 0.55, 2.4), (-2.2, 34.4, 0.5, 4.6),
                          (-1.0, 35.2, 0.5, 4.6)):  # fmt: skip
        c = f.at(e, n)
        garden.cypress(m, c, z(*c), r, high, cone, 9, 9)
    # the corner sign: a block of brick with a sloped cap, a framed board, a banner on its left
    c = f.at(-2.3, 36.7)
    u, g = (math.cos(0.75), math.sin(0.75)), z(*c)
    u = (-u[0], -u[1])  # as one reads it from the crossing
    end = lambda k, t=0.0: (c[0] + u[0] * k, c[1] + u[1] * k)  # noqa: E731
    w = Face(m, end(-1.05), end(1.05), MATS)
    w.slab(0, 2.1, g - 0.3, g + 1.25, 0.22, "brick", -0.22)
    w.m.poly([w.at(0, g + 1.25, 0.27), w.at(2.1, g + 1.25, 0.27), w.at(2.1, g + 1.5, -0.1),
              w.at(0, g + 1.5, -0.1)], BRICK)  # fmt: skip
    w.m.poly([w.at(2.1, g + 1.25, -0.27), w.at(0, g + 1.25, -0.27), w.at(0, g + 1.5, -0.1),
              w.at(2.1, g + 1.5, -0.1)], BRICK)  # fmt: skip
    for s, k in ((0.0, 1), (2.1, -1)):
        tri = [w.at(s, g + 1.25, -0.27), w.at(s, g + 1.25, 0.27), w.at(s, g + 1.5, -0.1)]
        m.poly(tri[::k], BRICK)
    w.slab(0.85, 1.95, g + 0.3, g + 1.12, 0.27, "trim", 0.22)
    w.flat(0.92, 1.88, g + 0.37, g + 1.05, "paper", 0.275)
    with m.inferred():
        write(w, "St. John's", 0.13, 1.4, g + 0.78, "trim", 0.28, 0.8)
        for k in range(3):
            w.flat(1.1, 1.7, g + 0.46 + 0.09 * k, g + 0.49 + 0.09 * k, "trim", 0.28)
    w.slab(0.12, 0.72, g + 0.2, g + 1.18, 0.24, "paper", 0.22)
    w.flat(0.18, 0.66, g + 0.55, g + 1.1, "sky", 0.245)
    w.flat(0.18, 0.66, g + 0.55, g + 0.72, "leaf", 0.25)
    # the banner of the anniversary, for some time in the bed right of the stair
    a, b = f.at(6.3, 38.5), f.at(3.9, 38.5)
    g = z(*a)
    for q in (a, b):
        m.box(q, f.E, (0.025, 0.025), g - 0.2, g + 1.5, IRON)
    w = Face(m, a, b, MATS)
    w.slab(0.03, w.len - 0.03, g + 0.4, g + 1.45, 0.02, "paper", 0.0)
    w.flat(0.03, w.len - 0.03, g + 0.4, g + 0.56, "deep", 0.025)
    w.flat(w.len, 0, g + 0.4, g + 1.45, "paper")
    w.flat(0.23, 0.29, g + 0.72, g + 1.32, "ruby", 0.025)
    w.flat(0.1, 0.42, g + 1.07, g + 1.13, "ruby", 0.025)
    for text, size, h, ink in (("St. John's Lutheran Church", 0.115, 1.25, "deep"),
                               ("130th Anniversary", 0.15, 1.0, "ruby")):  # fmt: skip
        write(w, text, size, 1.4, g + h, ink, 0.025, 0.72)
    for h, half, ink in ((0.86, 0.85, "deep"), (0.7, 0.65, "ruby")):  # two lines too small to read
        w.flat(1.4 - half, 1.4 + half, g + h, g + h + 0.045, ink, 0.025)


def fence(f, z, line):
    """Low black posts with a hanging chain on a kerb of wood."""
    for a, b in zip(line, line[1:], strict=False):
        n = max(1, round(math.dist(a, b) / 1.5))
        spots = [tuple(a[i] + (b[i] - a[i]) * k / n for i in (0, 1)) for k in range(n + 1)]
        g = [z(*f.at(*q)) for q in spots]
        beam(f, (*a, g[0] + 0.14), (*b, g[-1] + 0.14), 0.05, 0.2, OAK)
        for k, q in enumerate(spots):
            f.solid(q[0] - 0.03, q[0] + 0.03, q[1] - 0.03, q[1] + 0.03, g[k] - 0.1, g[k] + 0.55,
                    IRON)  # fmt: skip
            if k:
                p = spots[k - 1]
                mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (g[k] + g[k - 1]) / 2 + 0.34)
                beam(f, (*p, g[k - 1] + 0.5), mid, 0.012, 0.024, IRON)
                beam(f, mid, (*q, g[k] + 0.5), 0.012, 0.024, IRON)


def trees(p):
    """One full street tree left of the stair, a small dark red one by the next house."""
    kinds, out = p.d["kinds"], []
    for t in p.d["trees"]:
        if math.dist(t[:2], (189.6, -132.5)) < 1:
            t = [191.5, -132.9, 12.5, 4.4, kinds.index("RedMaple")]
        out.append(t)
    small = kinds.index("Cherry" if "Cherry" in kinds else "RedMaple")
    p.d["trees"] = [*out, [195.0, -136.8, 5.2, 1.9, small]]


def build(m, p):
    f = frame(m)
    nave(f)
    for row in AISLES:
        aisle(f, *row)
    porch(f, p.z)
    ramp(f, p.z)
    rooms(f)
    chapel(f, p.z)
    garden_(f, p)
    trees(p)
    with m.inferred():  # the hydrant stands before the next house, no pole before the church
        kerbside.keep_off(p, (186.7, -132.0, 2.5))
        kerbside.put(p, "hydrant", (196.0, -133.0))
