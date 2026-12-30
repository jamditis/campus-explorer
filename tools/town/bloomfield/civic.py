"""Municipal Plaza: the town hall with its clock tower (1940), the post office (1934) and the fire
headquarters.

Town hall: a postcard of the 1930s or 1940s (commons.wikimedia.org: Municipal building, Bloomfield,
N. J. (8425254400).jpg) for the front, a photograph of 17 March 2010 (Bloomfield townhall rodunda
jeh.jpg) for the tower. Post office: Bloomfield PO jeh.jpg. Fire headquarters: Bloomfield Fire HQ
south jeh.jpg and west jeh.jpg. Fronts are set straight by their length in the plan; heights are
from the 2023 scan. UNVERIFIED: the sides and backs that no picture shows, and the walls of the
round hall beside the town hall.
"""

import math
from functools import partial

import garden
import letters
from forms import column, turned
from looks import material
from openings import Face, arch, bar, circle, pane, ring_of
from shapely import affinity
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

POST_LOW = 36.91
HALL, POST, FIRE = "1202455691", "786603408", "1202455763"
IDS = {HALL, POST, FIRE}
BRICK = material("brick", "#935647")
TAN = material("brick", "#80584b")  # the fire headquarters
DARKER = material("brick", "#874536")
STONE = ("", "stone_c9c2b2", "#c9c2b2")
WHITE = ("", "trim_efece2", "#efece2")
STEP = ("concrete", "trim_b5afa2", "#b5afa2")
BRONZE = ("metal", "trim_3f3227", "#3f3227")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
GLASS = ("glass", "window", "#2b3640")
SLATE = ("shingle", "roof_787a79", "#787a79")
FLAT = ("roof", "roof_4a4c4d", "#4a4c4d")
PALE = ("roof", "roof_a39f94", "#a39f94")
BELL = ("metal", "trim_8a8272", "#8a8272")
GILT = ("metal", "trim_c79a3a", "#c79a3a")
RED = ("wood", "door_6d1f22", "#6d1f22")
PAVED = ("concrete", "sidewalk", "#aaa59a")  # the light concrete of the town hall's plaza
APRON = ("concrete", "sidewalk", "#a5a39c")
BRICKWAY = material("brick", "#a3776a")
YELLOW = ("concrete", "trim_c99a2e", "#c99a2e")
BLUE = ("metal", "trim_24508f", "#24508f")
CUT = ("", "stone_a59d8c", "#a59d8c")  # letters cut into stone, in their own shadow
FLAG = {k: ("", "trim_" + c, "#" + c) for k, c in
        (("red", "b22234"), ("white", "f4f4f1"), ("blue", "3c3b6e"))}  # fmt: skip
MATS = {"cut": CUT, "wall": BRICK, "band": DARKER, "trim": STONE, "white": WHITE, "frame": WHITE,
        "glass": GLASS, "bronze": BRONZE, "black": IRON, "red": RED, "step": STEP}  # fmt: skip

FIRE_MATS = {**MATS, "wall": TAN}


class Site:
    """A building's own frame: `s` metres along its front from the left end as the visitor sees it
    (`a` to `b`), `d` metres behind that front, heights over its ground."""

    def __init__(self, m, a, b, low):
        self.m, self.low = m, low
        self.o, self.len = a, math.dist(a, b)
        self.u = ((b[0] - a[0]) / self.len, (b[1] - a[1]) / self.len)
        self.v = (-self.u[1], self.u[0])  # inward

    def at(self, s, d):
        return (self.o[0] + self.u[0] * s + self.v[0] * d,
                self.o[1] + self.u[1] * s + self.v[1] * d)  # fmt: skip

    def z(self, h):
        return self.low + h

    def rect(self, s0, s1, d0, d1):
        return [self.at(s0, d0), self.at(s1, d0), self.at(s1, d1), self.at(s0, d1)]

    def face(self, a, b, mats=MATS):
        return Face(self.m, self.at(*a), self.at(*b), mats)

    def block(self, s0, s1, d0, d1, h0, h1, mat, under=False):
        self.m.prism(self.rect(s0, s1, d0, d1), self.z(h0), self.z(h1), mat, under)

    def lid(self, s0, s1, d0, d1, h, mat):
        self.m.poly([(*p, self.z(h)) for p in self.rect(s0, s1, d0, d1)], mat)


def hall_site(m):
    return Site(m, (172.24, -532.89), (135.9, -547.56), 36.97)


def post_site(m):
    return Site(m, (91.72, -527.46), (131.55, -511.83), POST_LOW)


def fire_site(m):
    return Site(m, (250.57, -524.12), (275.11, -537.45), 37.55)


ROUND = [
    (181.57, -535.0),
    (182.21, -536.57),
    (180.0, -541.8),
    (185.7, -544.01),
    (187.34, -548.85),
    (193.47, -551.65),
    (196.72, -560.92),
    (223.79, -550.0),
    (222.82, -547.63),
    (229.83, -544.8),
    (225.2, -533.39),
    (220.63, -535.24),
    (215.04, -521.49),
    (201.49, -515.53),
    (187.76, -521.16),
]
REAR = [(148.05, -567.17), (154.78, -583.73), (155.74, -583.33), (159.36, -592.24),
        (177.15, -585.06), (171.58, -571.38), (157.73, -576.98), (152.94, -565.2)]  # fmt: skip


def footprint():
    h, p, f = hall_site(None), post_site(None), fire_site(None)
    hall = [h.rect(0, h.len, 0, 22.8), h.rect(8.6, 30.6, -3.6, 0), ROUND, REAR, link(h)]
    post = [[(85.56, -489.04), (88.47, -496.4), (80.73, -499.44), (81.52, -501.42),
             (78.96, -502.42), (88.04, -525.41), (90.53, -524.43), (91.72, -527.46),
             (131.55, -511.83), (130.67, -509.62), (132.78, -508.79), (122.54, -482.88),
             (112.51, -486.81), (109.66, -479.59)], p.rect(12.0, 27.4, -3.2, 0)]  # fmt: skip
    fire = [[(260.31, -506.31), (250.57, -524.12), (275.11, -537.45), (278.73, -530.83),
             (282.27, -532.75), (284.72, -528.28), (281.18, -526.36), (284.86, -519.64)],
            f.rect(12.1, 18.1, -0.5, 0)]  # fmt: skip
    return unary_union([Polygon(r).buffer(0) for r in [*hall, *post, *fire]]).buffer(0.02)


def link(h):
    return h.rect(-9.8, 0, 5.4, 12.6)


