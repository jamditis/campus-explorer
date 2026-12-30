"""The Children's Library, 90 Broad Street: Bloomfield's public library of 1927 (John F. Capen).

The front is read off a photograph of 1965 (New Jersey State Library, Digital Jerseyana,
dspace.njstatelib.org/handle/10929/31301), set straight by the 22 m between its corners: pilasters,
windows, columns, steps. Colours, the lettering and the north side are from photographs of 2010 and
2022 (commons.wikimedia.org: Bloomfield PL jeh.JPG; Bloomfield Historic District - Museum of the
Historical Society of Bloomfield.jpg). Where it stands and its roofs are from the 2023 scan.
UNVERIFIED: the windows of the wing behind and of the west side.
"""

import math

import letters
from forms import column
from looks import material
from openings import Face, arch, bar, circle, pane, plate, ring_of, slope
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ID = "1075610646"
LOW = 41.13
O, E, N = (-39.06, 11.41), (0.99567, -0.09298), (0.09298, 0.99567)  # noqa: E741
WEST, EAST, WIDE = 18.7, 33.3, 22.5  # the front block: its back, its front, its length
MID, RIDGE = WIDE / 2, (WEST + EAST) / 2
FLOOR = LOW + 1.6  # the top of the white basement, and of the steps
HEAD, EAVE = FLOOR + 4.6, FLOOR + 5.55  # of the pilasters, and the foot of the roof
TOP, PITCH = LOW + 11.4, 0.57
PORCH, HALF = 2.45, 3.35  # how far the porch stands out, half its width
WING = (0.0, WEST, 2.5, 20.0)  # west, east, south, north
BRICK = material("brick", "#81493b")
SOLDIER = material("brick", "#6f4136")
WHITE = ("", "trim_efece2", "#efece2")
GOLD = ("", "trim_b99a5e", "#b99a5e")
SLATE = ("shingle", "roof_71837a", "#71837a")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
STEP = ("concrete", "trim_a9a297", "#a9a297")
GLASS = ("glass", "window", "#2b3640")
FLAT = ("roof", "roof_3f4245", "#3f4245")
MATS = {"wall": BRICK, "trim": WHITE, "frame": WHITE, "white": WHITE, "glass": GLASS,
        "soldier": SOLDIER, "gold": GOLD, "black": IRON, "flat": FLAT}  # fmt: skip


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def rect(e0, e1, n0, n1):
    return [at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)]


def footprint():
    parts = [(WEST, EAST, 0, WIDE), WING, (EAST, EAST + PORCH, MID - HALF, MID + HALF)]
    return unary_union([Polygon(rect(*r)) for r in parts]).buffer(0.02)


def face(m, a, b):
    return Face(m, at(*a), at(*b), MATS)


def window(w, mid):
    """A round-headed window of many panes; a white panel under it, brick voussoirs over it."""
    half, foot, head = 0.74, FLOOR + 1.15, FLOOR + 3.7
    hole, spring = arch(mid, half, foot, head, 10), head - half
    lines = [[(mid + half * k / 2.5, foot), (mid + half * k / 2.5, spring)]
             for k in (-1.5, -0.5, 0.5, 1.5)]  # fmt: skip
    rows = 6
    lines += [[(mid - half, z), (mid + half, z)]
              for z in (foot + (spring - foot) * k / rows for k in range(1, rows + 1))]  # fmt: skip
    for r in (0.36, 0.7):
        lines.append([(mid + half * r * math.cos(t), spring + half * r * math.sin(t))
                      for t in (math.pi * k / 8 for k in range(9))])  # fmt: skip
    for k in range(1, 6):
        c, s = math.cos(math.pi * k / 6) * half, math.sin(math.pi * k / 6) * half
        lines.append([(mid + 0.36 * c, spring + 0.36 * s), (mid + c, spring + s)])
    w.bars(hole, lines, 0.035, depth=0.16, rim=0.07)
    ring = ring_of(mid, spring, half, half + 0.36).intersection(
        Polygon(pane(mid, 2, spring, head + 1))
    )
    w.raised(ring, "soldier", 0.015)
    for k in (-1, 1):
        w.slab(*sorted((mid + k * half, mid + k * (half + 0.36))), spring - 0.12, spring + 0.1,
               0.05, "white")  # fmt: skip
    key = [(mid - 0.07, head - 0.02), (mid + 0.07, head - 0.02), (mid + 0.12, head + 0.4),
           (mid - 0.12, head + 0.4)]  # fmt: skip
    w.raised(Polygon(key), "white", 0.06)
    w.slab(mid - half - 0.06, mid + half + 0.06, FLOOR, foot - 0.08, 0.03, "white")
    w.slab(mid - half - 0.12, mid + half + 0.12, foot - 0.08, foot, 0.09, "white")
    return hole


