"""The Center for Student Success, the west end of Schweitzer Hall on the lawn of Bloomfield's
campus: a link with an arched way through it, a red stair hall with a tall glass wall under a flat
metal roof, a low red entrance with a clock at the head of broad steps, a block of the same orange
tan brick as the link with a dark bracketed cornice to the campus, and a small wing in pale green
boards.

Heights, outlines, the landing and the steps are from the 2023 scan. Windows, doors and the clock of
the north side are measured on photographs of the college and the university (2007 to 2023). The
colours, the plain white roof edge and the bare foot of the south and east sides are as seen in the
street in October 2026. UNVERIFIED: the windows of the other sides, which repeat the north side's,
and the way's south end.
"""

import math

import garden
from facade import Wall
from houseparts import cased, clad, rod, win
from letters import write
from library import UNIT, flat
from looks import material
from quad import L_ANNEX, L_RING, LOW, PASS, RED_HALL, S_LINK, WHITE, long_wing, schweitzer
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapes import cdt
from techcenter import GLASS

RED = material("brick", "#a05a42")
MUSTARD = BUFF = material("brick", "#cf9858")  # an even light orange tan
BASE = ("square_block", "wall_85705c", "#85705c")  # brownstone
TAN, CAP = material("brick", "#c09262"), ("concrete", "trim_b9ad97", "#b9ad97")
BOARDS = ("siding", "wall_siding_b7bb97", "#b7bb97")
GREEN = ("plaster", "trim_69756b", "#69756b")  # the cornice
METAL, FRAME = ("metal", "trim_a7aba6", "#a7aba6"), ("metal", "trim_8d938f", "#8d938f")
PALE, IRON = ("plaster", "trim_efefea", "#efefea"), ("metal", "trim_2e2c2a", "#2e2c2a")
STEPS = ("concrete", "trim_b8ab98", "#b8ab98")
MATS = {"base": BASE, "case": FRAME, "sash": FRAME, "glass": GLASS, "trim": CAP, "pale": PALE,
        "iron": IRON, "metal": METAL, "green": GREEN, "step": STEPS}  # fmt: skip
PLINTH, FIRST, SECOND = 41.55, (42.35, 44.2), (46.0, 47.85)  # the base's top, the windows
TOP, ROOF = 50.0, 49.12  # the mustard block's
LINK, ARCH = 49.65, (43.0, 43.62)  # the link's top; where the arch springs, its crown
LANDING, DOOR = 41.6, 4.5
STEP_RING = (5.0, 12.4, 28.8, 33.7)


def mats(wall):
    return {**MATS, "wall": wall}


def pairs(middles, *storeys):
    return [win(s + t, 1.05, *z) for s in middles for t in (-0.75, 0.75) for z in storeys]


def arch(mid, half, foot):
    """The outline of the way's opening on a wall."""
    r = (half**2 + (ARCH[1] - ARCH[0]) ** 2) / (2 * (ARCH[1] - ARCH[0]))
    turn = math.asin(half / r)
    head = [(mid + r * math.sin(t), ARCH[1] - r + r * math.cos(t))
            for t in (turn - 2 * turn * k / 12 for k in range(13))]  # fmt: skip
    return Polygon([(mid - half, foot), (mid + half, foot), *head])