def sash(w, s, half, foot, head, panes=(3, 4), mat="white", depth=0.18, stone="trim", key=True):
    """A window of small panes with a stone sill and a flat stone head."""
    h = pane(s, half, foot, head)
    nx, nz = panes
    lines = [[(s - half + 2 * half * k / nx, foot), (s - half + 2 * half * k / nx, head)]
             for k in range(1, nx)]  # fmt: skip
    lines += [[(s - half, foot + (head - foot) * k / nz), (s + half, foot + (head - foot) * k / nz)]
              for k in range(1, nz)]  # fmt: skip
    w.bars(h, lines, 0.035, mat, depth, 0.06)
    mid = (foot + head) / 2
    w.flat(s - half, s + half, mid - 0.03, mid + 0.03, mat, -depth + 0.06)
    w.slab(s - half - 0.1, s + half + 0.1, foot - 0.14, foot, 0.07, stone)
    if key:
        w.slab(s - half - 0.12, s + half + 0.12, head, head + 0.24, 0.03, stone)
        w.slab(s - 0.13, s + 0.13, head, head + 0.36, 0.06, stone)
    return h


def plain(w, foot, head, holes, depth=0.18, mat="wall"):
    w.skin([(0, foot), (w.len, foot), (w.len, head), (0, head)], holes, mat, depth)


def stripes(w, z0, z1, wide=0.62, ends=(0, 1)):
    """Corners of brick in raised courses."""
    n = round((z1 - z0) / 0.42)
    for k in range(n):
        z = z0 + (z1 - z0) * k / n
        for e in ends:
            s = 0.0 if e == 0 else w.len - wide
            w.slab(s, s + wide, z, z + 0.33, 0.045, "wall", under=False)


def coping(site, ring, h0, h1, mat=BRICK, cap=STONE, deep=0.35):
    """A parapet on a closed ring of (s, d): its outer face is the wall below; inside and top."""
    m = site.m
    n = len(ring)
    inner = list(Polygon(ring).buffer(-deep, join_style="mitre").exterior.coords)[:-1]
    inner = [min(inner, key=lambda q, p=p: math.dist(p, q)) for p in ring]
    for i in range(n):
        j = (i + 1) % n
        a, b, e, f = (site.at(*q) for q in (ring[i], ring[j], inner[j], inner[i]))
        m.poly([(*a, site.z(h1)), (*b, site.z(h1)), (*e, site.z(h1)), (*f, site.z(h1))], cap)
        m.poly([(*e, site.z(h0)), (*f, site.z(h0)), (*f, site.z(h1)), (*e, site.z(h1))], mat)


# --- the town hall ---------------------------------------------------------------------------


def balustrade(site, a, b, h, tall=0.95, posts=2, urns=True):
    """White balusters between posts, from (s, d) a to b on the height h."""
    m = site.m
    p, q = site.at(*a), site.at(*b)
    long = math.dist(p, q)
    u = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
    pt = lambda t: (p[0] + u[0] * t, p[1] + u[1] * t)  # noqa: E731
    z = site.z(h)
    m.box(pt(long / 2), u, (long / 2, 0.11), z, z + 0.14, WHITE)
    m.box(pt(long / 2), u, (long / 2, 0.12), z + tall - 0.14, z + tall, WHITE, True)
    for k in range(posts):
        c = pt(long * k / (posts - 1))
        m.box(c, u, (0.2, 0.2), z, z + tall + 0.08, WHITE)
        if urns:
            r = [(0.06, 0.08), (0.1, 0.2), (0.19, 0.42), (0.17, 0.58), (0.08, 0.64), (0.1, 0.7),
                 (0.0, 0.86)]  # fmt: skip
            turned(m, c, [(x, z + tall + y) for x, y in r], WHITE, 8)
    n = round(long / 0.24)
    for k in range(1, n):
        m.box(pt(long * k / n), u, (0.045, 0.045), z + 0.14, z + tall - 0.14, WHITE, top=False)


def hall_front(site):
    z, f = site.z, site.len
    side, floor, top = 9.0, 1.3, 11.0
    for s0, s1 in ((0.0, side), (f - side, f)):
        w = site.face((s0, 0), (s1, 0))
        holes = []
        for s in (2.75, 6.35) if s0 == 0 else (side - 6.35, side - 2.75):
            holes.append(sash(w, s, 0.62, z(6.3), z(8.45)))
            holes.append(sash(w, s, 0.62, z(1.55), z(3.7)))
            ring = ring_of(s, z(4.1), 0.85, 1.05).intersection(box(-9, z(4.1), 99, z(99)))
            w.raised(ring, "band", 0.03)
            for k in (-1.0, 0.0, 1.0):
                h = 4.02 if k else 5.05
                w.slab(s + k * 0.98 - 0.1, s + k * 0.98 + 0.1, z(h), z(h + 0.24), 0.05, "white")
            for k in range(9):  # the little white railing under the window
                q = s - 0.6 + 0.15 * k
                w.slab(q - 0.025, q + 0.025, z(0.55), z(1.35), 0.12, "white", back=0.07)
            w.slab(s - 0.68, s + 0.68, z(1.35), z(1.43), 0.14, "white")
        plain(w, z(-0.8), z(top), holes)
        stripes(w, z(0.5), z(9.2))
        w.slab(0, side, z(0.2), z(0.45), 0.07, "white")
        w.slab(-0.05, side + 0.05, z(9.3), z(9.55), 0.12, "white")
        w.slab(-0.2, side + 0.2, z(9.75), z(10.05), 0.3, "white")
    for a, b in (((side, 0), (side, 3.2)), ((f - side, 3.2), (f - side, 0))):
        site.face(a, b).flat(0, 3.2, z(-0.8), z(top), "wall")
    w = site.face((side, 3.2), (f - side, 3.2))  # behind the columns
    one = w.len / 5
    holes = []
    for k in range(5):
        s = one * (k + 0.5)
        holes.append(sash(w, s, 0.6, z(6.0), z(8.0)))
        if k != 2:
            holes.append(sash(w, s, 0.6, z(2.0), z(4.2)))
    s = w.len / 2
    door = pane(s, 0.95, z(floor), z(4.0))
    w.surround(door, 0.28, 0.1, "white", z(floor))
    w.slab(s - 1.5, s + 1.5, z(4.28), z(4.5), 0.4, "white")
    w.bars(
        door,
        [
            [(s, z(floor)), (s, z(3.4))],
            [(s - 1, z(3.4)), (s + 1, z(3.4))],
            [(s - 0.48, z(1.8)), (s - 0.48, z(3.4))],
            [(s + 0.48, z(1.8)), (s + 0.48, z(3.4))],
        ],
        0.1,
        "white",
        0.2,
        0.1,
    )
    plain(w, z(-0.8), z(10.0), [*holes, door])
    site.block(side - 0.4, f - side + 0.4, -0.35, 3.2, -0.8, floor, STEP)
    for k in range(7):
        site.block(
            side + 0.2,
            f - side - 0.2,
            -0.35 - 0.36 * (k + 1),
            -0.35 - 0.36 * k + 0.02,
            -0.8,
            floor - 0.18 * (k + 1),
            STEP,
        )
    for k in range(6):
        s = side + 0.32 + (f - 2 * side - 0.64) * k / 5
        if k in (0, 5):
            site.block(s - 0.3, s + 0.3, -0.1, 0.45, floor, 8.6, WHITE)
        else:
            column(site.m, site.at(s, 0.15), 0.34, z(floor), z(8.6), WHITE, 16)
    site.block(side - 0.05, f - side + 0.05, -0.25, 3.2, 8.6, 9.3, WHITE, True)
    site.block(side - 0.05, f - side + 0.05, -0.5, 3.2, 9.3, 9.6, WHITE, True)
    balustrade(site, (side + 0.2, -0.1), (f - side - 0.2, -0.1), 9.6, 1.1, 6)


