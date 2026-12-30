"""The Church on the Green (First Presbyterian Church of Bloomfield, 1797) with its hall behind.

The church is from the Historic American Buildings Survey's drawings, measured in November 1934
(HABS NJ-660, eight sheets, public domain: commons.wikimedia.org, "First Presbyterian Church
on-the-Green, Bloomfield, Essex County, NJ HABS NJ,7-BLOFI,1-"): plan, doors, windows, eaves,
gable and every stage of the steeple, in feet. The black dials and the toothed stones are from a
photograph of 17 March 2010 (File:Bloomfield Presby jeh.JPG). Where it stands, the parish house's
walls and roofs and the piece between them are from the 2023 scan and the 2020 aerial. The colours,
the parish house's windows, the steel props and the signs are as seen by eye in October 2026.
UNVERIFIED: the sizes of the parish house's windows, the places of the signs and of the bushes.
"""

import math

import garden
import letters
import towngreen
import windows
from civic import laid
from forms import column, turned
from looks import material
from openings import Face, arch, bar, circle, pane, ring_of, slope
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ID = "1071175226"
FT = 0.3048
O, E, N = (85.94, 252.48), (0.99817, -0.0605), (0.0605, 0.99817)  # noqa: E741  middle of the front
FLOOR = 42.82  # the drawings' water table; the ridge then lies where the scan has it
HALF, DEEP = 27.69 * FT, 93.14 * FT  # half the front, and the nave's length to the hall
TOWER, OUT = 9.1 * FT, 7.83 * FT
EAVE, RISE = 28.0 * FT, 0.70  # the foot of the cornice, the gable's slope
STONE = material("limestone", "#b99b8f")
DRESSED = material("limestone", "#8c6558")
WHITE = ("", "trim_f1eee6", "#f1eee6")
SLATE = ("shingle", "roof_8b968b", "#8b968b")
GRAY = ("shingle", "roof_7e7f80", "#7e7f80")
GILT = ("metal", "trim_c79a3a", "#c79a3a")
DULL = ("metal", "trim_978a63", "#978a63")  # the cap of the steeple
BUFF = material("brick", "#c9a877")
BRICK = material("brick", "#93594a")
CREAM = ("plaster", "wall_f3ecdc", "#f3ecdc")
WORN = ("concrete", "lane_8b8a86", "#8b8a86")
MARK = ("", "trim_d9d8d2", "#d9d8d2")
YELLOW = ("", "trim_c9a63a", "#c9a63a")
RED = ("", "trim_b3262b", "#b3262b")
RUST = ("metal", "trim_8a4630", "#8a4630")
PALE = ("plaster", "trim_c3cfc4", "#c3cfc4")  # the glass over the galleries, pale green-white
BLACK = ("metal", "trim_1c1d1f", "#1c1d1f")
LOUVRE = ("", "trim_7b8180", "#7b8180")
GLASS = ("glass", "window", "#2b3640")
PANEL = ("", "trim_d5d2c9", "#d5d2c9")
MATS = {"wall": STONE, "trim": DRESSED, "frame": WHITE, "white": WHITE, "glass": GLASS,
        "door": WHITE, "louvre": LOUVRE, "gilt": GILT, "panel": PANEL, "black": BLACK, "buff": BUFF,
        "brick": BRICK, "cream": CREAM, "pale": PALE}  # fmt: skip
HALL = (-13.3, 54.0, 28.4, 41.4)  # west, east, south, north of the parish house's walls
SPLIT = 17.0  # stone and one high storey west of here, two storeys of tan brick east of it
BACK = 25.2  # the nave's north gable; a lower roof joins it to the parish house
WING = (30.2, 44.4, 24.8)  # the cream wing toward the green: west, east, its front
LOW = 41.9  # the scan's heights of these roofs are over this


def at(e, n):
    return (O[0] + E[0] * e + N[0] * n, O[1] + E[1] * e + N[1] * n)


def z(feet):
    return FLOOR + feet * FT