def opened(f, a, b, wall, mid, half, wins, top):
    """A wall with the way's arch in it and `wins` over it."""
    w = clad(f, a, b, mats(wall), [(44.1, top, "wall")], wins, wide=0.05)
    hole = arch(mid, half, LOW)
    for t in cdt(box(0, LOW, w.len, 44.1).difference(hole)):
        w.m.poly([w.at(*p) for p in t], wall)
    ring = arch(mid, half + 0.22, LOW).difference(hole)
    ring = ring.intersection(box(0, ARCH[0], w.len, 45))
    for t in cdt(ring):
        w.m.poly([w.at(*p, 0.02) for p in t], CAP)
    rim = [p for p in hole.exterior.coords[:-1] if p[1] > LOW]
    line = [(mid + half, LOW), *rim, (mid - half, LOW)]
    for p, q in zip(line, line[1:], strict=False):  # the depth of the arch
        w.m.poly([w.at(*p), w.at(*q), w.at(*q, -0.47), w.at(*p, -0.47)], wall)
    inner = box(mid - 1.1, LOW, mid + 1.1, ARCH[1])  # where the arch meets the way behind it
    for shape, turn in ((hole.difference(inner), 1), (inner.difference(hole), -1)):
        for t in cdt(shape):
            w.m.poly([w.at(*p, -0.45) for p in t][::turn], wall)
    w.slab(0, w.len, top, top + 0.12, 0.06, "pale", back=-0.3)


def way(f, ground):
    """The way through the link: its walls, ceiling and lantern."""
    e0, e1, n0, n1 = PASS
    n0, n1, top = n0 + 0.4, n1 - 0.45, ARCH[1]
    for a, b in (((e1, n1), (e1, n0)), ((e0, n0), (e0, n1))):
        w = Wall(f.m, f.at(*a), f.at(*b), {"wall": BUFF, "red": RED})
        w.flat(0, w.len, LOW, top, "wall")
        for k in range(1, 4):
            w.slab(w.len * k / 4 - 0.25, w.len * k / 4 + 0.25, LOW, top, 0.12, "red")
    f.face([(e0, n0, top), (e1, n0, top), (e1, n1, top), (e0, n1, top)], WHITE, (0, 0, -1))
    mid = (e0 + e1) / 2
    f.solid(mid - 0.02, mid + 0.02, 9.98, 10.02, 43.2, top, IRON)
    f.solid(mid - 0.14, mid + 0.14, 9.86, 10.14, 42.75, 43.15, PALE, True)
    f.solid(mid - 0.18, mid + 0.18, 9.82, 10.18, 43.15, 43.22, IRON, True)


def link(f, ground):
    m = f.m
    e0, e1, n1 = -3.4, 0.05, 11.2
    middle = (PASS[0] + PASS[1]) / 2
    upper = (45.2, 46.95)
    opened(f, (e1, n1), (e0, n1), BUFF, e1 - middle, 1.22,
           [win(1.2, 0.9, *upper), win(2.25, 0.9, *upper)], LINK)  # fmt: skip
    way(f, ground)
    f.face([(e0, 6.0, 49.1), (e1, 6.0, 49.1), (e1, n1, 49.1), (e0, n1, 49.1)], WHITE)
    with m.inferred():
        south = [win(s, 0.95, *z) for s in (1.2, 2.9, 4.3) for z in (upper, (48.2, 49.7))]
        opened(f, S_LINK[4], S_LINK[5], BUFF, middle - S_LINK[4][0], 1.22, south, 50.9)
        rows = [win(s, 0.95, *z) for s in (1.6, 4.0) for z in (FIRST, SECOND)]
        for a, b, wins in (((RED_HALL[0], 5.9), (-5.2, 5.9), []), ((-5.2, 5.9), S_LINK[4], rows),
                           ((e1, 6.0), (e0, 6.0), [])):  # fmt: skip
            clad(f, a, b, mats(BUFF), [(LOW if wins or a[0] < -6 else 49.1, 50.9, "wall")], wins)
    f.face([(*p, 50.72) for p in (S_LINK[4], S_LINK[5], (e1, 6.0), (-5.2, 6.0))], WHITE)
    # the stair's tower, over the way where it reaches it
    f.solid(-5.9, PASS[0] - 0.05, 0.25, 3.8, LOW, 44.0, BUFF)
    f.solid(-5.9, -2.3, 0.25, 3.8, 44.0, 52.3, BUFF, True)
    f.solid(-5.95, -2.25, 0.2, 3.85, 52.1, 52.33, WHITE, True)