def caps(w, inside, line, half, deep):
    """The white capping of a gable along a line, `deep` thick, with its back on the face inside."""
    strip = LineString(line).buffer(half, cap_style="flat", join_style="mitre")
    w.raised(strip, "white", 0.08, -deep)
    back = affinity.scale(strip, -1, 1, origin=(w.len / 2, 0))
    inside.sheet(back, "white", deep)


def hall_body(site):
    z, f, m = site.z, site.len, site.m
    deep, side, top = 22.8, 9.0, 11.0
    ridge, rm = 13.3, 11.0
    with m.inferred():
        for a, b in (((0, deep), (0, 0)), ((f, 0), (f, deep))):
            w = site.face(a, b)
            c = rm if b[1] else deep - rm
            holes = [sash(w, s, 0.62, z(h), z(h + 2.15)) for s in (2.0, 4.6, deep - 4.6, deep - 2.0)
                     for h in (1.55, 6.3)]  # fmt: skip
            light = arch(c, 0.6, z(6.6), z(9.0))
            w.bars(
                light,
                [[(c, z(6)), (c, z(9))], [(c - 1, z(7.4)), (c + 1, z(7.4))]],
                0.05,
                "white",
                0.18,
            )
            w.surround(light, 0.14, 0.05, "white")
            gable = [(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(top)), (c + 5.0, z(top)),
                     (c + 1.4, z(13.6)), (c + 1.0, z(15.2)), (c - 1.0, z(15.2)), (c - 1.4, z(13.6)),
                     (c - 5.0, z(top)), (0, z(top))]  # fmt: skip
            w.skin(gable, [*holes, light], depth=0.18)
            lo, hi = c - 6.8, c + 6.8  # what stands over the roofs inside
            line = [(min(max(s, lo), hi), h) for s, h in gable[2:]]
            back = Polygon([(lo, z(9.5)), (hi, z(9.5)), *line])
            inside = site.face(b, a)
            inside.sheet(affinity.scale(back, -1, 1, origin=(w.len / 2, 0)), "wall", 0.45)
            caps(w, inside, gable[3:9], 0.1, 0.5)
            w.slab(-0.05, w.len + 0.05, z(9.3), z(9.55), 0.12, "white")
            w.slab(-0.2, w.len + 0.2, z(9.75), z(10.05), 0.3, "white")
            stripes(w, z(0.5), z(9.2))
        w = site.face((f, deep), (0, deep))
        n = 10
        holes = [sash(w, w.len * (k + 0.5) / n, 0.62, z(h), z(h + 2.15)) for k in range(n)
                 for h in (1.55, 6.3)]  # fmt: skip
        plain(w, z(-0.8), z(top), holes)
    for s0, s1, h in ((0.45, side, 12.6), (side, f - side, ridge), (f - side, f - 0.45, 12.6)):
        e = 10.0 if h == ridge else 10.4
        half = 6.8 if h == ridge else 4.6
        for k in (-1, 1):
            q = [(*site.at(s0, rm + k * half), z(e)), (*site.at(s1, rm + k * half), z(e)),
                 (*site.at(s1, rm), z(h)), (*site.at(s0, rm), z(h))]  # fmt: skip
            m.poly(q if k < 0 else q[::-1], SLATE)
    for s, k in ((side, 1), (f - side, -1)):  # the brick gables with chimneys over the inner walls
        for a, b in (((s, 17.8), (s, 4.2)), ((s + k * 0.4, 4.2), (s + k * 0.4, 17.8))):
            w = site.face(a, b) if k > 0 else site.face(b, a)
            line = [(0, z(9.5)), (13.6, z(9.5)), (13.6, z(10.4)), (7.9, z(13.7)), (7.8, z(15.4)),
                    (5.8, z(15.4)), (5.7, z(13.7)), (0, z(10.4))]  # fmt: skip
            w.sheet(Polygon(line), "wall")
        w = site.face((s, 17.8), (s, 4.2)) if k > 0 else site.face((s, 4.2), (s, 17.8))
        line = [(0, z(10.4)), (5.7, z(13.7)), (5.8, z(15.4)), (7.8, z(15.4)), (7.9, z(13.7)),
                (13.6, z(10.4))]  # fmt: skip
        caps(w, Face(m, w.at(w.len, 0, 0)[:2], w.at(0, 0, 0)[:2], MATS), line, 0.09, 0.48)
    site.lid(0.3, f - 0.3, 0.3, deep - 0.3, 10.0, PALE)
    coping(site, [(0, 0), (side, 0), (side, 4.2), (0, 4.2)], 10.0, top)
    coping(site, [(f - side, 0), (f, 0), (f, 4.2), (f - side, 4.2)], 10.0, top)
    coping(site, [(0, 17.8), (f, 17.8), (f, deep), (0, deep)], 10.0, top)


