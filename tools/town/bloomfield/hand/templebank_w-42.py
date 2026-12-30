"""The narrow bank of 1912 at the bridge in Glen Ridge: four pale pilasters on a stone base carry
a whole entablature and a panelled parapet before a plain brick house of two floors, a door in a
wide frame, a half-round window over it. The front and the south-west side are measured on a
photograph of 1978-79 (National Register nomination), the side to the tracks with its white cellar
wall on photographs of July 2011 taken from the platform, the wing that stands out and the low
piece behind it on the aerial of 2020. The white trim and shutters, the raised landing with its
steps, the ramp and its rails, the lanterns, the sign, the rail on the roof and the blue spruce are
as seen in the street in December 2026. UNVERIFIED: the rear, the last windows of the side to the
tracks, the measures of the landing and the ramp."""

import math
from pathlib import Path

import garden
import looks
import sides
from facade import Wall
from forms import turned
from letters import fill, write
from shapely.geometry import Polygon
from shapely.ops import unary_union

ID = "1202455730"
AT, U, V = (-581.24, 385.54), (-0.8443, -0.5356), (0.5371, -0.8435)  # its corner at the bridge
WIDE, WING, STEP, REAR, LONG = 6.67, 7.2, 13.2, 23.6, 26.85
TOP, K = 64.93, 0.807  # the top of the parapet; metres to one of the photograph's
LANDING = 0.75  # over the pavement, the foot of the photograph's measures
BRICK_LOW = 0.75  # over the ground at the front: the foot of the brick on the sides
SHUT = "#efeee9"
BLUE_SPRUCE = ("", "trim_5a736f", "#5a736f")
SPRUCE = (9.6, 3.6)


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
    z, at = lambda h: g + LANDING + h * K, w.len  # noqa: E731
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
    door(w, z)
    lunette(w, at / 2, z(4.36), 0.8)


def door(w, z):
    s, foot = w.len / 2, z(0.22)
    a, b, head, top = s - 0.75, s + 0.75, z(2.62), z(3.14)
    for c, d in ((s - 1.09, a), (b, s + 1.09)):
        w.slab(c, d, z(0) - 0.3, z(3.3), 0.24, "trim")
    w.slab(s - 1.09, s + 1.09, top, z(3.62), 0.24, "trim", back=0.0)
    for k in range(5):  # small round ornaments over the door
        sides.ring(w, s + 0.34 * (k - 2), z(3.44), 0.05, 0.03, "shade", math.tau, 8, 0.25)
    w.slab(s - 1.16, s + 1.16, z(3.62), z(3.72), 0.32, "trim")
    w.slab(s - 1.26, s + 1.26, z(3.72), z(3.86), 0.44, "trim")
    w.flat(a, b, foot, head, "glass", 0.03)
    w.flat(a, b, head, top, "sign", 0.05)
    with w.m.inferred():
        fill(w, a, b, head, top, "trim", 0.06, "BANK", 0.55)
    with w.m.inferred():
        for c in (a, s - 0.05, s + 0.01, b - 0.07):
            w.flat(c, c + 0.07, foot, head, "door", 0.06)
        for q in (foot, z(1.15), head - 0.08):
            w.flat(a, b, q, q + (0.18 if q == foot else 0.08), "door", 0.06)
    for k in (-1, 1):
        lantern(w, s + 1.62 * k, z(2.75))


def lantern(w, s, z):
    """A black wall lantern."""
    c, iron = w.at(s, 0, 0.3)[:2], w.mats["iron"]
    turned(w.m, c, [(0.0, z - 0.14), (0.1, z)], iron, 6)
    turned(w.m, c, [(0.1, z), (0.15, z + 0.32)], w.mats["lamp"], 6)
    turned(w.m, c, [(0.2, z + 0.32), (0.05, z + 0.46), (0.0, z + 0.56)], iron, 6)
    w.slab(s - 0.02, s + 0.02, z - 0.12, z - 0.08, 0.3, "iron")


