"""The main building of the Bloomfield Public Library (1960s) between the esplanade and State
Street, as it stands in October 2026: on every side wide panels of red-brown brick, each a little
folded, and between two of them a narrow slot of windows with a white upright fin; a thin white
slab edge follows the folds round the whole building.

Outline from the plan, heights from the 2023 scan. UNVERIFIED: the south side, the depth of the
folds (from the zigzag of the roof's white edge in the 2020 aerial).
"""

import math

import garden
import letters
from civic import laid
from forms import turned
from looks import material
from openings import Face, bar
from shapely.geometry import Point, Polygon
from shapes import cdt

ID = "1071175227"
LOW = 40.79
CORNERS = [(-78.04, -19.08), (-47.51, -22.14), (-42.94, 23.06), (-73.47, 26.13)]
COUNT = (6, 9, 6, 9)  # slots on the south, east, north and west side
FOLD, SLOT = 0.36, 0.44  # how far a panel stands out at its fold, half a slot
SLAB, TOP = 6.3, 7.62
BRICK = material("brick", "#a4624d")
WHITE = ("", "trim_efece4", "#efece4")
DARK = ("metal", "trim_2c2e30", "#2c2e30")
CAP = ("metal", "trim_b9bab8", "#b9bab8")
BLACK = ("roof", "roof_2e3033", "#2e3033")
GLASS = ("glass", "window", "#2b3640")
BAND = ("", "trim_d9d3c4", "#d9d3c4")
SILVER = ("metal", "trim_b4b8ba", "#b4b8ba")
ASPHALT = ("asphalt", "drive_worn", "#77767a")
IRON = ("metal", "trim_1c1d1f", "#1c1d1f")
MATS = {"wall": BRICK, "white": WHITE, "glass": GLASS, "dark": DARK, "band": BAND,
        "silver": SILVER, "door": ("metal", "door_5d5148", "#5d5148")}  # fmt: skip


def z(h):
    return LOW + h


def side(i):
    """The points of a side from corner to corner: fold, slot, slot, fold, slot ..."""
    a, b = CORNERS[i], CORNERS[(i + 1) % 4]
    long = math.dist(a, b)
    u = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
    n = (u[1], -u[0])
    p = lambda s, o: (a[0] + u[0] * s + n[0] * o, a[1] + u[1] * s + n[1] * o)  # noqa: E731
    one = long / COUNT[i]
    out = []
    for k in range(COUNT[i]):
        mid = one * (k + 0.5)
        if k:
            out.append(("fold", p(one * k, FOLD)))
        out += [("slot", p(mid - SLOT, 0.0)), ("end", p(mid + SLOT, 0.0))]
    return out, p, one


def outline():
    pts = []
    for i in range(4):
        a, b, c = CORNERS[i - 1], CORNERS[i], CORNERS[(i + 1) % 4]
        out = [0.0, 0.0]
        for p, q in ((a, b), (b, c)):
            d = math.dist(p, q)
            out[0] += (q[1] - p[1]) / d * FOLD
            out[1] -= (q[0] - p[0]) / d * FOLD
        pts.append(("fold", (b[0] + out[0], b[1] + out[1])))
        pts += side(i)[0]
    return pts


def footprint():
    s = side(1)[1]
    porch = Polygon([s(20.1, 0), s(20.1, 0.75), s(25.2, 0.75), s(25.2, 0)])
    return Polygon([q for _, q in outline()]).union(porch).buffer(0.02)


def slot(m, a, b):
    """Two strips of windows, dark, five panes high, and the thick white fin between them."""
    w = Face(m, a, b, MATS)
    mid = w.len / 2
    w.flat(0, w.len, z(-0.7), z(SLAB), "glass", -0.12)
    for s in (0.0, w.len):
        w.slab(max(0, s - 0.07), min(w.len, s + 0.07), z(-0.7), z(SLAB), 0.02, "white", -0.12)
    w.slab(mid - 0.09, mid + 0.09, z(-0.7), z(SLAB), 0.34, "white", -0.12)
    for h in (0.0, 1.25, 2.5, 3.75, 5.0):
        w.slab(0.05, w.len - 0.05, z(h) - 0.04, z(h) + 0.04, -0.05, "white", -0.12)
    w.flat(0.05, w.len - 0.05, z(-0.7), z(0.0), "white", -0.08)


