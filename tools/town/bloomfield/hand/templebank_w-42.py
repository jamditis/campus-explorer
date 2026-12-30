"""The narrow bank of 1912 at the bridge in Glen Ridge: four pale pilasters on a stone base carry
a whole entablature and a panelled parapet before a plain brick house of two floors, a door in a
wide frame, a half-round window over it. Five steps and a ramp with black rails lead to the door,
all trim is white, the foot of the front is bare stone, the sign, the shutters, the rail on the roof
and the blue spruce beside it: seen in the street, October 2026. The front and the south-west side
are measured on a
photograph of 1978-79 (National Register nomination), the side to the tracks with its white cellar
wall on photographs of July 2011 taken from the platform, the wing that stands out and the low
piece behind it on the aerial of 2020. UNVERIFIED: the rear, the last windows of the side to the
tracks, the way of the ramp, the cellar windows to the post office (how many, where), the places of
the lamp post, the notice board and the hydrant."""

import math
from pathlib import Path

import garden
import letters
import looks
import sides
from facade import Wall
from forms import turned
from shapely.geometry import Polygon
from shapely.ops import unary_union

ID = "1202455730"
AT, U, V = (-581.24, 385.54), (-0.8443, -0.5356), (0.5371, -0.8435)  # its corner at the bridge
WIDE, WING, STEP, REAR, LONG = 6.67, 7.2, 13.2, 23.6, 26.85
TOP, K = 64.93, 0.907  # the top of the parapet; metres to one of the photograph's
BRICK_LOW = 0.75  # over the ground at the front: the foot of the brick on the sides
SHUT = "#f0efea"
IRON = looks.paint("#232527", "metal")
LAMP = ("glass", "window_lamp", "#d9d3bd")
BLUE, RED = looks.paint("#1d3f8f", "metal"), looks.paint("#b3202e", "metal")
FLOOR, RISERS, LANDING = 0.86, 5, (1.95, 4.95, 1.5)  # the door over the ground; from, to, how deep
PAVED = ("concrete", "trim_c4bfb4", "#c4bfb4")
SPRUCE, OLD_TREE = (12.0, 2.1), (-590.6, 377.1)  # it stands in the scan as a tree of 7.8 m
NEEDLES = (
    "plaster",
    "BF_blue_spruce",
    "#5d7d84",
)  # the viewer paints lawns, shrubs and "needles" green


def spot(s, t):
    return AT[0] + U[0] * s + V[0] * t, AT[1] + U[1] * s + V[1] * t


def area(s0, s1, t0, t1):
    return [spot(s0, t0), spot(s1, t0), spot(s1, t1), spot(s0, t1)]


def footprint():
    return unary_union([Polygon(area(0, WIDE, 0, STEP + 0.1)), Polygon(area(0, WING, STEP, LONG))])


def green():
    """The strip of lawn beside it."""
    return Polygon(area(WIDE, WING + 1.2, 0.6, STEP))


def plaza():
    """The pavement before the door."""
    return Polygon(area(-1.6, WING + 2.6, -6.0, 0.4))