def hall_tower(site):
    """The clock tower: a brick foot, a balustrade with urns, a stone stage with four dials, an open
    eight-sided belfry, the gilt dome."""
    m, z = site.m, site.z
    s, d = site.len / 2, 11.6
    c, turn = site.at(s, d), math.atan2(site.u[1], site.u[0])
    h = 2.6
    site.block(s - h, s + h, d - h, d + h, 11.0, 14.6, BRICK)
    for k, (z0, z1) in enumerate(((14.6, 14.8), (14.8, 15.0))):
        o = h + 0.15 * (k + 1)
        site.block(s - o, s + o, d - o, d + o, z0, z1, WHITE, True)
    ring = [(s - h, d - h), (s + h, d - h), (s + h, d + h), (s - h, d + h)]
    for i in range(4):
        balustrade(site, ring[i], ring[(i + 1) % 4], 15.0, 0.85, 2)
    half, cut = 1.95, 0.5  # the stage of the dials: a square with its corners cut
    out = [
        (-half + cut, -half),
        (half - cut, -half),
        (half, -half + cut),
        (half, half - cut),
        (half - cut, half),
        (-half + cut, half),
        (-half, half - cut),
        (-half, -half + cut),
    ]
    pts = lambda grow: [site.at(s + a * grow, d + b * grow) for a, b in out]  # noqa: E731
    stage = [(1.0, 15.0, 18.05), (1.06, 18.05, 18.2), (1.13, 18.2, 18.35), (0.78, 18.35, 18.75)]
    for grow, z0, z1 in stage:
        m.prism(pts(grow), z(z0), z(z1), STONE, True)
    for i in range(4):
        a, b = (
            site.at(s + out[2 * i][0], d + out[2 * i][1]),
            site.at(s + out[2 * i + 1][0], d + out[2 * i + 1][1]),
        )
        dial(Face(m, a, b, MATS), z(16.7), "nwse"[i])
    r = 1.27 / math.cos(math.pi / 8)
    ring8 = [
        (
            c[0] + r * math.cos(turn + math.pi / 8 + math.pi * k / 4),
            c[1] + r * math.sin(turn + math.pi / 8 + math.pi * k / 4),
        )
        for k in range(8)
    ]
    for k in range(8):
        w = Face(m, ring8[k], ring8[(k + 1) % 8], MATS)
        back = Face(m, ring8[(k + 1) % 8], ring8[k], MATS)
        hole = arch(w.len / 2, w.len * 0.3, z(18.95), z(20.65), 6)
        wall = Polygon(pane(w.len / 2, w.len / 2, z(18.75), z(21.05)))
        w.sheet(wall.difference(Polygon(hole)), "trim")
        back.sheet(wall.difference(Polygon(hole)), "trim", 0.2)
        w.rim(Polygon(hole), "trim", -0.2, 0.0)
        a = turn + math.pi / 8 + math.pi * k / 4  # a scroll at each foot
        u = (math.cos(a), math.sin(a))
        m.box((c[0] + u[0] * 1.5, c[1] + u[1] * 1.5), u, (0.16, 0.08), z(18.35), z(18.95), STONE)
    a0 = turn + math.pi / 8
    turned(m, c, [(1.25, z(18.75)), (0.0, z(18.76))], STONE, 8, a0)
    turned(m, c, [(0.0, z(21.0)), (r, z(21.0)), (r + 0.1, z(21.05)), (r + 0.18, z(21.25)),
                  (r + 0.18, z(21.35)), (r, z(21.4))], STONE, 8, a0)  # fmt: skip
    turned(m, c, [(1.36, z(21.38)), (1.24, z(21.6)), (1.06, z(22.0)), (0.74, z(22.34)),
                  (0.44, z(22.44))], GILT, 8, a0)  # fmt: skip
    turned(m, c, [(0.42, z(22.4)), (0.2, z(22.75)), (0.17, z(22.9)), (0.22, z(22.95)),
                  (0.08, z(23.05)), (0.09, z(23.15)), (0.13, z(23.3)), (0.0, z(23.65))],
           STONE, 8, a0)  # fmt: skip


def dial(w, height, name, r=0.86):
    """A white dial with black numbers and hands that turn."""
    m, mid = w.m, w.len / 2
    w.raised(ring_of(mid, height, r, r + 0.07), "black", 0.06)
    m.named(f"SW_clock_bloomfield_hall_{name}_dial")
    m.poly([w.at(s, q, 0.03) for s, q in circle(mid, height, r, 24)], WHITE)
    for h in range(1, 13):
        t = math.radians(30 * h)
        at = mid + 0.76 * r * math.sin(t), height + 0.76 * r * math.cos(t) - 0.09
        letters.write(w, str(h), 0.18, *at, "black", 0.035)
    x, y, up = w.at(mid, height, 0.04)
    centre = [round(x, 4), round(y - 7040.0, 4), round(up, 4)]
    axis = [round(w.n[0], 5), round(w.n[1], 5), 0]
    for hand, long, half, out in (("hour", 0.55, 0.035, 0.045), ("minute", 0.82, 0.022, 0.055)):
        clock = {"id": f"bloomfield_hall_{name}", "hand": hand, "centre": centre, "axis": axis}
        m.named(f"CLOCK_bloomfield_hall_{name}_{hand}", {"clock": clock})
        shape = ((-half, -0.1), (half, -0.1), (half * 0.5, long * r), (-half * 0.5, long * r))
        m.poly([w.at(mid + a, height + b, out) for a, b in shape], IRON)
    m.named(None)


def flag(m, c, top, turn, long=2.4):
    """The flag of the United States on a pole at `c`, flying the way of `turn`: thirteen stripes,
    the blue field with rows of stars, waves that grow toward its free end."""
    drop, n = long / 1.7, 15
    u, v = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))

    def on(t, h, off=0.0):
        x, y = 0.05 + 0.96 * long * t, 0.1 * long * t * math.sin(2.4 * math.pi * t) + off
        return (c[0] + u[0] * x + v[0] * y, c[1] + u[1] * x + v[1] * y,
                top - 0.16 * drop * t * t - drop * h)  # fmt: skip

    def patch(t0, t1, h0, h1, mat, off=0.0):
        q = [(t0, h1), (t1, h1), (t1, h0), (t0, h0)]
        m.poly([on(*p, -off) for p in q], FLAG[mat])
        m.poly([on(*p, off) for p in q[::-1]], FLAG[mat])

    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        for j in range(7 if i < 6 else 0, 13):
            patch(t0, t1, j / 13, (j + 1) / 13, "white" if j % 2 else "red")
        if i < 6:
            patch(t0, t1, 0.0, 7 / 13, "blue")
    for r in range(9):
        for k in range(6 - r % 2):
            t, h = 0.022 + (k + 0.5 * (r % 2)) * 0.064, 0.034 + r * 0.056
            patch(t, t + 0.013, h, h + 0.022, "white", 0.012)


def lantern(m, p, foot, tall=2.4):
    """A bronze post with a glass lantern under a cap."""
    top = foot + tall
    turned(m, p, [(0.3, foot), (0.24, foot + 0.2), (0.08, foot + 0.35), (0.06, top - 0.1),
                  (0.13, top), (0.0, top + 0.02)], BRONZE, 8)  # fmt: skip
    turned(m, p, [(0.15, top), (0.23, top + 0.65), (0.0, top + 0.66)],
           ("glass", "lamp_globe", "#f3eedf"), 8)  # fmt: skip
    turned(m, p, [(0.27, top + 0.65), (0.1, top + 0.9), (0.0, top + 1.1)], BRONZE, 8)


def laid(m, p, ring, mat, lift=0.035):
    """A sheet on the ground as it lies."""
    for t in cdt(Polygon(ring).segmentize(2.0)):
        m.poly([(x, y, p.z(x, y) + lift) for x, y in t], mat)


