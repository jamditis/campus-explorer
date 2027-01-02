"""Municipal Plaza: the post office (1934) and the fire headquarters, and what these and the town
hall (cityhall.py) share.

Post office: Bloomfield PO jeh.jpg. Fire headquarters: Bloomfield Fire HQ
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
from mesh import ROAD
from openings import Face, arch, bar, circle, pane, ring_of
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapes import areas, cdt, sheet

POST_LOW = 36.91
POST, FIRE = "786603408", "1202455763"
IDS = {POST, FIRE}
BRICK = material("brick", "#935647")
TAN = material("brick", "#a2664f")  # the fire headquarters
DARKER = material("brick", "#874536")
STONE = ("", "stone_c9c2b2", "#c9c2b2")
WHITE = ("", "trim_efece2", "#efece2")
STEP = ("concrete", "trim_b5afa2", "#b5afa2")
BRONZE = ("metal", "trim_3f3227", "#3f3227")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
GLASS = ("glass", "window", "#2b3640")
SLATE = ("shingle", "roof_787a79", "#787a79")
GRAVEL = ("roof", "roof_c2b292", "#c2b292")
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
MATS = {"cut": CUT, "pale": ("", "trim_8d8a83", "#8d8a83"), "wall": BRICK, "band": DARKER,
        "trim": STONE, "white": WHITE, "frame": WHITE,
        "glass": GLASS, "bronze": BRONZE, "black": IRON, "red": RED, "step": STEP}  # fmt: skip

FIRE_MATS = {**MATS, "wall": TAN, "black": IRON, "brown": ("metal", "trim_43352c", "#43352c"),
             "carved": ("", "trim_a9a499", "#a9a499"), "blind": ("", "trim_d6d3c9", "#d6d3c9"),
             "worn": ("", "trim_a59c8c", "#a59c8c")}  # fmt: skip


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


def post_site(m):
    return Site(m, (91.72, -527.46), (131.55, -511.83), POST_LOW)


def fire_site(m):
    return Site(m, (250.57, -524.12), (275.11, -537.45), 37.55)


BAY = (9.4, 18.4)  # the entrance bay of the fire headquarters toward Montgomery Street
SILL = 0.38  # its step over the floor: the asphalt before it lies at 0.24


def footprint():
    p, f = post_site(None), fire_site(None)
    post = [[(85.56, -489.04), (88.47, -496.4), (80.73, -499.44), (81.52, -501.42),
             (78.96, -502.42), (88.04, -525.41), (90.53, -524.43), (91.72, -527.46),
             (131.55, -511.83), (130.67, -509.62), (132.78, -508.79), (122.54, -482.88),
             (112.51, -486.81), (109.66, -479.59)], p.rect(12.0, 27.4, -3.2, 0)]  # fmt: skip
    fire = [[(260.31, -506.31), (250.57, -524.12), (275.11, -537.45), (278.73, -530.83),
             (282.27, -532.75), (284.72, -528.28), (281.18, -526.36), (284.86, -519.64)],
            f.rect(12.1, 18.1, -0.5, 0), f.rect(*BAY, 20.2, 20.9),
            f.rect(27.8, 32.4, 5.0, 12.4)]  # fmt: skip
    return unary_union([Polygon(r).buffer(0) for r in [*post, *fire]]).buffer(0.02)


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


# --- clock, flag, lamp, ground -----


def dial(w, height, name, r=0.86, place="hall"):
    """A white dial with black numbers and hands that turn."""
    m, mid = w.m, w.len / 2
    w.raised(ring_of(mid, height, r, r + 0.035), "bronze", 0.05)
    m.named(f"SW_clock_bloomfield_{place}_{name}_dial")
    m.poly([w.at(s, q, 0.03) for s, q in circle(mid, height, r, 24)], WHITE)
    for h in range(1, 13):
        t = math.radians(30 * h)
        at = mid + 0.76 * r * math.sin(t), height + 0.76 * r * math.cos(t) - 0.1 * r
        letters.write(w, str(h), 0.2 * r, *at, "pale", 0.035, free=True, bold=False)
    x, y, up = w.at(mid, height, 0.04)
    centre = [round(x, 4), round(y - 7040.0, 4), round(up, 4)]
    axis = [round(w.n[0], 5), round(w.n[1], 5), 0]
    for hand, long, half, out in (("hour", 0.55, 0.035, 0.045), ("minute", 0.82, 0.022, 0.055)):
        clock = {"id": f"bloomfield_{place}_{name}", "hand": hand, "centre": centre, "axis": axis}
        m.named(f"CLOCK_bloomfield_{place}_{name}_{hand}", {"clock": clock})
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


def missing(m, c, top, turn, long=1.9):
    """The black flag for the missing soldiers on the pole at `c`: its white disc, both sides."""
    drop, u, v = long / 1.6, (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
    on = lambda x, h, o: (  # noqa: E731
        c[0] + u[0] * x + v[0] * (o + 0.08 * math.sin(2.2 * x)),
        c[1] + u[1] * x + v[1] * (o + 0.08 * math.sin(2.2 * x)),
        top - h,
    )
    for k in range(5):
        a, b = 0.05 + long * k / 5, 0.05 + long * (k + 1) / 5
        q = [on(a, drop, 0), on(b, drop, 0), on(b, 0, 0), on(a, 0, 0)]
        m.poly(q, IRON)
        m.poly(q[::-1], IRON)
    for o in (0.03, -0.03):
        ring = [on(0.05 + x, h, o) for x, h in circle(long / 2, drop / 2, drop * 0.3, 12)]
        m.poly(ring if o > 0 else ring[::-1], WHITE)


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
    for t in sheet(Polygon(ring)):
        m.poly([(x, y, p.z(x, y) + lift) for x, y in t], mat)


def painted(m, p, area, mat, marks, lift=0.035):
    """A sheet of asphalt with its paint in it: `marks` {colour of the road's paint: shape}."""
    marks = {k: g.intersection(area) for k, g in marks.items()}
    left = area.difference(unary_union(list(marks.values())))
    for shape, own in ((left, mat), *((g, paint_of(k)) for k, g in marks.items())):
        for g in areas(shape):
            for t in sheet(g):
                m.poly([(x, y, p.z(x, y) + lift) for x, y in t], own)


def paint_of(name):
    return ("asphalt", "painted_street", ROAD[name])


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


# --- the post office -------------------------------------------------------------------------


def spread(w, text, tall, s0, s1, z, mat, out, **font):
    """`text` with its letters far apart, so that it fills the wall from s0 to s1."""
    wide = [letters.word(c, tall, **font)[1] if c != " " else tall * 0.55 for c in text]
    gap = (s1 - s0 - sum(wide)) / (len(text) - 1)
    s = s0
    for c, one in zip(text, wide, strict=True):
        if c != " ":
            letters.write(w, c, tall, s + one / 2, z, mat, out, **font)
        s += one + gap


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


LIME = ("", "trim_d4cab6", "#d4cab6")  # the limestone of the post office, washed by the rain
MID_RED = material("brick", "#ae6a50")
GILT_BRONZE = ("metal", "trim_a07a3c", "#a07a3c")  # its doors and window bars
PATINA = ("metal", "trim_4f6659", "#4f6659")
BLIND = ("", "trim_cfcabd", "#cfcabd")
WHITE_ROOF = ("roof", "roof_d9d8d2", "#d9d8d2")
POST_MATS = {
    **MATS,
    "wall": MID_RED,
    "trim": LIME,
    "white": LIME,
    "gold": GILT_BRONZE,
    "green": PATINA,
    "blind": BLIND,
    "brown": ("wood", "door_5a3d2a", "#5a3d2a"),
    "cream": ("metal", "trim_ddd5c0", "#ddd5c0"),
    "cut": ("", "trim_8f8675", "#8f8675"),
}
POST_EAVE = 7.95  # the flat roof; the walls stand a little over it


def lit(w, s, half, foot, head, panes, depth=0.2, blind=0.55):
    """A tall window with bars of bronze and a pale blind behind its upper part."""
    hole = pane(s, half, foot, head)
    nx, nz = panes
    lines = [[(s - half + 2 * half * k / nx, foot), (s - half + 2 * half * k / nx, head)]
             for k in range(1, nx)]  # fmt: skip
    lines += [[(s - half, foot + (head - foot) * k / nz), (s + half, foot + (head - foot) * k / nz)]
              for k in range(1, nz)]  # fmt: skip
    w.bars(hole, lines, 0.045, "gold", depth, 0.08)
    if blind:
        w.flat(s - half, s + half, head - (head - foot) * blind, head, "blind", -depth + 0.02)
    return hole


def stone_case(w, s, half, foot, head, z):
    """A pale stone case: flat posts, a frieze, over it a curved pediment open in the middle with
    an urn in the gap."""
    for k in (-1, 1):
        q = s + k * (half + 0.2)
        w.slab(q - 0.2, q + 0.2, z(foot), z(head), 0.14, "trim")
    r = half + 0.55
    w.slab(s - r + 0.1, s + r - 0.1, z(head), z(head + 0.42), 0.18, "trim")
    w.slab(s - r, s + r, z(head + 0.42), z(head + 0.56), 0.34, "trim")
    for k in (-1, 1):
        arc = [(s + k * r * math.cos(t), z(head + 0.56) + 0.62 * math.sin(t)) for t in
               (math.radians(12 + 9 * i) for i in range(6))]  # fmt: skip
        w.raised(LineString(arc).buffer(0.09, cap_style="flat"), "trim", 0.3)
    c = w.at(s, 0, 0.12)[:2]
    turned(w.m, c, [(0.12, z(head + 0.56)), (0.05, z(head + 0.68)), (0.17, z(head + 0.95)),
                    (0.08, z(head + 1.1)), (0.0, z(head + 1.25))], LIME, 8)  # fmt: skip


def eagle(w, s, z0, wide):
    """An eagle in low relief with open wings."""
    for k in (-1, 1):
        wing = [
            (s, z0 + 0.2),
            (s + k * wide * 0.32, z0 + 0.12),
            (s + k * wide, z0 + 0.62),
            (s + k * wide * 0.92, z0 + 0.78),
            (s + k * wide * 0.4, z0 + 0.72),
            (s, z0 + 0.6),
        ]
        w.raised(Polygon(wing).buffer(0), "trim", 0.07)
        for i in (0.45, 0.62, 0.8):
            line = [(s + k * wide * i * 0.75, z0 + 0.2 + 0.3 * i), (s + k * wide * i, z0 + 0.72)]
            w.raised(LineString(line).buffer(0.02), "cut", 0.08)
    w.raised(Polygon(circle(s, z0 + 0.42, 0.17, 10)), "trim", 0.13)
    w.raised(Polygon(circle(s + 0.03, z0 + 0.76, 0.09, 8)), "trim", 0.13)


def post(m, p):
    """Seven bays of paired columns in pale stone between two brick ends, over steps as wide as the
    three doors."""
    site = post_site(m)
    face = partial(site.face, mats=POST_MATS)
    z = site.z
    c0, c1, floor, beam, top = 5.9, 34.3, 1.15, 6.75, 8.25
    one, deep = (c1 - c0) / 7, 0.75
    for s0, s1 in ((0.0, c0), (c1, site.len)):  # the brick ends: two blind arches each
        w = face((s0, 0), (s1, 0))
        half = w.len * 0.17
        holes = []
        for s in (w.len * 0.27, w.len * 0.73):
            spring, ring = 4.6, ring_of(s, z(4.6), half, half + 0.24)
            holes.append(sash(w, s, 0.46, z(2.75), z(4.55), (3, 4), "gold", stone="trim"))
            w.raised(ring.intersection(box(-9, z(spring), 99, z(99))), "band", 0.05)
            for k in (-1, 1):
                w.slab(s + k * (half + 0.12) - 0.14, s + k * (half + 0.12) + 0.14, z(4.45), z(4.72),
                       0.07, "trim")  # fmt: skip
                w.slab(s + k * (half + 0.06) - 0.05, s + k * (half + 0.06) + 0.05, z(1.1), z(4.45),
                       0.05, "band")  # fmt: skip
            w.slab(s - 0.14, s + 0.14, z(4.55 + half), z(5.0 + half), 0.09, "trim")
        plain(w, z(-0.9), z(top), holes)
        stripes(w, z(1.2), z(7.0))
        w.slab(0, w.len, z(-0.9), z(1.1), 0.12, "trim")
        w.slab(-0.05, w.len + 0.05, z(7.0), z(7.5), 0.08, "trim")
        w.slab(-0.25, w.len + 0.25, z(7.5), z(7.85), 0.32, "trim")
    post_middle(m, site, face, c0, c1, floor, beam, one, deep)
    post_stair(m, site, p, c0 + 2 * one, c1 - 2 * one, floor)
    with m.inferred():  # the ramp along the left of the front
        way = [(0.3, -3.3), (c0 + 1.6 * one, -3.3), (c0 + 1.6 * one, -1.0)]
        ramp(site, p, way, 0.65, floor)
    c = site.at(c0 + 1.4 * one, -6.6)
    mailbox(m, c, site.u, p.z(*c) + 0.03)
    c = site.at(-3.6, -3.6)
    g = p.z(*c)
    turned(m, c, [(0.3, g - 0.1), (0.24, g + 0.3), (0.12, g + 0.35), (0.09, g + 6),
                  (0.05, g + 12.5), (0.0, g + 12.6)], WHITE, 10)  # fmt: skip
    flag(m, c, g + 12.3, math.radians(35))
    missing(m, c, g + 10.7, math.radians(35))
    post_sides(m, site, face, top)
    post_back(m, site, face, p, top)
    post_roof(m, site, top)


def post_middle(m, site, face, c0, c1, floor, beam, one, deep):
    """The stone front: slim columns close before the wall, high windows, three bronze doors."""
    z = site.z
    for a, b in (((c0, 0), (c0, deep)), ((c1, deep), (c1, 0))):
        face(a, b).flat(0, deep, z(-0.9), z(beam), "trim")
    w = face((c0, deep), (c1, deep))
    holes = []
    for k in range(7):
        s = one * (k + 0.5)
        if k in (2, 3, 4):
            holes.append(lit(w, s, 1.02, z(4.1), z(6.05), (3, 2), 0.2, 0.0))
            d = pane(s, 0.95, z(floor), z(3.45))
            w.sheet(Polygon(d), "gold", -0.19)
            for q in (-0.48, 0.48):  # two shining leaves, a long pane in each
                w.slab(s + q - 0.45, s + q + 0.45, z(floor + 0.04), z(3.4), -0.12, "gold", -0.19)
                w.flat(s + q - 0.27, s + q + 0.27, z(floor + 0.4), z(3.15), "glass", -0.11)
            w.surround(d, 0.17, 0.1, "green", z(floor))
            w.slab(s - 1.25, s + 1.25, z(3.62), z(3.85), 0.24, "green")
            eagle_small(w, s, z(3.85))
            holes.append(d)
        else:
            holes.append(lit(w, s, 1.02, z(2.2), z(6.05), (3, 5)))
            w.slab(s - 1.12, s + 1.12, z(2.06), z(2.2), 0.1, "trim")
            w.flat(s - 1.02, s + 1.02, z(floor + 0.05), z(2.06), "wall", 0.02)
        w.slab(s - 1.15, s + 1.15, z(6.1), z(6.6), 0.05, "trim")
        for q in range(9):  # the key pattern over the window
            a = s - 1.05 + 0.24 * q
            w.slab(a, a + 0.05, z(6.22), z(6.48), 0.075, "trim")
            h = 6.43 if q % 2 else 6.22
            w.slab(a, a + 0.18, z(h), z(h + 0.05), 0.075, "trim")
    w.skin([(0, z(-0.9)), (w.len, z(-0.9)), (w.len, z(beam)), (0, z(beam))], holes, "trim", 0.2)
    site.block(c0, c1, -0.1, deep, -0.9, floor, LIME)  # the foot wall under the columns
    for k in range(1, 7):
        for d in (-0.36, 0.36):
            c = site.at(c0 + one * k + d, 0.3)
            column(m, c, 0.23, z(floor), z(beam), WHITE, 14)
            m.box(c, site.u, (0.27, 0.27), z(floor), z(floor + 0.12), LIME, True)
            for i in range(8):  # a ring of small leaves
                t = math.pi * i / 4
                u = (math.cos(t), math.sin(t))
                m.box((c[0] + 0.22 * u[0], c[1] + 0.22 * u[1]), u, (0.03, 0.06), z(6.2), z(6.52),
                      WHITE)  # fmt: skip
            m.box(c, site.u, (0.3, 0.3), z(beam - 0.14), z(beam), LIME, True)
    for s in (c0 + 0.3, c1 - 0.3):
        site.block(s - 0.27, s + 0.27, 0.05, deep, floor, beam, LIME)
    site.block(c0, c1, -0.02, deep, beam, 7.5, LIME, True)
    w = face((c0, -0.02), (c1, -0.02))
    n = 110
    for k in range(n):
        q = w.len * (k + 0.5) / n
        w.slab(q - 0.07, q + 0.07, z(7.36), z(7.5), 0.12, "trim")
    site.block(c0 - 0.05, c1 + 0.05, -0.4, deep, 7.5, 7.85, LIME, True)
    site.block(c0, c1, 0.1, 4.6, 7.8, 9.55, LIME)
    site.block(c0 + 0.6, c1 - 0.6, 2.2, 4.2, 9.5, 10.05, LIME)
    w = face((c0, 0.1), (c1, 0.1))
    spread(w, "UNITED STATES POST OFFICE", 0.52, 3.0, w.len - 3.0, z(8.35), "cut", 0.008)
    w.slab(-0.03, w.len + 0.03, z(9.43), z(9.57), 0.07, "cut")
    for s in (1.45, w.len - 1.45):
        eagle(w, s, z(8.2), 1.15)


def eagle_small(w, s, z0):
    """The spread eagle over a door."""
    for k in (-1, 1):
        wing = [(s, z0 + 0.05), (s + k * 0.12, z0 + 0.04), (s + k * 0.4, z0 + 0.28),
                (s + k * 0.12, z0 + 0.26), (s, z0 + 0.22)]  # fmt: skip
        w.raised(Polygon(wing), "green", 0.12)
    w.raised(Polygon(circle(s, z0 + 0.3, 0.06, 8)), "green", 0.14)


def post_stair(m, site, p, a, b, floor):
    """Seven steps before the three doors, two pairs of rails, a green lamp on a block at each end;
    beside them broken stones and bushes at the foot of the wall."""
    z = site.z
    for k in range(7):
        site.block(a, b, -0.1 - 0.34 * (k + 1), -0.1 - 0.34 * k + 0.02, -0.9,
                   floor - 0.17 * k - 0.002, STEP)  # fmt: skip
    for s in (a - 0.4, b + 0.4):
        site.block(s - 0.4, s + 0.4, -2.3, -0.1, -0.9, floor - 0.1, LIME)
        c = site.at(s, -1.7)
        for t in range(4):  # claws
            u = (math.cos(math.pi * t / 2 + 0.8), math.sin(math.pi * t / 2 + 0.8))
            bar(m, (*c, z(floor + 0.25)), (c[0] + 0.24 * u[0], c[1] + 0.24 * u[1], z(floor - 0.08)),
                0.035, PATINA)  # fmt: skip
        turned(m, c, [(0.1, z(floor)), (0.06, z(floor + 0.3)), (0.05, z(floor + 1.8)),
                      (0.12, z(floor + 1.95)), (0.0, z(floor + 1.96))], PATINA, 8)  # fmt: skip
        m.box(c, site.u, (0.15, 0.15), z(floor + 1.95), z(floor + 2.45),
              ("glass", "lamp_globe", "#f3eedf"))  # fmt: skip
        turned(m, c, [(0.28, z(floor + 2.45)), (0.1, z(floor + 2.65)), (0.0, z(floor + 2.8))],
               PATINA, 4, math.atan2(site.u[1], site.u[0]) + math.pi / 4)  # fmt: skip
    rail = ("metal", "trim_5a5540", "#5a5540")
    third = (b - a) / 3
    for s in (a + third - 0.3, a + third + 0.3, b - third - 0.3, b - third + 0.3):
        up, q = (*site.at(s, -0.15), z(floor + 0.9)), (*site.at(s, -2.5), z(0.85))
        bar(m, up, q, 0.025, rail)
        for t in (0.0, 0.5, 1.0):
            r = [up[i] + (q[i] - up[i]) * t for i in range(3)]
            m.box(r[:2], site.u, (0.022, 0.022), r[2] - 0.95, r[2], rail)
    stones = ("stone", "stone_aba8a1", "#aba8a1")
    laid(m, p, site.rect(b + 1.0, 42.6, -2.0, -0.15), stones, 0.05)
    with m.inferred():
        for t, r, h in ((29.0, 0.8, 1.5), (31.4, 0.9, 1.7), (33.6, 0.8, 1.4), (36.0, 1.3, 2.8),
                        (38.6, 1.35, 3.0), (41.2, 1.3, 2.9)):  # fmt: skip
            c = site.at(t, -1.35)
            garden.bush(m, c, p.z(*c) - 0.05, r, h)


WEST, EAST_SIDE = (-2.7, 3.25, 28.0), (45.0, 2.4, 30.2)  # s, first d, last d


def crown(w, z, s0, s1, top):
    """The pale foot, the pale band and the cornice of a brick side."""
    w.slab(s0, s1, z(-0.9), z(1.1), 0.08, "trim")
    w.slab(s0, s1, z(7.0), z(7.4), 0.06, "trim")
    w.slab(s0, s1, z(7.4), z(7.75), 0.24, "trim")
    w.slab(s0, s1, z(top - 0.12), z(top), 0.05, "trim")


def post_sides(m, site, face, top):
    """Toward Bloomfield Avenue six tall windows and, near the corner, an entrance in a stone case;
    toward the lane a window in the same case, five tall ones and a door."""
    z = site.z
    s, d0, d1 = WEST
    w = face((s, d1), (s, d0))
    mid = w.len - 3.6
    holes = [lit(w, 1.9 + 2.95 * k, 0.72, z(2.4), z(6.1), (3, 5)) for k in range(6)]
    for k in range(6):
        w.slab(1.0 + 2.95 * k, 2.8 + 2.95 * k, z(6.1), z(6.32), 0.05, "trim")
        w.slab(1.05 + 2.95 * k, 2.75 + 2.95 * k, z(2.28), z(2.4), 0.09, "trim")
    door = pane(mid, 0.95, z(0.35), z(4.1))
    lines = [[(mid, z(0.3)), (mid, z(2.75))], [(mid - 1, z(2.75)), (mid + 1, z(2.75))]]
    lines += [[(mid + q, z(2.75)), (mid + q, z(4.1))] for q in (-0.6, -0.3, 0.0, 0.3, 0.6)]
    lines += [[(mid - 1, z(h)), (mid + 1, z(h))] for h in (3.2, 3.65)]
    w.bars(door, lines, 0.07, "gold", 0.2, 0.12)
    holes.append(door)
    plain(w, z(-0.9), z(top), holes, 0.2)
    crown(w, z, 0, mid - 1.4, top)
    crown(w, z, mid + 1.4, w.len, top)
    w.slab(mid - 1.4, mid + 1.4, z(7.0), z(7.4), 0.06, "trim")
    w.slab(mid - 1.4, mid + 1.4, z(7.4), z(7.75), 0.24, "trim")
    stone_case(w, mid, 0.95, -0.9, 4.15, z)
    for k in range(2):
        site.block(s - 0.4 * (2 - k), s, d1 - mid - 1.6, d1 - mid + 1.6, -0.9, 0.0 + 0.17 * (k + 1),
                   LIME)  # fmt: skip
    for q in (-1.75, 1.75):
        c = w.at(mid + q, 0, 0.22)[:2]
        m.box(c, site.u, (0.13, 0.13), z(2.9), z(3.4), ("glass", "lamp_globe", "#f3eedf"))
        turned(m, c, [(0.2, z(3.4)), (0.08, z(3.6)), (0.0, z(3.75))], IRON, 6)
        turned(m, c, [(0.0, z(2.7)), (0.15, z(2.88)), (0.16, z(2.92))], IRON, 6)
    a = (*site.at(s - 1.2, d1 - mid + 1.4), z(0.5))
    bar(m, (*site.at(s - 0.05, d1 - mid + 1.4), z(1.2)), a, 0.025, IRON)
    m.box(a[:2], site.u, (0.025, 0.025), z(-0.7), z(0.52), IRON)
    w = face((s, d0), (0.0, d0))
    plain(w, z(-0.9), z(top), [lit(w, 1.35, 0.4, z(2.4), z(6.1), (2, 5))], 0.2)
    crown(w, z, 0, w.len, top)
    w = face((0.0, d0), (0.0, 0.0))
    side = pane(1.6, 0.5, z(1.15), z(3.3))
    w.sheet(Polygon(side), "brown", -0.12)
    w.flat(1.35, 1.85, z(2.3), z(3.0), "glass", -0.11)
    plain(w, z(-0.9), z(top), [side], 0.2)
    crown(w, z, 0, 1.0, top)
    crown(w, z, 2.2, w.len, top)
    w.slab(1.0, 2.2, z(7.0), z(7.4), 0.06, "trim")
    site.block(-1.3, 0.0, 0.2, 2.6, -0.9, 1.15, STEP)
    s, d0, d1 = EAST_SIDE
    w = face((s, d0), (s, d1))
    holes = [lit(w, 2.3, 0.85, z(2.4), z(5.0), (3, 4))]
    stone_case(w, 2.3, 0.85, 2.3, 5.05, z)
    w.slab(1.3, 3.3, z(1.5), z(2.3), 0.1, "trim")
    w.slab(1.55, 3.05, z(1.65), z(2.15), 0.14, "cut")
    for k in range(5):
        t = 6.4 + 3.3 * k
        holes.append(lit(w, t, 0.75, z(2.4), z(6.1), (3, 5)))
        w.slab(t - 0.9, t + 0.9, z(6.1), z(6.32), 0.05, "trim")
        w.slab(t - 0.85, t + 0.85, z(2.28), z(2.4), 0.09, "trim")
    t = w.len - 3.4
    door = pane(t, 0.75, z(0.3), z(3.2))
    w.sheet(Polygon(door), "brown", -0.15)
    w.flat(t - 0.4, t + 0.4, z(1.6), z(2.6), "glass", -0.14)
    stone_case(w, t, 0.75, -0.9, 3.25, z)
    site.block(s, s + 0.9, d0 + t - 1.2, d0 + t + 1.2, -0.9, 0.28, LIME)
    w.slab(w.len - 1.2, w.len - 1.08, z(0.0), z(7.2), 0.14, "cream", 0.02)
    plain(w, z(-0.9), z(top), [*holes, door], 0.2)
    crown(w, z, 0, t - 1.2, top)
    crown(w, z, t + 1.2, w.len, top)
    w.slab(t - 1.2, t + 1.2, z(7.0), z(7.4), 0.06, "trim")
    w = face((site.len, d0), (s, d0))
    plain(w, z(-0.9), z(top), [], 0.2)
    crown(w, z, 0, w.len, top)
    w = face((site.len, 0), (site.len, d0))
    plain(w, z(-0.9), z(top), [], 0.2)
    crown(w, z, 0, w.len, top)
    c = site.at(43.4, 27.6)  # the tall chimney with its round metal hood
    m.box(c, site.u, (0.95, 0.95), z(7.0), z(15.0), MID_RED)
    m.box(c, site.u, (1.02, 1.02), z(14.2), z(14.6), LIME, True)
    m.box(c, site.u, (1.02, 1.02), z(15.0), z(15.2), LIME, True)
    for a in (0, 1):
        v = (site.u[0], site.u[1]) if a == 0 else site.v
        for k in (-1, 1):
            q = (c[0] + v[0] * 0.95 * k, c[1] + v[1] * 0.95 * k)
            m.box(q, v, (0.03, 0.4), z(12.6), z(13.7), IRON)
    turned(m, c, [(0.55, z(15.2)), (0.55, z(15.9)), (0.8, z(16.0)), (0.0, z(16.6))], IRON, 12)


def post_back(m, site, face, p, top):
    """The loading dock: a long flat canopy, over it a row of low wide windows, a platform with
    doors under it, vans that stand with their backs to it."""
    z = site.z
    with m.inferred():
        ring = [(34.2, 30.2), (8.3, 30.2)]
        w = face(*ring)
        one = w.len / 6
        holes = [lit(w, one * (k + 0.5), 1.5, z(5.5), z(6.9), (6, 3), blind=0) for k in range(6)]
        for k in range(4):
            q = w.len * (k + 0.5) / 4
            d = pane(q, 1.2, z(1.1), z(3.7))
            w.sheet(Polygon(d), "cream", -0.1)
            holes.append(d)
        plain(w, z(-0.9), z(top), holes, 0.2)
        w.slab(0, w.len, z(7.4), z(7.75), 0.2, "trim")
        site.block(8.3, 34.2, 30.2, 38.0, 4.55, 5.0, WHITE, True)
        site.block(8.3, 34.2, 30.2, 33.4, -0.9, 1.1, STEP)
        for s in (8.6, 17.1, 25.5, 33.9):
            site.block(s - 0.12, s + 0.12, 37.5, 37.74, -0.6, 4.6, WHITE)
        laid(m, p, site.rect(8.3, 34.2, 33.4, 38.0), ("asphalt", "drive_worn", "#66656a"), 0.03)
        for a, b in (((8.3, 30.1), (0.0, 30.1)), ((45.0, 30.2), (34.2, 30.2)),
                     ((0.0, 30.1), (0.0, 28.0)), ((0.0, 28.0), (-2.7, 28.0))):  # fmt: skip
            w = face(a, b)
            holes = []
            if w.len > 5:
                holes = [lit(w, w.len * k, 0.7, z(2.4), z(6.1), (3, 5)) for k in (0.3, 0.7)]
            plain(w, z(-0.9), z(top), holes, 0.2)
            crown(w, z, 0, w.len, top)
        if getattr(p, "props", None):
            for k in range(6):
                x, y = site.at(11.4 + 3.6 * k, 41.2)
                p.props.put("car_van", x, y, math.atan2(site.v[1], site.v[0]), 0.9, always=True)


def post_roof(m, site, top):
    """White, flat, with air ducts and fans; the box in the middle is white too."""
    z = site.z
    ring = [(0, 0.3), (0, 3.25), (-2.7, 3.25), (-2.7, 28), (0, 28), (0, 30.1), (45, 30.1),
            (45, 2.4), (site.len, 2.4), (site.len, 0.3)]  # fmt: skip
    outer = Polygon(ring).buffer(0.0)
    for t in cdt(outer):
        t = (
            t
            if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) > (t[1][1] - t[0][1]) * (t[2][0] - t[0][0])
            else t[::-1]
        )
        m.poly([(*site.at(*q), z(POST_EAVE)) for q in t], WHITE_ROOF)
    inner = list(outer.buffer(-0.35, join_style="mitre").exterior.coords)[:-1]
    rim = outer.difference(Polygon(inner))
    for t in cdt(rim):
        t = (
            t
            if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) > (t[1][1] - t[0][1]) * (t[2][0] - t[0][0])
            else t[::-1]
        )
        m.poly([(*site.at(*q), z(top)) for q in t], LIME)
    inner = inner if Polygon(inner).exterior.is_ccw else inner[::-1]
    for a, b in zip(inner, [*inner[1:], inner[0]], strict=True):
        a, b = site.at(*a), site.at(*b)
        m.poly([(*b, z(POST_EAVE)), (*a, z(POST_EAVE)), (*a, z(top)), (*b, z(top))], WHITE)
    site.block(16.2, 27.4, 17.4, 28.0, POST_EAVE - 0.1, 11.4, WHITE)
    grey = ("metal", "trim_b4b5b1", "#b4b5b1")
    with m.inferred():
        for s0, s1, d0, d1, h in (
            (13.0, 13.8, 9.0, 12.5, 1.8), (13.0, 28.0, 11.6, 12.4, 1.7),
            (8.0, 10.6, 15.0, 19.0, 2.2),
            (10.6, 16.2, 17.8, 18.6, 1.9), (27.4, 33.0, 17.4, 18.2, 1.9),
            (32.0, 34.6, 16.4, 22.0, 2.2),
            (36.0, 39.6, 12.0, 14.6, 2.2), (37.4, 38.2, 14.6, 20.4, 1.7),
            (37.0, 40.4, 18.6, 21.0, 1.7),
        ):  # fmt: skip
            site.block(s0, s1, d0, d1, POST_EAVE - 0.1, POST_EAVE + h, grey)
        for s, d in ((21.4, 9.4), (24.6, 13.6), (5.0, 22.0), (30.0, 25.0)):
            turned(m, site.at(s, d), [(0.35, z(7.9)), (0.35, z(8.5)), (0.6, z(8.6)), (0.0, z(9.0))],
                   grey, 10)  # fmt: skip