def stair_hall(f):
    """The red hall with the tall glass wall, a band of glass under its roof."""
    m = f.m
    e0, e1, n0, n1 = RED_HALL
    w = Wall(m, f.at(e1, n1), f.at(e0, n1), mats(RED))
    s0, s1, z0, z1 = 0.6, 3.35, 44.75, 50.45
    band = (49.5, z1)
    holes = [box(s0, z0, s1, z1), box(s1, band[0], w.len, z1)]
    low = [(0.75, 1.75, *FIRST), (2.2, 3.2, *FIRST)]
    holes = unary_union([*holes, *(box(a, c, b, d) for a, b, c, d in low)])
    for t in cdt(box(0, PLINTH, w.len, z1).difference(holes)):
        m.poly([w.at(*p) for p in t], RED)
    w.slab(0, w.len, LOW, PLINTH, 0.08, "base")
    for h in low:
        cased(w, h, (1, 2), wide=0.05)
    w.flat(s0, s1, z0, z1, "glass", -0.1)
    for a, b in ((s0, s0 + 0.09), (s1 - 0.09, s1), (0.5 * (s0 + s1) - 0.11, 0.5 * (s0 + s1) + 0.11),
                 (s0 + 0.66, s0 + 0.72), (s1 - 0.72, s1 - 0.66)):  # fmt: skip
        w.slab(a, b, z0, z1, 0.0, "metal", back=-0.1)
    for z in (z0, 46.35, 47.95, 49.5, z1 - 0.1):
        w.slab(s0, s1, z, z + 0.1, 0.0, "metal", back=-0.1)
    w.slab(s0 - 0.12, s1 + 0.12, z0 - 0.17, z0, 0.1, "trim")
    w.flat(s1, w.len, *band, "glass", -0.1)
    w.slab(s1, w.len + 0.06, band[0] - 0.17, band[0], 0.08, "trim", back=-0.12)
    # the two sides: buff toward the entrance, red over the link
    west = Wall(m, f.at(e0, n1), f.at(e0, n0), mats(BUFF))
    west.flat(0, west.len, LOW, band[0] - 0.1, "wall")
    west.flat(0, 1.1, *band, "glass", -0.02)
    west.flat(0, 1.1, band[0] - 0.1, band[0], "trim")
    west.flat(1.1, west.len, band[0] - 0.1, z1, "wall")
    east = Wall(m, f.at(e1, n0), f.at(e1, n1), mats(RED))
    east.flat(0, east.len, LOW, z1, "wall")
    # the roof, lower toward the south, as the scan has it
    a, b, c, d = e0 - 0.4, e1 + 1.05, n0 - 0.1, n1 + 0.65
    top, foot = {c: 50.5, d: 51.0}, {c: 50.12, d: 50.6}
    f.face([(a, c, top[c]), (b, c, top[c]), (b, d, top[d]), (a, d, top[d])], WHITE)
    f.face([(a, c, foot[c]), (b, c, foot[c]), (b, d, foot[d]), (a, d, foot[d])], METAL, (0, 0, -1))
    for p, q, look in (((a, d), (b, d), (0, 1, 0)), ((a, c), (b, c), (0, -1, 0)),
                       ((a, c), (a, d), (-1, 0, 0)), ((b, c), (b, d), (1, 0, 0))):  # fmt: skip
        f.face([(*p, foot[p[1]]), (*q, foot[q[1]]), (*q, top[q[1]]), (*p, top[p[1]])], METAL, look)


def cornice(f, a, b):
    """The bracketed cornice of the front to the campus."""
    w = Wall(f.m, f.at(*a), f.at(*b), mats(MUSTARD))
    w.slab(-0.05, w.len + 0.05, 49.05, 49.72, 0.07, "green")
    w.slab(-0.4, w.len + 0.4, 49.72, TOP, 0.42, "green", back=-0.25)
    w.flat(0, w.len, ROOF, TOP, "green", -0.2)
    n = max(1, round(w.len / 0.72))
    for k in range(n + 1):
        s = 0.12 + (w.len - 0.24) * k / n
        w.slab(s - 0.06, s + 0.06, 49.36, 49.72, 0.32, "green", back=0.07)


