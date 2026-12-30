"""The Church on the Green (First Presbyterian Church of Bloomfield, 1797) with its hall behind.

The church is from the Historic American Buildings Survey's drawings, measured in November 1934
(HABS NJ-660, eight sheets, public domain: commons.wikimedia.org, "First Presbyterian Church
on-the-Green, Bloomfield, Essex County, NJ HABS NJ,7-BLOFI,1-"): plan, doors, windows, eaves,
gable and every stage of the steeple, in feet. Its colours, the gilt dome and the black dials are
from a photograph of 17 March 2010 (File:Bloomfield Presby jeh.JPG). Where it stands and the hall's
roofs are from the 2023 scan and the 2020 aerial. UNVERIFIED: the hall's windows and doors.
"""

import math

from forms import column, turned
from looks import material
from openings import Face, arch, circle, pane, ring_of, slope
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ID = "1071175226"
FT = 0.3048
O, E, N = (85.94, 252.48), (0.99817, -0.0605), (0.0605, 0.99817)  # noqa: E741  middle of the front
FLOOR = 42.82  # the drawings' water table; the ridge then lies where the scan has it
HALF, DEEP = 27.69 * FT, 93.14 * FT  # half the front, and the nave's length to the hall
TOWER, OUT = 9.1 * FT, 7.83 * FT
EAVE, RISE = 28.0 * FT, 0.70  # the foot of the cornice, the gable's slope
STONE = material("limestone", "#a0938a")
DRESSED = material("limestone", "#7b675f")
WHITE = ("", "trim_f1eee6", "#f1eee6")
SLATE = ("shingle", "roof_5f6a66", "#5f6a66")
GILT = ("metal", "trim_c79a3a", "#c79a3a")
BLACK = ("metal", "trim_1c1d1f", "#1c1d1f")
LOUVRE = ("", "trim_7b8180", "#7b8180")
GLASS = ("glass", "window", "#2b3640")
PANEL = ("", "trim_d5d2c9", "#d5d2c9")
MATS = {"wall": STONE, "trim": DRESSED, "frame": WHITE, "white": WHITE, "glass": GLASS,
        "door": WHITE, "louvre": LOUVRE, "gilt": GILT, "panel": PANEL, "black": BLACK}  # fmt: skip
HALL = (-13.3, 54.0, 28.4, 41.6)  # west, east, south, north of the hall's walls
HALL_EAVE, HALL_RIDGE = 6.75, 12.1


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def z(feet):
    return FLOOR + feet * FT


def footprint():
    w, e, s, n = HALL
    parts = [(-HALF, HALF, 0, DEEP), (-TOWER, TOWER, -OUT, 0), (w, e, s, n), (28.5, 40.2, 25.6, s)]
    rings = [[at(a, c), at(b, c), at(b, d), at(a, d)] for a, b, c, d in parts]
    return unary_union([Polygon(r) for r in rings]).buffer(0.02)


def face(m, a, b):
    return Face(m, at(*a), at(*b), MATS)


def moulding(m, ring, z0, z1, out, mat=WHITE, steps=2):
    """A cornice round a closed ring (e, n), wider step by step."""
    for k in range(steps):
        o = out * (k + 1) / steps
        wide = []
        for i, p in enumerate(ring):
            a, b = ring[i - 1], ring[(i + 1) % len(ring)]
            u = _unit(a, p)
            v = _unit(p, b)
            n0, n1 = (u[1], -u[0]), (v[1], -v[0])
            f = o / (1 + n0[0] * n1[0] + n0[1] * n1[1])
            wide.append((p[0] + (n0[0] + n1[0]) * f, p[1] + (n0[1] + n1[1]) * f))
        low, high = (z0 + (z1 - z0) * j / steps for j in (k, k + 1))
        m.prism([at(*p) for p in wide], low, high, mat, bottom=True)


def _unit(a, b):
    d = math.dist(a, b)
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def window(w, mid, foot, head, half=2.12 * FT):
    """A round-headed window: two lancets and an eye in white bars, dressed stones round it."""
    hole = arch(mid, half, z(foot), z(head))
    spring = z(head) - half
    r = half / 2
    bows = [[(mid + k * r + r * math.cos(t), spring - 0.12 + r * math.sin(t))
             for t in (math.pi * i / 8 for i in range(9))] for k in (-1, 1)]  # fmt: skip
    eye = [(mid + 0.17 * math.cos(t), spring + half * 0.62 + 0.17 * math.sin(t))
           for t in (math.pi * i / 5 for i in range(11))]  # fmt: skip
    w.bars(hole, [[(mid, z(foot)), (mid, spring + 0.1)], *bows, eye], 0.07, depth=0.3)
    w.surround(hole, 0.3, 0.05, foot=z(foot))
    w.slab(mid - half - 0.35, mid + half + 0.35, z(foot) - 0.2, z(foot), 0.1, "trim")
    return hole


