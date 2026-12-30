"""The Children's Library, 90 Broad Street: Bloomfield's public library of 1927 (John F. Capen).

The front is read off a photograph of 1965 (New Jersey State Library, Digital Jerseyana,
dspace.njstatelib.org/handle/10929/31301), set straight by the 22 m between its corners: pilasters,
windows, columns, steps. Colours, the lettering and the north side are from photographs of 2010 and
2022 (commons.wikimedia.org: Bloomfield PL jeh.JPG; Bloomfield Historic District - Museum of the
Historical Society of Bloomfield.jpg). Where it stands and its roofs are from the 2023 scan.
UNVERIFIED: the windows of the wing behind and of the west side.
"""

import math

import garden
from civic import spread
from forms import turned
from looks import material
from openings import Face, arch, bar, circle, pane, plate, ring_of, slope
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from shapes import cdt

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
BRICK = material("brick", "#a3614c")
SOLDIER = material("brick", "#935341")
WHITE = ("", "trim_efece2", "#efece2")
GOLD = ("", "trim_ddcfa6", "#ddcfa6")
CREAM = ("", "trim_f0e6c8", "#f0e6c8")
INK = ("", "trim_2b2a28", "#2b2a28")
MARBLE = ("", "stone_e2e1df", "#e2e1df")
VEIN = ("", "trim_a3a4a6", "#a3a4a6")
COPPER = ("metal", "trim_b9693f", "#b9693f")
SLATE = ("shingle", "roof_7c8188", "#7c8188")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
STEP = ("concrete", "trim_a9a297", "#a9a297")
GLASS = ("glass", "window", "#2b3640")
FLAT = ("roof", "roof_3f4245", "#3f4245")
MATS = {"wall": BRICK, "trim": WHITE, "frame": WHITE, "white": WHITE, "glass": GLASS,
        "soldier": SOLDIER, "gold": GOLD, "black": IRON, "flat": FLAT, "cream": CREAM,
        "ink": INK}  # fmt: skip


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def rect(e0, e1, n0, n1):
    return [at(e0, n0), at(e1, n0), at(e1, n1), at(e0, n1)]


def footprint():
    parts = [(WEST, EAST, 0, WIDE), WING, (EAST, EAST + PORCH, MID - HALF, MID + HALF)]
    return unary_union([Polygon(rect(*r)) for r in [*parts, STAIR]]).buffer(0.02)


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
    w.slab(mid - half - 0.06, mid + half + 0.06, FLOOR, foot - 0.08, 0.03, "cream")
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
        for k in range(1, 5):
            z = FLOOR + 0.42 + (head - FLOOR - 0.6) * k / 5
            w.flat(c - 0.24, c + 0.24, z - 0.015, z + 0.015, "white", -0.11)
        for q in (-0.08, 0.08):
            w.flat(c + q - 0.013, c + q + 0.013, FLOOR + 0.42, head - 0.18, "white", -0.11)
    w.slab(mid - half, mid + half, head, spring, -0.06, "white", back=-0.16)
    w.bars(hole, [], 0.03, depth=0.16, rim=0.06)
    w.surround(hole, 0.16, 0.1, "white", foot=FLOOR)
    ring = ring_of(mid, spring, half + 0.16, half + 0.5)
    w.raised(ring.intersection(Polygon(pane(mid, 3, spring, spring + 3))), "soldier", 0.03)
    w.slab(mid - half - 0.36, mid - half, spring - 0.12, spring + 0.04, 0.16, "white")
    w.slab(mid + half, mid + half + 0.36, spring - 0.12, spring + 0.04, 0.16, "white")
    w.slab(mid - 0.1, mid + 0.1, spring + half, spring + half + 0.42, 0.14, "white")
    return hole


def pilaster(w, s, half=0.27):
    w.slab(s - half, s + half, FLOOR + 0.18, HEAD - 0.16, 0.12, "white", under=False)
    w.slab(s - half - 0.06, s + half + 0.06, FLOOR, FLOOR + 0.18, 0.18, "white", under=False)
    w.slab(s - half - 0.06, s + half + 0.06, HEAD - 0.16, HEAD, 0.18, "white")