def forecourt(site, p):
    """The plaza before the steps as the 2020 aerial shows it: light concrete, a strip of brick on
    the axis between two planted squares, the ramp round its small lawn, the walk to the link; the
    pole on the lawn left of them, a lamp at each end of the steps."""
    m, z = site.m, site.z
    beds = [(13.7, 18.1, -11.0, -6.8), (22.2, 26.6, -11.0, -6.8)]
    whole = Polygon(site.rect(9.4, 31.6, -12.9, -2.8))
    strip = Polygon(site.rect(18.4, 21.9, -12.9, -2.8))
    holes = unary_union([Polygon(site.rect(*b)) for b in beds])
    for part, mat in ((whole.difference(holes.union(strip)), PAVED), (strip, BRICKWAY)):
        for t in cdt(part.segmentize(2.0)):
            m.poly([(x, y, p.z(x, y) + 0.04) for x, y in t], mat)
    laid(m, p, site.rect(-6.6, -5.1, -12.5, 5.4), PAVED)
    for s0, s1, d0, d1 in beds:
        garden.bed(m, site.rect(s0, s1, d0, d1), p.z, 0.05)
    with m.inferred():  # what grows in the beds, the ramp's height, the lamps' pattern
        for s0, _, d0, _ in beds:
            for i in range(3):
                for j in range(3):
                    q = site.at(s0 + 0.8 + 1.4 * i, d0 + 0.75 + 1.35 * j)
                    garden.bush(m, q, p.z(*q), 0.5, 0.6 + 0.12 * ((i + j) % 2))
        way = [(9.4, -9.3), (4.0, -9.3), (4.0, -1.6), (9.2, -1.6)]
        ramp(site, p, way, 0.7, 1.3)
        for s in (8.6, site.len - 8.6):
            q = site.at(s, -3.5)
            lantern(m, q, p.z(*q) - 0.05, 3.0)
        c = site.at(1.7, -7.1)
        g = p.z(*c)
        turned(m, c, [(0.55, g - 0.3), (0.3, g + 0.4), (0.1, g + 0.6), (0.05, z(12)),
                      (0.0, z(12.1))], WHITE, 10)  # fmt: skip
        flag(m, c, z(11.8), math.radians(35))


def ramp(site, p, way, half, rise, low=0.03):
    """A ramp of concrete with rails along the points `way` (s, d), from the ground up to `rise`."""
    m, z = site.m, site.z
    long = [0.0]
    for a, b in zip(way, way[1:], strict=False):
        long.append(long[-1] + math.dist(a, b))
    start = p.z(*site.at(*way[0])) + low
    up = lambda t: start + (z(rise) - start) * t / long[-1]  # noqa: E731
    left = list(LineString(way).offset_curve(half, join_style="mitre").coords)
    right = list(LineString(way).offset_curve(-half, join_style="mitre").coords)
    for i in range(len(way) - 1):
        h0, h1 = up(long[i]), up(long[i + 1])
        a, b, c, d = (site.at(*q) for q in (left[i], left[i + 1], right[i + 1], right[i]))
        for ring in (
            [(*d, h0), (*c, h1), (*b, h1), (*a, h0)],
            [(*a, h0), (*b, h1), (*c, h1), (*d, h0)],
        ):
            if (ring[1][0] - ring[0][0]) * (ring[2][1] - ring[1][1]) > (ring[1][1] - ring[0][1]) * (
                ring[2][0] - ring[1][0]
            ):
                m.poly(ring, STEP)
        for q, r in ((a, b), (d, c)):
            foot = min(p.z(*q), p.z(*r)) - 0.3
            for f in ([(*q, foot), (*r, foot), (*r, h1), (*q, h0)],):
                m.poly(f, STEP)
                m.poly(f[::-1], STEP)
            for h in (0.55, 0.95):
                bar(m, (*q, h0 + h), (*r, h1 + h), 0.026, IRON)
            n = max(1, round(math.dist(q, r) / 1.4))
            for k in range(n + 1):
                t = k / n
                x, y, g = q[0] + (r[0] - q[0]) * t, q[1] + (r[1] - q[1]) * t, h0 + (h1 - h0) * t
                m.box((x, y), site.u, (0.025, 0.025), g - 0.02, g + 0.95, IRON)


def annexes(site):
    """The round hall, the link to it and the rear wing: plain brick with a stone band."""
    m, z = site.m, site.z
    with m.inferred():
        for ring, top, roof in ((ROUND, 7.6, FLAT), (REAR, 11.9, PALE), (link(site), 4.6, PALE)):
            ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]
            for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
                w = Face(m, a, b, MATS)
                n = int(w.len / 3.4)
                holes = [sash(w, w.len * (k + 0.5) / n, 0.7, z(h), z(h + 1.7), (2, 2), "bronze")
                         for k in range(n) for h in (1.3, 4.6, 8.4) if h + 2.2 < top]  # fmt: skip
                plain(w, z(-0.8), z(top), holes)
                w.slab(0, w.len, z(top - 0.35), z(top), 0.1, "trim")
                for t in cdt(Polygon(ring)):
                    m.poly([(*p, z(top - 0.02)) for p in t], roof)
        c = (201.3, -537.5)  # the round hall's low roof of slates
        turned(m, c, [(18.0, z(7.6)), (0.6, z(9.4)), (0.0, z(9.4))], FLAT, 8, math.radians(22))
        turned(m, c, [(1.0, z(9.3)), (0.9, z(9.8)), (0.0, z(10.3))], WHITE, 12)


# --- the post office -------------------------------------------------------------------------


def mailbox(m, c, u, g):
    """The blue box of the mail at the curb: four legs, a round top, the flap toward the street."""
    n = (-u[1], u[0])
    for a in (-0.22, 0.22):
        for b in (-0.2, 0.2):
            q = (c[0] + u[0] * a + n[0] * b, c[1] + u[1] * a + n[1] * b)
            m.box(q, u, (0.03, 0.03), g, g + 0.2, BLUE)
    arc = [(0.27 * math.cos(math.pi * k / 8), g + 0.98 + 0.27 * math.sin(math.pi * k / 8))
           for k in range(9)]  # fmt: skip
    side = [(-0.27, g + 0.16), (0.27, g + 0.16), *arc]
    on = lambda a, b, h: (c[0] + u[0] * a + n[0] * b, c[1] + u[1] * a + n[1] * b, h)  # noqa: E731
    m.poly([on(0.28, b, h) for b, h in side], BLUE)
    m.poly([on(-0.28, b, h) for b, h in side[::-1]], BLUE)
    for (b0, h0), (b1, h1) in zip(side, [*side[1:], side[0]], strict=True):
        m.poly([on(-0.28, b0, h0), on(-0.28, b1, h1), on(0.28, b1, h1), on(0.28, b0, h0)][::-1],
               BLUE)  # fmt: skip
    m.box(on(0, -0.27, 0)[:2], u, (0.17, 0.02), g + 0.55, g + 0.8, WHITE)