def front(w, g):
    """The stone front, `g` the pavement before it."""
    z, at = lambda h: g + h * K, w.len  # noqa: E731
    w.flat(0, at, g - 0.6, z(1.45), "base")
    w.flat(0, at, z(1.45), z(5.58), "wall")
    for a, b in ((0.0, 0.331), (0.659, 1.0)):
        w.slab(at * a, at * b, g - 0.6, z(1.4), 0.1, "base")
        w.slab(at * a, at * b, z(1.4), z(1.5), 0.14, "trim")
    for c in (0.044, 0.263, 0.737, 0.956):
        s, half = at * c, 0.25
        w.slab(s - half - 0.05, s + half + 0.05, z(1.5), z(1.62), 0.17, "trim")
        w.slab(s - half, s + half, z(1.62), z(5.3), 0.13, "trim")
        w.slab(s - half - 0.03, s + half + 0.03, z(5.3), z(5.38), 0.16, "trim")
        w.slab(s - half - 0.06, s + half + 0.06, z(5.44), z(5.58), 0.2, "trim")
        w.flat(s - half, s + half, z(5.38), z(5.44), "trim", 0.13)
    # the entablature, its dentils, the cornice, the parapet with its panels
    w.slab(-0.02, at + 0.02, z(5.58), z(6.12), 0.14, "trim")
    w.slab(-0.05, at + 0.05, z(5.8), z(5.85), 0.18, "trim")
    n = round(at / 0.17)
    for k in range(n):
        s = at * (k + 0.5) / n
        w.slab(s - 0.045, s + 0.045, z(6.12), z(6.22), 0.24, "trim")
    w.flat(0, at, z(6.12), z(6.22), "trim", 0.16)
    w.slab(-0.3, at + 0.3, z(6.22), z(6.42), 0.34, "trim")
    w.slab(-0.38, at + 0.38, z(6.42), z(6.52), 0.42, "trim")
    w.slab(0, at, z(6.52), TOP, 0.05, "trim", back=-0.35)
    w.slab(-0.05, at + 0.05, TOP - 0.1, TOP + 0.02, 0.12, "trim", back=-0.38)
    for a, b in ((0.03, 0.235), (0.26, 0.74), (0.765, 0.97)):
        w.flat(at * a, at * b, z(6.68), TOP - 0.2, "shade", 0.055)
        w.flat(at * a + 0.03, at * b - 0.03, z(6.68) + 0.03, TOP - 0.23, "trim", 0.06)
    door(w, z, g)
    lunette(w, at / 2, z(4.36), 0.8)


def door(w, z, g):
    s, foot = w.len / 2, g + FLOOR
    a, b, head, top = s - 0.75, s + 0.75, foot + 2.05, foot + 2.33
    for c, d in ((s - 1.09, a), (b, s + 1.09)):
        w.slab(c, d, g - 0.3, z(3.7), 0.24, "trim")
    w.slab(s - 1.09, s + 1.09, top, z(3.78), 0.24, "trim", back=0.0)
    w.slab(s - 1.16, s + 1.16, z(3.78), z(3.86), 0.32, "trim")
    w.slab(s - 1.26, s + 1.26, z(3.86), z(4.0), 0.44, "trim")
    w.flat(a, b, foot, head, "glass", 0.03)
    w.flat(a, b, head, top, "blue", 0.05)
    letters.write(w, "BANK", 0.13, s, head + 0.08, "white", 0.06)
    for c in (a, s - 0.07, s + 0.01, b - 0.06):
        w.flat(c, c + 0.06, foot, head, "door", 0.06)
    for q in (foot, foot + 0.95, head - 0.08):
        w.flat(a, b, q, q + (0.16 if q == foot else 0.07), "door", 0.06)
    for c in (s - 1.62, s + 1.62):  # black lanterns
        lantern(w, c, foot + 1.75)


def lantern(w, s, z):
    c, turn = w.at(s, 0, 0.2)[:2], math.atan2(w.u[1], w.u[0]) + math.pi / 4
    turned(w.m, c, [(0.0, z - 0.15), (0.09, z)], IRON, 4, turn)
    turned(w.m, c, [(0.08, z), (0.13, z + 0.32)], LAMP, 4, turn)
    turned(w.m, c, [(0.17, z + 0.32), (0.05, z + 0.46), (0, z + 0.55)], IRON, 4, turn)
    w.slab(s - 0.025, s + 0.025, z - 0.1, z - 0.05, 0.2, "iron")
    w.slab(s - 0.05, s + 0.05, z - 0.25, z + 0.05, 0.03, "iron")


def rail(w, a, b):
    """A black rail with its bars from a to b, (s, out, z) at its foot."""
    for up in (0.1, 0.5, 0.88):
        f = [w.at(a[0], a[2] + up, a[1]), w.at(b[0], b[2] + up, b[1]),
             w.at(b[0], b[2] + up + 0.045, b[1]), w.at(a[0], a[2] + up + 0.045, a[1])]  # fmt: skip
        w.m.poly(f, IRON)
        w.m.poly(f[::-1], IRON)
    n = max(1, round(math.dist(a, b) / 0.15))
    for k in range(n + 1):
        s, o, z = (p + (q - p) * k / n for p, q in zip(a, b, strict=True))
        thick = 0.025 if k in (0, n) else 0.009
        w.m.box(w.at(s, 0, o)[:2], w.u, (thick, thick), z - 0.05, z + 0.92, IRON)