# --- the fire headquarters ---------------------------------------------------------------------


def blinded(w, s, half, foot, head, panes=(3, 4), key=False, share=0.5):
    """A window of two sashes in brown frames, a white blind behind its upper part."""
    hole = sash(w, s, half, foot, head, panes, "brown", key=key)
    w.flat(s - half, s + half, head - (head - foot) * share, head, "blind", -0.165)
    return hole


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
        for h, out in ((3.8, 0.1), (3.98, 0.17), (4.16, 0.25), (4.34, 0.34)):  # a long scroll
            w.slab(s - 0.15, s + 0.15, z(h), z(h + 0.2), out, "carved")
        for q in (-1.92, 1.92):
            w.slab(s + q - 0.2, s + q + 0.2, z(3.05), z(3.28), 0.05, "trim")
            w.slab(s + q - 0.22, s + q + 0.22, z(-0.8), z(0.95), 0.06, "trim")
    pair = [3.0, 6.85, 8.4, 11.6, 13.15, 17.3]
    for s in pair:
        holes.append(blinded(w, s, 0.56, z(5.35), z(7.95)))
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
        holes.append(sash(w, s, 0.2, z(6.6), z(7.5), (1, 2), "brown", key=False))
    plain(w, z(-0.8), z(top), holes, 0.2)
    stripes(w, z(1.0), z(8.3), 0.8)
    w.slab(0, w.len, z(8.4), z(8.9), 0.06, "trim")
    spread(w, "BLOOMFIELD FIRE HEADQVARTERS", 0.26, 6.0, 14.3, z(8.52), "worn", 0.066)
    for s in (0.6, 5.2, 9.98, 14.82, 19.6):  # black lanterns on the blocks between the gates
        c = w.at(s, 0, 0.24)[:2]
        w.slab(s - 0.05, s + 0.05, z(3.3), z(3.4), 0.24, "black")
        turned(m, c, [(0.0, z(2.95)), (0.09, z(3.05)), (0.14, z(3.5)), (0.0, z(3.51))],
               ("glass", "lamp_globe", "#f3eedf"), 6)  # fmt: skip
        turned(m, c, [(0.18, z(3.5)), (0.07, z(3.68)), (0.0, z(3.8))], IRON, 6)
    mid = w.len / 2
    w.slab(mid - 0.95, mid + 0.95, z(9.4), z(10.2), 0.05, "trim")  # a panel with a wreath
    w.raised(ring_of(mid, z(9.8), 0.19, 0.3, 12), "worn", 0.09)
    for k in (-1, 1):
        w.raised(LineString([(mid + k * 0.34, z(9.72)), (mid + k * 0.6, z(9.62)),
                             (mid + k * 0.84, z(9.86))]).buffer(0.05), "worn", 0.08)  # fmt: skip
    q = [w.at(mid + k, 0, 0.05)[:2] for k in (-1.1, 1.1)]
    c = ((q[0][0] + q[1][0]) / 2 + 0.0, (q[0][1] + q[1][1]) / 2)
    u = ((q[1][0] - q[0][0]) / 2.2, (q[1][1] - q[0][1]) / 2.2)
    m.box((c[0] + u[1] * -0.22, c[1] + u[0] * 0.22), u, (1.1, 0.2), z(top), z(top + 0.28), TAN)
    # the side on the plaza: two floors of windows and a bay in the middle that stands out
    f = site.len
    b0, b1, out = 12.1, 18.1, 0.5
    for s0, s1, d in ((0.0, b0, 0.0), (b0, b1, -out), (b1, f, 0.0)):
        w = fire_face((s0, d), (s1, d))
        holes = []
        if d:
            c = w.len / 2
            for q, half in ((-1.05, 0.32), (0.0, 0.55), (1.05, 0.32)):
                holes.append(blinded(w, c + q, half, z(6.1), z(7.85)))
            light = pane(c, 1.5, z(1.0), z(3.3))
            w.bars(light, [[(c + q, z(1)), (c + q, z(3.3))] for q in (-0.75, 0.0, 0.75)], 0.09,
                   "brown", 0.2, 0.1)  # fmt: skip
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
                holes.append(blinded(w, s - s0, 0.62, z(6.1), z(7.85)))
                w.slab(s - s0 - 0.13, s - s0 + 0.13, z(7.85), z(8.2), 0.05, "trim")
                if s in (6.6, 10.7, 19.35, 22.1, 24.9):
                    holes.append(blinded(w, s - s0, 0.68, z(1.15), z(3.75), key=True))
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
    fire_back(m, site, fire_face, top)
    fire_entrance(m, site, fire_face, top)
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):  # the cornice under the parapet
        if a == ring[3]:
            continue  # with the entrance
        w = Face(m, a, b, FIRE_MATS)
        w.slab(-0.3, w.len + 0.3, z(8.9), z(9.1), 0.22, "trim")
        w.slab(-0.45, w.len + 0.45, z(9.1), z(band), 0.42, "trim")
    ring_ = [(0, 0), (f, 0), (f, 20.3), (0, 20.3)]
    coping(site, ring_, 9.2, top, TAN)
    site.lid(0.2, f - 0.2, 0.2, 20.1, 9.25, GRAVEL)
    w = fire_face((b0, -out), (b1, -out))
    w.slab(-0.42, w.len + 0.42, z(9.1), z(band), 0.42, "trim")
    site.lid(b0, b1, -out, 0.3, top + 0.15, STONE)