def footprint():
    w, e, s, n = HALL
    parts = [
        (-HALF, HALF, 0, DEEP),
        (-TOWER, TOWER, -OUT, 0),
        (w, e, s, n),
        (WING[0], WING[1], WING[2], s),
        (8.4, 13.0, 26.4, s),
        (-5.4, 3.4, n, 42.2),
        (23.4, 25.5, n, 42.6),
    ]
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


def window(w, mid, foot, head, half=2.12 * FT, pale=False):
    """A round-headed window: two lancets and an eye in white bars, dressed stones round it."""
    hole = arch(mid, half, z(foot), z(head))
    spring = z(head) - half
    r = half / 2
    bows = [[(mid + k * r + r * math.cos(t), spring - 0.12 + r * math.sin(t))
             for t in (math.pi * i / 8 for i in range(9))] for k in (-1, 1)]  # fmt: skip
    eye = [(mid + 0.17 * math.cos(t), spring + half * 0.62 + 0.17 * math.sin(t))
           for t in (math.pi * i / 5 for i in range(11))]  # fmt: skip
    w.bars(hole, [[(mid, z(foot)), (mid, spring + 0.1)], *bows, eye], 0.07, depth=0.3)
    if pale:
        w.sheet(Polygon(hole), "pale", -0.28)
    w.surround(hole, 0.3, 0.05, foot=z(foot))
    w.slab(mid - half - 0.35, mid + half + 0.35, z(foot) - 0.2, z(foot), 0.1, "trim")
    return hole


def low_window(w, mid, foot, head, half=2.45 * FT):
    """A short wide window under a low arch, plain glass before it, darker stones round it."""
    rise = 0.32
    top = [(mid + half * math.cos(t), z(head) - rise + rise * math.sin(t))
           for t in (math.pi * k / 8 for k in range(9))]  # fmt: skip
    hole = [(mid - half, z(foot)), (mid + half, z(foot)), *top]
    w.bars(hole, [[(mid, z(foot)), (mid, z(head))]], 0.05, depth=0.12, rim=0.06)
    w.surround(hole, 0.32, 0.05, foot=z(foot))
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
    w.slab(0.55, 1.2, z(3.8), z(6.9), 0.12, "white")  # a notice case, and an arched tablet
    w.flat(0.62, 1.13, z(4.0), z(6.7), "glass", 0.125)
    w.raised(Polygon(arch(w.len - 0.88, 0.34, z(3.9), z(7.2))), "white", 0.06)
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
    end = BACK
    mids = [(10.4 + 12.42 * k) * FT for k in range(6)]
    for k in (-1, 1):
        a, b = ((HALF, 0), (HALF, end)) if k > 0 else ((-HALF, end), (-HALF, 0))
        w = face(m, a, b)
        holes = []
        for q in mids:
            s = q if k > 0 else w.len - q
            holes += [low_window(w, s, 3.3, 9.7), window(w, s, 15.67, 25.17, pale=True)]
        w.skin([(0, foot), (w.len, foot), (w.len, top), (0, top)], holes, depth=0.3)
        w.quoins(z(0), top, ends=((0,) if k > 0 else (1,)))
        w.slab(0, w.len, z(0) - 0.12, z(0) + 0.05, 0.07, "trim")
        w.slab(-0.35, w.len, top, top + 0.5, 0.35, "white")
        edge, ridge = HALF + 0.45, top + 0.6 + HALF * RISE
        low = ridge - edge * RISE
        q = [(*at(0, -0.4), ridge), (*at(0, end + 0.3), ridge), (*at(k * edge, end + 0.3), low),
             (*at(k * edge, -0.4), low)]  # fmt: skip
        slope(m, q[::-1] if k > 0 else q, SLATE)
        # the lower walls and roof between the nave and the parish house
        a, b = ((HALF, end), (HALF, HALL[2])) if k > 0 else ((-HALF, HALL[2]), (-HALF, end))
        face(m, a, b).flat(0, HALL[2] - end, foot, LOW + 8.6, "wall")
        q = [(*at(0, end), LOW + 12.2), (*at(0, 34.0), LOW + 12.2),
             (*at(k * 4.0, 34.0), LOW + 11.9),
             (*at(k * 4.0, end), LOW + 11.9)]  # fmt: skip
        slope(m, q[::-1] if k > 0 else q, GRAY)
        q = [(*at(k * 4.0, end), LOW + 11.9), (*at(k * 4.0, 34.0), LOW + 11.9),
             (*at(k * 8.9, 34.0), LOW + 8.4), (*at(k * 8.9, end), LOW + 8.4)]  # fmt: skip
        slope(m, q[::-1] if k > 0 else q, GRAY)
    w = face(m, (HALF, end), (-HALF, end))  # the stone gable over it
    peak = top + 0.55 + HALF * RISE
    w.skin([(0, LOW + 7), (w.len, LOW + 7), (w.len, top + 0.5), (HALF, peak), (0, top + 0.5)], [])
    for k in range(5):  # raking props of steel along the east side
        n = (mids[k] + mids[k + 1]) / 2
        head, toe = (*at(HALF + 0.05, n), z(24)), (*at(HALF + 3.4, n), LOW + 0.3)
        bar(m, head, toe, 0.09, RUST)
        m.box(at(HALF + 3.4, n), E, (0.35, 0.3), LOW, LOW + 0.55, RUST)
        m.box(at(HALF + 0.06, n), E, (0.05, 0.25), z(21.5), z(25), RUST, True)
    m.box(at(1.0, 24.0), E, (0.45, 0.35), top + RISE * HALF - 0.5, top + RISE * HALF + 1.5, DRESSED)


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
    turned(m, c, [(r * FT / math.cos(math.pi / 8), z(h)) for r, h in dome], DULL, 8,
           turn + math.pi / 8)  # fmt: skip
    ball = [(0.95 * math.cos(t), 121.5 + 0.95 * math.sin(t))
            for t in (math.pi * (k / 6 - 0.5) for k in range(7))]  # fmt: skip
    turned(m, c, [(max(0.0, r) * FT, z(h)) for r, h in ball], DULL, 10)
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


