"""Seibert Hall of Bloomfield's campus: three storeys of brick on a brownstone base, a slate mansard
with gabled dormers under a broad crown, an iron lace porch over two yellow doors, and the
college's bell between two stone piers before it.

The outline and the heights of the roof are the plan's (2023 scan). The west front is measured on
"Seibert Hall BC jeh.jpg" of Wikimedia Commons (17 March 2010, CC0), taken nearly square to it, with
the scan's length of the front as its scale. The quad side is in seibertquad.py. The two
ends, the colours, the car park and the hedge are as seen by eye in October 2026, the car park's
outline from the 2020 aerial. UNVERIFIED: the dormer at the north end, the front porch's depth, the
bell's sizes, and the places of the bushes and hedges along the front. The bell's place is from two
photographs (2010, 2023) and the slanting walk of the 2020 aerial.
"""

import math

import garden
import grounds
import kerbside
import seibertquad
import windows
from facade import Wall
from forms import turned
from letters import write
from looks import material
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt
from signs import sign
from techcenter import GLASS

ID = "786595794"
RING = [(62.05, -138.11), (60.24, -158.12), (74.46, -159.41), (76.28, -139.39)]
BRICK = material("brick", "#b06f55")
BROWN = ("concrete", "trim_6f544b", "#6f544b")  # brownstone
BASE = ("square_block", "wall_7d5243", "#7d5243")  # rough courses of it, with their joints
SLATE, FLAT = ("shingle", "roof_959799", "#959799"), ("roof", "roof_59636d", "#59636d")
CREAM = ("plaster", "trim_f0e6cb", "#f0e6cb")
YELLOW = ("wood", "trim_d8c67e", "#d8c67e")
SASH = ("metal", "trim_5d5347", "#5d5347")
IRON = ("metal", "trim_2e3331", "#2e3331")
LEAD = ("metal", "trim_4e4c4b", "#4e4c4b")  # the porch's roof
PALE = ("concrete", "wall_b9b6ae", "#b9b6ae")
BRONZE = ("metal", "trim_4b504d", "#4b504d")
PLATE = ("metal", "trim_4a3a28", "#4a3a28")
STONE = ("square_block", "wall_a89c88", "#a89c88")
COPING = ("concrete", "trim_9a9385", "#9a9385")
PAVER = material("brick", "#84594b")
SIGN = ("plaster", "trim_efeee9", "#efeee9")
MATS = {"wall": BRICK, "trim": BROWN, "glass": GLASS, "sash": SASH, "cream": CREAM, "iron": IRON,
        "yellow": YELLOW, "sign": SIGN, "unit": seibertquad.UNIT, "shade": seibertquad.SHADE,
        "brown": seibertquad.BROWN, "base": BASE}  # fmt: skip
LOW, FLOOR, TOP = 39.2, 41.62, 51.55  # the walls' foot, the base's top, the walls' top
EAVE, SLOPE, CROWN = 51.95, 55.27, 55.55  # the gutter, the slates' top, the roof
INSET, OUT = 1.35, 0.5  # how far the slates lean back, how far the eave stands out
STOREYS = [(FLOOR, 45.3, 42.5, 44.52), (45.3, 48.4, 46.1, 47.82), (48.4, TOP, 48.95, 50.5)]
COLUMNS = [1.62, 3.98, 6.3, 8.72, 11.2, 13.6, 16.08, 18.42]  # the windows' middles, from the north
DOORS = (6.24, 13.62)
WIDE = 0.98
PORCH, DEPTH = (5.35, 14.35), 2.4
BELL = (47.6, -148.3)  # west of the slanting walk, before the middle of the front
BUSHES = [  # along the front, before it, radius, height; the two beside the steps are clipped round
    (0.8, 1.0, 0.5, 0.8),
    (4.3, 2.0, 0.95, 1.6),
    (8.6, 3.5, 1.0, 1.7),
    (15.3, 1.0, 0.6, 1.5),
    (18.9, 1.0, 0.5, 0.9),
]
YEW = (58.0, -158.9)  # an egg of clipped yew at the south-west corner, two storeys high
OAK = (65.0, -125.2)
CORNER_HEDGE = [(74.6, -124.7), (62.5, -123.8), (60.9, -124.6), (60.2, -126.4), (59.4, -136.5)]
SIGN_AT = (77.3, -124.6)
BLADES = tuple(("leaf", f"flower_{c}", f"#{c}") for c in ("8a9a4d", "cbb98c"))
HEDGES = [(1.4, 3.3, 0.9), (9.8, 14.2, 3.0), (16.0, 18.3, 0.9)]  # from, to, before the front