def rose(w, mid, height, r=2.1 * FT):
    hole = circle(mid, z(height), r)
    petals = [[(mid + r * 0.62 * math.cos(a) + r * 0.31 * math.cos(t),
                z(height) + r * 0.62 * math.sin(a) + r * 0.31 * math.sin(t))
               for t in (math.pi * i / 4 for i in range(9))]
              for a in (math.pi * k / 3 for k in range(6))]  # fmt: skip
    w.bars(hole, petals, 0.05, depth=0.2, rim=0.05)
    w.raised(ring_of(mid, z(height), r, r + 0.32), "trim", 0.05)
    return hole


def door(w, mid, half, head, round_=False):
    """Double doors with panels; a fanlight or a plain light over them; dressed stones."""
    hole = arch(mid, half, z(0), z(head)) if round_ else pane(mid, half, z(0), z(head))
    top = z(8.3)
    w.sheet(Polygon(pane(mid, half, z(0), top)), "door", -0.2)
    w.bars(hole, [[(mid - half, top), (mid + half, top)]], 0.12, depth=0.24)
    for s in (-0.5, 0.5):
        for k in range(4):
            foot = z(0.5 + 1.95 * k)
            w.flat(mid + s * half - 0.2, mid + s * half + 0.2, foot, foot + 0.44, "panel", -0.19)
    w.flat(mid - 0.012, mid + 0.012, z(0), top, "black", -0.185)
    w.surround(hole, 0.32, 0.05, foot=z(0))
    w.slab(mid - half - 0.3, mid + half + 0.3, z(0) - 0.35, z(0), 0.5, "trim", back=-0.2)
    return hole


def front(m):
    """The south front: two doors, the tower with the third, and the half gables beside it."""
    foot = z(0) - 0.8
    for k in (-1, 1):
        a, b = sorted((k * TOWER, k * HALF))
        w = face(m, (a, 0), (b, 0))
        mid = k * 14.6 * FT - a
        ridge = lambda e: z(28) + 0.55 + (HALF - abs(e)) * RISE  # noqa: E731
        holes = [door(w, mid, 2.12 * FT, 9.67), window(w, mid, 15.67, 25.17), rose(w, mid, 33.6)]
        w.skin([(0, foot), (w.len, foot), (w.len, ridge(b)), (0, ridge(a))], holes, depth=0.3)
        w.quoins(z(0), z(28), ends=((1,) if k > 0 else (0,)))
        w.slab(0, w.len, z(28), z(28) + 0.5, 0.35, "white")
        rake = Polygon([(0, ridge(a) - 0.42), (w.len, ridge(b) - 0.42), (w.len, ridge(b) + 0.05),
                        (0, ridge(a) + 0.05)])  # fmt: skip
        w.raised(rake, "white", 0.3)
    top = z(53.04)
    w = face(m, (-TOWER, -OUT), (TOWER, -OUT))
    mid = w.len / 2
    holes = [door(w, mid, 2.3 * FT, 10.8, True), window(w, mid, 16.3, 25.8), rose(w, mid, 41.7)]
    w.skin([(0, foot), (w.len, foot), (w.len, top), (0, top)], holes, depth=0.3)
    w.quoins(z(0), z(28))
    w.quoins(z(34.5), top)
    w.slab(mid - 0.46, mid + 0.46, z(13.2), z(15.8), 0.05, "white")
    # the low pediment before the tower
    p0, tip = z(28) + 0.5, z(35.3)
    w.slab(-0.4, w.len + 0.4, z(28), p0, 0.4, "white")
    gable = Polygon([(-0.4, p0), (w.len + 0.4, p0), (mid, tip)])
    w.raised(gable, "white", 0.12)
    line = LineString([(-0.4, p0 + 0.12), (mid, tip), (w.len + 0.4, p0 + 0.12)])
    w.raised(line.buffer(0.17, join_style="mitre", cap_style="flat"), "white", 0.42)
    for a, b in (((TOWER, -OUT), (TOWER, 5.0)), ((-TOWER, 5.0), (-TOWER, -OUT))):
        w = face(m, a, b)  # the tower's sides; over the roof they go on to its back
        w.flat(0, w.len, foot, top, "wall")
        w.quoins(z(0), z(28), ends=((0,) if a[0] > 0 else (1,)))
        w.quoins(z(34.5), top, ends=((0,) if a[0] > 0 else (1,)))
        s = 0 if a[0] > 0 else w.len - OUT
        w.slab(s, s + OUT, z(28), p0, 0.35, "white")
    face(m, (TOWER, 5.0), (-TOWER, 5.0)).flat(0, 2 * TOWER, z(35), top, "wall")