def feet(h):
    """A height over the lawn as the drawings' feet over their water table."""
    return (LOW + h - FLOOR) / FT


def pair(w, s, foot, head, half=0.45, trim="trim"):
    """Two sash windows side by side in white, with flat stones over and under them."""
    holes = []
    for d in (-0.52, 0.52):
        q = (s + d - half, s + d + half, LOW + foot, LOW + head)
        windows.frame(w, *q, -0.1, 0.07, 1, 2, "white")
        holes.append(pane(s + d, half, q[2], q[3]))
    for h0, h1, out in ((foot - 0.18, foot, 0.08), (head, head + 0.24, 0.04)):
        w.slab(s - half - 0.7, s + half + 0.7, LOW + h0, LOW + h1, out, trim)
    return holes


def gabled(m, ridge, half, n0, n1, eave, top, mat, over=0.3):
    """The two slopes of a cross gable: its ridge on e = `ridge`, from n0 to n1."""
    fall = (top - eave) / half
    for k in (-1, 1):
        x, low = ridge + k * (half + over), LOW + eave - over * fall
        q = [(*at(ridge, n0), LOW + top), (*at(ridge, n1), LOW + top), (*at(x, n1), low),
             (*at(x, n0), low)]  # fmt: skip
        slope(m, q[::-1] if (k > 0) == (n1 > n0) else q, mat)


def boards(w, line, wide=0.16, out=0.32):
    """White boards along the edge of a gable, `line` in (s, height)."""
    w.raised(LineString(line).buffer(wide, join_style="mitre", cap_style="flat"), "white", out)


