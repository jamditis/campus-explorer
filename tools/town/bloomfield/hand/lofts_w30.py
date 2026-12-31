"""The old brick works on Bloomfield Avenue, flats since 2007. The kit cannot draw it: the plan has
its block, which stands askew to the scan's grid, as a stair of boxes. The place of each body comes
from the 2020 aerial, set on the scan's outline; the south gable with its six bays, both storeys
of windows, the painted sign, the stone basement, the entrance house, the low brick wing and the
free-standing chimney are measured on a listing's public photograph. The Glen Ridge nomination
(1978-80, entry 310) has the recessed bays with segmental arches, the stone foundation and the
chimney. UNVERIFIED: the windows of the long sides and of the back, all but the end of the west
wing's front, its other walls, the red garage behind; the words on the sign are neutral ones."""

import math

import letters
import looks
from facade import Wall
from shapely.geometry import Polygon
from shapely.ops import unary_union

ID = "s-395_145"
AT, U, V = (-402.9, 133.25), (0.9724, -0.2334), (0.2334, 0.9724)  # the south-west corner
WIDE, LONG = 15.5, 25.2
FOOT, STONE, EAVES, PEAK = 43.0, 45.35, 54.5, 55.6  # heights over the sea
FLOORS = ((46.65, 49.7), (51.1, 53.75))  # sill and crown of both rows of windows
HALF, RISE, OUT = 0.88, 0.28, 0.16  # half a window, its arch, the piers before the recessed bays
SOUTH = [0.107, 0.274, 0.431, 0.589, 0.744, 0.9]  # the bays, shares of the wall
WING = [(-17.6, 8.1), (0, 8.1), (0, 24.2), (-3.5, 22.2), (-3.5, 20.6), (-9.5, 18.6), (-9.5, 17.4),
        (-17.6, 16.4)]  # fmt: skip
WING_TOP = 52.6
ENTRY = (-5.8, 0.0, 3.4, 8.1)
LOW = (WIDE, 23.4, 0.6, 7.6)
STACK = (21.8, 5.9)
GARAGE = [(-393.6, 164.7), (-390.0, 159.9), (-385.3, 163.4), (-388.9, 168.2)]
BRICK, OLD, DARK = ["brick", "#9c4f39"], ["brick", "#9c5a44"], "#27343a"
MATS = looks.mats(*BRICK, "#e6e3da", "#4b4f52", DARK, ["brownstone", "#7a584c"]) | {
    "roof": looks.paint("#5c6569"),
    "dark": looks.paint(DARK, "metal"),
    "metal": looks.paint("#8c9296", "metal"),
    "pale": looks.paint("#a9b4b9", "metal"),
    "ink": looks.paint("#dedbd2"),
    "sill": looks.paint("#77736b"),
    "head": looks.material("brick", "#a0604c"),
    "red": ("shingle", "roof_7d4a3c", "#7d4a3c"),
    "door": looks.paint("#e6e3da", "metal"),
    "teal": looks.paint("#1f4a4d", "metal"),
}


def spot(s, t):
    return AT[0] + U[0] * s + V[0] * t, AT[1] + U[1] * s + V[1] * t


def rect(s0, s1, t0, t1):
    return [spot(s0, t0), spot(s1, t0), spot(s1, t1), spot(s0, t1)]


def footprint():
    boxes = [rect(0, WIDE, 0, LONG), [spot(*q) for q in WING], rect(*ENTRY), rect(*LOW), GARAGE]
    return unary_union([Polygon(q).buffer(0) for q in boxes])


def bars(w, a, b, z0, z1, crown, mat="frame"):
    """The bars of a window: two sashes side by side of six panes over six, over them on the
    ground floor a light that goes across."""
    o, mid = -0.13, (a + b) / 2
    for s0, s1 in ((a, a + 0.1), (mid - 0.07, mid + 0.07), (b - 0.1, b)):
        w.flat(s0, s1, z0, z1, mat, o)
    w.flat(a, b, z0, z0 + 0.09, mat, o)
    w.flat(a, b, crown - RISE - 0.05, crown, mat, o)
    top = crown - RISE - 0.05
    if crown == FLOORS[0][1]:
        top -= 0.5
        w.flat(a, b, top, top + 0.13, mat, o)
    half = (z0 + top) / 2
    w.flat(a, b, half - 0.035, half + 0.035, mat, o)
    for s0, s1 in ((a + 0.1, mid - 0.07), (mid + 0.07, b - 0.1)):
        for k in (1, 2):
            s = s0 + (s1 - s0) * k / 3
            w.flat(s - 0.012, s + 0.012, z0, top, mat, o - 0.005)
        for z in ((z0 + half) / 2, (half + top) / 2):
            w.flat(s0, s1, z - 0.012, z + 0.012, mat, o - 0.005)