def cellar(w, mids, low):
    """The white basement with a pair of sashes of six panes under each window."""
    foot, head = FLOOR - 1.32, FLOOR - 0.3
    holes = [pane(s + k * 0.4, 0.33, foot, head) for s in mids for k in (-1, 1)]
    for h in holes:
        s = (h[0][0] + h[1][0]) / 2
        cross = [[(s, foot), (s, head)]]
        cross += [[(s - 1, foot + 0.34 * k), (s + 1, foot + 0.34 * k)] for k in (1, 2)]
        w.bars(h, cross, 0.035, "white", 0.16, 0.05)
    w.skin([(0, low), (w.len, low), (w.len, FLOOR), (0, FLOOR)], holes, "white", 0.16)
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
    """The two gable ends: a window, a blind arch of brick and a window between
    pilasters; in the brick gable two quarter-round lights side by side."""
    low, deep = LOW - 0.8, EAST - WEST
    rise = TOP - 0.06
    for a, b in (((WEST, 0), (EAST, 0)), ((EAST, WIDE), (WEST, WIDE))):
        w = face(m, a, b)
        mids = [deep * k / 6 for k in (1, 3, 5)]
        lights = []
        for k in (-1, 1):
            c, z0 = deep / 2 + k * 0.12, EAVE + 0.95
            fan = [(c + k * 1.0 * math.cos(math.pi * i / 16), z0 + 1.0 * math.sin(math.pi * i / 16))
                   for i in range(9)]  # fmt: skip
            quarter = Polygon([(c, z0), *fan])
            quarter = list(quarter.exterior.coords)[:-1]
            w.bars(quarter, [[(c, z0), (c + k, z0 + 1.0)]], 0.05, depth=0.16)
            w.surround(quarter, 0.1, 0.04, "white")
            lights.append(quarter)
        outer = (mids[0], mids[2])
        holes = [window(w, s) for s in outer]
        blind = arch(mids[1], 0.74, FLOOR + 0.05, FLOOR + 3.7, 10)
        ring = ring_of(mids[1], FLOOR + 2.96, 0.74, 1.1)
        w.raised(ring.intersection(Polygon(pane(mids[1], 2, FLOOR + 2.96, FLOOR + 5))), "soldier",
                 0.03)  # fmt: skip
        w.sheet(Polygon(blind), "wall", -0.1)
        w.rim(Polygon(blind), "wall", -0.1, 0.0)
        w.slab(mids[1] - 0.1, mids[1] + 0.1, FLOOR + 3.66, FLOOR + 4.1, 0.06, "white")
        shape = Polygon([(0, FLOOR), (deep, FLOOR), (deep, EAVE), (deep / 2, rise), (0, EAVE)])
        w.skin(list(shape.exterior.coords)[:-1], [*holes, *lights], depth=0.16)
        for s in (0.27, deep / 3, deep * 2 / 3, deep - 0.27):
            pilaster(w, s)
        cellar(w, outer, low)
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
        gut = at(edge + k * 0.05, WIDE / 2)
        m.box(gut, N, (WIDE / 2 + over, 0.08), up - 0.13, up + 0.02, COPPER, True)
        band = [(*at(edge, -over), up + 0.012), (*at(edge, WIDE + over), up + 0.012),
                (*at(edge - k * 0.4, WIDE + over), up + 0.4 * PITCH + 0.012),
                (*at(edge - k * 0.4, -over), up + 0.4 * PITCH + 0.012)]  # fmt: skip
        m.poly(band if k > 0 else band[::-1], COPPER)
        for row in range(3):  # small snow guards
            e = edge - k * (0.75 + 0.45 * row)
            h = up + (0.75 + 0.45 * row) * PITCH
            for i in range(24):
                c = at(e, -0.1 + (WIDE + 0.2) * (i + 0.5 * (row % 2)) / 24)
                m.box(c, N, (0.05, 0.012), h, h + 0.09, IRON)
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
            shaft(m, at(out - 0.38, MID + k * d))
    m.prism(rect(EAST, out, a, b), HEAD, HEAD + 0.62, WHITE, True)
    m.prism(rect(EAST, out + 0.2, a - 0.2, b + 0.2), HEAD + 0.62, HEAD + 0.74, WHITE, True)
    m.prism(rect(EAST, out + 0.4, a - 0.4, b + 0.4), HEAD + 0.74, EAVE + 0.02, WHITE, True)
    w = face(m, (out, a), (out, b))
    w.flat(0.1, 2 * HALF - 0.1, HEAD + 0.06, HEAD + 0.56, "cream", 0.006)
    spread(w, "PUBLIC LIBRARY", 0.25, HALF - 2.3, HALF + 2.3, HEAD + 0.18, "ink", 0.012, bold=False,
           face="DejaVu Serif")  # fmt: skip
    for k in range(34):  # dentils under the pediment
        s = (2 * HALF) * (k + 0.5) / 34
        w.slab(s - 0.05, s + 0.05, HEAD + 0.5, HEAD + 0.62, 0.1, "white")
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
    for k in range(1, 15):  # and along its slopes
        for j in (-1, 1):
            s = HALF + j * (HALF + 0.4) * k / 15
            h = tip - (HALF + 0.4) * k / 15 * PITCH - 0.4
            if h > EAVE + 0.02:
                w.slab(s - 0.05, s + 0.05, h, h + 0.1, 0.1, "white")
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