def front():
    """The front's own line, for places along it (s) and before it (out)."""
    return Wall(None, *RING[:2], {})


def spot(s, out):
    return front().at(s, 0, out)[:2]


def footprint():
    porch = [spot(*p) for p in ((PORCH[0], 0), (PORCH[0], DEPTH), (PORCH[1], DEPTH), (PORCH[1], 0))]
    steps = [spot(*p) for p in ((5.45, 2.3), (5.45, 4.5), (7.3, 4.5), (7.3, 2.3))]
    return unary_union([Polygon(RING), Polygon(porch).buffer(0.01), Polygon(steps),
                        seibertquad.outlines(RING[2:4], RING[1:3])]).buffer(0)  # fmt: skip


def plaza():
    """From the steps to the walk along the front."""
    x, y = spot(6.35, 4.6)
    return box(54.5, y - 1.1, x + 0.1, y + 1.1)


def green():
    return seibertquad.lawn(*RING[2:4])


def trees(p):
    """Broad oaks and no conifers round the hall, none in the car park."""
    kinds, out = p.d["kinds"], []
    evergreen = [kinds.index(k) for k in ("NorwaySpruce", "WhitePine") if k in kinds]
    for t in p.d["trees"]:
        q = Point(t[:2])
        if grounds.LOT.buffer(1.0).contains(q) or math.dist(t[:2], YEW) < 3:
            continue
        if t[4] in evergreen and q.distance(Polygon(RING)) < 35:
            t = [*t[:4], kinds.index("PinOak" if t[2] > 11 else "RedMaple")]
        out.append(t)
    p.d["trees"] = [*out, [*OAK, 20.6, 6.4, kinds.index("PinOak")]]


def north_ground(m, p):
    """The clipped hedge round the corner, the college's sign and pier at its end, tall grass
    and low shrubs before it."""
    for a, b in zip(CORNER_HEDGE, CORNER_HEDGE[1:], strict=False):
        garden.hedge(m, a, b, p.z, 1.0, 1.3)
    sign(m, p.z, SIGN_AT, (-1.0, 0.03), seal="left", tall=2.05)
    garden.bed(m, [(74.6, -122.75), (79.6, -122.9), (79.6, -124.3), (74.6, -124.05)], p.z)
    with m.inferred():  # which plants stand where
        for x, y, r, high in ((78.9, -123.5, 0.6, 1.5), (75.2, -123.35, 0.5, 1.3)):
            garden.grass(m, (x, y), p.z(x, y), r, high, *BLADES)
        for x, y, r, high in ((78.0, -123.45, 0.4, 0.5), (77.1, -123.3, 0.36, 0.42),
                              (76.2, -123.45, 0.42, 0.5)):  # fmt: skip
            garden.bush(m, (x, y), p.z(x, y) - 0.05, r, high)
    if getattr(p, "props", None):  # at the mouth of the car park (UNVERIFIED: the exact spot)
        kerbside.put(p, "meter_station", (78.4, -123.0))
        kerbside.keep_off(p, (86.8, -122.2, 1.0))  # no "no parking" sign there
        for x, y in seibertquad.under(RING[2:4]):
            p.props.hold(x, y, 1.2)
        for k, s in enumerate((3.4, 6.3, 9.2)):  # cars with their fronts to the wall
            x, y = Wall(None, RING[3], RING[0], {}).at(s, 0, 4.1)[:2]
            p.props.car(x, y, math.atan2(-0.996, 0.09), "seibert", k)