def entrance(m, p):
    """Toward the esplanade: a white slab roof with a very low peak, a white screen of upright
    slots, the name in dark capitals, six glass doors in silver frames."""
    at = side(1)[1]
    s0, s1, out = 20.1, 25.2, 0.7
    w = Face(m, at(s0, out), at(s1, out), MATS)
    mid = w.len / 2
    w.flat(0, w.len, z(-0.6), z(5.0), "dark", -0.12)
    for a, b in (((s0, 0), (s0, out)), ((s1, out), (s1, 0))):
        Face(m, at(*a), at(*b), MATS).flat(0, out, z(-0.6), z(5.0), "wall")
    for s in (0.0, w.len - 0.22):
        w.slab(s, s + 0.22, z(-0.6), z(5.0), 0.04, "white", -0.12)
    w.flat(0.22, w.len - 0.22, z(-0.6), z(3.15), "glass", -0.08)
    one = (w.len - 0.44) / 6
    for k in range(7):
        s = 0.22 + one * k
        w.slab(s - 0.035, s + 0.035, z(-0.6), z(3.15), -0.02, "silver", -0.1)
    for h, t in ((0.0, 0.16), (2.3, 0.09), (3.06, 0.09)):
        w.slab(0.22, w.len - 0.22, z(h), z(h + t), -0.02, "silver", -0.1)
    for k in range(6):
        s = 0.22 + one * (k + (0.86 if k % 2 == 0 else 0.14))
        w.slab(s - 0.015, s + 0.015, z(0.85), z(1.35), 0.05, "silver", 0.0)
    w.slab(0.0, w.len, z(3.15), z(3.85), 0.05, "band", -0.12)
    letters.write(w, "BLOOMFIELD PUBLIC LIBRARY", 0.19, mid, z(3.38), "dark", 0.056)
    for k in range(29):  # the screen
        s = 0.3 + (w.len - 0.6) * k / 28
        w.slab(s - 0.045, s + 0.045, z(3.85), z(4.95), 0.05, "white", -0.1)
    w.slab(0.2, w.len - 0.2, z(4.36), z(4.44), 0.05, "white", -0.1)
    e0, e1, deep = s0 - 0.5, s1 + 0.5, 2.7  # the roof with its low peak
    c = (e0 + e1) / 2
    for a, b, h0, h1 in ((e0, c, 5.0, 5.28), (c, e1, 5.28, 5.0)):
        ring = [(a, 0.0, h0), (a, deep, h0), (b, deep, h1), (b, 0.0, h1)]
        for lift, turn in ((0.22, 1), (0.0, -1)):
            r = [(*at(s, o), z(h + lift)) for s, o, h in ring]
            m.poly(r[::-1] if turn < 0 else r, WHITE)
        m.poly([(*at(a, deep), z(h0)), (*at(b, deep), z(h1)), (*at(b, deep), z(h1 + 0.22)),
                (*at(a, deep), z(h0 + 0.22))], WHITE)  # fmt: skip
    for s, turn in ((e0, 1), (e1, -1)):
        ends = ((0, 5.0), (deep, 5.0), (deep, 5.22), (0, 5.22))
        r = [(*at(s, o), z(h)) for o, h in ends]
        m.poly(r[::turn], WHITE)
    turned(m, at(c, 1.6), [(0.0, z(4.98)), (0.16, z(5.0)), (0.16, z(5.12))],
           ("glass", "lamp_globe", "#f3eedf"), 10)  # fmt: skip


def state_street(m, p):
    """The side of the car park: asphalt up to the wall, a small door with three steps, a kerb and
    the parking meters along the sidewalk."""
    pts, at, one = side(3)
    fold, end = at(6 * one, FOLD), at(6.5 * one - SLOT, 0.0)
    w = Face(m, fold, end, MATS)
    s = w.len / 2
    w.slab(s - 0.6, s + 0.6, z(0.35), z(2.75), 0.06, "white")
    w.slab(s - 0.48, s + 0.48, z(0.42), z(2.62), 0.08, "door")
    u = ((end[0] - fold[0]) / w.len, (end[1] - fold[1]) / w.len)
    c = w.at(s, 0, 0.6)[:2]
    ground = p.z(*c)
    n = 3
    for k in range(n):
        q = w.at(s, 0, 0.45 + 0.3 * k)[:2]
        m.box(q, u, (0.75, 0.45), ground - 0.3, z(0.42) - (z(0.42) - ground) * k / n, ASPHALT)
    ring = [at(-0.6, 0.0), at(-0.6, 2.2), at(9 * one + 0.6, 2.2), at(9 * one + 0.6, 0.0)]
    strip = Polygon(ring).difference(footprint())
    for g in getattr(strip, "geoms", [strip]):
        for t in cdt(g.segmentize(3.0)):
            m.poly([(x, y, p.z(x, y) + 0.03) for x, y in t], ASPHALT)
    road = p.shape("road")
    with m.inferred():
        foot = [("metal", "trim_2f6b45", "#2f6b45"), ("metal", "trim_c9a23a", "#c9a23a")]
        for k in range(12):
            q = at(2.0 + 3.6 * k, 21.5)
            if road.contains(Point(q)):
                continue
            g = p.z(*q)
            turned(m, q, [(0.045, g - 0.1), (0.045, g + 0.35)], foot[k % 2], 6)
            turned(m, q, [(0.03, g + 0.35), (0.03, g + 1.05), (0.085, g + 1.12), (0.09, g + 1.3),
                          (0.0, g + 1.44)], IRON, 8)  # fmt: skip