def edge(f, a, b):
    """The low parapet of the other sides, a thin white line on it."""
    w = Wall(f.m, f.at(*a), f.at(*b), mats(MUSTARD))
    w.flat(0, w.len, 49.1, TOP - 0.13, "wall")
    w.slab(-0.04, w.len + 0.04, TOP - 0.13, TOP, 0.05, "pale", back=-0.25)
    back = Wall(f.m, f.at(*b), f.at(*a), mats(MUSTARD))
    back.flat(0, w.len, ROOF, TOP - 0.13, "wall", -0.2)


def block(w):
    """The mustard block and the long wing behind it."""
    fields = [(LOW, PLINTH, "base"), (PLINTH, 49.1, "wall")]
    front = [win(10.9 - e, 1.07, *SECOND, panes=(1, 2)) for e in (8.25, 6.75, 3.35, 1.87)]
    front += [win(10.9 - e, 1.07, *FIRST) for e in (3.35, 1.87)]
    n = len(L_RING)
    for i in range(n):
        a, b = L_RING[i], L_RING[(i + 1) % n]
        if a[1] == b[1] == 28.8:
            clad(w, a, b, mats(MUSTARD), fields, front, wide=0.05)
            cornice(w, a, b)
            continue
        long = math.dist(a, b)
        with w.m.inferred():
            count = int((long - 1.0) / 4.2)
            middles = [long * (k + 0.5) / count for k in range(count)] if count else []
            wins = pairs(middles, SECOND)
            shut = 19.6 if i == n - 1 else 99  # the low wing stands against this end
            wins += [q for q in pairs(middles, FIRST) if long - q.s < shut - 0.6 or shut == 99]
            if i == n - 1:
                wins = [q for q in wins if q.z0 > 45 or q.s > long - 19.0]
            bare = i < 5  # brick down to the ground, small windows of the basement in it
            if bare:
                wins += [win(s, 1.0, 40.3, 40.85, (2, 1)) for s in middles]
            field = [(LOW, 49.1, "wall")] if bare else fields
            clad(w, a, b, mats(MUSTARD), field, wins, wide=0.05)
            edge(w, a, b)
    for t in cdt(Polygon(L_RING)):
        w.m.poly([(*w.at(*p), ROOF) for p in t], WHITE)
    for e, q in ((7.0, 24.5), (5.8, 18.9), (6.2, 12.9)):
        w.solid(e - 1.2, e + 1.2, q - 0.9, q + 0.9, 49.1, 50.7, UNIT)


def low_wing(w):
    """The wing in green boards at the west end."""
    e0, e1, n0, n1 = L_ANNEX
    fields = [(LOW, PLINTH, "base"), (PLINTH, 45.6, "wall")]
    white = mats(BOARDS) | {"case": PALE, "sash": PALE}
    clad(w, (e1, n1), (e0, n1), white, fields, [win(2.3, 1.0, *FIRST)], wide=0.1)
    with w.m.inferred():
        clad(w, (e0, n1), (e0, n0), white, fields, [win(s, 1.0, *FIRST) for s in (2.2, 6.6)])
        clad(w, (e0, n0), (e1, n0), white, fields)
    for a, b in (((e1, n1), (e0, n1)), ((e0, n1), (e0, n0)), ((e0, n0), (e1, n0))):
        q = Wall(w.m, w.at(*a), w.at(*b), white)
        q.slab(-0.05, q.len + 0.05, 45.58, 45.8, 0.07, "case", back=-0.25)
        q.slab(0, 0.12, PLINTH, 45.6, 0.03, "case")
        q.slab(q.len - 0.12, q.len, PLINTH, 45.6, 0.03, "case")
    w.flats([(e0, e1, n0, n1)], 45.4, WHITE)