def shaft(m, c):
    """A slim round column of white marble with grey veins, its head and foot moulded."""
    r = 0.185
    m.box(c, E, (0.25, 0.25), FLOOR, FLOOR + 0.1, WHITE, True)
    turned(m, c, [(0.25, FLOOR + 0.1), (0.24, FLOOR + 0.18), (r, FLOOR + 0.24), (r, HEAD - 1.6),
                  (r * 0.86, HEAD - 0.3), (0.2, HEAD - 0.26), (0.18, HEAD - 0.2),
                  (0.25, HEAD - 0.09)], MARBLE, 20)  # fmt: skip
    m.box(c, E, (0.26, 0.26), HEAD - 0.09, HEAD, WHITE, True)
    for k in range(5):  # veins that climb round it
        a0, z0 = 1.3 * k + c[1], FLOOR + 0.35 + 0.72 * k
        last = None
        for i in range(7):
            a, z = a0 + 0.24 * i, z0 + 0.13 * i + 0.05 * math.sin(3.1 * i + k)
            q = (c[0] + (r + 0.004) * math.cos(a), c[1] + (r + 0.004) * math.sin(a))
            if last:
                (x, y), h = last
                m.poly([(x, y, h), (*q, z), (*q, z + 0.035), (x, y, h + 0.03)], VEIN)
            last = (q, z)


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


def double(w, s, foot, head, half=0.5):
    """A white window of two sashes, two by two panes each."""
    h = pane(s, half, foot, head)
    mid = (foot + head) / 2
    w.bars(h, [[(s, foot), (s, head)], [(s - 1, mid), (s + 1, mid)]], 0.05, "white", 0.16)
    w.slab(s - half - 0.1, s + half + 0.1, foot - 0.12, foot, 0.06, "white")
    return h


STAIR = (15.0, WEST, 17.6, 22.2)  # west, east, south, north: the square tower at the joint


