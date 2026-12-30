"""The post office of 1936 in Glen Ridge: the frieze with its letters, the arched doorway, the
cupola, the ramp and the paving before the door, measured on a photograph (Glen_Ridge_PO_jeh.JPG on
Wikimedia Commons). The cornice and the frieze cross the gables too (the National Register). The
house itself is the one of its look (looks/-4_2.json). The slate, the flat dark roof behind, the
tall chimney at the back corner and the north-east side are as seen in the street in December
2026, the open shelter behind it from the air. UNVERIFIED: the windows of the south-west side and
the rear."""

import json
import math
from pathlib import Path

import houses
import letters
import looks
import sides
import towngreen
from facade import Wall
from forms import ring, turned
from shapely.geometry import Polygon

ID = "s-594_351"
WHITE = looks.paint("#f3f2ed")
COPPER = ("metal", "trim_6f8f82", "#6f8f82")
GREEN = looks.paint("#34453e")
LOUVRE = looks.paint("#5b7a74")
SLAT = looks.paint("#38504b")
ARCH = looks.material("brick", "#8a5444")
PIPE = looks.paint("#33302e", "metal")
POLE = (-599.4, 368.7)  # the flagpole on the lawn, from the 2020 aerial
INK = looks.paint("#2c2d2e", "metal")
LAMP = ("glass", "window_lamp", "#d9d3bd")
UNSEEN = ("right", "back")
TAR = looks.paint("#4b4a48")
BLACK = looks.paint("#1d1e20", "metal")
OPENINGS = ("trim", "window", "door", "garage")
RAMP = (4.5, 6.0, 7.2)  # its first leg, from and to along the front; how far before the wall
WORDS = (("UNITED", -2.32), ("STATES", -0.61), ("POST", 0.87), ("OFFICE", 2.32))
PLAN = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
ROW = next(b for b in PLAN if b["id"] == ID)