def wall(m, k, columns, doors=()):
    """`doors`: the places without a window on the ground floor."""
    a, b = RING[k], RING[(k + 1) % 4]
    w = Wall(m, a, b, MATS)
    cellar = [(s - 0.5, s + 0.5, 40.55, 41.2) for s in columns]
    windows.row(w, LOW, FLOOR, [], (), wall="base")
    for s0, s1, z0, z1 in cellar:  # barred windows of the basement
        if k not in (0, 2) or not (k or PORCH[0] - 0.6 < (s0 + s1) / 2 < PORCH[1] + 0.6):
            w.flat(s0, s1, z0, z1, "glass", 0.01)
            for j in range(6):
                s = s0 + 0.1 + j * 0.16
                w.flat(s - 0.012, s + 0.012, z0, z1, "iron", 0.03)
    w.slab(0, w.len, FLOOR - 0.14, FLOOR, 0.06, "trim")
    for j, (z0, z1, foot, head) in enumerate(STOREYS):
        free = [s for s in columns if j or all(abs(s - d) > 0.5 for d in doors)]
        holes = [(s - WIDE / 2, s + WIDE / 2, foot, head) for s in free]
        windows.row(w, z0, z1, holes, (), (2, 2), True)
    for z, y, out in ((50.75, 50.85, 0.05), (50.95, 51.08, 0.08), (51.3, TOP, 0.16)):
        w.slab(-out, w.len + out, z, y, out, "cream" if out == 0.08 else "wall", ends=False)
    return w


def end(m, k, doors=()):
    """An end wall: three windows close together, the middle one narrow and a little lower, and a
    blind panel in the brick toward each corner. `doors`: storeys whose middle window is a door."""
    a, b = RING[k], RING[(k + 1) % 4]
    w = Wall(m, a, b, MATS)
    mid = w.len / 2
    windows.row(w, LOW, FLOOR, [], (), wall="base")
    w.slab(0, w.len, FLOOR - 0.14, FLOOR, 0.06, "trim")
    for j, (z0, z1, foot, head) in enumerate(STOREYS):
        small = (mid - 0.38, mid + 0.38, foot, head - 0.22)
        if j in doors:
            small = (mid - 0.45, mid + 0.45, z0 + 0.01, head - 0.1)
        holes = [(mid - 2.65, mid - 1.45, foot, head), small, (mid + 1.45, mid + 2.65, foot, head)]
        blind = [(s - 0.6, s + 0.6, foot, head) for s in (1.75, w.len - 1.75)]
        for t in cdt(box(0, z0, w.len, z1).difference(
                unary_union([box(s0, c, s1, d) for s0, s1, c, d in holes + blind]))):  # fmt: skip
            m.poly([w.at(*q) for q in t], BRICK)
        for s0, s1, c, d in blind:
            windows.reveal(w, s0, s1, c, d, 0.09, "wall")
            w.flat(s0, s1, c, d, "wall", -0.09)
            w.slab(s0 - 0.08, s1 + 0.08, c - 0.12, c, 0.06, "trim")
        for q in holes:
            if j in doors and q is small:
                windows.reveal(w, *q, 0.08, "cream")
                w.flat(*q, "cream", -0.08)
                for z, top in ((z0 + 0.15, z0 + 0.95), (z0 + 1.1, q[3] - 0.15)):
                    for s0, s1 in ((mid - 0.35, mid - 0.04), (mid + 0.04, mid + 0.35)):
                        w.slab(s0, s1, z, top, -0.05, "sign", -0.08)
                continue
            windows.window(w, q, 2, 2, True)
    for z, y, out in ((50.75, 50.85, 0.05), (50.95, 51.08, 0.08), (51.3, TOP, 0.16)):
        w.slab(-out, w.len + out, z, y, out, "wall", ends=False)
    return w