def build(m, p):
    pts = outline()
    south = len(side(0)[0]) + 1  # its corner and its points come first
    for k, ((kind, a), (_, b)) in enumerate(zip(pts, pts[1:] + pts[:1], strict=True)):
        with m.inferred(lambda mat, k=k: k < south):
            if kind == "slot":
                slot(m, a, b)
            else:
                Face(m, a, b, MATS).flat(0, math.dist(a, b), z(-0.7), z(SLAB), "wall")
    ring = Polygon([q for _, q in pts])
    grown = lambda d: list(ring.buffer(d, join_style="mitre").exterior.coords)[:-1]  # noqa: E731
    ccw = lambda r: r if Polygon(r).exterior.is_ccw else r[::-1]  # noqa: E731
    m.prism(ccw(grown(0.22)), z(SLAB), z(SLAB + 0.16), WHITE, True)
    m.prism(ccw(grown(-0.2)), z(SLAB + 0.16), z(SLAB + 0.4), DARK)
    m.prism(ccw(grown(-0.08)), z(SLAB + 0.4), z(TOP - 0.08), BRICK, True)
    m.prism(ccw(grown(-0.03)), z(TOP - 0.08), z(TOP), WHITE, True)
    m.prism(ccw(grown(-0.5)), z(TOP), z(TOP + 0.01), BLACK)
    entrance(m, p)
    state_street(m, p)
    at = side(1)[1]
    with m.inferred():  # the plant on the roof
        q = at(27.0, -10.0)
        m.box(q, (0.996, -0.09), (0.9, 0.9), z(TOP), z(TOP + 0.45), WHITE)
        for s, o in ((12.4, -9.6), (31.6, -10.4)):
            fan = [(0.55, z(TOP)), (0.55, z(TOP + 0.6)), (0.0, z(TOP + 0.7))]
            turned(m, at(s, o), fan, WHITE, 10)
        for s, o in ((8.0, -20.0), (18.0, -16.0), (36.0, -21.0), (40.0, -7.0)):
            turned(m, at(s, o), [(0.12, z(TOP)), (0.12, z(TOP + 0.5)), (0.0, z(TOP + 0.5))], CAP, 6)
        # clipped shrubs at the foot of the wall on the esplanade, a round-cut fir by the door
        for k in range(12):
            s = 1.6 + 3.4 * k + (2.0 if k > 5 else 0.0)
            if 17.5 < s < 28.6:
                continue
            q = at(s, 1.35)
            garden.bush(m, q, p.z(*q) - 0.05, 0.62, 0.95 + 0.2 * (k % 3), garden.HEDGE)
        q = at(28.0, 1.9)
        garden.cypress(m, q, p.z(*q), 1.35, 4.2, garden.BODY, 14, 14)
    walk = [at(18.6, 2.4), at(18.6, 5.6), at(27.0, 5.6), at(27.0, 2.4), at(25.6, 0.72),
            at(19.8, 0.72)]  # fmt: skip
    laid(m, p, walk, ("concrete", "sidewalk", "#b9b2a4"), 0.035)
    a, b = at(27.2, 2.6), at(27.2, 5.2)
    for h in (0.55, 0.95):
        bar(m, (*a, p.z(*a) + h), (*b, p.z(*b) + h), 0.025, IRON)
    for q in (a, b):
        m.box(q, (1, 0), (0.025, 0.025), p.z(*q) - 0.1, p.z(*q) + 0.97, IRON)