def fire_back(m, site, face, top):
    """Behind: windows, a brick block a storey higher, the tall chimney with a band of stone."""
    z, f = site.z, site.len
    with m.inferred():
        w = face((f, 0), (f, 20.3))
        holes = [blinded(w, w.len * (k + 0.5) / 7, 0.62, z(h), z(h + t)) for k in (0, 5, 6)
                 for h, t in ((1.15, 2.4), (6.1, 1.75))]  # fmt: skip
        plain(w, z(-0.8), z(top), holes)
        w.slab(0, w.len, z(-0.8), z(0.95), 0.06, "trim")
        w.slab(0, w.len, z(8.4), z(8.9), 0.06, "trim")
        r = (27.7, 32.3, 5.1, 12.3)
        site.block(*r, -0.8, 13.45, TAN)
        site.block(r[0] - 0.08, r[1] + 0.08, r[2] - 0.08, r[3] + 0.08, 13.4, 13.52, STONE, True)
        site.lid(r[0] + 0.3, r[1] - 0.3, r[2] + 0.3, r[3] - 0.3, 13.53, GRAVEL)
        c = site.at(26.5, 10.6)
        m.box(c, site.u, (0.95, 0.95), z(9.0), z(18.6), TAN)
        m.box(c, site.u, (1.02, 1.02), z(17.7), z(18.0), STONE, True)
        m.box(c, site.u, (1.05, 1.05), z(18.55), z(18.7), STONE, True)
        silver = ("metal", "trim_c3c5c3", "#c3c5c3")
        for s0, s1, d0, d1, h in ((3.4, 7.4, 8.6, 10.2, 1.2), (7.0, 8.6, 6.4, 8.4, 1.3),
                                  (9.6, 12.4, 8.8, 10.6, 1.3), (13.0, 14.8, 7.0, 10.6, 1.4),
                                  (17.0, 20.6, 9.0, 11.4, 1.1)):  # fmt: skip
            site.block(s0, s1, d0, d1, 9.2, 9.25 + h, silver, True)
        for s, d, h in ((23.0, 15.0, 15.6), (24.2, 3.4, 14.4), (21.4, 17.2, 14.0)):  # masts
            turned(m, site.at(s, d), [(0.05, z(9.2)), (0.03, z(h)), (0.0, z(h))], IRON, 5)