def clock(w, s, z, r=0.5):
    """The round clock with Roman figures as strokes; its hands turn with the viewer's time."""
    m = w.m
    ring = lambda q, out: [w.at(s + q * math.sin(t), z + q * math.cos(t), out)  # noqa: E731
                           for t in (-2 * math.pi * k / 28 for k in range(28))]  # fmt: skip
    rim, face = ring(r + 0.05, 0.12), ring(r, 0.13)
    back = ring(r + 0.05, 0.0)
    for k in range(28):
        n = (k + 1) % 28
        m.poly([back[k], back[n], rim[n], rim[k]], METAL)
    m.poly(rim, METAL)
    m.named("SW_clock_bloomfield_success_dial")
    m.poly(face, PALE)
    for h, text in enumerate(("XII", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X",
                              "XI")):  # fmt: skip
        t = math.radians(30 * h)
        at = s + 0.78 * r * math.sin(t), z + 0.78 * r * math.cos(t) - 0.05
        write(w, text, 0.1, *at, "iron", 0.135, 0.7, free=True)
    x, y, up = w.at(s, z, 0.14)
    centre = [round(x, 4), round(y - 7040.0, 4), round(up, 4)]
    axis = [round(w.n[0], 5), round(w.n[1], 5), 0]
    for hand, long, half, out in (("hour", 0.5, 0.022, 0.145), ("minute", 0.75, 0.015, 0.155)):
        about = {"id": "bloomfield_success", "hand": hand, "centre": centre, "axis": axis}
        m.named(f"CLOCK_bloomfield_success_{hand}", {"clock": about})
        shape = ((-half, -0.07), (half, -0.07), (half * 0.5, long * r), (-half * 0.5, long * r))
        m.poly([w.at(s + a, z + b, out) for a, b in shape], IRON)
    m.named(None)