def strip(w, ends, out, tall, half=0.012):
    """A thin iron plate between two places (s, z), `tall` metres high, closed on both faces."""
    (s0, z0), (s1, z1) = ends
    for o in (out - half, out + half):
        q = [w.at(s0, z0, o), w.at(s1, z1, o), w.at(s1, z1 + tall, o), w.at(s0, z0 + tall, o)]
        w.m.poly(q if (o > out) == (s1 > s0) else q[::-1], IRON)


def escape(w):
    """The fire escape: a landing at each storey, rails, stairs that turn back at each landing, a
    ladder drawn up out of reach. Every bar is closed: one looks through it from all sides."""
    half, deep, mid = 3.2, 1.25, w.len / 2
    u, a, b = w.u, mid - half, mid + half

    def bar(s0, s1, o0, o1, z0, z1):
        w.m.box(w.at((s0 + s1) / 2, 0, (o0 + o1) / 2)[:2], u, ((s1 - s0) / 2, (o1 - o0) / 2),
                z0, z1, IRON, True)  # fmt: skip

    heights = [z[0] + 0.45 for z in STOREYS]
    for k, z in enumerate(heights):
        bar(a, b, 0, deep, z, z + 0.07)
        for h in (0.5, 0.95):
            bar(a, b, deep - 0.04, deep, z + h, z + h + 0.04)
            for t in (a, b - 0.04):
                bar(t, t + 0.04, 0, deep - 0.04, z + h, z + h + 0.04)
        for i in range(17):
            t = a + (b - a - 0.03) * i / 16
            bar(t, t + 0.03, deep - 0.035, deep - 0.005, z + 0.07, z + 0.95)
        if k:
            s0, s1 = (b - 0.3, a + 0.9) if k % 2 else (a + 0.3, b - 0.9)
            low = heights[k - 1] + 0.07
            for o in (0.45 * deep, 0.86 * deep):
                strip(w, ((s0, low), (s1, z)), o, 0.18)
            for i in range(1, 10):
                s, y = s0 + (s1 - s0) * i / 10, low + (z - low) * i / 10 + 0.08
                bar(s - 0.1, s + 0.1, 0.45 * deep + 0.012, 0.86 * deep - 0.012, y, y + 0.03)
    for t in (a + 0.3, a + 0.7):
        bar(t, t + 0.04, deep - 0.14, deep - 0.1, max(LOW + 2.4, heights[0] - 2.4), heights[0])


def north(m):
    """The end toward Liberty Street with its iron fire escape and the name on a white board."""
    w = end(m, 3)
    escape(w)
    w.slab(1.0, 2.9, 45.02, 45.38, 0.05, "sign")
    write(w, "SEIBERT HALL", 0.17, 1.95, 45.12, "iron", 0.055)
    for s in (1.25, 2.1):
        w.slab(s, s + 0.55, 44.6, 44.88, 0.04, "sign")
    return w


def ring_out(d):
    """The outline, `d` metres wider on every side."""
    return list(Polygon(RING).buffer(d, join_style="mitre").exterior.coords)[:-1]


def level(inner, z):
    return [(*p, z) for p in inner]


def roof(m):
    """The eave, the slates, the crown that stands out over them, and the chimney."""
    m.prism(ring_out(0.18), TOP, EAVE - 0.16, BRICK, True)
    m.prism(ring_out(OUT), EAVE - 0.16, EAVE, CREAM, True)  # one thin cornice
    foot, head = ring_out(0.25), ring_out(0.25 - INSET)
    foot = [min(foot, key=lambda p, c=c: math.dist(p, c)) for c in RING]
    head = [min(head, key=lambda p, c=c: math.dist(p, c)) for c in RING]
    for i in range(4):
        j = (i + 1) % 4
        m.poly([(*foot[i], EAVE), (*foot[j], EAVE), (*head[j], SLOPE), (*head[i], SLOPE)], SLATE)
        lip = [min(ring_out(0.42 - INSET), key=lambda p, c=c: math.dist(p, c)) for c in RING]
        m.poly([(*head[i], SLOPE), (*head[j], SLOPE), (*lip[j], CROWN - 0.12),
                (*lip[i], CROWN - 0.12)], CREAM)  # fmt: skip
        m.poly([(*lip[i], CROWN - 0.12), (*lip[j], CROWN - 0.12), (*lip[j], CROWN),
                (*lip[i], CROWN)], CREAM)  # fmt: skip
    m.poly(level(lip, CROWN), FLAT)
    # two low stacks on the middle line, one near each long side as on the aerial, and a vent
    for c, half in (((62.9, -149.2), 1.2), ((70.0, -149.8), 1.15)):
        m.box(c, (0.996, -0.09), (half, 0.38), CROWN - 0.1, CROWN + 0.75, PALE)
        m.box(c, (0.996, -0.09), (half + 0.07, 0.45), CROWN + 0.75, CROWN + 0.85, COPING, True)
    m.box((66.5, -149.5), (0.996, -0.09), (0.35, 0.3), CROWN - 0.1, CROWN + 0.45, PALE)