def post(m, p):
    """Seven bays of paired columns in pale stone between two brick ends, over broad steps."""
    site = post_site(m)
    z = site.z
    c0, c1, floor, beam, top = 5.9, 34.3, 1.25, 6.75, 9.2
    one = (c1 - c0) / 7
    for s0, s1 in ((0.0, c0), (c1, site.len)):  # the brick ends
        w = site.face((s0, 0), (s1, 0))
        n = 1 if s1 - s0 < 7 else 2
        holes = [sash(w, w.len * (k + 0.5) / n, 0.75, z(2.2), z(5.9), (3, 6), "bronze")
                 for k in range(n)]  # fmt: skip
        plain(w, z(-0.8), z(top), holes)
        site.block(s0, s1, 0.02, 0.4, 8.3, top, BRICK)
        stripes(w, z(1.2), z(7.0))
        w.slab(0, w.len, z(-0.8), z(1.1), 0.12, "trim")
        w.slab(-0.05, w.len + 0.05, z(7.0), z(7.6), 0.08, "trim")
        w.slab(-0.25, w.len + 0.25, z(7.6), z(7.95), 0.32, "trim")
    for a, b in (((c0, 0), (c0, 1.7)), ((c1, 1.7), (c1, 0))):
        site.face(a, b).flat(0, 1.7, z(-0.8), z(beam), "trim")
    w = site.face((c0, 1.7), (c1, 1.7))
    holes = []
    for k in range(7):
        s = one * (k + 0.5)
        door = k in (2, 3, 4)
        foot = 4.35 if door else 1.5
        hole = pane(s, 1.12, z(foot), z(6.1))
        grid = [[(s + q, z(foot)), (s + q, z(6.1))] for q in (-0.62, -0.42, 0.0, 0.42, 0.62)]
        grid += [[(s - 2, z(h)), (s + 2, z(h))] for h in (3.55, 3.75) if h > foot]
        w.bars(hole, grid, 0.05, "bronze", 0.25, 0.1)
        w.slab(s - 1.12, s + 1.12, z(6.15), z(6.6), 0.05, "trim")
        for q in range(8):  # the key pattern over the window
            a = s - 1.05 + 0.27 * q
            w.slab(a, a + 0.16, z(6.25), z(6.5), 0.08, "trim")
        holes.append(hole)
        if door:
            d = pane(s, 0.95, z(floor), z(3.9))
            w.surround(d, 0.2, 0.22, "bronze", z(floor))
            w.slab(s - 1.3, s + 1.3, z(4.1), z(4.32), 0.42, "bronze")
            w.bars(d, [[(s, z(floor)), (s, z(3.3))], [(s - 1, z(3.3)), (s + 1, z(3.3))]], 0.12,
                   "bronze", 0.2, 0.12)  # fmt: skip
            holes.append(d)
    w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(beam)), (0, z(beam))], holes, "trim", 0.25)
    site.block(c0, c1, -0.15, 1.7, -0.8, floor, STEP)
    site.block(c0 + 0.5 * one, c1 - 0.5 * one, -1.6, -0.15, -0.8, floor, STEP)
    a, b = c0 + 1.9 * one, c1 - 1.9 * one
    for k in range(7):
        site.block(
            a, b, -1.6 - 0.34 * (k + 1), -1.6 - 0.34 * k + 0.02, -0.8, floor - 0.16 * (k + 1), STEP
        )
    for s in (a - 0.45, b + 0.45):  # a block and a bronze lamp on each side of the steps
        site.block(s - 0.45, s + 0.45, -3.2, -1.6, -0.8, floor - 0.05, STONE)
        lantern(m, site.at(s, -2.6), z(1.2))
    for s in (a, b):
        up, q = (*site.at(s, -1.5), z(floor + 0.9)), (*site.at(s, -4.0), z(0.95))
        bar(m, up, q, 0.025, IRON)
        for t in (0.0, 0.5, 1.0):
            r = [up[i] + (q[i] - up[i]) * t for i in range(3)]
            m.box(r[:2], site.u, (0.02, 0.02), r[2] - 0.92, r[2], IRON)
    with m.inferred():  # the yews before the end bays, the ramp along the left of the front
        for t, r, h in ((8.9, 1.3, 2.7), (10.8, 1.2, 2.4), (29.0, 1.4, 2.5), (31.6, 1.35, 2.2),
                        (34.6, 1.3, 2.3), (37.4, 1.3, 2.0)):  # fmt: skip
            garden.bush(m, site.at(t, -2.2), z(-0.15), r, h)
        ramp(site, p, [(0.3, -4.3), (a - 1.7, -4.3), (a - 1.7, -1.9)], 0.65, floor)
        c = site.at(a - 0.6, -7.2)
        mailbox(m, c, site.u, p.z(*c) + 0.03)
    for k in range(1, 7):
        for d in (-0.4, 0.4):
            c = site.at(c0 + one * k + d, 0.45)
            column(m, c, 0.31, z(floor), z(beam), STONE, 16)
            leaves = [(0.27, z(6.1)), (0.29, z(6.3)), (0.39, z(6.5)), (0.37, z(6.55))]
            turned(m, c, leaves, STONE, 12)  # the palm leaves of the capital
    for s in (c0 + 0.32, c1 - 0.32):
        site.block(s - 0.3, s + 0.3, 0.1, 0.8, floor, beam, STONE)
    site.block(c0, c1, 0.0, 1.7, beam, 7.6, STONE, True)
    site.block(c0 - 0.05, c1 + 0.05, -0.35, 1.7, 7.6, 7.95, STONE, True)
    site.block(c0, c1, 0.1, 1.9, 7.95, top + 0.35, STONE)
    w = site.face((c0, 0.1), (c1, 0.1))
    letters.write(w, "UNITED STATES POST OFFICE", 0.5, w.len / 2, z(8.4), "step", 0.015)
    for s in (2.0, w.len - 2.0):  # the eagles with garlands
        w.slab(s - 1.0, s + 1.0, z(8.2), z(9.2), 0.05, "trim")
        w.slab(s - 0.2, s + 0.2, z(8.45), z(9.05), 0.12, "trim")
        for k in (-1, 1):
            sag = [(s + k * (0.2 + 0.65 * t), z(8.85 - 0.9 * t * (1 - t))) for t in
                   (0, 0.25, 0.5, 0.75, 1)]  # fmt: skip
            w.raised(LineString(sag).buffer(0.07), "trim", 0.1)
    ring = [(85.56, -489.04), (88.47, -496.4), (80.73, -499.44), (81.52, -501.42), (78.96, -502.42),
            (88.04, -525.41), (90.53, -524.43), (91.72, -527.46), (131.55, -511.83),
            (130.67, -509.62), (132.78, -508.79), (122.54, -482.88), (112.51, -486.81),
            (109.66, -479.59)]  # fmt: skip
    with m.inferred():
        for i in (0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13):
            w = Face(m, ring[i], ring[(i + 1) % len(ring)], MATS)
            n = int(w.len / 4.2)
            holes = [sash(w, w.len * (k + 0.5) / n, 0.75, z(2.2), z(5.9), (3, 6), "bronze")
                     for k in range(n)]  # fmt: skip
            plain(w, z(-0.8), z(8.6), holes)
            w.slab(0, w.len, z(-0.8), z(1.1), 0.08, "trim")
            w.slab(0, w.len, z(7.1), z(7.4), 0.08, "trim")
        for t in cdt(Polygon(ring)):
            m.poly([(*p, z(8.58)) for p in t], FLAT)
        m.prism([(96.07, -496.77), (99.73, -506.07), (109.04, -502.41), (105.38, -493.11)], z(8.3),
                z(11.4), BRICK)  # fmt: skip