def fire_entrance(m, site, face, top):
    """Toward Montgomery Street: three windows a storey, the bay with the entrance under an arched
    window on an iron balcony, five windows."""
    z, f, d = site.z, site.len, 20.3
    b0, b1 = BAY
    for s0, s1, n, low in ((f, b1, 3, 0.66), (b0, 0.0, 5, 0.58)):
        w = face((s0, d), (s1, d))
        holes = []
        for k in range(n):
            s = 0.15 + (w.len - 1.3) * (k + 0.5) / n + (1.0 if n == 3 else 0.0)
            holes.append(blinded(w, s, 0.6 if n == 3 else 0.52, z(6.1), z(7.85), key=k == n // 2))
            holes.append(blinded(w, s, low, z(1.15), z(3.75), key=True))
        plain(w, z(-0.8), z(top), holes, 0.2)
        w.slab(0, w.len, z(-0.8), z(0.95), 0.06, "trim")
        w.slab(0, w.len, z(8.4), z(8.9), 0.06, "trim")
        w.slab(-0.3 * (n == 3), w.len + 0.3 * (n == 5), z(8.9), z(9.1), 0.22, "trim")
        w.slab(-0.45 * (n == 3), w.len + 0.45 * (n == 5), z(9.1), z(9.3), 0.42, "trim")
        stripes(w, z(1.0), z(8.3), 0.8, (0,) if n == 3 else (1,))
    out = d + 0.6
    for a, b in (((b1, d), (b1, out)), ((b0, out), (b0, d))):
        face(a, b).flat(0, 0.6, z(-0.8), z(top + 0.4), "wall")
    w = face((b1, out), (b0, out))
    mid = w.len / 2
    door = pane(mid, 1.0, z(SILL), z(3.3))
    w.bars(door, [[(mid, z(SILL)), (mid, z(2.45))], [(mid - 1, z(2.45)), (mid + 1, z(2.45))]], 0.1,
           "brown", 0.2, 0.1)  # fmt: skip
    letters.write(w, "BLOOMFIELD", 0.17, mid, z(2.95), "trim", -0.14)
    letters.write(w, "FIRE HEADQUARTERS", 0.14, mid, z(2.68), "trim", -0.14)
    for k in (-1, 1):
        q = mid + k * 1.25
        w.slab(q - 0.25, q + 0.25, z(0), z(3.5), 0.14, "trim")
        c = w.at(mid + k * 1.95, 0, 0.2)[:2]
        w.slab(mid + k * 1.95 - 0.04, mid + k * 1.95 + 0.04, z(2.7), z(2.8), 0.2, "black")
        turned(m, c, [(0.0, z(2.3)), (0.09, z(2.4)), (0.14, z(2.85)), (0.0, z(2.86))],
               ("glass", "lamp_globe", "#f3eedf"), 6)  # fmt: skip
        turned(m, c, [(0.18, z(2.85)), (0.07, z(3.03)), (0.0, z(3.15))], IRON, 6)
    w.slab(mid - 1.5, mid + 1.5, z(3.5), z(3.95), 0.16, "trim")
    w.slab(mid - 1.65, mid + 1.65, z(3.95), z(4.12), 0.34, "trim")
    light = arch(mid, 0.72, z(5.0), z(7.95))
    lines = [[(mid + q, z(5)), (mid + q, z(7.95))] for q in (-0.36, 0.0, 0.36)]
    lines += [[(mid - 1, z(h)), (mid + 1, z(h))] for h in (5.6, 6.15, 6.7, 7.23)]
    w.bars(light, lines, 0.045, "brown", 0.2, 0.08)
    ring = ring_of(mid, z(7.23), 0.72, 1.0).intersection(box(-9, z(7.23), 99, z(99)))
    w.raised(ring, "band", 0.03)
    w.slab(mid - 0.13, mid + 0.13, z(7.9), z(8.35), 0.08, "trim")
    for h in (4.92, 5.9):
        w.slab(mid - 1.05, mid + 1.05, z(h), z(h + 0.05), 0.45, "black", 0.41)
    w.slab(mid - 1.05, mid + 1.05, z(4.86), z(4.92), 0.45, "black")
    for k in range(16):
        q = mid - 1.03 + 2.06 * k / 15
        w.slab(q - 0.011, q + 0.011, z(4.95), z(5.92), 0.44, "black", 0.42)
    for k in (-1.03, 1.03):
        bar(m, w.at(mid + k, z(5.93), 0.0), w.at(mid + k, z(5.93), 0.44), 0.022, IRON)
    plain(w, z(-0.8), z(top + 0.4), [door, light], 0.2)
    for s0, s1 in ((0, mid - 1.5), (mid + 1.5, w.len)):
        w.slab(s0, s1, z(-0.8), z(0.95), 0.06, "trim")
    w.slab(0, w.len, z(8.4), z(8.9), 0.06, "trim")
    w.slab(-0.25, w.len + 0.25, z(8.9), z(9.1), 0.22, "trim")
    w.slab(-0.4, w.len + 0.4, z(9.1), z(9.3), 0.42, "trim")
    site.block(b0, b1, d - 0.35, out, 9.4, top + 0.4, TAN)
    site.block(b0 - 0.05, b1 + 0.05, d - 0.4, out + 0.05, top + 0.38, top + 0.5, STONE, True)
    site.block(b0 + mid - 1.5, b0 + mid + 1.5, out, out + 1.1, -0.6, SILL, STEP)


def sheets():
    """The asphalt along that side and behind."""
    ring = Polygon(
        [
            (271.6, -500.3),
            (284.6, -498.9),
            (287.6, -520.0),
            (290.0, -543.0),
            (281.6, -545.6),
            (264.0, -549.0),
            (256.4, -541.6),
            (262.0, -537.0),
            (266.0, -533.0),
            (277.5, -533.0),
            (283.0, -520.0),
            (270.0, -511.0),
        ]
    )
    return ring.difference(footprint().buffer(0.02))


def fire_yard(m, p):
    """The ground on that side: asphalt along the wall to the back, places with blue lines before
    the entrance, a white and red sign, two round bushes, the retaining wall with its fence."""
    site = fire_site(m)
    ring = sheets()
    for g in getattr(ring, "geoms", [ring]):
        for t in sheet(g):
            m.poly([(x, y, p.z(x, y) + 0.04) for x, y in t], ("asphalt", "drive_worn", "#66656a"))
    blue = ("", "trim_2f62a8", "#2f62a8")
    for k in range(5):
        a, b = site.at(9.6 + 2.7 * k, 22.6), site.at(9.6 + 2.7 * k, 27.4)
        line = LineString([a, b]).buffer(0.06, cap_style="flat")
        laid(m, p, list(line.exterior.coords)[:-1], blue, 0.06)
    for k in (-1, 1):
        c = site.at(sum(BAY) / 2 + k * 2.9, 21.9)
        garden.bush(m, c, p.z(*c), 0.85, 1.5, garden.HEDGE)
    with m.inferred():
        way = [(285.0, -501.0), (287.9, -520.0), (290.3, -543.0)]
        for a, b in zip(way, way[1:], strict=False):
            n = round(math.dist(a, b) / 2.0)
            u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
            for k in range(n):
                e, g = ([a[i] + (b[i] - a[i]) * t / n for i in (0, 1)] for t in (k, k + 1))
                c = ((e[0] + g[0]) / 2, (e[1] + g[1]) / 2)
                h = p.z(*c) + 1.1
                m.box(c, u, (math.dist(e, g) / 2, 0.14), h - 1.6, h, PAVED)
                for t in (0.15, 1.0):
                    bar(m, (*e, h + t), (*g, h + t), 0.02, IRON)
                for j in range(8):
                    x = (e[0] + (g[0] - e[0]) * j / 8, e[1] + (g[1] - e[1]) * j / 8)
                    m.box(x, u, (0.01, 0.01), h, h + 1.0, IRON, top=False)
        c = site.at(7.4, 23.6)
        g = p.z(*c)
        m.box(c, site.u, (0.04, 0.04), g - 0.2, g + 1.9, IRON)
        w = Face(m, site.at(7.95, 23.66), site.at(6.85, 23.66), FIRE_MATS)
        w.slab(0, w.len, g + 0.95, g + 1.8, 0.03, "blind", back=-0.02)
        w.raised(Polygon(circle(w.len / 2, g + 1.55, 0.15, 12)), "red", 0.04)
        letters.write(w, "VISITOR", 0.14, w.len / 2, g + 1.2, "red", 0.035)
        letters.write(w, "PARKING", 0.14, w.len / 2, g + 1.02, "red", 0.035)


def fire_garden(m, p):
    """Before the south side: the broad sloping bed in bloom with the flag in its middle and tall
    cannas behind, the old bell in its black frame, the fireman between two brick blocks."""
    site = fire_site(m)
    bed = [(-1.6, -9.0), (2.6, -9.8), (7.4, -8.4), (7.6, -5.4), (3.4, -4.2), (-1.0, -4.6)]
    ring = [site.at(*q) for q in bed]
    garden.in_bloom(m, ring, p.z)
    for s in (0.0, 1.5, 3.0, 4.5, 6.0):
        c = site.at(s, -4.95)
        garden.cannas(m, c, p.z(*c), 0.7, 12)
    c = site.at(3.0, -7.0)
    g = p.z(*c)
    turned(m, c, [(0.3, g), (0.12, g + 0.35), (0.09, g + 5), (0.05, g + 11), (0.0, g + 11.1)],
           WHITE, 10)  # fmt: skip
    flag(m, c, g + 10.8, math.radians(20))
    missing(m, c, g + 9.2, math.radians(20))
    b = site.at(1.6, -3.0)
    g = p.z(*b)
    for k in (-1.0, 1.0):
        for q in (-0.35, 0.35):
            foot = (*site.at(1.6 + k, -3.0 + q), g - 0.1)
            bar(m, foot, (*site.at(1.6 + k, -3.0), g + 1.55), 0.045, IRON)
    m.box(b, site.u, (1.08, 0.06), g + 1.5, g + 1.62, IRON, True)
    turned(m, b, [(0.0, g + 0.5), (0.5, g + 0.5), (0.46, g + 0.6), (0.33, g + 0.92),
                  (0.27, g + 1.3), (0.12, g + 1.48), (0.0, g + 1.5)], BELL, 14)  # fmt: skip
    laid(m, p, site.rect(8.6, 11.8, -3.6, -0.3), PAVED)
    c, g = site.at(10.2, -1.6), p.z(*site.at(10.2, -1.6))
    m.box(c, site.u, (0.42, 0.42), g - 0.2, g + 0.75, TAN)
    m.box(c, site.u, (0.47, 0.47), g + 0.75, g + 0.85, STONE, True)
    fireman(m, site, c, g + 0.35)
    for k in (-1.15, 1.15):
        q = site.at(10.2 + k, -2.0)
        m.box(q, site.u, (0.32, 0.25), g - 0.2, g + 0.55, TAN)
        r = [
            (*site.at(10.2 + k + e, -2.0 + h), g + t)
            for e, h, t in (
                (-0.36, -0.29, 0.56),
                (0.36, -0.29, 0.56),
                (0.36, 0.27, 0.84),
                (-0.36, 0.27, 0.84),
            )
        ]
        m.poly(r, STONE)
        m.poly(r[::-1], STONE)
    with m.inferred():
        q = site.at(8.0, -10.2)
        m.box(q, site.u, (0.35, 0.25), p.z(*q) - 0.1, p.z(*q) + 1.25, ("metal", "trim_9aa09d",
              "#9aa09d"))  # fmt: skip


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


def fireman(m, site, c, g):
    """The stone fireman, his block's top at g + 0.5."""
    at = lambda k, d: (c[0] + site.u[0] * k + site.v[0] * d, c[1] + site.u[1] * k + site.v[1] * d)  # noqa: E731
    for k in (-0.13, 0.13):
        turned(m, at(k, 0), [(0.13, g + 0.5), (0.1, g + 0.9), (0.12, g + 1.3)], STONE, 8)
    coat = [(0.3, g + 1.0), (0.24, g + 1.5), (0.27, g + 1.85), (0.1, g + 2.0), (0.08, g + 2.05)]
    turned(m, c, coat, STONE, 10)
    hat = [(0.12, g + 2.03), (0.13, g + 2.2), (0.24, g + 2.24), (0.13, g + 2.3), (0.0, g + 2.42)]
    turned(m, c, hat, STONE, 10)
    for k in (-0.33, 0.33):
        m.box(at(k, -0.05), site.u, (0.07, 0.09), g + 1.15, g + 1.85, STONE)


def trees(p):
    """Four small dense trees on the strip of lawn between the post office and the avenue."""
    if "trees" in p.d and not getattr(p, "_civic", False):
        p._civic = True
        site = post_site(None)
        for d in (11.0, 15.2, 19.6, 24.0):
            p.d["trees"].append([*site.at(-5.2, d), 5.2, 1.7, p.d["kinds"].index("RedMaple")])


def build(m, p):
    trees(p)
    post(m, p)
    fire(m)
    apron(m, p)
    fire_garden(m, p)
    fire_yard(m, p)
