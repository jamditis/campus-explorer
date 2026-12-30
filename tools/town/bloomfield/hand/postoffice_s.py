"""The post office of 1936 in Glen Ridge: the frieze with its letters, the arched doorway, the
cupola, the ramp and the paving before the door, measured on a photograph (Glen_Ridge_PO_jeh.JPG on
Wikimedia Commons). The cornice and the frieze cross the gables too (the National Register). The
house itself is the one of its look (looks/-4_2.json). The middle of the front that stands forward,
the four windows and the half rounds of the flanks, the wide chimney at the back left corner, the
dark flat roof of the rear half and the open roof behind it: seen in the street and from the air,
October 2026. UNVERIFIED: the back wall with its dock, the posts of the open roof, the windows of
the south-west side, the place of the fir, the bushes, the letter box and the lamp post."""

import json
import math
from pathlib import Path

import garden
import houses
import letters
import looks
import sides
import towngreen
from facade import Wall
from forms import ring, turned
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapes import areas, cdt

ID = "s-594_351"
WHITE = looks.paint("#f3f2ed")
COPPER = ("metal", "trim_6f8f82", "#6f8f82")
GREEN = looks.paint("#34453e")
LOUVRE = looks.paint("#5b7a74")
SLAT = looks.paint("#38504b")
ARCH = looks.material("brick", "#8a5444")
PIPE = looks.paint("#33302e", "metal")
POLE = (-599.4, 368.7)  # the flagpole on the lawn, from the 2020 aerial
INK = looks.paint("#5b5d5e", "metal")
LAMP = ("glass", "window_lamp", "#d9d3bd")
UNSEEN = ("right", "back")
OPENINGS = ("trim", "window", "door", "garage")
RAMP = (4.5, 6.0, 7.2)  # its first leg, from and to along the front; how far before the wall
WORDS = (("UNITED", -2.32), ("STATES", -0.61), ("POST", 0.87), ("OFFICE", 2.32))
MIDDLE, FORTH = (0.284, 0.752), 0.1  # the downpipes; how far the wall between them stands out
CHIMNEY = (13.9, 20.72, 10.7)  # its place from the aerial of 2020, its top from the photograph
NO_TREE = (-581.9, 358.4)  # the scan's "tree" in the drive is this chimney
ASPHALT = ("asphalt", "drive_worn", "#66656a")
# the drive at the left and the yard behind it (aerial of 2020), x from the front, y to the left
DRIVE = [(-8.7, 22.6), (36, 22.6), (36, 27), (24, 30.8), (10, 30.2), (-8.7, 28.4)]
YARD = [(19.9, 16.6), (26.9, 16.6), (26.9, 9.5), (36, 10.5), (36, 22.7), (19.9, 22.7)]
DARK_ROOF = "#45474a"
NEEDLES = ("grass", "BF_dark_fir_shrub_mass", "#2c4030")
CONE = ("grass", "BF_cone_shrub_mass", "#41592c")
PLAN = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
ROW = next(b for b in PLAN if b["id"] == ID)


def spot(s, t):
    (x, y), (ux, uy) = ROW["at"], ROW["turn"]
    return x + ux * s - uy * t, y + uy * s + ux * t