def small(w, mid):
    """One of the two narrow windows beside the door."""
    foot, head = FLOOR + 1.5, FLOOR + 2.85
    hole = pane(mid, 0.21, foot, head)
    rows = [[(mid - 1, z), (mid + 1, z)] for z in (foot + (head - foot) * k / 5 for k in range(5))]
    w.bars(hole, [[(mid, foot), (mid, head)], *rows], 0.03, depth=0.14, rim=0.05)
    w.surround(hole, 0.09, 0.03, "white")
    w.slab(mid - 0.4, mid + 0.4, foot - 0.14, foot - 0.02, 0.08, "white")
    w.slab(mid - 0.09, mid + 0.09, head + 0.09, head + 0.4, 0.06, "white")
    return hole


def door(w, mid):
    """Two glazed doors under a fanlight, in a white arch on pilasters."""
    half, spring = 0.86, FLOOR + 2.95
    hole, head = arch(mid, half, FLOOR, spring + half, 10), FLOOR + 2.4
    w.sheet(Polygon(pane(mid, half, FLOOR, head)), "white", -0.13)
    for s in (-1, 1):
        c = mid + s * 0.42
        w.flat(c - 0.24, c + 0.24, FLOOR + 0.42, head - 0.18, "glass", -0.12)
        for k in range(1, 6):
            z = FLOOR + 0.42 + (head - FLOOR - 0.6) * k / 6
            w.flat(c - 0.24, c + 0.24, z - 0.015, z + 0.015, "white", -0.11)
        w.flat(c - 0.015, c + 0.015, FLOOR + 0.42, head - 0.18, "white", -0.11)
    w.slab(mid - half, mid + half, head, spring, -0.06, "white", back=-0.16)
    fan = [[(mid, spring), (mid + half * math.cos(t), spring + half * math.sin(t))]
           for t in (math.pi * k / 6 for k in range(1, 6))]  # fmt: skip
    bow = [(mid + 0.4 * math.cos(t), spring + 0.4 * math.sin(t))
           for t in (math.pi * k / 8 for k in range(9))]  # fmt: skip
    w.bars(hole, [*fan, bow], 0.03, depth=0.16, rim=0.06)
    w.surround(hole, 0.3, 0.1, "white", foot=FLOOR)
    w.slab(mid - half - 0.36, mid - half, spring - 0.12, spring + 0.04, 0.16, "white")
    w.slab(mid + half, mid + half + 0.36, spring - 0.12, spring + 0.04, 0.16, "white")
    w.slab(mid - 0.1, mid + 0.1, spring + half, spring + half + 0.42, 0.14, "white")
    return hole


def pilaster(w, s, half=0.27):
    w.slab(s - half, s + half, FLOOR + 0.18, HEAD - 0.16, 0.12, "white", under=False)
    w.slab(s - half - 0.06, s + half + 0.06, FLOOR, FLOOR + 0.18, 0.18, "white", under=False)
    w.slab(s - half - 0.06, s + half + 0.06, HEAD - 0.16, HEAD, 0.18, "white")


def cellar(w, mids, low):
    """The white basement with a pair of low windows under each window."""
    holes = [pane(s, 0.72, FLOOR - 1.12, FLOOR - 0.42) for s in mids]
    for h in holes:
        s = (h[0][0] + h[1][0]) / 2
        cross = [[(s + d, FLOOR - 2), (s + d, FLOOR)] for d in (-0.36, 0.0, 0.36)]
        w.bars(h, [*cross, [(s - 1, FLOOR - 0.77), (s + 1, FLOOR - 0.77)]], 0.04, "white", 0.2)
    w.skin([(0, low), (w.len, low), (w.len, FLOOR), (0, FLOOR)], holes, "white", 0.2)
    w.slab(-0.1, w.len + 0.1, FLOOR - 0.14, FLOOR + 0.02, 0.1, "white")