def arch(w, a, b, crown, wide=0.4, out=0.02):
    """The brick that closes a straight hole to a low arch, and the arch of three rows on it."""
    mid, half = (a + b) / 2, (b - a) / 2
    r = (half * half + RISE * RISE) / (2 * RISE)
    line = [(mid + half * (k / 4 - 1), crown - r + math.sqrt(r * r - (half * (k / 4 - 1)) ** 2))
            for k in range(9)]  # fmt: skip
    for (s0, z0), (s1, z1) in zip(line, line[1:], strict=False):
        w.m.poly([w.at(s0, z0, 0.01), w.at(s1, z1, 0.01), w.at(s1, crown + 0.01, 0.01),
                  w.at(s0, crown + 0.01, 0.01)], w.mats["wall"])  # fmt: skip
        w.m.poly([w.at(s0, z0, out), w.at(s1, z1, out), w.at(s1, z1 + wide, out),
                  w.at(s0, z0 + wide, out)], w.mats["head"])  # fmt: skip


def side(m, a, b, mids, top, rows=FLOORS):
    """A wall of the works from the stone to `top`: windows in recessed bays between piers."""
    w = Wall(m, a, b, MATS)
    z = STONE
    w.flat(0, w.len, FOOT, STONE, "base", 0.05)
    w.m.poly([w.at(0, STONE, 0.05), w.at(w.len, STONE, 0.05), w.at(w.len, STONE), w.at(0, STONE)],
             w.mats["base"])  # fmt: skip
    for sill, crown in rows:
        holes = [(s - HALF, s + HALF, sill, crown) for s in mids]
        w.row(z, crown + 0.5, holes, 1, 0.16, "pane")
        z = crown + 0.5
        for h in holes:
            bars(w, *h[:2], sill, crown, crown)
            arch(w, *h[:2], crown)
            w.slab(h[0] - 0.05, h[1] + 0.05, sill - 0.15, sill, 0.08, "sill")
    w.flat(0, w.len, z, top, "wall")
    edges = [0, *((p + q) / 2 for p, q in zip(mids, mids[1:], strict=False)), w.len]
    for k, s in enumerate(edges):
        s0, s1 = max(0, s - 0.3), min(w.len, s + 0.3)
        if k == 0:
            s1 = mids[0] - HALF - 0.12
        if k == len(edges) - 1:
            s0 = mids[-1] + HALF + 0.12
        w.slab(s0, s1, STONE, top, OUT, "wall")
    return w


def cellar(w, openings):
    """What stands in the stone foot of the south wall: low windows and a door under flat arches of
    brick, and a hatch without one."""
    for s, z0, kind in openings:
        a, b, crown, rise = s - 0.5, s + 0.5, STONE - 0.42, 0.13
        if kind == "hatch":
            w.slab(a, b, z0, STONE - 0.12, 0.08, "teal")
            w.flat(a + 0.3, b - 0.3, z0 + 0.5, z0 + 0.72, "ink", 0.09)
            continue
        line = [(a + (b - a) * k / 8, crown - rise * (k / 4 - 1) ** 2) for k in range(9)]
        w.m.poly([w.at(a, z0, 0.06), w.at(b, z0, 0.06), *(w.at(*q, 0.06) for q in line[::-1])],
                 w.mats["teal" if kind == "door" else "glass"])  # fmt: skip
        mat = "teal" if kind == "door" else "frame"
        if kind == "door":
            w.flat(a + 0.16, b - 0.16, z0 + 0.62, crown - rise - 0.08, "glass", 0.065)
        for s0, s1 in ((a, a + 0.08), (b - 0.08, b), (s - 0.025, s + 0.025)):
            w.flat(s0, s1, z0, crown - rise, mat, 0.075)
        w.flat(a, b, z0, z0 + 0.08, mat, 0.075)
        for (s0, h0), (s1, h1) in zip(line, line[1:], strict=False):
            for low, high, m_, o in ((-0.08, 0, mat, 0.08), (0, 0.27, "head", 0.09)):
                w.m.poly([w.at(s0, h0 + low, o), w.at(s1, h1 + low, o), w.at(s1, h1 + high, o),
                          w.at(s0, h0 + high, o)], w.mats[m_])  # fmt: skip