def area(x0, x1, y0, y1):
    return Polygon([spot(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])


def footprint():
    """The house without the open roof behind it, under which the ground goes on; the asphalt."""
    return area(0.3, 19.2, 0.3, 21.2) | asphalt()  # the ground runs a little under the walls


def asphalt():
    """The drive and the yard behind the house."""
    return unary_union([Polygon([spot(*q) for q in zone]) for zone in (DRIVE, YARD)])


def plaza():
    """The path from the sidewalk to the steps, and the sidewalk at the foot of the ramp."""
    return (
        area(-9.0, 0.3, 8.6, 12.1)
        .union(area(-9.0, -6.7, 12.0, 21.5))
        .union(area(-9.5, -8.7, 21.5, 29.0))
    )


def green():
    """The lawn on both sides of it and of the drive, where the plan has asphalt."""
    lawn = area(-9.0, 0.3, 0.0, 21.5) | area(-8.7, 14.0, 21.0, 31.5)
    return lawn.difference(plaza() | asphalt())


def lights(w, a, b, c, d, cols, rows, out, wide=0.03):
    """The bars of a window from a to b and from c to d."""
    for k in range(1, cols):
        s = a + (b - a) * k / cols
        w.flat(s - wide / 2, s + wide / 2, c, d, "trim", out)
    for k in range(1, rows):
        z = c + (d - c) * k / rows
        half = wide if 2 * k == rows else wide / 2
        w.flat(a, b, z - half, z + half, "trim", out)


def windows(h, w, forth):
    """The wide white frames flush with the brick, the small panes, a stone lintel and sill."""
    flush = w
    (lo, hi), first = h.extent["w"], h.line(h.parts[0], "w")[0]
    for at, kind, more in h.look["windows"]["front"]["1"]:
        if kind != "tall":
            continue
        s, c = lo + (hi - lo) * at - first, h.low + h.base + more["sill"]
        mid = MIDDLE[0] < at < MIDDLE[1]
        w, inn = (forth, FORTH) if mid else (flush, 0.0)
        a, b, d, k = s - more["w"] / 2, s + more["w"] / 2, c + more["h"], 0.13
        for r in (
            (a - k, a + 0.02, c - k, d + k),
            (b - 0.02, b + k, c - k, d + k),
            (a, b, d - 0.02, d + k),
            (a, b, c - k, c + 0.02),
        ):  # white back to the glass, over the brick of the opening
            w.slab(*r, 0.05, "trim", back=-0.165 - inn)
        lights(w, a, b, c, d, 4, 6, -0.12 - inn)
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
        w.slab(a, a + 0.015, z, z + tall, 0.05, "trim", back=-0.16 - FORTH)
    a, b = s - door + 0.13, s + door - 0.13
    lights(w, a, b, z + 1.05, z + tall - 0.13, 3, 3, -0.11 - FORTH, 0.035)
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


def middle(h, w):
    """The wall between the downpipes stands a little before the rest: brick and its base round the
    openings."""
    z, low = h.low + h.base, h.low + h.parts[0].low - 0.95
    a, b = (w.len * k for k in MIDDLE)
    cuts, holes = [a], []
    for at, _, more in h.look["windows"]["front"]["1"]:
        if MIDDLE[0] < at < MIDDLE[1]:
            s = w.len * at
            c, d = s - more["w"] / 2, s + more["w"] / 2
            foot = more.get("sill", 0.0)
            holes.append((c, d, z + foot, z + foot + more["h"]))
            cuts += [c, d]
    cuts.append(b)
    for c, d in zip(cuts[::2], cuts[1::2], strict=True):
        w.slab(c, d, z, low, FORTH, "wall")
    for c, d, foot, top in holes:
        w.slab(c, d, z, foot, FORTH, "wall")
        w.slab(c, d, top, low, FORTH, "wall")
    w.slab(a, b, h.low - 0.6, z, FORTH, "base")


def half_round(w, s, z, r):
    """A small white half round with louvres in a gable."""
    n = 12
    w.m.poly([w.at(s + r * math.cos(math.pi * k / n), z + r * math.sin(math.pi * k / n), 0.02)
              for k in range(n + 1)], WHITE)  # fmt: skip
    sides.ring(w, s, z, r - 0.02, 0.1, "trim", n=n, out=0.05)
    w.slab(s - r - 0.1, s + r + 0.1, z - 0.08, z, 0.07, "trim")
    for k in range(1, 5):
        y = r * k / 5
        x = math.sqrt(r * r - y * y) - 0.04
        w.flat(s - x, s + x, z + y - 0.014, z + y + 0.014, "slat", 0.03)


def chimney(h):
    """The wide chimney at the back left corner, from the ground up."""
    x, y, top = CHIMNEY
    foot, brick, cap = h.ground(*h.xy(x, y + 1)) - 0.3, h.mats["wall"], looks.paint("#8b8074")
    h.m.box(h.xy(x, y), h.u, (0.55, 0.88), foot, h.low + top, brick)
    for up, k in ((0.0, 0.05), (0.14, 0.1)):
        h.m.box(h.xy(x, y), h.u, (0.55 + k, 0.88 + k), h.low + top + up, h.low + top + up + 0.14,
                brick, bottom=True)  # fmt: skip
    h.m.box(h.xy(x, y), h.u, (0.5, 0.8), h.low + top + 0.28, h.low + top + 0.36, cap)


def rear(h):
    """The open roof behind the house, dark with a white edge, over a dock before the back door."""
    dark, z = looks.paint(DARK_ROOF), h.low + 3.95
    for x0, x1, y0, y1 in ((19.5, 23.5, 5.5, 16.0), (23.5, 26.5, 7.0, 14.5)):
        for e, low, high, mat in ((0.0, z - 0.35, z, WHITE), (0.14, z, z + 0.02, dark)):
            ring = ((x0, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0, y1 - e))
            h.m.prism([h.xy(*q) for q in ring], low, high, mat, bottom=e == 0)
    with h.m.inferred():
        for x, y in ((23.2, 5.8), (23.2, 15.7), (26.2, 7.3), (26.2, 14.2)):
            c = h.xy(x, y)
            h.m.box(c, h.u, (0.1, 0.1), h.ground(*c) - 0.3, z - 0.35, WHITE)
        floor = h.low + h.base
        low = min(h.ground(*h.xy(x, y)) for x in (20, 23) for y in (6, 15)) - 0.4
        h.m.prism([h.xy(*q) for q in ((19.5, 7.6), (22.0, 7.6), (22.0, 13.9), (19.5, 13.9))],
                  low, floor, h.mats["floor"])  # fmt: skip
        drop = floor - h.ground(*h.xy(20.5, 6.8))
        n = max(1, math.ceil(drop / 0.18) - 1)
        for k in range(n):
            h.m.box(h.xy(20.4, 7.6 - 0.3 * k - 0.15), h.u, (0.7, 0.15), low,
                    floor - drop * (k + 1) / (n + 1), h.mats["floor"])  # fmt: skip


def beds(h, w, p):
    """Round and cone bushes, grasses beside the ramp and right of the steps, the fir at the right
    end, a notice board right of the door."""
    s = w.len * 0.52 + 2.35
    z = h.low + h.base + 1.2
    w.slab(s - 0.28, s + 0.28, z, z + 0.75, FORTH + 0.04, "trim")
    at = lambda s, o: w.at(s, 0, o)[:2]  # noqa: E731
    with h.m.inferred():
        for s, o, r, high in ((6.7, 2.4, 0.5, 0.8), (8.4, 2.9, 0.45, 0.7), (6.8, 4.6, 0.5, 0.75),
                              (15.6, 1.3, 0.5, 0.8), (17.0, 1.2, 0.45, 0.65),
                              (14.6, 3.0, 0.4, 0.55)):  # fmt: skip
            c = at(s, o)
            garden.bush(h.m, c, p.z(*c) - 0.05, r, high)
        for s, o, high in ((7.6, 2.5, 1.7), (14.2, 1.5, 1.6)):
            c = at(s, o)
            garden.cypress(h.m, c, p.z(*c) - 0.05, 0.62, high, CONE, 12, 10)
        for s, o in ((7.3, 3.8), (8.2, 4.2), (15.4, 2.6)):
            c = at(s, o)
            garden.grass(h.m, c, p.z(*c), 0.4, 0.9, looks.paint("#8d8a55"), looks.paint("#c9b98d"),
                         40)  # fmt: skip
        c = at(20.0, 4.2)
        garden.cypress(h.m, c, p.z(*c) - 0.05, 2.1, 11.0, NEEDLES, 24, 36)


def laid(m, shape, z, lift, mat):
    """A paving or a bed on the ground z(x, y), in pieces of a metre that follow it, its edge
    carried down into the ground. The plan's own ground is left out under it (`footprint`)."""
    x0, y0, x1, y1 = (math.floor(k) for k in shape.bounds)
    rim = shape.boundary
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for g in areas(box(x, y, x + 1, y + 1) & shape):
                for t in cdt(g):
                    m.poly([(*q, z(*q) + lift) for q in t], mat)
                    for a, b in zip(t, [*t[1:], t[0]], strict=True):
                        if rim.distance(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) < 1e-6:
                            m.poly([(*a, z(*a) - 0.6), (*b, z(*b) - 0.6), (*b, z(*b) + lift),
                                    (*a, z(*a) + lift)], mat)  # fmt: skip


def drive(h, p):
    """The asphalt of the drive and of the yard behind the house, laid on the ground of the plan."""
    laid(h.m, asphalt(), p.z, 0.025, ASPHALT)


def letter_box(m, c, u, z, colour):
    """A letter box on four legs with a round top, `u` the unit vector to the street."""
    side, mat, dark = (-u[1], u[0]), looks.paint(colour, "metal"), looks.paint("#16233c", "metal")
    at = lambda s, t, h: (c[0] + side[0] * s + u[0] * t, c[1] + side[1] * s + u[1] * t, h)  # noqa: E731
    for s in (-0.22, 0.22):
        for t in (-0.2, 0.2):
            m.box(at(s, t, 0)[:2], u, (0.03, 0.03), z - 0.1, z + 0.2, mat)
    arc = [(0.27 * math.cos(math.pi * k / 8), 1.0 + 0.27 * math.sin(math.pi * k / 8))
           for k in range(9)]  # fmt: skip
    ring = [(-0.27, 0.18), (0.27, 0.18), *arc]  # t, height
    m.poly([at(0.28, t, z + h) for t, h in ring[::-1]], mat)
    m.poly([at(-0.28, t, z + h) for t, h in ring], mat)
    for (a, b), (d, e) in zip(ring, [*ring[1:], ring[0]], strict=True):
        m.poly([at(0.28, a, z + b), at(0.28, d, z + e), at(-0.28, d, z + e), at(-0.28, a, z + b)],
               mat)  # fmt: skip
    m.box(at(0, 0.27, 0)[:2], side, (0.19, 0.012), z + 0.86, z + 0.98, dark, bottom=True)


def kerbside(h, p):
    """The blue letter box at the kerb and the dark lamp post before the right end of the front."""
    with h.m.inferred():
        c = h.xy(-11.6, 15.5)
        letter_box(h.m, c, (-h.u[0], -h.u[1]), p.z(*c), "#24508f")
        c = h.xy(-9.6, 3.2)
        garden.lamp(h.m, c, p.z(*c))


def pipes(h, w):
    """The two black downpipes."""
    for at in (0.284, 0.752):
        s = w.len * at
        w.slab(s - 0.06, s + 0.06, h.low - 0.2, h.low + h.parts[0].low - 0.15, 0.14, "pipe")
    a, b = h.parts[0].side("n")  # and one between the pairs of windows of the left flank
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"pipe": PIPE})
    s = w.len / 2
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
    w.mats = w.mats | {"slat": looks.paint("#b9bab6")}
    half_round(w, w.len / 2, z + 0.55, 0.55)