def rail(m, a, b, mat):
    """An iron rail with its bars from a to b, (s, t, z) at its foot."""
    for up in (0.1, 0.9):
        line = [(*spot(*a[:2]), a[2] + up), (*spot(*b[:2]), b[2] + up),
                (*spot(*b[:2]), b[2] + up + 0.05), (*spot(*a[:2]), a[2] + up + 0.05)]  # fmt: skip
        m.poly(line, mat)
        m.poly(line[::-1], mat)
    n = max(1, round(math.dist(a, b) / 0.15))
    for k in range(n + 1):
        s, t, z = (p + (q - p) * k / n for p, q in zip(a, b, strict=True))
        thick = 0.025 if k % 10 == 0 or k == n else 0.009
        m.box(spot(s, t), U, (thick, thick), z - 0.02, z + 0.94, mat)


def approach(m, p, mats, g):
    """The landing before the door, its steps to the street, the ramp beside them, iron rails."""
    z, out, a, b = g + LANDING + 0.22 * K, 1.9, 1.75, WIDE - 1.2
    stone, iron = mats["base"], mats["iron"]
    m.prism(area(0.1, b, -out, 0.0), g - 0.4, z, stone)
    foot = p.z(*spot((a + b) / 2, -out - 1.2))
    n = max(2, round((z - foot) / 0.16))
    for k in range(1, n):
        m.prism(area(a, b, -out - 0.32 * k, -out - 0.32 * (k - 1)), foot - 0.3,
                z - (z - foot) * k / n, stone)  # fmt: skip
    end = -out - 0.32 * (n - 1)
    rail(m, (b - 0.06, -0.1, z), (b - 0.06, -out, z), iron)
    for s in (a + 0.06, b - 0.06):
        rail(m, (s, -out, z), (s, end, foot), iron)
    far, lo, hi = -6.0, 0.1, a - 0.15
    low = p.z(*spot((lo + hi) / 2, far)) + 0.02
    top = [(*spot(lo, -out), z), (*spot(lo, far), low), (*spot(hi, far), low), (*spot(hi, -out), z)]
    m.poly(top, stone)
    for q, r in ((top[0], top[1]), (top[2], top[3])):
        side = [(q[0], q[1], g - 0.3), (r[0], r[1], g - 0.3), r, q]
        m.poly(side, stone)
        m.poly(side[::-1], stone)
    rail(m, (lo + 0.06, -0.1, z), (lo + 0.06, -out, z), iron)
    for s in (lo + 0.06, hi - 0.06):
        rail(m, (s, -out, z), (s, far, low), iron)