def steps(w, g, p):
    """Five steps to a landing before the door, black rails, and at the left a ramp: along the
    front from the landing, then out to the pavement."""
    a, b, deep = LANDING
    floor = g + FLOOR
    out = lambda s, o: p.z(*w.at(s, 0, o)[:2])  # noqa: E731
    low = min(g, out(a, 6.0), out(b, 3.0)) - 0.5
    w.slab(a, b, low, floor, deep, "paved", under=False)
    drop, n = floor - out((a + b) / 2, deep + 1.3), RISERS - 1
    for k in range(n):
        w.slab(a + 0.5, b, low, floor - drop * (k + 1) / RISERS, deep + 0.31 * (k + 1), "paved",
               back=deep + 0.31 * k, under=False)  # fmt: skip
    end = deep + 0.31 * n
    for s in (a + 0.55, s_mid := (a + b + 0.5) / 2, b - 0.05):
        rail(w, (s, deep if s == s_mid else deep - 0.05, floor),
             (s, end, floor - drop * n / RISERS))  # fmt: skip
    rail(w, (b - 0.05, 0.3, floor), (b - 0.05, deep, floor))
    with w.m.inferred():
        far, wide, c = 5.4, 1.2, 0.1
        foot = out(c + wide / 2, far) + 0.03
        mid = floor - (floor - foot) * 0.28

        def slope(q):
            w.m.poly([w.at(s, z, o) for s, o, z in q], PAVED)
            for (s, o, z), (t, r, y) in zip(q, [*q[1:], q[0]], strict=True):
                w.m.poly([w.at(s, low, o), w.at(t, low, r), w.at(t, y, r), w.at(s, z, o)], PAVED)

        d = c + wide
        slope([(d, deep, mid), (a, deep, floor), (a, 0.28, floor), (d, 0.28, mid)])
        slope([(c, deep, mid), (d, deep, mid), (d, 0.28, mid), (c, 0.28, mid)])
        slope([(c, far, foot), (d, far, foot), (d, deep, mid), (c, deep, mid)])
        rail(w, (c + 0.04, 0.3, mid), (c + 0.04, deep, mid))
        rail(w, (c + 0.04, deep, mid), (c + 0.04, far, foot))
        rail(w, (d - 0.04, deep, mid), (d - 0.04, far, foot))
        rail(w, (d, deep - 0.04, mid), (a, deep - 0.04, floor))
        rail(w, (a, deep - 0.04, floor), (a + 0.55, deep - 0.04, floor))


def lunette(w, s, z, r):
    """A half round in a broad white frame, in three lights with small panes."""
    turn = [math.pi * k / 16 for k in range(17)]
    w.m.poly([w.at(s + r * math.cos(t), z + r * math.sin(t), 0.02) for t in turn], w.mats["glass"])
    sides.ring(w, s, z, r - 0.1, 0.2, "trim", n=16, out=0.06)
    w.slab(s - r - 0.14, s + r + 0.14, z - 0.12, z + 0.05, 0.1, "trim")
    for k in (-1, 1):
        c = s + 0.29 * k
        w.flat(c - 0.045, c + 0.045, z, z + math.sqrt(r * r - 0.29**2) - 0.04, "trim", 0.05)
    for c, high in ((s, r), (s - 0.5, 0.58), (s + 0.5, 0.58)):
        w.flat(c - 0.013, c + 0.013, z, z + high - 0.03, "trim", 0.04)
    for h in (0.27, 0.5):
        x = math.sqrt(r * r - h * h) - 0.05
        w.flat(s - x, s + x, z + h - 0.013, z + h + 0.013, "trim", 0.04)


def side(w, g, rows, top, foot, bands=((0.0, 1.0),)):
    """A brick wall over its white cellar. `rows`: [(s, z over `g`, kind, {more})]."""
    look = {"heads": "none", "panes": [3, 2, 3, 2]}
    low = g + BRICK_LOW
    w.flat(0, w.len, foot, low, "cellar")
    lo = [(s, kind, {"sill": z - BRICK_LOW} | q) for s, z, kind, q in rows if z < 2.7]
    hi = [(s, kind, {"sill": z - 3.1} | q) for s, z, kind, q in rows if z >= 2.7]
    sides.strip(w, low, g + 3.1, lo, look, 2)
    sides.strip(w, g + 3.1, top, hi, look, 2)