def dormer(w, s):
    """A sash window in cream wood with a small gable, standing on the foot of the slates."""
    m, out = w.m, 0.2  # at the foot of the slates
    foot, head, peak = EAVE + 0.12, 53.85, 54.62
    lean = lambda z: 0.25 - INSET * (z - EAVE) / (SLOPE - EAVE)  # noqa: E731
    half, glass = 0.62, 0.4
    around = ((-half, -glass, foot, head), (glass, half, foot, head),
              (-glass, glass, foot, foot + 0.1), (-glass, glass, head - 0.2, head))  # fmt: skip
    for a, b, c, d in around:
        w.flat(s + a, s + b, c, d, "cream", out)
    hole = (s - glass, s + glass, foot + 0.1, head - 0.2)
    w.flat(*hole, "glass", out)
    windows.frame(w, *hole, out + 0.02, 0.05, 1, 2, "sash")
    m.poly([w.at(s - half, head, out), w.at(s + half, head, out), w.at(s, peak - 0.1, out)], CREAM)
    for q, turn in ((s - half, 1), (s + half, -1)):
        side = [w.at(q, foot, lean(foot)), w.at(q, foot, out), w.at(q, head, out),
                w.at(q, head, lean(head))]  # fmt: skip
        m.poly(side[::turn], SLATE)
    for turn in (-1, 1):
        q, low = s + turn * (half + 0.25), head - 0.3
        top = [w.at(q, low, out + 0.17), w.at(s, peak, out + 0.17), w.at(s, peak, lean(peak)),
               w.at(q, low, lean(low))]  # fmt: skip
        m.poly(top[::turn], SLATE)
        m.poly([(x, y, z - 0.03) for x, y, z in top[::-turn]], CREAM)
        lip = out + 0.18
        edge = [w.at(q, low - 0.16, lip), w.at(s, peak - 0.17, lip), w.at(s, peak, lip),
                w.at(q, low, lip)]  # fmt: skip
        m.poly(edge[::-turn], CREAM)


def door(w, s):
    """A yellow door with four small arched lights under a round panel, in a yellow frame."""
    half, foot, spring = 0.6, FLOOR, 44.1
    w.flat(s - half, s + half, foot, spring, "cream", 0.03)
    arch = [(s + half * math.cos(t), spring + 0.52 * math.sin(t))
            for t in (math.pi * k / 10 for k in range(11))]  # fmt: skip
    w.m.poly([w.at(x, z, 0.03) for x, z in arch], CREAM)
    w.slab(s - half, s + half, spring - 0.06, spring + 0.06, 0.09, "cream")
    w.flat(s - 0.46, s + 0.46, foot + 0.04, spring - 0.14, "yellow", 0.05)
    for k in range(4):
        q = s - 0.27 + k * 0.18
        w.flat(q - 0.055, q + 0.055, spring - 0.68, spring - 0.38, "glass", 0.06)
        w.m.poly([w.at(q + 0.055, spring - 0.38, 0.06), w.at(q, spring - 0.3, 0.06),
                  w.at(q - 0.055, spring - 0.38, 0.06)], GLASS)  # fmt: skip
    for a, b in ((-0.38, -0.05), (0.05, 0.38)):  # the panels
        for z0, z1 in ((foot + 0.2, foot + 0.75), (foot + 0.88, foot + 1.55)):
            w.flat(s + a, s + b, z0, z1, "cream", 0.056)
    w.slab(s + 0.36, s + 0.42, foot + 0.95, foot + 1.03, 0.11, "iron", back=0.05)