def main_block(m):
    c = [spot(0, 0), spot(WIDE, 0), spot(WIDE, LONG), spot(0, LONG)]
    south = side(m, c[0], c[1], [WIDE * k for k in SOUTH], EAVES)
    cellar(south, [(0.274 * WIDE, 44.25, "hatch"), (0.431 * WIDE, 44.0, "sash"),
                   (0.589 * WIDE, 43.9, "sash"), (0.744 * WIDE, 43.6, "door"),
                   (0.9 * WIDE, 43.7, "sash")])  # fmt: skip
    south.slab(0.2 * WIDE, 0.83 * WIDE, 49.98, 50.48, OUT + 0.03, "sign")
    for z in (49.96, 50.46):
        south.flat(0.2 * WIDE, 0.83 * WIDE, z, z + 0.05, "ink", OUT + 0.04)
    letters.write(south, "METAL POLISH WORKS", 0.26, 0.515 * WIDE, 50.1, "ink", OUT + 0.045, 1.35)
    with m.inferred():
        n = 10
        mids = [LONG * (k + 0.5) / n for k in range(n)]
        side(m, c[1], c[2], mids, EAVES)
        north = side(
            m, c[2], c[3], sorted(WIDE * (1 - k) for k in SOUTH), EAVES, ((47.3, 49.7), FLOORS[1])
        )
        west = Wall(m, c[3], c[0], MATS)
        west.flat(0, LONG, FOOT, EAVES, "wall")
        west.slab(0, LONG, EAVES - 0.4, EAVES, OUT, "wall")
    for w in (south, north):  # the low gable, with the brick panels set back between the piers
        with m.inferred(lambda mat, n=w is north: n):
            for o in (0.0, OUT):
                m.poly([w.at(0, EAVES, o), w.at(WIDE, EAVES, o), w.at(WIDE / 2, PEAK, o)],
                       MATS["wall"])  # fmt: skip
    over, thick = 0.55, 0.3
    k = (PEAK - EAVES) / (WIDE / 2)
    lo, hi = EAVES - over * k + 0.12, PEAK + 0.12
    for s0, z0, s1, z1 in ((-over, lo, WIDE / 2, hi), (WIDE / 2, hi, WIDE + over, lo)):
        a, b = -over, LONG + over
        q = [(*spot(s0, a), z0), (*spot(s1, a), z1), (*spot(s1, b), z1), (*spot(s0, b), z0)]
        m.poly(q, MATS["roof"])
        m.poly([(x, y, z - thick) for x, y, z in q[::-1]], MATS["dark"])
        m.poly([(*q[0][:2], z0 - thick), (*q[1][:2], z1 - thick), q[1], q[0]], MATS["dark"])
        m.poly([(*q[2][:2], z1 - thick), (*q[3][:2], z0 - thick), q[3], q[2]], MATS["dark"])
        p, r = (q[3], q[0]) if s0 < 0 else (q[1], q[2])
        m.poly([(*p[:2], lo - thick), (*r[:2], lo - thick), r, p], MATS["dark"])
    for s, t in ((9.6, 18.2), (9.1, 9.0)):  # the two skylights
        z = PEAK - abs(s - WIDE / 2) * k
        m.box(spot(s, t), U, (0.95, 1.1), z - 0.3, z + 0.45, MATS["pale"])