def hall(m):
    """The parish house: the stone hall with its cross gable, then two storeys of tan brick with a
    cream wing toward the green."""
    w0, e0, s0, n0 = HALL
    low, mid = LOW - 0.6, (s0 + n0) / 2
    stone, tan = (8.1, 12.7), (7.0, 12.1)  # eave and ridge
    # the stone hall
    w = face(m, (SPLIT, n0), (w0, n0))
    holes = [
        window(w, SPLIT - e, feet(1.5), feet(6.7), 0.95) for e in (-11.6, -7.6, 6.0, 10.0, 14.2)
    ]
    w.skin([(0, low), (w.len, low), (w.len, LOW + stone[0]), (0, LOW + stone[0])], holes)
    for a, b in (((3.4, n0), (3.4, 42.2)), ((-5.4, 42.2), (-5.4, n0))):
        face(m, a, b).flat(0, 42.2 - n0, low, LOW + 8.2, "wall")
    w = face(m, (3.4, 42.2), (-5.4, 42.2))
    c = w.len / 2
    big = window(w, c, feet(1.6), feet(7.6), 1.7)
    top = [(w.len, LOW + 8.1), (c, LOW + 11.6), (0, LOW + 8.1)]
    w.skin([(0, low), (w.len, low), *top], [big, rose(w, c, feet(9.3), 0.6)])
    boards(w, top)
    w.quoins(low, LOW + 8.0)
    gabled(m, -1.0, 4.4, 42.5, mid, 8.1, 11.6, GRAY)
    w = face(m, (w0, n0), (w0, s0))  # the gable toward Broad Street
    c = w.len / 2
    holes = [window(w, c, feet(5.6), feet(9.8), 1.15),
             low_window(w, c - 3.2, feet(1.4), feet(4.5), 1.1),
             low_window(w, c + 3.2, feet(1.4), feet(4.5), 1.1)]  # fmt: skip
    top = [(w.len, LOW + stone[0]), (c, LOW + stone[1]), (0, LOW + stone[0])]
    w.skin([(0, low), (w.len, low), *top], holes)
    boards(w, top)
    w.quoins(low, LOW + stone[0])
    pier = at(w0 - 0.2, s0 + 1.6)
    m.box(pier, E, (0.55, 0.55), low, LOW + 10.4, STONE)
    m.box(pier, E, (0.68, 0.68), LOW + 10.4, LOW + 10.8, DRESSED, True)
    m.box(pier, E, (0.5, 0.5), LOW + 10.8, LOW + 11.5, DRESSED)
    w = face(m, (w0, s0), (-HALF, s0))
    w.skin([(0, low), (w.len, low), (w.len, LOW + stone[0]), (0, LOW + stone[0])],
           [window(w, 2.4, feet(1.5), feet(6.2), 0.8)])  # fmt: skip
    w = face(m, (HALF, s0), (SPLIT, s0))
    w.skin([(0, low), (w.len, low), (w.len, LOW + stone[0]), (0, LOW + stone[0])],
           [window(w, s, feet(1.5), feet(6.2), 0.8) for s in (6.4,)])  # fmt: skip
    # the small porch of red-brown brick beside the church
    for a, b in (((8.4, s0), (8.4, 26.4)), ((13.0, 26.4), (13.0, s0))):
        face(m, a, b).flat(0, s0 - 26.4, low, LOW + 3.3, "brick")
    w = face(m, (8.4, 26.4), (13.0, 26.4))
    c = w.len / 2
    door_ = arch(c, 0.62, LOW + 0.5, LOW + 2.9)
    w.sheet(Polygon(door_), "white", -0.1)
    w.surround(door_, 0.2, 0.05, "trim", LOW + 0.5)
    edge = [(w.len, LOW + 3.5), (c, LOW + 4.9), (0, LOW + 3.5)]
    w.skin([(0, low), (w.len, low), *edge], [door_], "brick")
    w.raised(LineString(edge).buffer(0.12, join_style="mitre", cap_style="flat"), "trim", 0.1, -0.3)
    m.poly([w.at(s, h, -0.29) for s, h in edge[::-1]], BRICK)
    m.poly([(*at(e, n), LOW + 3.3) for e, n in ((8.4, 26.4), (13.0, 26.4), (13.0, s0), (8.4, s0))],
           GRAY)  # fmt: skip
    # the tan part, two storeys of windows in pairs
    rows = ((1.3, 3.1), (4.6, 6.4))
    for a, b, spots in (((e0, n0), (SPLIT, n0), [2.6 + 4.55 * k for k in range(8)]),
                        ((SPLIT, s0), (WING[0], s0), [2.2, 6.6, 11.0]),
                        ((WING[1], s0), (e0, s0), [1.7, 4.8, 7.9]),
                        ((e0, s0), (e0, n0), [3.4, 9.6])):  # fmt: skip
        w = face(m, a, b)
        holes = [h for s in spots for q in rows for h in pair(w, s, *q)
                 if not (a == (e0, n0) and abs(e0 - s - 24.5) < 2.3)]  # fmt: skip
        eave = [(w.len, LOW + tan[0]), (0, LOW + tan[0])]
        if a == (e0, s0):
            eave.insert(1, (w.len / 2, LOW + tan[1]))
            boards(w, eave)
        w.skin([(0, low), (w.len, low), *eave], holes, "buff")
        w.slab(0, w.len, LOW + 3.95, LOW + 4.12, 0.05, "trim")
    w = face(m, (SPLIT, s0), (SPLIT, n0))  # the hall's own gable stands over the lower roof
    c = w.len / 2
    w.skin([(0, LOW + 6), (w.len, LOW + 6), (w.len, LOW + stone[0]), (c, LOW + stone[1]),
            (0, LOW + stone[0])], [])  # fmt: skip
    for x0, x1, (eave, ridge) in ((w0 - 0.3, SPLIT + 0.15, stone), (SPLIT, e0 + 0.3, tan)):
        for y in (s0 - 0.35, n0 + 0.35):
            up = LOW + eave - 0.2
            q = [(*at(x0, mid), LOW + ridge), (*at(x0, y), up), (*at(x1, y), up),
                 (*at(x1, mid), LOW + ridge)]  # fmt: skip
            slope(m, q if y < mid else q[::-1], GRAY)
    m.box(at(24.45, 42.0), E, (1.05, 0.75), low, LOW + 12.6, BUFF)  # the broad stack
    m.box(at(24.45, 42.0), E, (1.15, 0.85), LOW + 12.6, LOW + 12.85, DRESSED, True)
    # the cream wing
    x0, x1, y0 = WING
    for a, b in (((x0, s0), (x0, y0)), ((x1, y0), (x1, s0))):
        w = face(m, a, b)
        w.skin(pane(w.len / 2, w.len / 2, low, LOW + 7.7), pair(w, w.len / 2, 1.2, 3.4), "cream")
    w = face(m, (x0, y0), (x1, y0))
    c = w.len / 2
    entry = arch(c, 0.75, LOW + 0.55, LOW + 3.3)
    w.sheet(Polygon(pane(c, 0.75, LOW + 0.55, LOW + 2.55)), "white", -0.12)
    w.flat(c - 0.012, c + 0.012, LOW + 0.55, LOW + 2.55, "black", -0.11)
    w.surround(entry, 0.28, 0.08, "white", LOW + 0.55)
    holes = [entry]
    for d in (-4.4, 4.4):
        holes += pair(w, c + d, 1.0, 3.3, 0.47, "white")
    for d in (-2.3, 2.3):
        q = (c + d - 0.6, c + d + 0.6, LOW + 4.7, LOW + 6.5)
        windows.frame(w, *q, -0.1, 0.07, 3, 4, "white")
        holes.append(pane(c + d, 0.6, q[2], q[3]))
    eye = circle(c, LOW + 9.0, 0.62)
    turns = [(0.62 * math.cos(t), 0.62 * math.sin(t)) for t in (math.pi * k / 4 for k in range(4))]
    spokes = [[(c - x, LOW + 9.0 - y), (c + x, LOW + 9.0 + y)] for x, y in turns]
    w.bars(eye, spokes, 0.05, "white", 0.15, 0.05)
    w.raised(ring_of(c, LOW + 9.0, 0.62, 0.8), "white", 0.05)
    top = [(w.len, LOW + 7.7), (c, LOW + 11.8), (0, LOW + 7.7)]
    w.skin([(0, low), (w.len, low), *top], [*holes, eye], "cream", 0.2)
    boards(w, top)
    m.box(at((x0 + x1) / 2, y0 - 0.6), E, (1.2, 0.6), low, LOW + 0.53, DRESSED)
    gabled(m, (x0 + x1) / 2, (x1 - x0) / 2, y0 - 0.35, mid, 7.7, 11.8, GRAY)