def lace(w, s0, s1, z0, z1, out, step=0.17, thin=0.014):
    """Cast iron lace: a frame filled with crossed bars, seen from both sides."""
    m, at = w.m, w.at

    def bar(a, b, c, d):
        n = math.dist((a, b), (c, d))
        u, v = -(d - b) / n * thin, (c - a) / n * thin
        for side in (1, -1):
            o = out + side * 0.004
            q = [at(a - u, b - v, o), at(c - u, d - v, o), at(c + u, d + v, o),
                 at(a + u, b + v, o)]  # fmt: skip
            m.poly(q[::side], IRON)

    for a, b, c, d in ((s0, z0, s0, z1), (s1, z0, s1, z1), (s0, z0, s1, z0), (s0, z1, s1, z1)):
        bar(a, b, c, d)
    across, up = max(1, round((s1 - s0) / step)), max(1, round((z1 - z0) / step))
    for i in range(across):
        for j in range(up):
            a, c = s0 + (s1 - s0) * i / across, s0 + (s1 - s0) * (i + 1) / across
            b, d = z0 + (z1 - z0) * j / up, z0 + (z1 - z0) * (j + 1) / up
            bar(a, b, c, d) if (i + j) % 2 else bar(a, d, c, b)


def porch(w, ground):
    m, (s0, s1) = w.m, PORCH
    at = w.at
    middle, u = lambda a, b, o, q: at((a + b) / 2, 0, (o + q) / 2)[:2], w.u

    def solid(a, b, o, q, z0, z1, mat, under=False):
        m.box(middle(a, b, o, q), u, ((b - a) / 2, (q - o) / 2), z0, z1, mat, under)

    solid(s0, s1, 0, DEPTH, FLOOR - 0.22, FLOOR, BROWN, True)
    for s in (s0 + 0.2, 7.55, 11.3, s1 - 0.2):  # piers under the floor
        solid(s - 0.2, s + 0.2, DEPTH - 0.45, DEPTH - 0.05, LOW, FLOOR - 0.2, BROWN)
    eave, high = 44.95, 45.62
    q = [at(s0 - 0.35, eave + 0.16, DEPTH + 0.35), at(s1 + 0.35, eave + 0.16, DEPTH + 0.35),
         at(s1 + 0.1, high, 0), at(s0 - 0.1, high, 0)]  # fmt: skip
    m.poly(q, LEAD)
    for turn, s, t in ((1, s0 - 0.35, s0 - 0.1), (-1, s1 + 0.35, s1 + 0.1)):
        end = [at(t, eave, 0), at(s, eave, DEPTH + 0.35), at(s, eave + 0.16, DEPTH + 0.35),
               at(t, high, 0)]  # fmt: skip
        m.poly(end[::turn], CREAM)
    solid(s0 - 0.35, s1 + 0.35, 0, DEPTH + 0.35, eave - 0.02, eave + 0.16, CREAM, True)
    for k in range(6):
        s = s0 + 0.2 + (s1 - s0 - 0.4) * k / 5
        solid(s - 0.05, s + 0.05, DEPTH + 0.02, DEPTH + 0.3, eave - 0.2, eave, CREAM, True)
    line = DEPTH - 0.08
    posts = [s0 + 0.05, 7.4, 9.7, 12.0, s1 - 0.4]
    for s in posts:
        lace(w, s, s + 0.35, FLOOR, eave - 0.05, line)
    for a, b in zip(posts, posts[1:], strict=False):  # brackets, and the frieze under the eave
        lace(w, a + 0.35, b, eave - 0.24, eave - 0.05, line)
        for s, way in ((a + 0.35, 1), (b, -1)):
            for z, wide in ((eave - 0.42, 0.6), (eave - 0.6, 0.32)):
                lace(w, min(s, s + way * wide), max(s, s + way * wide), z, z + 0.18, line)
    for a, b in ((7.75, 9.7), (10.05, 12.0), (12.35, s1 - 0.4)):
        lace(w, a, b, FLOOR + 0.1, FLOOR + 0.92, line)
    for s in (s0 + 0.05, s1 - 0.05):  # the ends
        end = Wall(m, at(s, 0, line)[:2], at(s, 0, 0.05)[:2], MATS)
        lace(end, 0.0, 0.3, FLOOR, eave - 0.05, 0)
        lace(end, 0.3, end.len, FLOOR + 0.1, FLOOR + 0.92, 0)
    a, b = 5.45, 7.3
    low = ground(*at(6.35, 0, 4.6)[:2])
    count, tread = 8, 0.3
    for k in range(1, count):
        o = DEPTH + (k - 1) * tread
        solid(a, b, o - 0.02, o + tread, LOW, FLOOR - k * (FLOOR - low) / count, BROWN)
    foot = DEPTH + (count - 1) * tread
    for s in (a + 0.04, b - 0.04):  # the rails
        for up in (0.5, 0.92):
            z0, z1 = FLOOR + up, low + up
            q = [at(s, z0, DEPTH), at(s, z1, foot), at(s, z1 - 0.04, foot), at(s, z0 - 0.04, DEPTH)]
            m.poly(q, IRON)
            m.poly(q[::-1], IRON)
        for k in range(12):
            o = DEPTH + (foot - DEPTH) * k / 11
            z = FLOOR + (low - FLOOR) * k / 11
            solid(s - 0.01, s + 0.01, o - 0.01, o + 0.01, z - 0.1, z + 0.92, IRON)