def crown(w, g, a=0.0, b=None):
    """The white cornice that goes on along the sides, under the brick parapet."""
    b = w.len if b is None else b
    w.slab(a, b, g + 5.65, g + 5.8, 0.18, "trim")
    w.slab(a, b, g + 5.8, g + 5.91, 0.28, "trim")


def build(m, p):
    known = looks.table(Path(__file__).parents[1])[ID]
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], OLD_TREE) > 1]
    house(m, p, known)
    c = spot(*SPRUCE)
    garden.cypress(m, c, p.z(*c) - 0.05, 2.7, 9.0, NEEDLES, 26, 34)
    with m.inferred():
        c = spot(6.1, -4.6)
        garden.lamp(m, c, p.z(*c))
        board(m, p)
        hydrant(m, spot(13.6, -1.3), p)


def board(m, p):
    """The white notice board on two posts."""
    c, white = spot(10.4, -1.5), looks.paint("#f1f1ee", "metal")
    z = p.z(*c)
    for s in (-0.55, 0.55):
        m.box((c[0] + U[0] * s, c[1] + U[1] * s), U, (0.04, 0.04), z - 0.4, z + 1.6, white)
    m.box(c, U, (0.51, 0.025), z + 0.7, z + 1.5, white, bottom=True)


def hydrant(m, c, p):
    """A red hydrant with a white top."""
    z, red, white = p.z(*c), looks.paint("#b3262a", "metal"), looks.paint("#efefec", "metal")
    turned(m, c, [(0.17, z - 0.1), (0.17, z + 0.05), (0.11, z + 0.07), (0.11, z + 0.52)], red, 10)
    turned(m, c, [(0.15, z + 0.52), (0.15, z + 0.57), (0.11, z + 0.68), (0.04, z + 0.74),
                  (0.03, z + 0.8), (0.0, z + 0.8)], white, 10)  # fmt: skip
    for way, out in ((U, 0.2), (V, 0.21)):  # its outlets
        m.box(c, way, (out, 0.055), z + 0.34, z + 0.45, red, bottom=True)