def around(m, p, mats, top):
    """The rail and the box on its roof, the spruce, the post office's notice, the hydrant."""
    iron = mats["iron"]
    ring = [(0.5, 1.2), (WIDE - 0.5, 1.2), (WIDE - 0.5, 9.0), (0.5, 9.0)]
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        n = max(1, round(math.dist(a, b) / 1.9))
        for k in range(n):
            q = spot(*(u + (v - u) * k / n for u, v in zip(a, b, strict=True)))
            m.box(q, U, (0.02, 0.02), top - 0.45, top + 0.75, iron)
        c, half = spot((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b) / 2
        for h in (0.35, 0.72):
            m.box(c, U if a[1] == b[1] else V, (half, 0.018), top + h, top + h + 0.035, iron,
                  bottom=True)  # fmt: skip
    m.box(spot(3.4, 12.0), U, (0.8, 0.8), top - 0.45, top + 0.5, looks.paint("#8d9092", "metal"))
    c = spot(*SPRUCE)
    p.d["trees"] = [q for q in p.d["trees"] if math.dist(q[:2], c) > 4]
    garden.cypress(m, c, p.z(*c), 2.3, 8.8, BLUE_SPRUCE, 18, 26)
    c = spot(12.6, -0.6)
    z = p.z(*c)
    for k in (-0.7, 0.7):
        m.box((c[0] + U[0] * k, c[1] + U[1] * k), U, (0.05, 0.05), z - 0.2, z + 1.6, mats["trim"])
    m.box(c, U, (0.8, 0.03), z + 0.75, z + 1.55, mats["trim"], bottom=True)
    for way in (1, -1):
        u, half = (U[0] * way, U[1] * way), 0.8
        o = c[0] + u[1] * 0.035, c[1] - u[0] * 0.035
        w = Wall(m, (o[0] - u[0] * half, o[1] - u[1] * half),
                 (o[0] + u[0] * half, o[1] + u[1] * half), mats)  # fmt: skip
        for k, words in enumerate(("PARKING FOR", "POSTAL VEHICLES", "& EMPLOYEES ONLY")):
            write(w, words, 0.095, half, z + 1.27 - 0.17 * k, "red", 0.01)
    c = spot(10.3, -4.6)
    z, red = p.z(*c), mats["red"]
    turned(m, c, [(0.14, z - 0.1), (0.14, z + 0.06), (0.09, z + 0.08), (0.09, z + 0.5)], red, 8)
    turned(m, c, [(0.13, z + 0.5), (0.11, z + 0.62), (0.03, z + 0.7), (0, z + 0.7)],
           mats["trim"], 8)  # fmt: skip
    m.box(c, U, (0.17, 0.05), z + 0.34, z + 0.45, red, bottom=True)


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
    w.slab(a, b, g + 5.77, g + 5.92, 0.18, "trim")
    w.slab(a, b, g + 5.92, g + 6.03, 0.28, "trim")


def build(m, p):
    known = looks.table(Path(__file__).parents[1])[ID]
    guess = {
        looks.material(*known["base"]),
    }
    with m.inferred(guess.__contains__):
        house(m, p, known)


def house(m, p, known):
    mats = looks.mats(*known["wall"], known["trim"], "#d9d5c9", known["trim"], known["base"])
    mats |= {
        "door": looks.paint(known["door"], "metal"),
        "sill": looks.paint(known["sill"]),
        "cellar": looks.paint("#d5d3ca"),
        "shade": looks.paint("#cfccc3"),
        "lamp": ("glass", "window_lamp", "#d9d3bd"),
        "iron": looks.paint("#1f2123", "metal"),
        "blue": looks.paint("#1f3f8f", "metal"),
        "red": looks.paint("#b5282c", "metal"),
        "shutter": looks.paint(SHUT, "wood"),
    }
    white = ("concrete", "roof_" + known["roof"][1:], known["roof"])
    g = p.z(*spot(WIDE / 2, -0.4))
    foot = min(p.z(*spot(s, t)) for s in (-0.3, WING + 0.3) for t in (0, STEP, LONG)) - 0.4
    top, low_top = TOP - 0.12, g + 4.0
    wall = lambda a, b: Wall(m, spot(*a), spot(*b), mats)  # noqa: E731
    front(wall((0, 0), (WIDE, 0)), g)
    up, down = {"h": 1.25, "w": 0.85}, {"h": 1.55, "w": 0.85}
    # the side to the post office: the front piece, the wing's step, the wing, the low piece
    w = wall((WIDE, 0), (WIDE, STEP))
    row = [(t, z, "sash", q) for t in (1.35, 7.4, 11.5) for z, q in ((3.95, up), (1.05, down))]
    side(w, g, row, top, foot)
    crown(w, g, 0.3)
    write(w, "BANK OF AMERICA", 0.26, 4.2, g + 3.02, "blue", 0.05)
    for k in range(3):  # its mark, a flag in stripes
        w.slab(6.45 + 0.09 * k, 6.95 + 0.09 * k, g + 3.0 + 0.11 * k, g + 3.07 + 0.11 * k, 0.05,
               "red" if k != 1 else "blue")  # fmt: skip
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
    approach(m, p, mats, g)
    around(m, p, mats, top)
    c = spot(WIDE - 0.1, STEP - 0.45)
    m.box(c, V, (0.45, 0.4), top - 1.0, top + 0.85, mats["wall"])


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