def nave(m):
    foot, top = z(0) - 0.8, z(28)
    mids = [(10.4 + 12.42 * k) * FT for k in range(6)]
    for k in (-1, 1):
        a, b = ((HALF, 0), (HALF, DEEP)) if k > 0 else ((-HALF, DEEP), (-HALF, 0))
        w = face(m, a, b)
        holes = []
        for q in mids:
            s = q if k > 0 else w.len - q
            holes += [window(w, s, 3.3, 11.3), window(w, s, 15.67, 25.17)]
        w.skin([(0, foot), (w.len, foot), (w.len, top), (0, top)], holes, depth=0.3)
        w.quoins(z(0), top, ends=((0,) if k > 0 else (1,)))
        w.slab(0, w.len, z(0) - 0.12, z(0) + 0.05, 0.07, "trim")
        w.slab(-0.35, w.len, top, top + 0.5, 0.35, "white")
        edge, ridge = HALF + 0.45, top + 0.6 + HALF * RISE
        low = ridge - edge * RISE
        q = [(*at(0, -0.4), ridge), (*at(0, DEEP + 3), ridge), (*at(k * edge, DEEP + 0.4), low),
             (*at(k * edge, -0.4), low)]  # fmt: skip
        slope(m, q[::-1] if k > 0 else q, SLATE)
    m.box(at(1.0, 24.6), E, (0.45, 0.35), top + RISE * HALF - 0.5, top + RISE * HALF + 1.5, DRESSED)


def square(half, mid=0.0):
    return [(-half, mid - half), (half, mid - half), (half, mid + half), (-half, mid + half)]


def louvres(w, hole):
    """White slats before the dark of a belfry window."""
    x0, y0, x1, y1 = Polygon(hole).bounds
    rows = [[(x0, y), (x1, y)] for y in (y0 + 0.2 * k for k in range(1, int((y1 - y0) / 0.2)))]
    w.bars(hole, rows, 0.11, "louvre", 0.18, 0.05)


def octagon(half, turn=math.pi / 8):
    """Corners (e, n) of an octagon `half` metres from its middle to each side, anticlockwise."""
    r, c = half / math.cos(math.pi / 8), MIDDLE
    return [(r * math.cos(turn + math.pi * k / 4), c + r * math.sin(turn + math.pi * k / 4))
            for k in range(8)]  # fmt: skip


MIDDLE = -OUT + TOWER  # the tower's middle, north of the front


def steeple(m):
    c, turn = at(0, MIDDLE), math.atan2(E[1], E[0])
    moulding(m, square(TOWER, MIDDLE), z(53.04), z(55.6), 0.52, steps=3)
    m.prism([at(*p) for p in square(9.0 * FT, MIDDLE)], z(55.6), z(56.6), WHITE)
    belfry(m)
    moulding(m, square(8.3 * FT, MIDDLE), z(68.2), z(71.2), 0.52, steps=3)
    clocks(m)
    drum(m, 82.0, 92.3, 6.7 * FT, 0.62, 0.27)  # the chime
    moulding(m, octagon(6.9 * FT), z(92.3), z(94.7), 0.55, steps=3)
    m.prism([at(*p) for p in octagon(6.0 * FT)], z(94.7), z(99.2), WHITE)
    for k in range(8):  # the scrolls on its corners
        a = math.pi / 8 + math.pi * k / 4 + turn
        u = (math.cos(a), math.sin(a))
        for r, half, z0, z1 in ((6.9, 0.32, 94.7, 96.6), (6.6, 0.2, 96.6, 99.2)):
            p = (c[0] + u[0] * r * FT, c[1] + u[1] * r * FT)
            m.box(p, u, (half, 0.13), z(z0), z(z1), WHITE)
    drum(m, 99.2, 107.6, 5.15 * FT, 0.6, 0.2)  # the lantern
    moulding(m, octagon(5.4 * FT), z(107.6), z(109.5), 0.5, steps=3)
    m.prism([at(*p) for p in octagon(5.9 * FT)], z(109.5), z(110.8), WHITE)
    dome = [(5.5, 110.8), (5.35, 112.2), (4.75, 114.3), (3.7, 116.6), (2.3, 118.5), (1.0, 119.6),
            (0.42, 120.3), (0.42, 120.6)]  # fmt: skip
    turned(m, c, [(r * FT / math.cos(math.pi / 8), z(h)) for r, h in dome], GILT, 8,
           turn + math.pi / 8)  # fmt: skip
    ball = [(0.95 * math.cos(t), 121.5 + 0.95 * math.sin(t))
            for t in (math.pi * (k / 6 - 0.5) for k in range(7))]  # fmt: skip
    turned(m, c, [(max(0.0, r) * FT, z(h)) for r, h in ball], GILT, 10)
    m.box(c, E, (0.03, 0.03), z(122.3), z(130.4), BLACK)
    m.box(c, E, (0.42, 0.02), z(125.2), z(125.45), BLACK, True)
    m.box(c, E, (0.42, 0.02), z(127.0), z(127.6), GILT, True)