# --- the fire headquarters ---------------------------------------------------------------------


def fire(m):
    site = fire_site(m)
    z = site.z
    fire_face = partial(site.face, mats=FIRE_MATS)
    band, top = 9.3, 10.3
    west = Face(m, (260.31, -506.31), (250.57, -524.12), FIRE_MATS)
    w, holes = west, []
    for s in (2.85, 7.55, 12.4, 17.25):  # the four gates under flat arches
        r = [(s - 1.7, z(0)), (s + 1.7, z(0)), (s + 1.7, z(3.25)), (s + 1.2, z(3.62)),
             (s + 0.6, z(3.84)), (s, z(3.92)), (s - 0.6, z(3.84)), (s - 1.2, z(3.62)),
             (s - 1.7, z(3.25))]  # fmt: skip
        holes.append(r)
        w.sheet(Polygon(r), "white", -0.14)
        for k in range(1, 5):
            w.flat(s - 1.7, s + 1.7, z(0.78 * k) - 0.012, z(0.78 * k) + 0.012, "trim", -0.13)
        for q in (-0.62, 0.62):
            for h in (1.52, 2.18):
                w.flat(s + q - 0.5, s + q + 0.5, z(h), z(h + 0.36), "glass", -0.125)
        w.surround(r, 0.34, 0.03, "band", z(3.25))
        w.slab(s - 0.16, s + 0.16, z(3.85), z(4.5), 0.16, "trim")
        for q in (-1.92, 1.92):
            w.slab(s + q - 0.2, s + q + 0.2, z(3.05), z(3.28), 0.05, "trim")
            w.slab(s + q - 0.22, s + q + 0.22, z(-0.8), z(0.95), 0.06, "trim")
    pair = [3.0, 6.85, 8.4, 11.6, 13.15, 17.3]
    for s in pair:
        holes.append(sash(w, s, 0.56, z(5.35), z(7.95), (3, 4), "black", key=False))
        w.slab(s - 0.13, s + 0.13, z(7.95), z(8.3), 0.05, "trim")
    for a, b in ((2.25, 3.75), (6.1, 9.15), (10.85, 13.9), (16.55, 18.05)):  # iron balconies
        w.slab(a, b, z(5.25), z(5.33), 0.5, "black")
        w.slab(a, b, z(6.25), z(6.3), 0.5, "black", back=0.46)
        n = round((b - a) / 0.14)
        for k in range(n + 1):
            s = a + (b - a) * k / n
            w.flat(s - 0.012, s + 0.012, z(5.3), z(6.28), "black", 0.48)
        for s in (a, b):
            m.poly([w.at(s, z(6.26), 0.0), w.at(s, z(6.26), 0.5), w.at(s, z(6.3), 0.5),
                    w.at(s, z(6.3), 0.0)], IRON)  # fmt: skip
    for s in (4.9, 15.15):
        holes.append(sash(w, s, 0.2, z(6.6), z(7.5), (1, 2), "black", key=False))
    plain(w, z(-0.8), z(top), holes, 0.2)
    stripes(w, z(1.0), z(8.3), 0.8)
    w.slab(0, w.len, z(8.4), z(8.9), 0.06, "trim")
    letters.write(w, "BLOOMFIELD FIRE HEADQUARTERS", 0.26, w.len / 2, z(8.52), "cut", 0.066)
    for s in (0.6, 5.2, 9.98, 14.82, 19.6):  # lamps on goosenecks between the gates
        q = w.at(s, z(3.6), 0.0)
        bar(m, q, w.at(s, z(3.95), 0.3), 0.022, IRON)
        bar(m, w.at(s, z(3.95), 0.3), w.at(s, z(3.78), 0.45), 0.022, IRON)
        turned(m, w.at(s, 0, 0.45)[:2], [(0.0, z(3.52)), (0.17, z(3.54)), (0.15, z(3.62)),
                                         (0.05, z(3.8)), (0.0, z(3.82))], IRON, 8)  # fmt: skip
    mid = w.len / 2
    w.slab(mid - 0.8, mid + 0.8, z(9.4), z(10.45), 0.08, "trim")
    for q in (-0.45, 0.0, 0.45):  # figures on the stone panel
        w.slab(mid + q - 0.12, mid + q + 0.12, z(9.55), z(10.25), 0.14, "trim")
    # the side on the plaza: two floors of windows and a bay in the middle that stands out
    f = site.len
    b0, b1, out = 12.1, 18.1, 0.5
    for s0, s1, d in ((0.0, b0, 0.0), (b0, b1, -out), (b1, f, 0.0)):
        w = fire_face((s0, d), (s1, d))
        holes = []
        if d:
            c = w.len / 2
            for q, half in ((-1.05, 0.32), (0.0, 0.55), (1.05, 0.32)):
                holes.append(sash(w, c + q, half, z(6.1), z(7.85), (2, 2), "black", key=False))
            light = pane(c, 1.5, z(1.0), z(3.3))
            w.bars(light, [[(c + q, z(1)), (c + q, z(3.3))] for q in (-0.75, 0.0, 0.75)], 0.09,
                   "black", 0.2, 0.1)  # fmt: skip
            holes.append(light)
            arc = [(c + 1.7 * math.cos(t), z(3.4) + 0.95 * math.sin(t)) for t in
                   (math.pi * k / 10 for k in range(11))]  # fmt: skip
            w.raised(Polygon(arc), "trim", 0.03)
            ring = Polygon(arc).buffer(0.32, join_style="mitre").difference(Polygon(arc))
            w.raised(ring.intersection(box(-9, z(3.4), 99, z(99))), "band", 0.04)
            w.slab(c - 0.15, c + 0.15, z(4.25), z(4.8), 0.14, "trim")
            stripes(w, z(1.0), z(8.3))
        else:
            for s in (2.5, 4.55, 6.6, 8.65, 10.7, 19.35, 22.1, 24.9):
                if not s0 < s < s1:
                    continue
                holes.append(sash(w, s - s0, 0.62, z(6.1), z(7.85), (2, 2), "black", key=False))
                w.slab(s - s0 - 0.13, s - s0 + 0.13, z(7.85), z(8.2), 0.05, "trim")
                if s in (6.6, 10.7, 19.35, 22.1, 24.9):
                    holes.append(sash(w, s - s0, 0.68, z(1.15), z(3.75), (2, 3), "black"))
            if s0 == 0:
                door = pane(2.5, 0.7, z(0.15), z(3.7))
                w.sheet(Polygon(pane(2.5, 0.7, z(0.15), z(2.5))), "red", -0.12)
                w.flat(2.2, 2.8, z(1.3), z(2.2), "glass", -0.11)
                w.bars(door, [[(1.8, z(2.55)), (3.2, z(2.55))]], 0.12, "black", 0.18, 0.06)
                w.slab(2.35, 2.65, z(3.7), z(4.1), 0.06, "trim")
                holes.append(door)
            stripes(w, z(1.0), z(8.3), 0.8, (0,) if s0 == 0 else (1,))
        plain(w, z(-0.8), z(top + (0.15 if d else 0)), holes, 0.2)
        if s0 != 0 or d:
            w.slab(0, w.len, z(-0.8), z(0.95), 0.06, "trim")
        else:
            w.slab(0, 1.7, z(-0.8), z(0.95), 0.06, "trim")
            w.slab(3.3, w.len, z(-0.8), z(0.95), 0.06, "trim")
        w.slab(0, w.len, z(8.4), z(8.9), 0.06, "trim")
    for a, b in (((b0, 0), (b0, -out)), ((b1, -out), (b1, 0))):
        fire_face(a, b).flat(0, out, z(-0.8), z(top + 0.15), "wall")
    ring = [(260.31, -506.31), (250.57, -524.12), (275.11, -537.45), (284.86, -519.64)]
    with m.inferred():
        for a, b in ((ring[2], ring[3]), (ring[3], ring[0])):
            w = Face(m, a, b, FIRE_MATS)
            n = round(w.len / 3.0)
            holes = [
                sash(w, w.len * (k + 0.5) / n, 0.62, z(h), z(h + h1), (2, 2), "black", key=False)
                for k in range(n)
                for h, h1 in ((1.15, 2.4), (6.1, 1.75))
            ]
            plain(w, z(-0.8), z(top), holes)
            w.slab(0, w.len, z(-0.8), z(0.95), 0.06, "trim")
            w.slab(0, w.len, z(8.4), z(8.9), 0.06, "trim")
        back = [(278.11, -530.0), (282.47, -532.37), (284.72, -528.28), (280.4, -525.9)]
        m.prism(back, z(-0.8), z(9.2), TAN)
        m.box(site.at(24.3, 13.0), site.u, (0.75, 0.6), z(9.0), z(13.4), TAN)  # the stack
        m.box(site.at(24.3, 13.0), site.u, (0.85, 0.7), z(13.1), z(13.45), STONE, True)
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):  # the cornice under the parapet
        w = Face(m, a, b, FIRE_MATS)
        w.slab(-0.3, w.len + 0.3, z(8.9), z(9.1), 0.22, "trim")
        w.slab(-0.45, w.len + 0.45, z(9.1), z(band), 0.42, "trim")
    ring_ = [(0, 0), (f, 0), (f, 20.3), (0, 20.3)]
    coping(site, ring_, 9.2, top, TAN)
    site.lid(0.2, f - 0.2, 0.2, 20.1, 9.25, PALE)
    w = fire_face((b0, -out), (b1, -out))
    w.slab(-0.42, w.len + 0.42, z(9.1), z(band), 0.42, "trim")
    site.lid(b0, b1, -out, 0.3, top + 0.15, STONE)
    # the lawn: a pole with a flag, the old bell
    with m.inferred():
        c = site.at(5.6, -5.2)
        g = z(-0.15)
        turned(m, c, [(0.3, g), (0.12, g + 0.35), (0.09, g + 5), (0.05, g + 11), (0.0, g + 11.1)],
               WHITE, 10)  # fmt: skip
        flag(m, c, g + 10.8, math.radians(20))
        b = site.at(2.6, -4.2)
        m.box(b, site.u, (0.75, 0.4), g - 0.2, g + 0.3, STONE)
        for k in (-0.62, 0.62):
            m.box(site.at(2.6 + k, -4.2), site.u, (0.06, 0.09), g + 0.3, g + 1.75, IRON)
        m.box(b, site.u, (0.72, 0.07), g + 1.65, g + 1.78, IRON, True)
        turned(m, b, [(0.46, g + 0.62), (0.42, g + 0.72), (0.32, g + 1.0), (0.26, g + 1.4),
                      (0.12, g + 1.6), (0.0, g + 1.62)], BELL, 14)  # fmt: skip