def area(x0, x1, y0, y1):
    (x, y), (ux, uy) = ROW["at"], ROW["turn"]
    return Polygon(
        [(x + ux * s - uy * t, y + uy * s + ux * t)
         for s, t in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    )  # fmt: skip


def plaza():
    """The pale paving from the sidewalk to the steps, and the sidewalk at the foot of the ramp."""
    return area(-9.0, 0.3, 7.3, 14.3).union(area(-9.0, -6.7, 14.2, 21.5))


def green():
    """The lawn on both sides of it, where the plan has asphalt."""
    return area(-9.0, 0.3, 0.0, 21.5).difference(plaza())


def lights(w, a, b, c, d, cols, rows, out, wide=0.03):
    """The bars of a window from a to b and from c to d."""
    for k in range(1, cols):
        s = a + (b - a) * k / cols
        w.flat(s - wide / 2, s + wide / 2, c, d, "trim", out)
    for k in range(1, rows):
        z = c + (d - c) * k / rows
        half = wide if 2 * k == rows else wide / 2
        w.flat(a, b, z - half, z + half, "trim", out)


def windows(h, w):
    """The wide white frames flush with the brick, the small panes, a stone lintel and sill."""
    (lo, hi), first = h.extent["w"], h.line(h.parts[0], "w")[0]
    for at, kind, more in h.look["windows"]["front"]["1"]:
        if kind != "tall":
            continue
        s, c = lo + (hi - lo) * at - first, h.low + h.base + more["sill"]
        a, b, d, k = s - more["w"] / 2, s + more["w"] / 2, c + more["h"], 0.13
        for r in (
            (a - k, a + 0.02, c - k, d + k),
            (b - 0.02, b + k, c - k, d + k),
            (a, b, d - 0.02, d + k),
            (a, b, c - k, c + 0.02),
        ):  # white back to the glass, over the brick of the opening
            w.slab(*r, 0.05, "trim", back=-0.165)
        lights(w, a, b, c, d, 4, 6, -0.12)
        w.slab(a - 0.28, b + 0.28, d + k, d + k + 0.2, 0.06, "sill")
        w.slab(a - 0.18, b + 0.18, c - k - 0.12, c - k, 0.09, "sill")


# one half of the eagle (its body, its wing in three pieces), the other half is its mirror
EAGLE = [
    [(0, 0.07), (0.11, 0.07), (0.17, 0.3), (0.1, 0.5), (0, 0.52)],
    [(0.1, 0.24), (0.25, 0.2), (0.31, 0.62), (0.1, 0.48)],
    [(0.25, 0.2), (0.41, 0.15), (0.48, 0.6), (0.31, 0.62)],
    [(0.41, 0.15), (0.53, 0.11), (0.59, 0.46), (0.48, 0.6)],
    [(0, 0), (0.62, 0), (0.62, 0.05), (0, 0.05)],
]
HEAD = [
    [(-0.06, 0.5), (0.06, 0.5), (0.08, 0.64), (0.02, 0.7), (-0.06, 0.69), (-0.09, 0.62)],
    [(-0.17, 0.59), (-0.08, 0.6), (-0.06, 0.68)],
]


def doorway(h, w):
    """White pilasters, narrow panes beside the door, a fan over it, an entablature with the name of
    the town and a wide half round with the eagle."""
    z, s = h.low + h.base, w.len * 0.52
    door, tall = 0.52, 2.1
    for a, b in ((s - 1.38, s - door), (s + door, s + 1.38)):
        w.flat(a, b, z, z + 2.8, "trim", 0.05)
    w.flat(s - door, s + door, z + tall, z + 2.8, "trim", 0.05)
    for a in (s - door, s + door - 0.015):  # the sides of the opening
        w.slab(a, a + 0.015, z, z + tall, 0.05, "trim", back=-0.16)
    lights(w, s - door + 0.13, s + door - 0.13, z + 1.05, z + tall - 0.13, 3, 3, -0.11, 0.035)
    for a in (s - 0.85, s + 0.62):
        w.flat(a, a + 0.23, z + 1.05, z + tall - 0.1, "glass", 0.065)
        lights(w, a, a + 0.23, z + 1.05, z + tall - 0.1, 1, 4, 0.08)
    for k in (-1, 1):
        c = s + k * 1.12
        w.slab(c - 0.21, c + 0.21, z, z + 0.25, 0.24, "trim")
        w.slab(c - 0.17, c + 0.17, z + 0.25, z + 2.66, 0.18, "trim")
        w.slab(c - 0.21, c + 0.21, z + 2.66, z + 2.78, 0.24, "trim")
    a, b, c, d = s - 0.76, s + 0.76, z + 2.24, z + 2.68
    w.flat(a, b, c, d, "glass", 0.065)
    for k in range(1, 8):  # the rays of the fan, as far as the edge of its pane
        t, e = math.pi * k / 8, 0.016
        x, y = math.cos(t), math.sin(t)
        r = min(0.76 / max(abs(x), 1e-6), 0.44 / y)
        q = [
            (s + y * e, c - x * e),
            (s + r * x + y * e, c + r * y - x * e),
            (s + r * x - y * e, c + r * y + x * e),
            (s - y * e, c + x * e),
        ]
        w.m.poly([w.at(*p, 0.085) for p in q], WHITE)
    for r in (0.2, 0.4):
        sides.ring(w, s, c, r, 0.03, "trim", out=0.09)
    w.slab(s - 1.4, s + 1.4, z + 2.78, z + 3.1, 0.22, "trim")
    letters.write(w, "GLEN RIDGE, NEW JERSEY", 0.11, s, z + 2.89, "ink", 0.235)
    w.slab(s - 1.5, s + 1.5, z + 3.1, z + 3.2, 0.34, "trim")
    foot, n = z + 3.2, 16
    turn = [math.pi * k / n for k in range(n + 1)]
    oval = lambda k, q: (s + 1.36 * k * math.cos(q), foot + 0.86 * k * math.sin(q))  # noqa: E731
    w.m.poly([w.at(*oval(1, q), 0.03) for q in turn], WHITE)
    for p, q in zip(turn, turn[1:], strict=False):  # its brick arch
        w.m.poly(
            [w.at(*r, 0.035) for r in (oval(1, p), oval(1.13, p), oval(1.13, q), oval(1, q))], ARCH
        )
    for piece in EAGLE:
        w.m.poly([w.at(s + x, foot + 0.03 + y, 0.07) for x, y in piece], GREEN)
        w.m.poly([w.at(s - x, foot + 0.03 + y, 0.07) for x, y in piece[::-1]], GREEN)
    for piece in HEAD:
        w.m.poly([w.at(s + x, foot + 0.03 + y, 0.075) for x, y in piece], GREEN)
    for t in (s - 1.95, s + 1.95):  # lanterns
        lantern(w, t, z + 2.12)


def lantern(w, s, z):
    """A black carriage lantern: glass that widens to a peaked top, on a bracket from the wall."""
    c, iron, turn = w.at(s, 0, 0.2)[:2], w.mats["iron"], math.atan2(w.u[1], w.u[0]) + math.pi / 4
    turned(w.m, c, [(0.0, z - 0.2), (0.035, z - 0.12), (0.05, z - 0.03), (0.1, z)], iron, 4, turn)
    turned(w.m, c, [(0.09, z), (0.155, z + 0.34)], LAMP, 4, turn)
    cap = [(0.2, 0.34), (0.1, 0.46), (0.045, 0.5), (0.04, 0.56), (0, 0.6)]
    turned(w.m, c, [(r, z + up) for r, up in cap], iron, 4, turn)
    for k in range(4):  # the bars at its corners
        q = turn + math.pi / 2 * k
        a, b = ((c[0] + r * math.cos(q), c[1] + r * math.sin(q), h) for r, h in
                ((0.094, z), (0.16, z + 0.34)))  # fmt: skip
        e = (-math.sin(q) * 0.012, math.cos(q) * 0.012)
        bar = [(a[0] - e[0], a[1] - e[1], a[2]), (a[0] + e[0], a[1] + e[1], a[2]),
               (b[0] + e[0], b[1] + e[1], b[2]), (b[0] - e[0], b[1] - e[1], b[2])]  # fmt: skip
        w.m.poly(bar, iron)
        w.m.poly(bar[::-1], iron)
    w.slab(s - 0.02, s + 0.02, z - 0.16, z - 0.12, 0.2, "iron")
    w.slab(s - 0.05, s + 0.05, z - 0.3, z + 0.02, 0.03, "iron")


def pipes(h, w):
    """The two black downpipes."""
    for at in (0.284, 0.752):
        s = w.len * at
        w.slab(s - 0.06, s + 0.06, h.low - 0.2, h.low + h.parts[0].low - 0.15, 0.14, "pipe")


def rail(w, a, b):
    """A black rail with its bars from a to b, (s, out, z) at its foot."""
    for up, thick in ((0.1, 0.03), (0.72, 0.03), (0.88, 0.05)):
        line = [w.at(a[0], a[2] + up, a[1]), w.at(b[0], b[2] + up, b[1]),
                w.at(b[0], b[2] + up + thick, b[1]),
                w.at(a[0], a[2] + up + thick, a[1])]  # fmt: skip
        w.m.poly(line, PIPE)
        w.m.poly(line[::-1], PIPE)
    long = math.dist(a, b)
    n = max(1, round(long / 0.15))
    posts = {round(n * k / max(1, round(long / 1.6))) for k in range(max(1, round(long / 1.6)) + 1)}
    for k in range(n + 1):
        s, out, z = (p + (q - p) * k / n for p, q in zip(a, b, strict=True))
        thick = 0.03 if k in posts else 0.009
        high = 0.98 if k in posts else 0.9
        w.m.box(w.at(s, 0, out)[:2], w.u, (thick, thick), z - 0.05, z + high, PIPE)


def ramp(h, w, p):
    """The ramp: from the sidewalk straight to the building between two black rails, a turn at the
    wall between the window and the downpipe, and along the wall to the landing at the door."""
    a, b, far = RAMP
    near, turn, end = 0.25, 1.75, w.len * 0.52 - 1.6
    foot = p.z(*w.at((a + b) / 2, 0, far)[:2]) + 0.03
    top = h.low + h.base - 0.02
    mid = foot + (top - foot) * (far - turn) / (far - turn + end - b)
    at, floor = w.at, h.mats["floor"]

    def slope(q):
        """A piece of the path, (s, out, z) anticlockwise from above, with its sides."""
        h.m.poly([at(s, z, o) for s, o, z in q], floor)
        for (s, o, z), (t, r, y) in zip(q, [*q[1:], q[0]], strict=True):
            h.m.poly([at(s, foot - 0.5, o), at(t, foot - 0.5, r), at(t, y, r), at(s, z, o)], floor)

    slope([(a, far, foot), (b, far, foot), (b, turn, mid), (a, turn, mid)])
    slope([(a, turn, mid), (b, turn, mid), (b, near, mid), (a, near, mid)])
    slope([(b, turn, mid), (end, turn, top), (end, near, top), (b, near, mid)])
    rail(w, (a + 0.05, far - 0.1, foot), (a + 0.05, near, mid))
    rail(w, (b - 0.05, far - 0.1, foot), (b - 0.05, turn, mid))
    rail(w, (b - 0.05, turn - 0.05, mid), (end, turn - 0.05, top))
    rail(w, (a + 0.05, near, mid), (b, near, mid))


def steps(h, w, p):
    """The steps as wide as the landing, a black rail at each end and the low stone block to the
    right of them."""
    c, half, out, z = w.len * 0.52, 1.6, 1.3, h.low + h.base
    drop = z - p.z(*w.at(c, 0, out + 0.9)[:2])
    n = max(1, math.ceil(drop / 0.17) - 1)
    for k in range(n):
        o = out + 0.3 * k + 0.15
        top = z - drop * (k + 1) / (n + 1) + 0.006
        w.m.box(w.at(c, 0, o)[:2], w.u, (half, 0.15), z - drop - 0.2, top, h.mats["floor"])
    for s in (c - half + 0.06, c + half - 0.06):
        if s > c:  # the other end of the landing opens to the ramp
            rail(w, (s, 0.45, z), (s, out, z))
        rail(w, (s, out, z), (s, out + 0.3 * n, z - drop))
    w.slab(
        c + half + 0.05, c + half + 1.0, z - drop - 0.3, z - drop + 0.42, 1.55, "base", back=0.55
    )


def vane(m, c, along, z):
    """The weathervane: a ball and over it a long thin arrow."""
    turn = [math.pi * k / 6 for k in range(7)]
    ball = [(0.09 * math.sin(t), z - 0.09 * math.cos(t)) for t in turn]
    turned(m, c, ball, COPPER, 10)
    m.box(c, along, (0.5, 0.009), z + 0.5, z + 0.518, COPPER, bottom=True)
    y = z + 0.509
    head = [(0.44, y - 0.07), (0.66, y), (0.44, y + 0.07)]
    tail = [(-0.62, y - 0.08), (-0.4, y - 0.02), (-0.4, y + 0.02), (-0.62, y + 0.08), (-0.55, y)]
    for piece in (head, tail):
        pts = [(c[0] + along[0] * s, c[1] + along[1] * s, q) for s, q in piece]
        m.poly(pts, COPPER)
        m.poly(pts[::-1], COPPER)


def pediment(h, s):
    """The box cornice with its dentils and the frieze across the foot of a gable."""
    p = h.parts[0]
    a, b = p.side(s)
    w, z = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), h.low + p.low
    front = 0.35  # the eaves of the front
    lo, hi = (-front, w.len) if s == "s" else (0.0, w.len + front)
    w.slab(lo, hi, z - 0.2, z, 0.35, "trim")
    w.slab(max(lo, -0.07), min(hi, w.len + 0.07), z - 0.95, z - 0.2, 0.07, "trim")
    n = round(w.len / 0.32)
    for k in range(n):
        t = w.len * (k + 0.5) / n
        w.slab(t - 0.07, t + 0.07, z - 0.32, z - 0.2, 0.12, "trim")