def crown(w, s0=0.0, s1=None, end=0.45):
    """The white beam over the pilasters, a row of small blocks, and the cornice."""
    s1 = w.len if s1 is None else s1
    w.slab(s0 - 0.08 * (s0 == 0), s1 + 0.08 * (s1 == w.len), HEAD, HEAD + 0.62, 0.08, "white")
    e0, e1 = (end if s0 == 0 else 0), (end if s1 == w.len else 0)
    w.slab(s0 - e0 * 0.6, s1 + e1 * 0.6, HEAD + 0.62, HEAD + 0.74, 0.27, "white")
    w.slab(s0 - e0, s1 + e1, HEAD + 0.74, EAVE + 0.02, 0.45, "white")


def front(m):
    low = LOW - 0.8
    w = face(m, (EAST, 0), (EAST, WIDE))
    mids = [MID + d for d in (-8.95, -5.05, 5.05, 8.95)]
    holes = [window(w, s) for s in mids] + [small(w, MID + d) for d in (-2.1, 2.1)] + [door(w, MID)]
    w.skin([(0, FLOOR), (WIDE, FLOOR), (WIDE, EAVE), (0, EAVE)], holes, depth=0.16)
    for s in (0.27, MID - 7.0, MID - 3.08, MID + 3.08, MID + 7.0, WIDE - 0.27):
        pilaster(w, s)
    cellar(w, mids, low)
    crown(w, 0.0, MID - HALF)
    crown(w, MID + HALF, WIDE)


def sides(m):
    """The two gable ends: three windows between pilasters, a brick gable with an arched light."""
    low, deep = LOW - 0.8, EAST - WEST
    rise = TOP - 0.06
    for a, b in (((WEST, 0), (EAST, 0)), ((EAST, WIDE), (WEST, WIDE))):
        w = face(m, a, b)
        mids = [deep * k / 6 for k in (1, 3, 5)]
        light = arch(deep / 2, 0.62, EAVE + 0.75, EAVE + 2.3, 8)
        w.bars(light, [[(deep / 2, EAVE), (deep / 2, TOP)],
                       [(0, EAVE + 1.68), (deep, EAVE + 1.68)]], 0.05, depth=0.16)  # fmt: skip
        w.surround(light, 0.16, 0.05, "white")
        holes = [window(w, s) for s in mids]
        w.skin([(0, FLOOR), (deep, FLOOR), (deep, EAVE), (deep / 2, rise), (0, EAVE)],
               [*holes, light], depth=0.16)  # fmt: skip
        for s in (0.27, deep / 3, deep * 2 / 3, deep - 0.27):
            pilaster(w, s)
        cellar(w, mids, low)
        crown(w)
        rake = LineString([(-0.4, EAVE - 0.22), (deep / 2, rise), (deep + 0.4, EAVE - 0.22)])
        under = Polygon([(-0.4, EAVE), (deep + 0.4, EAVE), (deep / 2, rise + 0.02)])
        band = rake.buffer(0.4, join_style="mitre", cap_style="flat").intersection(under)
        w.raised(band, "white", 0.34)
    w = face(m, (WEST, WIDE), (WEST, 0))
    w.flat(0, w.len, low, EAVE, "wall")
    over = 0.38
    for k in (-1, 1):
        run = (EAST - WEST) / 2 + 0.47
        edge = RIDGE + k * run
        up = TOP + 0.04 - run * PITCH
        q = [(*at(RIDGE, WIDE + over), TOP + 0.04), (*at(RIDGE, -over), TOP + 0.04),
             (*at(edge, -over), up), (*at(edge, WIDE + over), up)]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], SLATE, 0.1, WHITE)
    for n in (0.95, WIDE - 0.95):
        m.box(at(RIDGE - 0.6, n), E, (0.62, 0.5), TOP - 1.6, LOW + 12.75, BRICK)
        m.box(at(RIDGE - 0.6, n), E, (0.68, 0.56), LOW + 12.75, LOW + 12.9, STEP, True)