def apron(m, p):
    """The light concrete before the gates, out to the walk, with yellow lines between the bays."""
    ring = [(260.45, -506.1), (262.3, -502.0), (255.0, -501.6), (247.0, -502.6), (241.0, -505.6),
            (238.6, -510.0), (239.4, -517.0), (243.6, -526.6), (247.4, -527.0),
            (250.45, -524.3)]  # fmt: skip
    laid(m, p, ring, APRON, 0.055)
    a, b = (260.31, -506.31), (250.57, -524.12)
    u = ((b[0] - a[0]) / 20.3, (b[1] - a[1]) / 20.3)
    n = (u[1], -u[0])
    on = lambda s, d: (a[0] + u[0] * s + n[0] * d, a[1] + u[1] * s + n[1] * d)  # noqa: E731
    for s in (0.3, 5.2, 9.98, 14.82, 19.9):
        laid(m, p, [on(s - 0.06, 0.6), on(s + 0.06, 0.6), on(s + 0.06, 10.5), on(s - 0.06, 10.5)],
             YELLOW, 0.075)  # fmt: skip


def fireman(m, site):
    """The stone fireman on his block at the lawn's far end."""
    c, g = site.at(17.9, -3.4), site.z(-0.2)
    m.box(c, site.u, (0.45, 0.45), g - 0.2, g + 0.5, STONE)
    for k in (-0.13, 0.13):
        turned(
            m, site.at(17.9 + k, -3.4), [(0.13, g + 0.5), (0.1, g + 0.9), (0.12, g + 1.3)], STONE, 8
        )
    coat = [(0.3, g + 1.0), (0.24, g + 1.5), (0.27, g + 1.85), (0.1, g + 2.0), (0.08, g + 2.05)]
    turned(m, c, coat, STONE, 10)
    hat = [(0.12, g + 2.03), (0.13, g + 2.2), (0.24, g + 2.24), (0.13, g + 2.3), (0.0, g + 2.42)]
    turned(m, c, hat, STONE, 10)
    for k in (-0.33, 0.33):
        m.box(site.at(17.9 + k, -3.45), site.u, (0.07, 0.09), g + 1.15, g + 1.85, STONE)


def hall(m, p):
    """The town hall with its tower, the round hall beside it and the flag."""
    site = hall_site(m)
    hall_front(site)
    hall_body(site)
    hall_tower(site)
    annexes(site)
    forecourt(site, p)


def build(m, p):
    hall(m, p)
    post(m, p)
    fire(m)
    apron(m, p)
    with m.inferred():
        fireman(m, fire_site(m))