def lunettes(h):
    """A white half round with louvres in each gable."""
    p = h.parts[0]
    for s in "sn":
        a, b = p.side(s)
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"louvre": looks.paint("#d9d8d2")})
        c, z, r = w.len / 2, h.low + p.low + 0.32, 0.55
        turn = [math.pi * k / 12 for k in range(13)]
        w.m.poly([w.at(c + r * math.cos(q), z + r * math.sin(q), 0.02) for q in turn],
                 w.mats["louvre"])  # fmt: skip
        sides.ring(w, c, z, r, 0.1, "trim", n=12, out=0.05)
        w.slab(c - r - 0.12, c + r + 0.12, z - 0.09, z, 0.09, "trim")
        for k in range(1, 5):
            y = 0.1 * k
            x = math.sqrt(r * r - y * y)
            w.flat(c - x, c + x, z + y - 0.012, z + y + 0.012, "frame", 0.035)


def behind(h):
    """The chimney from the ground at the back corner, the flat roof's pale edge, the shelter."""
    m, q = h.m, h.parts[1]
    c = h.xy(q.x1 - 0.8, q.y1 + 0.35)
    m.box(c, h.u, (0.75, 0.4), h.ground(*c) - 0.3, h.low + 10.0, h.mats["wall"])
    m.box(c, h.u, (0.82, 0.47), h.low + 9.55, h.low + 9.75, h.mats["wall"], bottom=True)
    m.box(c, h.u, (0.55, 0.22), h.low + 10.0, h.low + 10.03, BLACK)
    z = h.low + q.low
    m.prism([h.xy(*k) for k in ((q.x0 + 0.3, q.y0 + 0.3), (q.x1 - 0.3, q.y0 + 0.3),
                                (q.x1 - 0.3, q.y1 - 0.3), (q.x0 + 0.3, q.y1 - 0.3))],
            z - 0.1, z + 0.05, TAR)  # fmt: skip
    x0, x1, y0, y1 = q.x1, q.x1 + 7.0, 6.0, 15.0
    ring = [h.xy(*k) for k in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    z = h.low + 3.55
    m.prism(ring, z, z + 0.32, WHITE, bottom=True)
    m.prism([h.xy(*k) for k in ((x0, y0 + 0.12), (x1 - 0.12, y0 + 0.12), (x1 - 0.12, y1 - 0.12),
                                (x0, y1 - 0.12))], z + 0.3, z + 0.34, TAR)  # fmt: skip
    for x in (x0 + 0.3, x1 - 0.3):
        for y in (y0 + 0.3, (y0 + y1) / 2, y1 - 0.3):
            k = h.xy(x, y)
            m.box(k, h.u, (0.07, 0.07), h.ground(*k) - 0.2, z, WHITE)


def black_flag(m, p):
    """The second flag on the pole, black, under the first; the round foot of the pole."""
    (x, y), z = POLE, p.z(*POLE)
    way, long, tall, top = (0.82, 0.57), 1.5, 0.85, z + 8.2
    for k in range(6):
        quad = []
        for s, h in ((long * k / 6, tall), (long * (k + 1) / 6, tall), (long * (k + 1) / 6, 0),
                     (long * k / 6, 0)):  # fmt: skip
            v, t = 0.1 * math.sin(s * 3.2) * min(1.0, s), s + 0.1
            quad.append((x + way[0] * t - way[1] * v, y + way[1] * t + way[0] * v,
                         top - h - 0.12 * s))  # fmt: skip
        m.poly(quad, BLACK)
        m.poly(quad[::-1], BLACK)


def cupola(h):
    m, low = h.m, h.low
    p = h.parts[0]
    c, top = h.xy((p.x0 + p.x1) / 2, p.y0 + (p.y1 - p.y0) * 0.5), low + p.top()
    turn = math.atan2(h.u[1], h.u[0]) + math.pi / 4
    k = math.sqrt(2)
    turned(
        m,
        c,
        [
            (0.85 * k, top - 0.6),
            (0.85 * k, top + 0.55),
            (0.72 * k, top + 0.6),
            (0.72 * k, top + 2.35),
            (0.86 * k, top + 2.45),
            (0.86 * k, top + 2.6),
        ],
        WHITE,
        4,
        turn,
    )
    turned(
        m,
        c,
        [
            (0.88 * k, top + 2.6),
            (0.4 * k, top + 2.95),
            (0.16 * k, top + 3.35),
            (0.03, top + 3.7),
            (0.018, top + 4.85),
            (0, top + 4.9),
        ],
        COPPER,
        4,
        turn,
    )
    t = math.atan2(h.v[1], h.v[0]) + 0.5  # not square to the roof, as the wind has it
    vane(m, c, (math.cos(t), math.sin(t)), top + 3.78)
    pts = ring(c, 0.72 * k, 4, turn)
    for i in range(4):
        w = Wall(m, pts[i], pts[(i + 1) % 4], h.mats | {"glass": LOUVRE, "slat": SLAT})
        s, z = w.len / 2, top + 0.85
        sides.flat_window(w, s, z, 0.55, 1.25, h.look, "arch", panes=False)
        for k in range(1, 13):  # the louvres
            y = 0.095 * k
            half = 0.27 if y < 0.97 else math.sqrt(max(0.0, 0.27**2 - (y - 0.97) ** 2))
            w.flat(s - half, s + half, z + y - 0.016, z + y + 0.016, "slat", 0.032)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    rows = b["says"]["windows"]  # the kit's bars are left out: windows() draws broader ones
    bare = [[at, kind, more | {"panes": [1, 1, 1, 1]}] for at, kind, more in rows["front"]["1"]]
    b = b | {"says": b["says"] | {"windows": rows | {"front": {"1": bare}}}}
    h = houses.House(m, b, looks.home_mats(b, known), p.z)
    wall = h.wall

    def side(part, s, *more):  # which openings no source shows
        some = h.name_of(s) in UNSEEN
        with m.inferred(lambda mat: some and mat[1].startswith(OPENINGS)):
            wall(part, s, *more)

    h.wall = side
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(2)
    front = h.parts[0].side("w")
    w = Wall(m, h.xy(*front[0]), h.xy(*front[1]), h.mats | {"ink": INK, "pipe": PIPE})
    z = h.low + h.parts[0].low
    w.slab(-0.05, w.len + 0.05, z - 0.95, z - 0.2, 0.07, "trim")
    for word, at in WORDS:  # small, thin and wide apart
        for k, letter in enumerate(word):
            s = w.len * 0.52 + at + 0.205 * (k - (len(word) - 1) / 2)
            letters.write(
                w, letter, 0.17, s, z - 0.68, "ink", 0.09, bold=False, face="DejaVu Serif"
            )
    pediment(h, "s")
    pediment(h, "n")
    windows(h, w)
    doorway(h, w)
    pipes(h, w)
    ramp(h, w, p)
    steps(h, w, p)
    towngreen.flagpole(m, p, POLE, 9.6, 0.5)
    black_flag(m, p)
    lunettes(h)
    with m.inferred():
        behind(h)
    cupola(h)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