def porch(m):
    """Four columns under a pediment on a white basement with arches, and the broad steps."""
    low, out = LOW - 0.8, EAST + PORCH
    a, b = MID - HALF, MID + HALF
    stair = 1.42
    m.poly([(*at(EAST, a), FLOOR), (*at(out, a), FLOOR), (*at(out, b), FLOOR),
            (*at(EAST, b), FLOOR)], STEP)  # fmt: skip
    for p, q, mids, half in (((out, a), (out, b), (0.98, 2 * HALF - 0.98), 0.62),
                             ((EAST, a), (out, a), (PORCH / 2,), 0.42),
                             ((out, b), (EAST, b), (PORCH / 2,), 0.42)):  # fmt: skip
        w = face(m, p, q)
        holes = [arch(s, half, low + 0.7, FLOOR - 0.42) for s in mids]
        w.skin([(0, low), (w.len, low), (w.len, FLOOR), (0, FLOOR)], holes, "white", 0.3, "black")
        w.slab(-0.08, w.len + 0.08, FLOOR - 0.14, FLOOR + 0.02, 0.08, "white")
    rows = 9
    rise, tread = (FLOOR - LOW + 0.05) / rows, 0.31
    for k in range(rows - 1):
        e = out + tread * k
        m.prism(rect(e, e + tread + 0.03, MID - stair, MID + stair), low,
                FLOOR - rise * (k + 1), STEP)  # fmt: skip
    run = tread * (rows - 1)
    for k in (-1, 1):  # the walls beside the steps
        n = MID + k * (stair + 0.14)
        side = [(0, low), (run + 0.25, low), (run + 0.25, LOW + 0.2), (run * 0.8, LOW + 0.42),
                (run * 0.45, LOW + 0.86), (0.25, FLOOR - 0.05), (0, FLOOR)]  # fmt: skip
        plate(m, at(out, n), E, side, 0.14, WHITE)
        for d, gap in ((stair - 0.05, 0.14), (0.45, 0.0)):
            rail(m, (out - 0.05, MID + k * d), (out + run, MID + k * d), FLOOR,
                 FLOOR - rise * (rows - 1), gap)  # fmt: skip
        rail(m, (out - 0.16, MID + k * (stair + 0.05)), (out - 0.16, MID + k * 2.65), FLOOR, FLOOR)
        rail(m, (out - 0.4, MID + k * (HALF - 0.14)), (EAST + 0.2, MID + k * (HALF - 0.14)), FLOOR,
             FLOOR)  # fmt: skip
        for d in (1.28, 2.92):
            column(m, at(out - 0.38, MID + k * d), 0.225, FLOOR, HEAD, WHITE, 16)
    m.prism(rect(EAST, out, a, b), HEAD, HEAD + 0.62, WHITE, True)
    m.prism(rect(EAST, out + 0.2, a - 0.2, b + 0.2), HEAD + 0.62, HEAD + 0.74, WHITE, True)
    m.prism(rect(EAST, out + 0.4, a - 0.4, b + 0.4), HEAD + 0.74, EAVE + 0.02, WHITE, True)
    w = face(m, (out, a), (out, b))
    letters.write(w, "PUBLIC LIBRARY", 0.27, HALF, HEAD + 0.17, "gold", 0.012)
    tip = EAVE + (HALF + 0.4) * PITCH
    field = Polygon([(-0.4, EAVE), (2 * HALF + 0.4, EAVE), (HALF, tip)])
    vent = circle(HALF, EAVE + 0.95, 0.27, 16)
    w.bars(vent, [[(HALF - 1, EAVE + 0.72 + 0.11 * k), (HALF + 1, EAVE + 0.72 + 0.11 * k)]
                  for k in range(5)], 0.05, "white", 0.12, 0.02)  # fmt: skip
    w.skin(list(field.exterior.coords)[:-1], [vent], "white", 0.12, "black")
    w.raised(ring_of(HALF, EAVE + 0.95, 0.27, 0.36), "gold", 0.03)
    for k in (-1, 1):  # the painted garlands
        for j in (0, 1):
            s = HALF + k * (0.42 + 0.48 * j)
            sag = [(s + k * 0.48 * t, EAVE + 0.95 - 0.55 * t * (1 - t)) for t in
                   (i / 6 for i in range(7))]  # fmt: skip
            w.sheet(LineString(sag).buffer(0.022, cap_style="flat"), "gold", 0.012)
    rake = LineString([(-0.4, EAVE), (HALF, tip), (2 * HALF + 0.4, EAVE)])
    band = rake.buffer(0.3, join_style="mitre", cap_style="flat").intersection(field)
    w.raised(band, "white", 0.4)
    ridge, foot = tip + 0.07, EAVE + 0.03
    back = lambda z: RIDGE + (TOP + 0.04 - z) / PITCH - 0.05  # noqa: E731  on the big roof
    for k in (-1, 1):
        n = MID + k * (HALF + 0.44)
        q = [(*at(back(ridge), MID), ridge), (*at(out + 0.48, MID), ridge),
             (*at(out + 0.48, n), foot), (*at(back(foot), n), foot)]  # fmt: skip
        slope(m, q if k > 0 else q[::-1], SLATE, 0.07, WHITE)
    c = at(EAST + 1.1, MID)  # the lantern over the door
    m.box(c, E, (0.012, 0.012), FLOOR + 3.6, HEAD, IRON)
    m.box(c, E, (0.13, 0.13), FLOOR + 3.1, FLOOR + 3.55, ("glass", "lamp_globe", "#f3eedf"), True)
    m.box(c, E, (0.17, 0.17), FLOOR + 3.55, FLOOR + 3.62, IRON, True)