def black_flag(m, p):
    """The second, black flag under the other one, and the round concrete foot of the pole."""
    (x, y), z, way = POLE, p.z(*POLE), (0.82, 0.57)
    turned(m, POLE, [(0.55, z - 0.3), (0.55, z + 0.5), (0.0, z + 0.5)],
           ("concrete", "trim_b9b4a9", "#b9b4a9"), 18)  # fmt: skip
    top, black = z + 9.6 - 1.45, looks.paint("#1d1e20")
    for k in range(6):
        q = []
        for s, h in ((k, 0.0), (k + 1, 0.0), (k + 1, 0.85), (k, 0.85)):
            t = 1.4 * s / 6
            o = 0.1 * math.sin(t * 2.6) * min(1.0, t)
            q.append((x + way[0] * (t + 0.1) - way[1] * o, y + way[1] * (t + 0.1) + way[0] * o,
                      top - h - 0.1 * t))  # fmt: skip
        m.poly(q, black)
        m.poly(q[::-1], black)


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
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], NO_TREE) > 1]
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

    h.wall, roof = side, h.roof

    def dark(q):  # the rear half has a flat dark roof
        with h.painted({"colors": {"roof": DARK_ROOF}} if q.kind == "flat" else {}):
            roof(q)

    h.roof = dark
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(2)
    front = h.parts[0].side("w")
    w = Wall(m, h.xy(*front[0]), h.xy(*front[1]), h.mats | {"ink": INK, "pipe": PIPE})
    z = h.low + h.parts[0].low
    forth = Wall(m, w.at(0, 0, FORTH)[:2], w.at(w.len, 0, FORTH)[:2], w.mats)
    middle(h, w)
    w.slab(-0.05, w.len + 0.05, z - 0.95, z - 0.2, 0.07, "trim")
    forth.slab(w.len * MIDDLE[0], w.len * MIDDLE[1], z - 0.95, z - 0.2, 0.07, "trim")
    for word, at in WORDS:  # small, thin and wide apart
        for k, letter in enumerate(word):
            s = w.len * 0.52 + at + 0.205 * (k - (len(word) - 1) / 2)
            letters.write(
                forth, letter, 0.17, s, z - 0.68, "ink", 0.09, bold=False, face="DejaVu Serif"
            )
    pediment(h, "s")
    pediment(h, "n")
    windows(h, w, forth)
    doorway(h, forth)
    pipes(h, w)
    chimney(h)
    rear(h)
    beds(h, w, p)
    drive(h, p)
    kerbside(h, p)
    ramp(h, w, p)
    steps(h, w, p)
    towngreen.flagpole(m, p, POLE, 9.6, 0.5)
    black_flag(m, p)
    cupola(h)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