def entry_house(m):
    """The brick house with the hipped metal roof before the west side: the way in."""
    s0, s1, t0, t1 = ENTRY
    ring, top = rect(*ENTRY), 53.9
    w = Wall(m, ring[0], ring[1], MATS)
    a, b, z0, z1 = 2.05, 3.75, 50.75, 52.6
    door = (2.2, 3.6, 45.3, 47.7)
    w.row(FOOT, 48.0, [door], 1, 0.35, "pane")
    w.row(48.0, top, [(a, b, z0, z1)], 1, 0.14, "pane")
    arch(w, a, b, z1, 0.3)
    for q in ((a, a + 0.07, z0, z1), (b - 0.07, b, z0, z1), (a + 0.32, a + 0.4, z0, z1),
              (b - 0.4, b - 0.32, z0, z1), (a, b, z0, z0 + 0.07), (a, b, 51.6, 51.68),
              (a, b, z1 - RISE - 0.04, z1)):  # fmt: skip
        w.flat(*q, "trim", -0.1)
    for q in ((2.2, 2.32, 45.3, 47.7), (3.48, 3.6, 45.3, 47.7), (2.84, 2.96, 45.3, 47.7),
              (2.2, 3.6, 45.3, 46.1), (2.2, 3.6, 47.55, 47.7)):  # fmt: skip
        w.flat(*q, "door", -0.3)
    w.slab(0.4, 5.0, 49.4, 49.62, 1.2, "trim")  # the thin white roof over the door
    for s in (0.55, 4.85):
        at = w.at(s, 0, 1.05)
        m.box(at[:2], w.u, (0.06, 0.06), FOOT, 49.4, MATS["trim"])
    west = Wall(m, ring[3], ring[0], MATS)
    west.flat(0, west.len, FOOT, top, "wall")
    east = Wall(m, ring[1], ring[2], MATS)
    east.flat(0, east.len, WING_TOP, top, "wall")
    north = Wall(m, ring[2], ring[3], MATS)
    north.flat(0, north.len, WING_TOP - 0.2, top, "wall")
    for f in (w, west, north):
        f.slab(-0.12, f.len + 0.12, top - 0.35, top, 0.14, "trim")
        f.slab(-0.35, f.len + 0.35, top, top + 0.14, 0.4, "metal")
    o, ridge, z = 0.4, 55.05, top + 0.14
    a, b, c, d = rect(s0 - o, s1, t0 - o, t1 + o)
    p, q = spot((s0 + s1) / 2 - 0.4, (t0 + t1) / 2), spot((s0 + s1) / 2 + 0.4, (t0 + t1) / 2)
    for face in ((a, b, q, p), (b, c, q), (c, d, p, q), (d, a, p)):
        m.poly([(*e, ridge if e in (p, q) else z) for e in face], MATS["pale"])