def belfry(m):
    """The square stage of the bell: an arch with slats in each side between pairs of columns."""
    half = 7.2 * FT
    ring = square(half, MIDDLE)
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4])
        hole = arch(w.len / 2, 2.85 * FT, z(57.2), z(66.9))
        w.skin([(0, z(56)), (w.len, z(56)), (w.len, z(68.3)), (0, z(68.3))], [hole], "white",
               0.2, "black")  # fmt: skip
        louvres(w, hole)
        w.surround(hole, 0.2, 0.07, "white")
        for s in (0.1, 0.98):
            for q in (s, w.len - s):
                x, y, _ = w.at(q, 0, 0.12)
                column(m, (x, y), 0.26, z(56.6), z(68.2), WHITE, 8)


def clocks(m):
    """The stage of the four dials, each under a small gable."""
    half = 8.2 * FT
    ring = square(half, MIDDLE)
    m.prism([at(*p) for p in square(half, MIDDLE)], z(71.2), z(78.9), WHITE)
    top = z(82.2)
    c = (0, MIDDLE)
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4])
        mid, eave, tip = w.len / 2, z(78.6), z(82.1)
        w.slab(-0.25, mid - 1.65, eave, eave + 0.2, 0.3, "white")
        w.slab(mid + 1.65, w.len + 0.25, eave, eave + 0.2, 0.3, "white")
        rake = LineString([(mid - 1.75, eave + 0.1), (mid, tip), (mid + 1.75, eave + 0.1)])
        field = Polygon([(mid - 1.75, z(75)), (mid + 1.75, z(75)), (mid + 1.75, eave + 0.1),
                         (mid, tip), (mid - 1.75, eave + 0.1)])  # fmt: skip
        w.raised(field, "white", 0.1)
        w.raised(rake.buffer(0.13, join_style="mitre", cap_style="flat"), "white", 0.34)
        dial(w, mid, z(76.9), "nesw"[(i + 2) % 4])
        a, b = ring[i], ring[(i + 1) % 4]
        m.poly([(*at(*a), z(79.2)), (*at(*b), z(79.2)), (*at(*c), top + 0.5)], SLATE)


def dial(w, mid, height, name, r=3.45 * FT):
    m = w.m
    w.raised(ring_of(mid, height, r, r + 0.14), "white", 0.24)
    m.named(f"SW_clock_bloomfield_{name}_dial")
    disc = circle(mid, height, r, 28)
    m.poly([w.at(s, q, 0.16) for s, q in disc], BLACK)
    for h in range(12):
        t = math.radians(30 * h)
        ca, sa, side = math.sin(t), math.cos(t), 0.035 if h % 3 else 0.055
        bar = ((r * 0.7, side), (r * 0.9, side), (r * 0.9, -side), (r * 0.7, -side))
        pts = [w.at(mid + q * ca + o * sa, height + q * sa - o * ca, 0.17) for q, o in bar]
        m.poly(pts, GILT)
    x, y, up = w.at(mid, height, 0.18)
    centre = [round(x, 4), round(y - 7040.0, 4), round(up, 4)]  # in the campus's frame, as the file
    axis = [round(w.n[0], 5), round(w.n[1], 5), 0]
    for hand, long, half, out in (("hour", 0.55, 0.055, 0.185), ("minute", 0.82, 0.035, 0.2)):
        clock = {"id": f"bloomfield_{name}", "hand": hand, "centre": centre, "axis": axis}
        m.named(f"CLOCK_bloomfield_{name}_{hand}", {"clock": clock})
        shape = ((-half, -0.15), (half, -0.15), (half * 0.4, long * r), (-half * 0.4, long * r))
        m.poly([w.at(mid + a, height + b, out) for a, b in shape], GILT)
    m.named(None)