def board(m, p, c, face_, wide, high, lines, green=False):
    """A sign on two posts that looks the way `face_` (a unit vector)."""
    g, u = p.z(*c), (-face_[1], face_[0])
    a, b = ((c[0] + u[0] * k * wide / 2, c[1] + u[1] * k * wide / 2) for k in (-1, 1))
    post = ("metal", "trim_1f3d2e", "#1f3d2e") if green else WHITE
    mats = {"sign": post if green else BLACK, "ink": GILT, "rim": GILT}
    for q in (a, b):
        m.box(q, u, (0.07, 0.07), g - 0.2, g + 0.75 + high, post)
        turned(
            m, q, [(0.0, g + 0.74 + high), (0.1, g + 0.84 + high), (0.0, g + 0.95 + high)], post, 8
        )
    for i, j in ((a, b), (b, a)):  # both sides have the words
        w = Face(m, i, j, mats)
        w.slab(0.05, wide - 0.05, g + 0.7, g + 0.7 + high, 0.04, "sign", back=0.0)
        rim = [Polygon(pane(wide / 2, wide / 2 - d, g + 0.65 + d, g + 0.75 + high - d))
               for d in (0.09, 0.12)]  # fmt: skip
        w.raised(rim[0].difference(rim[1]), "rim", 0.045)
        step = (high - 0.2) / len(lines)
        for k, text in enumerate(lines):
            size = min(step * 0.62, (wide - 0.4) / len(text) * 1.02)
            letters.write(w, text, size, wide / 2, g + 0.6 + high - step * (k + 0.8), "ink", 0.05)