def house(m, p, known):
    mats = looks.mats(*known["wall"], known["trim"], "#dddbd4", known["trim"], known["base"])
    mats |= {
        "door": looks.paint(known["door"], "metal"),
        "sill": looks.paint(known["sill"]),
        "cellar": looks.paint("#e9e7e1"),
        "shade": looks.paint("#d3d1ca"),
        "blue": BLUE,
        "red": RED,
        "white": looks.paint("#ffffff"),
        "paved": PAVED,
        "iron": IRON,
        "shutter": looks.paint(SHUT, "wood"),
    }
    white = ("concrete", "roof_" + known["roof"][1:], known["roof"])
    g = p.z(*spot(WIDE / 2, -0.4))
    foot = min(p.z(*spot(s, t)) for s in (-0.3, WING + 0.3) for t in (0, STEP, LONG)) - 0.4
    top, low_top = TOP - 0.12, g + 4.0
    wall = lambda a, b: Wall(m, spot(*a), spot(*b), mats)  # noqa: E731
    front(wall((0, 0), (WIDE, 0)), g)
    steps(wall((0, 0), (WIDE, 0)), g, p)
    up, down = {"h": 1.25, "w": 0.85}, {"h": 1.55, "w": 0.85}
    # the side to the post office: the front piece, the wing's step, the wing, the low piece
    w = wall((WIDE, 0), (WIDE, STEP))
    row = [(t, z, "sash", q) for t in (1.35, 7.4, 11.5) for z, q in ((3.95, up), (1.05, down))]
    side(w, g, row, top, foot)
    with m.inferred():  # small and dark, in the white foot
        for t in (1.35, 7.4, 11.5):
            sides.flat_window(w, t, g + 0.1, 0.8, 0.38, {}, "sash", panes=False)
    letters.write(w, "BANK", 0.34, 1.75, g + 3.05, "blue", 0.05)
    w.slab(2.72, 3.12, g + 3.05, g + 3.22, 0.05, "blue")  # the two-coloured mark after it
    w.slab(2.72, 3.12, g + 3.22, g + 3.39, 0.05, "red")
    crown(w, g, 0.3)
    w = wall((WIDE, STEP), (WING, STEP))
    side(w, g, [], top, foot)
    crown(w, g)
    w = wall((WING, STEP), (WING, REAR))
    small = {"h": 0.85, "w": 0.7, "panes": [2, 1, 2, 1], "shutters": False}
    side(w, g, [(t, z, "sash", q) for t in (1.7, 5.0, 8.3) for z, q in ((3.95, up), (1.95, small))],
         top, foot)  # fmt: skip
    crown(w, g)
    side(wall((WING, REAR), (WING, LONG)), g, [], low_top, foot)
    with m.inferred():
        w = wall((WING, LONG), (0, LONG))
        side(w, g, [(3.6, 1.1, "sash", {"shutters": False})], low_top, foot)
    w = wall((WING, REAR), (0, REAR))
    w.flat(0, w.len, low_top - 0.3, top, "wall")
    crown(w, g)
    side(wall((0, LONG), (0, REAR)), g, [], low_top, foot)
    # to the tracks: from its rear to the front
    w = wall((0, REAR), (0, 0))
    at = lambda t: w.len - t  # noqa: E731
    bare = {"shutters": False}
    pair = bare | {"w": 2.3, "h": 1.75, "panes": [3, 3, 3, 3]}
    sash = bare | {"w": 0.95, "h": 1.6, "panes": [1, 1, 1, 1]}
    seen = [(at(1.7), 1.0, "sash", sash), (at(5.0), 1.15, "pair", pair),
            (at(1.7), 3.95, "sash", up | bare),
            (at(19.0), 1.3, "sash", bare | {"h": 1.3})]  # fmt: skip
    side(w, g, seen, top, foot)
    with m.inferred():
        for t in (6.2, 10.6, 15.0, 19.0):
            sides.flat_window(w, at(t), g + 3.95, 0.95, 1.25, {}, "sash")
        sides.flat_window(w, at(10.8), g + 1.2, 0.95, 1.4, {}, "sash")
    for t in (1.6, 6.4):  # the cellar's windows
        sides.flat_window(w, at(t), g - 0.35, 1.1, 0.6, {}, "sash", panes=False)
    crown(w, g, 0.0, w.len - 0.3)
    for t in (14.6, 21.2):  # white pipes
        w.slab(at(t) - 0.05, at(t) + 0.05, foot, top - 0.8, 0.1, "trim")
    roof(m, white, mats, top, low_top)
    c = spot(WIDE - 0.1, STEP - 0.45)
    m.box(c, V, (0.45, 0.4), top - 1.0, top + 0.85, mats["wall"])
    m.box(spot(3.3, 11.0), V, (0.9, 0.7), top - 0.5, top + 0.55, looks.paint("#8f9293", "metal"))
    for a, b in (((0.3, 4.2), (0.3, 0.7)), ((0.3, 0.7), (WIDE - 0.3, 0.7)),
                 ((WIDE - 0.3, 0.7), (WIDE - 0.3, 4.2))):  # fmt: skip
        w = wall(a, b)
        rail(w, (0, 0, top - 0.05), (w.len, 0, top - 0.05))


def roof(m, white, mats, top, low_top):
    """Flat white roofs behind brick parapets."""
    for ring, high in (
        (area(0, WIDE, 0, STEP), top),
        (area(0, WING, STEP, REAR), top),
        (area(0, WING, REAR, LONG), low_top),
    ):
        if not Polygon(ring).exterior.is_ccw:
            ring = ring[::-1]
        m.poly([(*q, high - 0.45) for q in ring], white)
        for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
            w = Wall(m, a, b, mats)
            t = [(q[0] - AT[0]) * V[0] + (q[1] - AT[1]) * V[1] for q in (a, b)]
            inner = max(t) < STEP + 0.1 and min(t) > STEP - 0.1  # the two roofs are one
            if inner or (max(t) < 0.1):
                continue
            w.slab(0, w.len, high - 0.5, high, 0.0, "wall", back=-0.25)
            Wall(m, b, a, mats).flat(0, w.len, high - 0.5, high, "wall", -0.25 + 0.5)
            w.slab(-0.03, w.len + 0.03, high, high + 0.07, 0.04, "cellar", back=-0.29)