def bell(m, ground):
    """The college's bell between two stepped piers of stone, on two round steps of brick."""
    z, w = ground(*BELL), front()
    u = tuple((q - p) / math.dist(*RING[:2]) for p, q in zip(*RING[:2], strict=True))
    f = tuple(q - p for p, q in zip(w.at(0, 0, 0), w.at(0, 0, 1), strict=True))[:2]
    pt = lambda s, o, h: (BELL[0] + u[0] * s + f[0] * o, BELL[1] + u[1] * s + f[1] * o, z + h)  # noqa: E731

    def block(s0, s1, half, low, h0, h1, mat):
        """From s0 to s1 along the front, its top leaning from h0 to h1."""
        if s0 > s1:
            s0, s1, h0, h1 = s1, s0, h1, h0
        lo = (lambda s: low) if not callable(low) else low
        ring = [(s0, half, h0), (s0, -half, h0), (s1, -half, h1), (s1, half, h1)]
        if (u[0] * f[1] - u[1] * f[0]) < 0:
            ring = ring[::-1]
        m.poly([pt(*c) for c in ring], mat)
        m.poly([pt(s, o, lo(s)) for s, o, _ in ring[::-1]], mat)
        for (s, o, h), (t, q, i) in zip(ring, ring[1:] + ring[:1], strict=True):
            m.poly([pt(s, o, lo(s)), pt(t, q, lo(t)), pt(t, q, i), pt(s, o, h)], mat)

    turned(m, BELL, [(1.62, z - 0.2), (1.62, z + 0.12), (1.3, z + 0.12), (1.3, z + 0.25),
                     (1.02, z + 0.25)], PAVER, 32)  # fmt: skip
    turned(m, BELL, [(1.02, z + 0.25), (0.0, z + 0.26)], PALE, 32)
    for k in (-1, 1):
        for s0, s1, half, h0, h1 in ((0.72, 1.3, 0.33, 1.95, 1.7), (1.3, 1.95, 0.36, 1.25, 0.95)):
            block(k * s0, k * s1, half, -0.25, h0, h1, STONE)
            lean = (h1 - h0) / (s1 - s0)
            top = lambda s, h=h0, a=s0, q=lean: h + (abs(s) - a) * q  # noqa: E731
            e0, e1 = s0 - (0.05 if s0 < 1 else 0), s1 + 0.06
            block(k * e0, k * e1, half + 0.05, top, top(e0) + 0.08, top(e1) + 0.08, COPING)
        block(k * 0.8, k * 1.22, 0.36, 1.1, 1.6, 1.6, PLATE)
    turned(m, BELL, [(0.6, z + 0.8), (0.6, z + 0.85), (0.54, z + 0.92), (0.47, z + 1.08),
                     (0.42, z + 1.3), (0.39, z + 1.55), (0.36, z + 1.68), (0.27, z + 1.77),
                     (0.0, z + 1.8)], BRONZE, 28)  # fmt: skip
    turned(m, BELL, [(0.0, z + 0.98), (0.6, z + 0.8)], IRON, 28)
    arch = [(0.72, 1.25), (0.68, 1.6), (0.52, 1.86), (0.28, 1.98), (0.0, 2.02)]
    arch += [(-s, h) for s, h in arch[-2::-1]]
    for (s, h), (t, i) in zip(arch, arch[1:], strict=False):  # the yoke, a bent iron
        inner = [(q * 0.88, v - 0.1) for q, v in ((s, h), (t, i))]
        bar = [(s, h), (t, i), inner[1], inner[0]]
        for o in (0.06, -0.06):
            m.poly([pt(q, o, v) for q, v in bar], IRON)
            m.poly([pt(q, o, v) for q, v in bar[::-1]], IRON)
        for (q, v), (r, y) in ((bar[0], bar[1]), (bar[3], bar[2])):
            face = [pt(q, 0.06, v), pt(q, -0.06, v), pt(r, -0.06, y), pt(r, 0.06, y)]
            m.poly(face, IRON)
            m.poly(face[::-1], IRON)