def yard(m, p):
    """What stands and grows round the church."""
    west = (-0.998, 0.06)
    name = ("BLOOMFIELD", "PRESBYTERIAN CHURCH", "ON THE GREEN")
    board(m, p, (47.2, 207.5), west, 2.7, 1.25, name)
    board(m, p, (69.4, 249.0), (-0.75, -0.66), 2.3, 1.1, name, True)
    board(m, p, (52.6, 233.6), (-0.6, -0.8), 2.4, 0.9, ("ALL ARE WELCOME",), True)
    board(m, p, (70.7, 288.0), west, 1.7, 0.9, ("PARISH HOUSE",), True)
    garden.hedge(m, at(-10.1, 1.5), at(-10.1, 24.5), p.z, 1.0, 1.05)
    for e, n, rad, high in ((-10.6, 0.2, 0.7, 1.1), (10.2, 1.4, 0.7, 1.1), (10.2, 4.4, 0.6, 0.9),
                            (-10.8, 26.6, 0.8, 1.2)):  # fmt: skip
        c = at(e, n)
        garden.bush(m, c, p.z(*c) - 0.05, rad, high)


def lane(m, p):
    """The lane between the church and Broad Street: worn grey asphalt with its paint."""
    wide, line = towngreen.DRIVE
    whole = towngreen.ribbon(wide - 0.1, line).difference(p.shape("road").buffer(0.3))
    for g in getattr(whole, "geoms", [whole]):
        laid(m, p, g.exterior.coords[:-1], WORN)
    mid = LineString(towngreen.bend(line))

    def spot(s, v=0.0):
        a, b = mid.interpolate(s), mid.interpolate(s + 0.4)
        d = a.distance(b)
        u = ((b.x - a.x) / d, (b.y - a.y) / d)
        return (a.x + u[1] * v, a.y - u[0] * v), u  # v to the right of the way north

    def strip(s0, s1, v, mat, half=0.06):
        n = max(1, round((s1 - s0) / 2))
        for k in range(n):
            a, b = (s0 + (s1 - s0) * (k + j) / n for j in (0, 1))
            ring = [spot(a, v + half)[0], spot(b, v + half)[0], spot(b, v - half)[0],
                    spot(a, v - half)[0]]  # fmt: skip
            m.poly([(x, y, p.z(x, y) + 0.06) for x, y in ring], mat)

    for k in range(12):
        strip(12 + 4.5 * k, 14 + 4.5 * k, 0.4, MARK)
    strip(10, 66, -3.0, YELLOW)
    for text, s, v in (("DROP", 27, 1.9), ("OFF", 24.6, 1.9), ("THRU", 27, -1.3), ("DROP", 51, 1.9),
                       ("OFF", 48.6, 1.9), ("THRU", 51, -1.3)):  # fmt: skip
        (x, y), u = spot(s, v)
        for t in letters.word(text, 1.5)[0]:
            pts = [(x + a * 0.4 * u[1] + b * u[0], y - a * 0.4 * u[0] + b * u[1])
                   for a, b in t]  # fmt: skip
            m.poly([(q[0], q[1], p.z(*q) + 0.06) for q in pts], MARK)
    for v in (1.9, -1.3):  # arrows
        for ring in ([(-0.08, 0), (0.08, 0), (0.08, 1.3), (-0.08, 1.3)],
                     [(-0.3, 1.3), (0.3, 1.3), (0, 2.1)]):  # fmt: skip
            pts = [spot(33 + b, v + a)[0] for a, b in ring]
            m.poly([(q[0], q[1], p.z(*q) + 0.06) for q in pts], MARK)
    for v in (-3.9, 3.9):  # at the north end, toward who comes from there
        q, u = spot(71.5, v)
        z = p.z(*q)
        m.box(q, u, (0.03, 0.03), z - 0.2, z + 2.7, ("metal", "trim_7d8285", "#7d8285"))
        side = (-u[1], u[0])
        a, b = ((q[0] + u[0] * 0.05 + side[0] * k, q[1] + u[1] * 0.05 + side[1] * k)
                for k in (0.38, -0.38))  # fmt: skip
        w = Face(m, b, a, {"white": WHITE, "red": RED})
        if (w.at(0, 0, 1)[0] - a[0]) * u[0] + (w.at(0, 0, 1)[1] - a[1]) * u[1] < 0:
            w = Face(m, a, b, {"white": WHITE, "red": RED})
        w.slab(0, 0.76, z + 1.95, z + 2.7, 0.0, "white", back=-0.02)
        m.poly([w.at(t, z + h, -0.02) for t, h in ((0.76, 1.95), (0, 1.95), (0, 2.7), (0.76, 2.7))],
               WHITE)  # fmt: skip
        w.raised(Polygon(circle(0.38, z + 2.325, 0.35)), "red", 0.01)
        w.slab(0.12, 0.64, z + 2.27, z + 2.38, 0.02, "white")
        letters.write(w, "DO NOT", 0.1, 0.38, z + 2.46, "white", 0.02)
        letters.write(w, "ENTER", 0.1, 0.38, z + 2.1, "white", 0.02)


def trees(p):
    """A great blue spruce left of the front."""
    kinds, c = p.d["kinds"], (74.6, 246.4)
    if "NorwaySpruce" not in kinds:
        kinds.append("NorwaySpruce")
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], c) > 5]
    p.d["trees"].append([*c, 9.4, 3.4, kinds.index("NorwaySpruce")])


def build(m, p):
    front(m)
    nave(m)
    steeple(m)
    hall(m)
    with m.inferred():
        yard(m, p)
        lane(m, p)
    trees(p)