def rail(m, a, b, z0, z1, gap=0.14):
    """An iron railing from plan point a (floor z0) to b (floor z1); `gap` 0: a handrail alone."""
    long, high = math.dist(a, b), 0.92
    p = lambda t: at(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)  # noqa: E731
    z = lambda t: z0 + (z1 - z0) * t  # noqa: E731
    bar(m, (*p(0), z0 + high), (*p(1), z1 + high), 0.025, IRON)
    if gap:
        bar(m, (*p(0), z0 + 0.12), (*p(1), z1 + 0.12), 0.015, IRON)
    n = max(1, round(long / (gap or 1.2)))
    for k in range(n + 1):
        wide = 0.022 if k in (0, n) or not gap else 0.009
        m.box(p(k / n), E, (wide, wide), z(k / n) - 0.02, z(k / n) + high, IRON, top=False)


def wing(m):
    """The flat wing behind, with the stacks' roof a little higher in its middle."""
    w0, e0, s0, n0 = WING
    low, top = LOW - 0.8, LOW + 8.1
    for a, b in (((w0, s0), (e0, s0)), ((e0, n0), (w0, n0)), ((w0, n0), (w0, s0))):
        w = face(m, a, b)
        n = round(w.len / 3.2)
        with m.inferred():
            holes = []
            for k in range(n):
                s = w.len * (k + 0.5) / n
                for foot, head in ((FLOOR + 0.6, FLOOR + 2.5), (FLOOR + 3.7, FLOOR + 5.2)):
                    h = pane(s, 0.62, foot, head)
                    mid = (foot + head) / 2
                    w.bars(h, [[(s, foot), (s, head)], [(s - 1, mid), (s + 1, mid)]], 0.05, "white",
                           0.16)  # fmt: skip
                    w.slab(s - 0.75, s + 0.75, foot - 0.12, foot, 0.06, "white")
                    holes.append(h)
            w.skin([(0, low), (w.len, low), (w.len, top), (0, top)], holes, depth=0.16)
        w.slab(-0.08, w.len + 0.08, top - 0.05, top + 0.12, 0.08, "white", back=-0.3)
    m.poly([(*p, top - 0.1) for p in rect(*WING)], FLAT)
    m.box(at(8.6, 11.4), E, (1.2, 1.9), top - 0.1, top + 0.55, WHITE)  # the skylight


def build(m, _p):
    front(m)
    sides(m)
    porch(m)
    wing(m)