def drum(m, low, high, half, share, r):
    """An eight-sided stage with an arch of slats in each side and a column on each corner."""
    ring = octagon(half)
    for i in range(8):
        w = face(m, ring[i], ring[(i + 1) % 8])
        a = w.len * share / 2
        hole = arch(w.len / 2, a, z(low) + 0.2, z(high) - 0.35)
        w.skin([(0, z(low)), (w.len, z(low)), (w.len, z(high)), (0, z(high))], [hole], "white",
               0.12, "black")  # fmt: skip
        louvres(w, hole)
        d = (half + r * 0.6) / half
        p = (ring[i][0] * d, MIDDLE + (ring[i][1] - MIDDLE) * d)
        column(m, at(*p), r * 0.75, z(low), z(high), WHITE, 8)


def hall(m):
    """The church house behind: a long gabled block with two cross gables to the south."""
    w0, e0, s0, n0 = HALL
    low = FLOOR - 0.9
    eave, ridge = 42.47 + HALL_EAVE, 42.47 + HALL_RIDGE
    mid = (s0 + n0) / 2
    pitch = (ridge - eave) / (mid - s0)
    ring = [(w0, s0), (e0, s0), (e0, n0), (w0, n0)]
    for i in range(4):
        w = face(m, ring[i], ring[(i + 1) % 4])
        count = max(2, round(w.len / 4.6))
        step = w.len / count
        end = i % 2
        with m.inferred():
            holes = []
            for k in range(count):
                s = step * (k + 0.5)
                if i == 0 and -HALF - 0.6 < w0 + s < HALF + 0.6 or i == 0 and 27.6 < w0 + s < 41:
                    continue  # the nave and the cross gable stand there
                hole = arch(s, 0.62, FLOOR + 1.1, FLOOR + 3.9)
                w.bars(hole, [[(s, FLOOR), (s, FLOOR + 5)],
                              [(s - 1, FLOOR + 2.2), (s + 1, FLOOR + 2.2)]], 0.06)  # fmt: skip
                w.surround(hole, 0.24, 0.04, foot=FLOOR + 1.1)
                holes.append(hole)
            if end:
                holes.append(circle(w.len / 2, eave + 1.6, 0.6))
            top = [(w.len, eave), *([(w.len / 2, ridge)] if end else []), (0, eave)]
            w.skin([(0, low), (w.len, low), *top], holes)
    for k in (-1, 1):
        y = mid + k * ((n0 - s0) / 2 + 0.4)
        up = eave - 0.4 * pitch + 0.1
        q = [(*at(w0 - 0.3, mid), ridge + 0.1), (*at(w0 - 0.3, y), up), (*at(e0 + 0.3, y), up),
             (*at(e0 + 0.3, mid), ridge + 0.1)]  # fmt: skip
        slope(m, q if k < 0 else q[::-1], SLATE)
    x0, x1, y0 = 28.5, 40.2, 25.6  # the cross gable toward the green
    ring = [(x0, s0), (x0, y0), (x1, y0), (x1, s0)]
    cx, tip = (x0 + x1) / 2, eave + 4.0
    for i in range(3):
        w = face(m, ring[i], ring[i + 1])
        with m.inferred():
            holes = []
            if i == 1:
                holes = [arch(w.len / 2 + d, 0.6, FLOOR + 1.1, FLOOR + 3.9) for d in (-3, 0, 3)]
            for h in holes:
                w.surround(h, 0.24, 0.04, foot=FLOOR + 1.1)
            top = [(w.len, eave), *([(w.len / 2, tip)] if i == 1 else []), (0, eave)]
            w.skin([(0, low), (w.len, low), *top], holes)
    back = s0 + (tip - eave) / pitch
    for k in (-1, 1):
        x = cx + k * ((x1 - x0) / 2 + 0.35)
        up = eave - 0.2
        q = [(*at(cx, y0 - 0.3), tip + 0.1), (*at(cx, back + 0.2), tip + 0.1), (*at(x, s0), up),
             (*at(x, y0 - 0.3), up)]  # fmt: skip
        slope(m, q[::-1] if k > 0 else q, SLATE)
    m.box(at(24.0, n0 + 0.5), E, (0.7, 0.6), low, 42.47 + 12.9, material("brick", "#7f4a3c"))


def build(m, _p):
    front(m)
    nave(m)
    steeple(m)
    hall(m)