def building(m, ground):
    w = wall(m, 0, COLUMNS, DOORS)
    for s in DOORS:
        door(w, s)
    for s in (2.95, 7.45, 12.4, 16.9):
        dormer(w, s)
    for s in (0.12, w.len - 0.12):  # downpipes
        w.slab(s - 0.05, s + 0.05, 40.4, 51.4, 0.12, "sash", back=0.02)
    w.slab(7.5, 8.12, 43.0, 43.42, 0.05, "sign")
    write(w, "SEIBERT HALL", 0.07, 7.81, 43.2, "iron", 0.055)
    w = wall(m, 2, seibertquad.COLUMNS, seibertquad.DOORS)
    seibertquad.units(w, [q[1:] for q in STOREYS])
    for s in seibertquad.DOORS:
        seibertquad.doorway(w, s, FLOOR, 44.45)
    for s in (2.95, 7.45, 12.4, 16.9):
        dormer(w, s)
    for s in (0.12, 6.62, w.len - 0.12):
        w.slab(s - 0.05, s + 0.05, 40.4, 51.4, 0.12, "sash", back=0.02)
    seibertquad.porch(m, *RING[2:4], FLOOR, 38.9, ground)
    w = end(m, 1, doors=(0,))
    dormer(w, w.len / 2)
    w = north(m)
    with m.inferred():
        dormer(w, w.len / 2)
        seibertquad.side(m, *RING[1:3], FLOOR, 38.9, ground)
        porch(Wall(m, *RING[:2], MATS), ground)
    roof(m)


def build(m, p):
    building(m, p.z)
    garden.bush(m, YEW, p.z(*YEW) - 0.3, 1.75, 6.3)
    north_ground(m, p)
    seibertquad.under_porches(m, RING[2:4], RING[1:3], p.z)
    trees(p)
    with m.inferred():
        bell(m, p.z)
        seibertquad.flowers(m, *RING[2:4], p.z)
        for s, out, r, high in BUSHES:
            at = spot(s, out)
            garden.bush(m, at, p.z(*at) - 0.05, r, high)
        for s0, s1, out in HEDGES:
            a, b = spot(s0, out), spot(s1, out)
            garden.hedge(m, a, b, p.z, 0.7, 0.75)