def wing(m, p):
    """The flat wing behind: pairs of white windows, a stair tower a storey higher at the joint,
    four round fans, at its west end a big window of many panes and a small wooden porch."""
    w0, e0, s0, n0 = WING
    low, top = LOW - 0.8, LOW + 8.1
    rows = ((FLOOR + 0.6, FLOOR + 2.5), (FLOOR + 3.7, FLOOR + 5.4))
    for a, b in (((w0, s0), (e0, s0)), ((STAIR[0], n0), (w0, n0)), ((w0, n0), (w0, s0))):
        w = face(m, a, b)
        with m.inferred(lambda _: a[1] == s0):  # noqa: B023
            holes = []
            if a[0] == b[0]:
                big = pane(w.len / 2, 1.6, FLOOR + 0.9, FLOOR + 4.1)
                lines = [[(w.len / 2 + 0.64 * q, 0), (w.len / 2 + 0.64 * q, 99)] for q in
                         (-1.5, -0.5, 0.5, 1.5)]  # fmt: skip
                lines += [[(0, FLOOR + 0.9 + 0.64 * q), (99, FLOOR + 0.9 + 0.64 * q)]
                          for q in (1, 2, 3, 4)]  # fmt: skip
                w.bars(big, lines, 0.06, "white", 0.16)
                w.surround(big, 0.12, 0.05, "white")
                holes = [big]
            else:
                for k in range(4):
                    s = w.len * (k + 0.5) / 4
                    holes += [double(w, s + q, *r) for q in (-0.62, 0.62) for r in rows]
            w.skin([(0, low), (w.len, low), (w.len, top), (0, top)], holes, depth=0.16)
        w.slab(-0.08, w.len + 0.08, top - 0.05, top + 0.12, 0.08, "white", back=-0.3)
    m.poly([(*q, top - 0.1) for q in rect(*WING)], FLAT)
    m.box(at(8.6, 11.4), E, (1.2, 1.9), top - 0.1, top + 0.55, WHITE)  # the skylight
    for k in range(4):
        c = at(13.6, 6.4 + 2.1 * k)
        turned(m, c, [(0.55, top - 0.1), (0.55, top + 0.55), (0.75, top + 0.6), (0.7, top + 0.8),
                      (0.0, top + 0.95)], ("metal", "trim_a9aaa6", "#a9aaa6"), 10)  # fmt: skip
    e, f, g, h = STAIR
    high = LOW + 11.1
    for a, b in (((f, h), (e, h)), ((e, h), (e, g)), ((e, g), (f, g)), ((f, g), (f, h))):
        w = face(m, a, b)
        holes = []
        if a[1] == b[1] == h:
            s = w.len / 2
            holes = [double(w, s, FLOOR + h, FLOOR + h + 1.7, 0.55) for h in (0.6, 3.4, 6.2)]
        w.skin([(0, low), (w.len, low), (w.len, high), (0, high)], holes, depth=0.16)
        w.slab(-0.08, w.len + 0.08, high - 0.16, high + 0.02, 0.08, "white")
    m.poly([(*q, high) for q in rect(e, f, g, h)], FLAT)
    with m.inferred():
        c = at(1.4, n0 - 1.0)  # the tall stack at the north-west corner
        m.box(c, E, (0.55, 0.55), low, LOW + 11.9, BRICK)
        m.box(c, E, (0.62, 0.62), LOW + 11.7, LOW + 11.95, STEP, True)
        c = at(w0 - 0.9, 6.2)  # the porch
        floor = LOW + 0.45
        m.box(c, E, (0.95, 1.2), LOW - 0.5, floor, WHITE)
        for d in (-1.05, 1.05):
            m.box(at(w0 - 1.7, 6.2 + d), E, (0.07, 0.07), floor, floor + 2.3, WHITE)
        roof = [(*at(w0 - 2.0, 4.8), floor + 2.3), (*at(w0, 4.8), floor + 2.75),
                (*at(w0, 7.6), floor + 2.75), (*at(w0 - 2.0, 7.6), floor + 2.3)]  # fmt: skip
        slope(m, roof, FLAT, 0.12, WHITE)
        w = face(m, (w0, 6.8), (w0, 5.6))
        w.slab(0.1, 1.1, floor, floor + 2.1, 0.04, "white")
        w.flat(0.28, 0.92, floor + 1.0, floor + 1.9, "glass", 0.05)
        for s in (4.6, 7.2, 9.8):  # three tall narrow firs before the south side
            c = at(s, s0 - 1.7)
            garden.cypress(m, c, p.z(*c), 1.0, 8.6, garden.BODY, 12, 18)
    lane(m, p)


def lane(m, p):
    """The narrow lane north of it from Broad Street to the car park, a picket fence, a strip of
    grass along the wall."""
    way = LineString([(EAST + 6.5, WIDE + 3.3), (WEST, WIDE + 3.0), (-9.0, WIDE + 2.4)])
    g = way.buffer(1.65, cap_style="flat").segmentize(3.0)
    for t in cdt(g):
        q = [at(*e) for e in t]
        m.poly([(*e, p.z(*e) + 0.04) for e in q], ("asphalt", "drive_worn", "#6f6e72"))
    with m.inferred():
        a, b = (12.5, WIDE + 1.0), (3.0, WIDE + 0.8)
        n = 60
        u = (-E[0], -E[1])
        for k in range(n + 1):
            c = at(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
            z = p.z(*c)
            m.box(c, u, (0.045, 0.012), z + 0.08, z + (1.1 if k % 10 else 1.25), WHITE)
        for h in (0.3, 0.85):
            p0, p1 = at(*a), at(*b)
            bar(m, (*p0, p.z(*p0) + h), (*p1, p.z(*p1) + h), 0.025, WHITE)
        if getattr(p, "props", None):
            c = at(EAST + 5.6, WIDE + 1.2)
            p.props.put("sign_one_way", *c, math.atan2(E[1], E[0]), 0.3)


def build(m, p):
    front(m)
    sides(m)
    porch(m)
    wing(m, p)