def entrance(f, ground):
    """The low red front with the clock, its glass doors, the landing and the steps."""
    m = f.m
    e0, e1, n0, n1 = 5.2, 12.3, 28.0, 29.25
    f.solid(e0, e1, n0, n1, LOW, 45.02, RED)
    f.solid(e0 - 0.05, e1 + 0.05, n0, n1 + 0.05, 45.02, 45.12, CAP, True)
    f.solid(e0 - 0.12, e1 + 0.12, n0, n1 + 0.14, 45.12, 45.28, CAP, True)
    w = Wall(m, f.at(e1, n1), f.at(e0, n1), mats(RED))
    clock(w, 1.72, 44.5)
    s = DOOR
    w.flat(s - 1.0, s + 1.0, LANDING, 44.25, "pale", 0.02)
    w.flat(s - 0.88, s + 0.88, 43.82, 44.15, "glass", 0.03)
    for a in (s - 0.88, s + 0.04):  # two leaves with two panes
        for z0, z1 in ((LANDING + 0.3, LANDING + 1.0), (LANDING + 1.12, 43.6)):
            w.flat(a + 0.12, a + 0.72, z0, z1, "glass", 0.035)
        w.flat(a - 0.01, a + 0.01, LANDING, 43.72, "metal", 0.03)
    for a in (s - 0.12, s + 0.09):
        w.slab(a, a + 0.03, LANDING + 0.85, LANDING + 1.3, 0.1, "iron", back=0.06)
    w.slab(s - 1.65, s + 1.65, 44.26, 44.35, 0.38, "metal")
    for a in (2.75, 6.25):  # half round lamps
        ring = [w.at(a + 0.24 * math.sin(t), 0, 0.24 * math.cos(t))[:2]
                for t in (math.pi * (0.5 - k / 8) for k in range(9))]  # fmt: skip
        m.prism(ring[::-1], 43.8, 43.98, PALE, True)
    # the name on a white board, its head a flat arch
    head = [(1.45 * math.cos(t), 0.36 + 0.2 * math.sin(t))
            for t in (math.pi * k / 10 for k in range(11))]  # fmt: skip
    ring = [(-1.45, 0.0), (1.45, 0.0), *head]
    for grow, mat, out in ((1.03, METAL, 0.32), (1.0, PALE, 0.33)):
        m.poly([w.at(s + x * grow, 44.4 + y * grow, out) for x, y in ring], mat)
    rim = [w.at(s + x * 1.03, 44.4 + y * 1.03) for x, y in ring]
    for (a, b, z), (c, d, q) in zip(rim, rim[1:] + rim[:1], strict=True):
        far, near = (tuple(v + w.n[i] * 0.32 for i, v in enumerate(p)) for p in ((a, b), (c, d)))
        m.poly([(a, b, z), (c, d, q), (*near, q), (*far, z)], METAL)
    for text, z in (("CENTER FOR", 44.7), ("STUDENT SUCCESS", 44.48)):
        write(w, text, 0.15, s, z, "iron", 0.34)
    # the landing, eight steps, tan stone at their sides, iron rails
    a, b, _, far = STEP_RING
    f.solid(a + 0.7, b - 0.7, n1 - 0.05, 31.0, LOW, LANDING, STEPS)
    low = ground(*f.at((a + b) / 2, far + 0.3))
    count = 8
    for k in range(1, count + 1):  # the last one lies level with the walk
        n = 31.0 + 0.34 * (k - 1)
        f.solid(a + 0.7, b - 0.7, n - 0.02, n + 0.34, LOW, LANDING - (LANDING - low) * k / count,
                STEPS)  # fmt: skip
    for e in (a, b - 0.7):
        f.solid(e, e + 0.7, n1, far, LOW, 41.9, TAN)
        f.solid(e - 0.04, e + 0.74, n1, far + 0.04, 41.9, 42.02, CAP, True)
    foot = 31.0 + 0.34 * (count - 1)
    for e in (a + 0.85, (a + b) / 2 + 0.15, b - 0.85):
        for up in (0.5, 0.92):
            rod(f, (e, 31.0, LANDING + up), (e, foot, low + up), 0.022, IRON)
            rod(f, (e, 30.4, LANDING + up), (e, 31.0, LANDING + up), 0.022, IRON)
        for n, z in ((30.4, LANDING), (31.0, LANDING), ((31 + foot) / 2, (LANDING + low) / 2),
                     (foot, low)):  # fmt: skip
            f.solid(e - 0.022, e + 0.022, n - 0.022, n + 0.022, z - 0.1, z + 0.94, IRON)


def around(m, ground):
    """The low evergreen and the seats before it, as the photographs show them."""
    w = long_wing(m)
    for e, n, r, high in ((3.6, 30.0, 0.5, 0.75), (2.2, 30.0, 0.5, 0.75), (-1.0, 29.7, 0.45, 0.7),
                          (-2.9, 29.7, 0.45, 0.7), (8.6, 37.6, 1.1, 0.8)):  # fmt: skip
        at = w.at(e, n)
        garden.bush(w.m, at, ground(*at) - 0.04, r, high)
    for e in (1.0, 14.2):
        a, b = w.at(e, 35.6), w.at(e + 1.9, 35.6)
        garden.bench(w.m, a, b, ground(*a), garden.GREEN, 1)


def paving():
    """The floor of the way through, and the walk to it."""
    e0, e1, n0, n1 = PASS
    return schweitzer().ring(flat(e0, e1, n0 - 1.5, n1 + 5.2))


def build(m, ground):
    f, w = schweitzer(m), long_wing(m)
    link(f, ground)
    stair_hall(f)
    block(w)
    low_wing(w)
    entrance(w, ground)