def wing(m):
    """The west wing, flat, a white coping round it."""
    ring = [spot(*q) for q in WING]
    m.poly([(*q, WING_TOP - 0.25) for q in (ring[0], ring[1], ring[2], ring[3])], MATS["roof"])
    m.poly([(*q, WING_TOP - 0.25) for q in (ring[0], ring[3], ring[4], ring[5])], MATS["roof"])
    m.poly([(*q, WING_TOP - 0.25) for q in (ring[0], ring[5], ring[6], ring[7])], MATS["roof"])
    south = Wall(m, ring[0], spot(ENTRY[0], WING[0][1]), MATS)
    n = 4
    pitch = south.len / n
    low, mid = 45.6, 49.0
    with m.inferred(lambda mat: mat != MATS["metal"]):
        holes = [(pitch * k + 0.5, pitch * (k + 1) - 0.5, 46.0, 48.6) for k in range(n)]
        south.row(low - 1.5, mid, holes, 1, 0.25, "pane")
        for a, b, z0, z1 in holes:
            for s in (a, (2 * a + b) / 3 - 0.04, (a + 2 * b) / 3 - 0.04, b - 0.08):
                south.flat(s, s + 0.08, z0, z1, "frame", -0.2)
            south.flat(a, b, 47.9, 48.0, "frame", -0.2)
        up = [(a + 0.3, b - 0.3, 49.9, 51.2) for a, b, *_ in holes]
        south.mats = MATS | {"wall": MATS["metal"]}
        south.row(mid, WING_TOP, up, 1, 0.1, "pane")
        for a, b, z0, z1 in up:
            for s in (a, (a + b) / 2 - 0.04, b - 0.08):
                south.flat(s, s + 0.08, z0, z1, "trim", -0.05)
        south.slab(0, south.len, mid, mid + 0.2, 1.0, "trim")
        for a, b in zip(ring[2:], [*ring[3:], ring[0]], strict=True):
            w = Wall(m, a, b, MATS)
            k = max(1, round(w.len / 3.4)) if w.len > 3 else 0
            row = [(w.len * (i + 0.5) / k - 0.7, w.len * (i + 0.5) / k + 0.7) for i in range(k)]
            w.row(FOOT, 49.6, [(*q, 47.4, 49.2) for q in row], 1, 0.14, "pane")
            w.row(49.6, WING_TOP, [(*q, 50.2, 51.9) for q in row], 1, 0.14, "pane")
            for c, d in row:
                for z0, z1 in ((47.4, 49.2), (50.2, 51.9)):
                    w.flat((c + d) / 2 - 0.05, (c + d) / 2 + 0.05, z0, z1, "frame", -0.1)
                    w.flat(c, d, (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03, "frame", -0.1)
    for a, b in ((ring[0], spot(ENTRY[0], WING[0][1])),
                 *zip(ring[2:], [*ring[3:], ring[0]], strict=True)):  # fmt: skip
        Wall(m, a, b, MATS).slab(-0.05, math.dist(a, b) + 0.05, WING_TOP - 0.12, WING_TOP + 0.06,
                                 0.1, "trim", back=-0.35)  # fmt: skip
    for t in (12.5, 14.0, 17.0, 19.6, 21.4):  # the lights in the strip beside the works
        m.box(spot(-1.7, t), U, (0.55, 0.45), WING_TOP - 0.3, WING_TOP + 0.1, MATS["pale"])


def low_wing(m):
    """The low brick wing east of the works, and the old chimney that stands in it."""
    s0, s1, t0, t1 = LOW
    ring, top = rect(*LOW), 46.35
    mats = MATS | {"wall": looks.material(*OLD), "base": looks.material("fieldstone", "#80685c")}
    w = Wall(m, ring[0], ring[1], mats)
    hole = (4.3, 6.8, 44.55, 45.85)
    w.row(FOOT, top, [hole], 1, 0.15, "pane")
    w.flat(0, w.len, FOOT, 43.95, "base", 0.03)
    for s in (hole[0], (hole[0] + hole[1]) / 2 - 0.05, hole[1] - 0.1):
        w.flat(s, s + 0.1, *hole[2:], "frame", -0.12)
    for z in (hole[2], hole[3] - 0.09):
        w.flat(hole[0], hole[1], z, z + 0.09, "frame", -0.12)
    with m.inferred():
        for k in (1, 2):
            Wall(m, ring[k], ring[k + 1], mats).flat(0, math.dist(ring[k], ring[k + 1]), FOOT, top,
                                                     "wall")  # fmt: skip
    m.poly([(*q, top) for q in ring], MATS["roof"])
    for k in (0, 1, 2):
        e = Wall(m, ring[k], ring[k + 1], mats)
        e.slab(-0.05, e.len + 0.05, top - 0.12, top + 0.1, 0.1, "dark", back=-0.25)
    foot, head, z0, z1 = 1.1, 0.88, FOOT, 56.1
    at = lambda h, z: [(*spot(STACK[0] + i * h, STACK[1] + j * h), z)  # noqa: E731
                       for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # fmt: skip
    a, b = at(foot, z0), at(head, z1)
    for k in range(4):
        n = (k + 1) % 4
        m.poly([a[k], a[n], b[n], b[k]], mats["wall"])
    m.box(spot(*STACK), U, (head + 0.05, head + 0.05), z1, z1 + 0.1, MATS["dark"], bottom=True)


def garage(m):
    """The small building with the red-brown roof behind the works; its ridge runs north-west."""
    a, b, c, d = GARAGE
    low, top, peak = 45.0, 49.2, 50.9
    e, f = (tuple((p + q) / 2 for p, q in zip(*r, strict=True)) for r in ((a, b), (c, d)))
    wood = MATS | {"wall": looks.material("siding", "#cfc8b8")}
    with m.inferred(lambda mat: mat != MATS["red"]):
        for p, q in ((a, b), (b, c), (c, d), (d, a)):
            w = Wall(m, p, q, wood)
            if (p, q) == (a, b):
                w.row(low, top, [(0.6, 2.8, 46.4, 48.6), (3.2, 5.4, 46.4, 48.6)], 1, 0.1, "pane")
                for s0, s1 in ((0.6, 2.8), (3.2, 5.4)):
                    w.flat(s0, s1, 45.4, 48.6, "garage", 0.02)
            else:
                w.flat(0, w.len, low, top, "wall")
        m.poly([(*a, top), (*b, top), (*e, peak)], wood["wall"])
        m.poly([(*c, top), (*d, top), (*f, peak)], wood["wall"])
    drop = 0.18
    for p, q, r, s in ((b, c, f, e), (d, a, e, f)):  # each slope, a little past the wall
        w = Wall(m, p, q, wood)
        o, n = w.at(-0.3, top - drop, 0.35), w.at(w.len + 0.3, top - drop, 0.35)
        x, y = ((r[0] - s[0]) / math.dist(r, s) * 0.3, (r[1] - s[1]) / math.dist(r, s) * 0.3)
        hi = [(r[0] + x, r[1] + y, peak + 0.05), (s[0] - x, s[1] - y, peak + 0.05)]
        m.poly([o, n, *hi], MATS["red"])
        m.poly([n, o, *((*h[:2], h[2] - 0.1) for h in hi[::-1])], MATS["trim"])


def build(m, p):
    main_block(m)
    entry_house(m)
    wing(m)
    low_wing(m)
    garage(m)
