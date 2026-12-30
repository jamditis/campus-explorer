"""Two houses on Park Place, from photographs of October 2023 on Wikimedia Commons (Bloomfield
Historic District - Postwar Apartments.jpg, - Home on Park Place.jpg): the apartments at number 11
round their entrance court, and the painted Victorian house at number 41. Places are from the plan
and the 2020 aerial, heights from the 2023 scan. The south side of number 11 (one column of single
windows and two of pairs, a black fire escape before the pairs, the plastered shaft in the recess)
is from the photograph of 1 Park Place beside it (- Bloomfield College, 1 Park Place 01.jpg); the
places along the wall are measured by eye. UNVERIFIED: the other sides and the backs."""

import math

import garden
import letters
from civic import Site
from looks import material
from openings import Face, arch, pane, slope
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union
from shapes import cdt

FLATS, HOUSE = "1288467569", "1289161158"
IDS = {FLATS, HOUSE}
BRICK = material("brick", "#70443a")
STONE = ("", "stone_cfc6b2", "#cfc6b2")
CREAM = ("", "trim_ddd5c0", "#ddd5c0")
ROOF = ("roof", "roof_a39f94", "#a39f94")
GLASS = ("glass", "window", "#2b3640")
BLACK = ("metal", "trim_23211f", "#23211f")
BRICKS = ("pavers", "paver_9a8f86", "#9a8f86")
PAVE = ("concrete", "trim_a8a196", "#a8a196")
PLASTER = material("stucco", "#b9ab8f")
NEEDLES = ("grass", "SW_foliage_cedar_bf", "#34463f")
BARK = ("wood", "trim_4d4238", "#4d4238")
CEDAR = (78.0, -78.0)  # the middle of its crown in the scan, 12.9 m high and 12 m wide
MATS = {"wall": BRICK, "trim": STONE, "frame": CREAM, "glass": GLASS, "black": BLACK}

SIDING = material("siding", "#e9e3c4")
OLIVE = ("wood", "trim_8d886d", "#8d886d")
DEEP = ("wood", "trim_6f6b55", "#6f6b55")
SLATE = ("shingle", "roof_7d847f", "#7d847f")
DECK = ("roof", "roof_4b5254", "#4b5254")
STEP = ("wood", "trim_867a66", "#867a66")
DOOR = ("wood", "door_3a2a22", "#3a2a22")
CHIMNEY = material("brick", "#8a4a38")
WOOD = {"wall": SIDING, "trim": OLIVE, "frame": OLIVE, "deep": DEEP, "glass": GLASS, "door": DOOR}

COURT = [(9.8, 0.0), (9.8, 3.8), (10.5, 5.0), (10.5, 9.5), (14.3, 9.5), (14.3, 5.0), (15.0, 3.8),
         (15.0, 0.0)]  # fmt: skip

BAYS = ((0.35, 3.1), (4.4, 7.4))  # number 41's south side


def flats_site(m):
    return Site(m, (83.34, -53.34), (81.01, -77.96), 40.19)


def flats_ring():
    """The outline, clockwise from the north-west corner as the plan has it, with the court from the
    photograph (outside on the right on the way back)."""
    site = flats_site(None)
    rest = [(100.38, -79.76), (101.22, -70.79), (106.05, -71.24), (105.25, -79.91),
            (108.48, -80.21), (108.31, -82.11), (117.39, -82.95), (119.87, -56.42),
            (110.72, -55.58), (110.47, -58.16), (106.7, -57.82), (106.18, -63.41),
            (101.93, -63.02), (102.49, -57.09), (94.15, -56.32), (94.33, -54.37)]  # fmt: skip
    return [site.at(0, 0), *(site.at(*q) for q in COURT), site.at(site.len, 0), *rest]


def house_site(m):
    """The front of number 41 from its north corner to the south one, behind the porch."""
    o, u = (99.03, 62.59), (0.99606, -0.08864)
    at = lambda e, n: (o[0] + u[0] * e - u[1] * n, o[1] + u[1] * e + u[0] * n)  # noqa: E731
    return Site(m, at(3.9, 14.7), at(3.9, 3.2), 41.1)


def footprint():
    h = house_site(None)
    parts = [h.rect(0, h.len, 0, 11.4), h.rect(-0.8, h.len + 0.85, -2.57, 0)]
    parts += [[h.at(h.len + o, d) for o, d in bay_line(d0, d1, 0.85)] for d0, d1 in BAYS]
    return unary_union([Polygon(q).buffer(0.02) for q in (flats_ring(), *parts)])


def bay_line(s0, s1, deep):
    cut = 0.62 * deep
    return [(0.0, s0), (deep, s0 + cut), (deep, s1 - cut), (0.0, s1)]


def path(m, p, ring, mat):
    """A walk on the ground as it lies."""
    for t in cdt(Polygon(ring).segmentize(2.0)):
        m.poly([(x, y, p.z(x, y) + 0.035) for x, y in t], mat)


# --- number 11 -------------------------------------------------------------------------------

FLOORS = ((2.2, 4.15), (5.25, 7.05), (8.2, 10.0), (11.15, 12.95))


def window(w, s, z, foot, head, half, cut):
    """Sashes between cream posts: `cut` metres from the middle to the posts (none: one sash)."""
    hole = pane(s, half, z(foot), z(head))
    lines = [[(s + k, z(foot)), (s + k, z(head))] for k in cut]
    w.bars(hole, lines, 0.17, "frame", 0.16, 0.1)
    mid = z(foot + 0.5 * (head - foot))
    edges = [-half, *cut, half]
    for a, b in zip(edges, edges[1:], strict=False):
        if b - a < 0.95:  # the wide pane in the middle is one piece
            w.flat(s + a, s + b, mid - 0.035, mid + 0.035, "frame", -0.1)
    w.slab(s - half - 0.12, s + half + 0.12, z(foot) - 0.17, z(foot), 0.08, "trim")
    return hole


def sashes(w, s, z, foot, head, halves):
    """White sashes of six panes over six, side by side in a plain brick wall."""
    out, wide = [], 0.42
    for k in halves:
        c, lo, hi = s + k, z(foot), z(head)
        hole, mid = pane(c, wide, lo, hi), (lo + hi) / 2
        w.bars(hole, [[(c - wide, mid), (c + wide, mid)]], 0.07, "frame", 0.14, 0.07)
        thin = [[(c + q, lo), (c + q, hi)] for q in (-0.14, 0.14)]
        thin += [[(c - wide, q), (c + wide, q)] for q in ((lo + mid) / 2, (mid + hi) / 2)]
        w.bars(hole, thin, 0.03, "frame", 0.14, 0.0)
        out.append(hole)
    edge = max(abs(k) for k in halves) + wide + 0.06
    w.slab(s - edge, s + edge, z(foot) - 0.1, z(foot), 0.05, "wall")
    return out


def south(w, z):
    """The side that one sees over number 1: its windows and the fire escape."""
    holes = []
    for s, halves in ((2.4, (0.0,)), (7.6, (-0.48, 0.48)), (14.4, (-0.48, 0.48))):
        for foot, head in FLOORS:
            holes += sashes(w, s, z, foot + 0.1, head - 0.2, halves)
        holes += sashes(w, s, z, 0.35, 1.1, halves)
    a, b, deep = 6.3, 15.8, 1.05
    for k, (foot, _) in enumerate(FLOORS[1:]):
        h = foot - 0.35
        w.slab(a, b, z(h - 0.06), z(h), deep, "black")
        for q in (0.35, 0.7, 1.0):  # the rails, before the landing and at its ends
            w.slab(a, b, z(h + q - 0.03), z(h + q), deep, "black", back=deep - 0.04)
            for e in (a, b - 0.04):
                w.slab(e, e + 0.04, z(h + q - 0.03), z(h + q), deep, "black")
        n = round((b - a) / 0.32)
        for i in range(n + 1):
            s = a + (b - a) * i / n
            w.slab(s - 0.012, s + 0.012, z(h), z(h + 1.0), deep, "black", back=deep - 0.03)
        if k < 2:  # the steep stair to the next landing, by turns to the left and the right
            top = FLOORS[k + 2][0] - 0.35
            s0, s1 = (9.4, 12.2) if k else (12.2, 9.4)
            for e in (0.35, 0.95):
                rail = LineString([(s0, z(h)), (s1, z(top))]).buffer(0.08, cap_style="flat")
                w.raised(rail, "black", e, e - 0.03)
            for i in range(1, 10):
                s, q = s0 + (s1 - s0) * i / 10, h + (top - h) * i / 10
                w.slab(s - 0.11, s + 0.11, z(q - 0.03), z(q), 0.95, "black", back=0.35)
    for s in (15.0, 15.4):  # the ladder to the roof, and the one that hangs over the ground
        w.slab(s - 0.02, s + 0.02, z(10.8), z(16.3), 0.22, "black", back=0.18)
        w.slab(s - 0.02, s + 0.02, z(2.9), z(4.9), deep, "black", back=deep - 0.04)
    for i in range(18):
        w.slab(15.0, 15.4, z(10.95 + 0.3 * i), z(10.98 + 0.3 * i), 0.21, "black", back=0.18)
    for i in range(7):
        w.slab(15.0, 15.4, z(3.0 + 0.3 * i), z(3.03 + 0.3 * i), deep, "black", back=deep - 0.03)
    return holes


def bands(w, z, ends=0.0):
    """The two stone courses, the arcaded cornice and the parapet's cap."""
    n = w.len
    for h, t, out in (
        (4.7, 0.2, 0.08),
        (10.95, 0.18, 0.07),
        (13.3, 0.16, 0.12),
        (13.95, 0.16, 0.36),
        (14.11, 0.14, 0.46),
    ):
        w.slab(-out * ends, n + out * ends, z(h), z(h + t), out, "trim")
    w.slab(0, n, z(13.46), z(13.95), 0.1, "trim")
    count = max(1, round(n / 0.42))
    for k in range(count):  # the small arches: posts and shadows under the cornice
        s = n * (k + 0.5) / count
        w.slab(s - 0.06, s + 0.06, z(13.46), z(13.95), 0.26, "trim")


def crest(w, z, mid, half=2.4):
    """The stepped middle of the parapet with its carved panel."""
    top = [(mid - half, z(15.3)), (mid + half, z(15.3)), (mid + half - 0.5, z(15.62)),
           (mid + 0.8, z(15.95)), (mid - 0.8, z(15.95)), (mid - half + 0.5, z(15.62))]  # fmt: skip
    shape = Polygon(top)
    w.raised(shape, "wall", 0.0, -0.35)
    back = Face(w.m, w.at(w.len, 0, 0)[:2], w.at(0, 0, 0)[:2], MATS)
    back.sheet(Polygon([(w.len - s, h) for s, h in top][::-1]), "wall", 0.35)
    line = LineString([top[0], top[5], top[4], top[3], top[2], top[1]])
    w.raised(line.buffer(0.08, cap_style="flat", join_style="mitre"), "trim", 0.06, -0.4)
    w.slab(mid - 1.1, mid + 1.1, z(14.85), z(15.55), 0.05, "trim")
    w.slab(mid - 0.22, mid + 0.22, z(14.95), z(15.45), 0.13, "trim")
    for k in (-0.65, 0.65):
        w.slab(mid + k - 0.28, mid + k + 0.28, z(15.08), z(15.3), 0.1, "trim")


def cedar(m, at, tall, reach=6.2):
    """A dark conifer with loose flat boughs that reach far out, higher ones shorter: each bough a
    few pads of needles that sink towards its end."""
    x, y, low = at
    m.prism([(x + 0.24 * math.cos(math.pi * k / 4), y + 0.24 * math.sin(math.pi * k / 4))
             for k in range(8)], low - 0.3, low + tall * 0.9, BARK)  # fmt: skip
    count = 130
    for k in range(count):
        up, t = k / count, 2.39996 * k + 0.3 * math.sin(5.1 * k)
        long = reach * (1 - up) ** 0.55 * (0.78 + 0.22 * math.sin(2.7 * k)) + 0.3
        if math.cos(t) > 0.1:  # the house's wall stops it
            long = min(long, 3.7 / math.cos(t))
        h = low + tall * (0.2 + 0.78 * up) + 0.25 * math.sin(3.7 * k)
        u, v = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
        pads = max(1, round(long / 1.15))
        for j in range(pads):
            mid, half = long * (j + 0.6) / pads, 0.75 * long / pads + 0.12
            side, z = 0.28 * math.sin(4.3 * k + 2.1 * j), h - 0.018 * mid * mid
            put = lambda s, o, q, u=u, v=v, mid=mid, side=side, z=z: (  # noqa: E731
                x + u[0] * (mid + s) + v[0] * (side + o), y + u[1] * (mid + s) + v[1] * (side + o),
                z + q)  # fmt: skip
            wide = 0.35 + 0.42 * half
            rim = [put(-half, 0, 0.05), put(-half * 0.2, -wide, -0.1),
                   put(half * 0.7, -wide * 0.7, -0.16), put(half, 0, -0.12),
                   put(half * 0.6, wide * 0.75, -0.18), put(-half * 0.3, wide, -0.08)]  # fmt: skip
            for a, b in zip(rim, [*rim[1:], rim[0]], strict=True):
                m.poly([a, b, put(0, 0, 0.26)], NEEDLES)
                m.poly([b, a, put(0, 0, -0.34)], NEEDLES)


def flats(m):
    site = flats_site(m)
    z, top = site.z, 15.3
    ring = flats_ring()
    for i, a in enumerate(ring):
        b = ring[(i + 1) % len(ring)]
        w = Face(m, a, b, MATS)
        holes = []
        if i in (0, 8):  # the two wings on the street
            spots = (2.35, 7.15) if i == 0 else (w.len - 7.15, w.len - 2.35)
            for s in spots:
                holes += [window(w, s, z, *f, 1.25, (-0.62, 0.62)) for f in FLOORS]
                holes.append(window(w, s, z, 0.35, 1.15, 1.25, (-0.45, 0.45)))
            if i == 8:
                letters.write(w, "11", 0.62, 0.75, z(3.0), "frame", 0.05)
        elif i in (2, 6):  # the slanting sides of the court
            holes += [window(w, w.len / 2, z, *f, 0.42, ()) for f in FLOORS]
        elif i in (3, 5):
            holes += [window(w, 2.2, z, *f, 0.5, ()) for f in FLOORS]
        elif i == 4:
            s = w.len / 2
            holes += [window(w, s, z, *f, 0.95, (0.0,)) for f in FLOORS[1:]]
            holes.append(entrance(w, s, z))
        elif i == 9:
            holes = south(w, z)
        elif i not in (1, 7):
            with m.inferred():
                n = int(w.len / 3.3)
                holes = [window(w, w.len * (k + 0.5) / n, z, *f, 0.75, (0.0,)) for k in range(n)
                         for f in FLOORS]  # fmt: skip
        w.skin([(0, z(-0.8)), (w.len, z(-0.8)), (w.len, z(top)), (0, z(top))], holes, "wall", 0.16)
        w.slab(0, w.len, z(top), z(top + 0.12), 0.06, "trim", back=-0.4)
        if i <= 8 or i == len(ring) - 1:
            bands(w, z, 1.0 if i in (0, 8) else 0.0)
        else:
            w.slab(0, w.len, z(4.7), z(4.9), 0.06, "trim")
        if i in (0, 4, 8):
            crest(w, z, w.len / 2, 2.4 if i != 4 else 1.6)
    flat = Polygon(ring)
    for t in cdt(flat):
        m.poly([(*p, z(14.5)) for p in t], ROOF)
    inner = flat.buffer(-0.36, join_style="mitre")
    for g in getattr(inner, "geoms", [inner]):  # the parapet's inside
        pts = list(g.exterior.coords)[:-1]
        pts = pts if g.exterior.is_ccw else pts[::-1]
        for a, b in zip(pts, [*pts[1:], pts[0]], strict=True):
            m.poly([(*b, z(14.5)), (*a, z(14.5)), (*a, z(top)), (*b, z(top))], BRICK)
    # the plastered shaft against the east wall of the recess in the south side: the scan
    shaft = [(104.35, -74.0), (104.9, -80.3), (106.0, -80.2), (105.45, -73.9)]
    m.prism(shaft, z(-0.6), z(12.1), PLASTER)
    with m.inferred():  # the lift's hut on the roof; what grows before the wings
        hut = [(101.08, -67.37), (100.8, -70.36), (106.78, -70.92), (107.05, -67.93)]
        m.prism(hut, z(14.4), z(18.2), BRICK)
        m.poly([(*p, z(18.2)) for p in hut], ROOF)
        for s0, s1 in ((1.0, 8.6), (16.2, 23.6)):
            garden.hedge(
                m, site.at(s0, -1.1), site.at(s1, -1.1), lambda _x, _y: z(-0.05), 0.9, 0.85
            )
        for s in (9.6, 15.3):
            garden.bush(m, site.at(s, -0.9), z(-0.1), 0.7, 1.7)
        for s, d in ((10.0, -1.9), (15.0, -1.9)):
            garden.bush(m, site.at(s, d), z(-0.1), 0.85, 1.05)


def entrance(w, s, z):
    """The stone doorway under a flat arch, with the coat of arms over it."""
    half, foot, spring, head = 1.35, 0.05, 2.75, 3.3
    rise = head - spring
    curve = [(s + half * math.cos(math.pi * k / 10), z(spring) + rise * math.sin(math.pi * k / 10))
             for k in range(11)]  # fmt: skip
    hole = [(s - half, z(foot)), (s + half, z(foot)), *curve]
    face = Polygon(pane(s, w.len / 2, z(foot), z(4.1))).difference(Polygon(hole))
    w.raised(face, "trim", 0.22)
    w.slab(s - w.len / 2, s + w.len / 2, z(4.1), z(4.3), 0.34, "trim")
    lines = [[(s + k, z(foot)), (s + k, z(2.5))] for k in (-0.75, 0.0, 0.75)]
    lines += [[(s - 2, z(h)), (s + 2, z(h))] for h in (1.0, 1.75, 2.5)]
    w.bars(hole, lines, 0.07, "black", 0.16, 0.08)
    letters.write(w, "11", 0.3, s, z(2.62), "frame", -0.06)
    w.slab(s - 0.42, s + 0.42, z(4.3), z(5.0), 0.2, "trim")
    w.slab(s - 0.25, s + 0.25, z(3.6), z(5.2), 0.3, "trim")
    for k in (-1.62, 1.62):  # the two lanterns
        w.slab(s + k - 0.11, s + k + 0.11, z(2.5), z(2.95), 0.42, "black", back=0.22)
    return hole


# --- number 41 -------------------------------------------------------------------------------


def sash(w, s, half, foot, head, crown=None):
    """A window of two panes in its broad painted frame; `crown`: "gable" or "shelf"."""
    hole = pane(s, half, foot, head)
    w.surround(hole, 0.14, 0.05)
    mid = (foot + head) / 2
    w.bars(hole, [[(s - half, mid), (s + half, mid)]], 0.06, "frame", 0.12, 0.05)
    w.slab(s - half - 0.2, s + half + 0.2, foot - 0.2, foot - 0.12, 0.1, "trim")
    if crown:
        w.slab(s - half - 0.26, s + half + 0.26, head + 0.16, head + 0.27, 0.16, "trim")
    if crown == "gable":
        peak = Polygon([(s - half - 0.26, head + 0.27), (s + half + 0.26, head + 0.27),
                        (s, head + 0.62)])  # fmt: skip
        w.raised(peak, "trim", 0.12)
    return hole


def pair(w, s, half, foot, head, crown=None):
    """Two windows side by side in one frame."""
    out = [sash(w, s + k * (half + 0.09), half, foot, head) for k in (-1, 1)]
    wide = 2 * half + 0.35
    w.slab(s - wide, s + wide, head + 0.16, head + 0.27, 0.16, "trim")
    if crown:
        w.raised(Polygon([(s - wide, head + 0.27), (s + wide, head + 0.27), (s, head + 0.72)]),
                 "trim", 0.12)  # fmt: skip
    return out


def small(w, z, s, half=0.46):
    """A low window under the eaves, its head a flat arch."""
    foot, head = z(7.95), z(8.95)
    curve = [(s + half * math.cos(math.pi * k / 8), head - 0.16 + 0.16 * math.sin(math.pi * k / 8))
             for k in range(9)]  # fmt: skip
    hole = [(s - half, foot), (s + half, foot), *curve]
    w.surround(hole, 0.13, 0.05)
    w.bars(hole, [[(s - half, z(8.42)), (s + half, z(8.42))]], 0.05, "frame", 0.12, 0.05)
    return hole


def frieze(w, z, gap=None):
    """The board under the eaves with its panels, and the pairs of brackets."""
    spans = [(0, w.len)] if gap is None else [(0, gap[0]), (gap[1], w.len)]
    for a, b in spans:
        w.slab(a, b, z(7.55), z(7.68), 0.05, "trim")
        w.slab(a, b, z(8.62), z(9.35), 0.04, "trim")
        n = max(1, round((b - a) / 1.5))
        for k in range(n + 1):
            for q in (-0.13, 0.13):
                s = min(max(a + (b - a) * k / n + q, a + 0.06), b - 0.06)
                w.slab(s - 0.055, s + 0.055, z(8.75), z(9.35), 0.24, "deep")
                w.slab(s - 0.055, s + 0.055, z(9.05), z(9.35), 0.52, "deep")
        for k in range(n):
            s = a + (b - a) * (k + 0.5) / n
            w.slab(s - 0.38, s + 0.38, z(8.98), z(9.24), 0.09, "wall")


def bay(site, s0, s1, d, deep, z0, z1, along=True):
    """A bay with slanting sides: on the front (`along`) or on the south side."""
    m, z, cut = site.m, site.z, 0.62 * deep
    pts = [(s0, 0.0), (s0 + cut, -deep), (s1 - cut, -deep), (s1, 0.0)]
    at = (lambda s, o: site.at(s, d + o)) if along else (lambda s, o: site.at(d - o, s))
    plan = [at(*q) for q in pts]
    for a, b in zip(plan, plan[1:], strict=False):
        w = Face(m, a, b, WOOD)
        wide = w.len / 2 - 0.22
        holes = [sash(w, w.len / 2, wide, z(f), z(f + 1.95)) for f in (1.75, 5.05)
                 if z0 < f < z1 - 1.5 and wide > 0.2]  # fmt: skip
        w.skin([(0, z(z0)), (w.len, z(z0)), (w.len, z(z1)), (0, z(z1))], holes, "wall", 0.12)
        w.slab(-0.05, w.len + 0.05, z(z1 - 0.38), z(z1 - 0.1), 0.06, "trim")
        w.slab(-0.1, w.len + 0.1, z(z1 - 0.1), z(z1 + 0.06), 0.3, "trim")
        for q in (0.12, w.len - 0.12):
            w.slab(q - 0.045, q + 0.045, z(z1 - 0.42), z(z1 - 0.1), 0.24, "deep")
    m.poly([(*p, z(z1 + 0.07)) for p in plan], SLATE)


def house(m):
    site = house_site(m)
    z, f, deep, eave = site.z, site.len, 11.4, 9.35
    c0, c1 = 3.75, 6.55  # the gabled middle
    mid = (c0 + c1) / 2
    w = site.face((0, 0), (f, 0), WOOD)
    holes = [
        *pair(w, 1.95, 0.47, z(5.05), z(7.0), True),
        *pair(w, 8.85, 0.55, z(5.05), z(7.0), True),
        small(w, z, 2.05),
        small(w, z, 8.75),
    ]
    holes += [sash(w, s, 0.42, z(1.45), z(3.6)) for s in (0.95, 2.15, 7.3, 8.5, 10.3)]
    door = pane(4.6, 0.72, z(1.0), z(3.55))
    w.surround(door, 0.16, 0.06, "trim", z(1.0))
    w.sheet(Polygon(door), "door", -0.08)
    for q in (-0.36, 0.36):
        w.flat(4.6 + q - 0.22, 4.6 + q + 0.22, z(1.9), z(3.2), "glass", -0.07)
    twin = [arch(mid + k * 0.5, 0.4, z(8.05), z(9.75), 6) for k in (-1, 1)]
    for hole, k in zip(twin, (-1, 1), strict=True):
        w.surround(hole, 0.09, 0.05)
        w.bars(hole, [[(mid + k * 0.5 - 1, z(8.95)), (mid + k * 0.5 + 1, z(8.95))]], 0.05, "frame",
               0.12, 0.05)  # fmt: skip
    apex = z(12.45)
    line = [(0, z(0.2)), (f, z(0.2)), (f, z(eave)), (c1 + 1.1, z(eave)), (mid, apex),
            (c0 - 1.1, z(eave)), (0, z(eave))]  # fmt: skip
    w.skin(line, [*holes, door, *twin], "wall", 0.12)
    frieze(w, z, (c0 - 0.1, c1 + 0.1))
    bay(site, c0 - 0.35, c1 + 0.35, 0.0, 0.95, 4.4, 7.45)
    loggia(site, c0, c1, mid, z)
    with m.inferred():
        for a, b, spots in (((f, 0), (f, deep), ()), ((f, deep), (0, deep), (1.6, 4.4, 7.2, 9.9)),
                            ((0, deep), (0, 0), (1.7, 5.7, 9.6))):  # fmt: skip
            side = site.face(a, b, WOOD)
            holes = [sash(side, s, 0.45, z(h), z(h + 1.95), "shelf") for s in spots
                     for h in (1.6, 5.05)]  # fmt: skip
            holes += [small(side, z, s) for s in (spots or (1.2, 3.55, 5.9, 10.2))]
            if not spots:
                holes += [sash(side, 10.2, 0.45, z(h), z(h + 1.95), "shelf") for h in (1.6, 5.05)]
            side.skin([(0, z(0.2)), (side.len, z(0.2)), (side.len, z(eave)), (0, z(eave))], holes,
                      "wall", 0.12)  # fmt: skip
            frieze(side, z)
        for d0, d1 in BAYS:
            bay(site, d0, d1, f, 0.85, -0.8, 7.5, False)
        site.block(-0.05, f + 0.05, -0.05, deep + 0.05, -0.8, 0.25, CHIMNEY)
    roof(site, mid, apex)
    porch(site)


def loggia(site, c0, c1, mid, z):
    """The balcony over the bay between two posts, and the pierced boards in the gable."""
    m, out = site.m, 1.0
    for s in (c0 + 0.3, c1 - 0.3):
        site.block(s - 0.1, s + 0.1, -out + 0.02, -out + 0.22, 7.5, 9.75, OLIVE, True)
        site.block(s - 0.16, s + 0.16, -out - 0.04, -out + 0.28, 9.4, 9.55, DEEP, True)
    w = site.face((c0, -out), (c1, -out), WOOD)
    w.slab(0.3, w.len - 0.3, z(8.22), z(8.3), 0.03, "trim", back=-0.05)
    n = 15
    for k in range(n):
        s = 0.42 + (w.len - 0.84) * k / (n - 1)
        w.slab(s - 0.025, s + 0.025, z(7.55), z(8.22), 0.0, "trim", back=-0.05)
    half = w.len / 2
    # the arch and the lattice between the posts and the gable's boards
    board = Polygon([(0.1, z(9.7)), (w.len - 0.1, z(9.7)), (half + 0.55, z(11.55)),
                     (half - 0.55, z(11.55))])  # fmt: skip
    bow = Polygon([(half + 1.02 * math.cos(math.pi * k / 12), z(9.68) + 0.62 * math.sin(
        math.pi * k / 12)) for k in range(13)])  # fmt: skip
    lines = [LineString([(half, z(10.2)), (half + 2.2 * math.cos(t), z(10.2) + 2.2 * math.sin(t))])
             for t in (math.pi * k / 7 for k in range(1, 7))]  # fmt: skip
    lines += [LineString([(0, z(9.76)), (w.len, z(9.76))]), LineString(board.exterior.coords)]
    lattice = Polygon()
    for q in lines:
        lattice = lattice.union(q.buffer(0.07, cap_style="flat"))
    lattice = lattice.union(bow.exterior.buffer(0.07)).intersection(board).difference(bow)
    w.raised(lattice, "trim", 0.0, -0.06)
    m.poly(
        [(*site.at(s, d), z(7.52)) for s, d in ((c0, -0.95), (c1, -0.95), (c1, 0), (c0, 0))], DECK
    )


def roof(site, mid, apex):
    """The hipped slates up to the flat deck, the front gable that cuts into them, the stacks."""
    m, z, f, deep = site.m, site.z, site.len, 11.4
    over, low, high, run = 0.72, 9.4, 12.15, 3.3
    e = [(-over, -over), (f + over, -over), (f + over, deep + over), (-over, deep + over)]
    t = [(run, run), (f - run, run), (f - run, deep - run), (run, deep - run)]
    for i in range(4):
        j = (i + 1) % 4
        m.poly([(*site.at(*e[i]), z(low + 0.12)), (*site.at(*e[j]), z(low + 0.12)),
                (*site.at(*t[j]), z(high)), (*site.at(*t[i]), z(high))], SLATE)  # fmt: skip
        w = site.face(e[i], e[j], WOOD)
        w.flat(0, w.len, z(low - 0.1), z(low + 0.12), "trim")
    m.poly([(*site.at(*q), z(high)) for q in t], DECK)
    m.poly([(*site.at(*q), z(low - 0.1)) for q in e][::-1], OLIVE)
    # the gable's own roof, out over the balcony
    half, foot, out, back = 2.6, z(9.75), -1.55, 4.0
    top = apex + 0.12
    left = [
        (*site.at(mid - half, out), foot),
        (*site.at(mid, out), top),
        (*site.at(mid, back), top),
        (*site.at(mid - half, back), foot),
    ]
    right = [(*site.at(mid, out), top), (*site.at(mid + half, out), foot),
             (*site.at(mid + half, back), foot), (*site.at(mid, back), top)]  # fmt: skip
    for pts in (left, right):
        slope(m, pts, SLATE, 0.24, OLIVE)
    with m.inferred():
        for s, d, h in ((f - 1.5, 5.3, 13.1), (1.4, 5.3, 12.8)):
            site.block(s - 0.45, s + 0.45, d - 0.3, d + 0.3, 9.6, h, CHIMNEY)
            site.block(s - 0.52, s + 0.52, d - 0.37, d + 0.37, h - 0.3, h - 0.12, CHIMNEY, True)


def porch(site):
    """The porch across the front: brackets, paired posts on panelled piers, turned rails."""
    m, z, f = site.m, site.z, site.len
    a, b, out, floor, beam = -0.8, f + 0.85, -2.65, 0.95, 3.75
    s0, s1 = 1.25, 5.15  # the steps
    site.block(a, b, out, 0.0, 0.78, floor, STEP, True)
    skirt = site.face((a, out + 0.08), (b, out + 0.08), WOOD)
    skirt.flat(0, skirt.len, z(-0.5), z(0.78), "deep")
    for p, q in (((a, 0), (a, out + 0.08)), ((b, out + 0.08), (b, 0))):
        side = site.face(p, q, WOOD)
        side.flat(0, side.len, z(-0.5), z(0.78), "deep")
    for k in range(5):
        site.block(
            s0, s1, out - 0.32 * (k + 1), out - 0.32 * k + 0.02, -0.5, floor - 0.17 * (k + 1), STEP
        )
    for d0, d1, x0, x1 in ((out, out + 0.3, a, b), (out, 0, a, a + 0.3), (out, 0, b - 0.3, b)):
        site.block(x0, x1, d0, d1, beam, beam + 0.42, OLIVE, True)
    e = [(a - 0.45, out - 0.45), (b + 0.45, out - 0.45), (b + 0.45, 0), (a - 0.45, 0)]
    site.m.poly([(*site.at(*q), z(beam + 0.42)) for q in e][::-1], OLIVE)
    for i in (0, 1, 3):
        w = site.face(e[i], e[(i + 1) % 4], WOOD)
        w.flat(0, w.len, z(beam + 0.42), z(beam + 0.6), "trim")
    h0, h1 = beam + 0.6, 4.95
    m.poly([(*site.at(*e[0]), z(h0)), (*site.at(*e[1]), z(h0)), (*site.at(f - 0.6, 0), z(h1)),
            (*site.at(0.6, 0), z(h1))], SLATE)  # fmt: skip
    m.poly(
        [(*site.at(*e[1]), z(h0)), (*site.at(*e[2]), z(h0)), (*site.at(f - 0.6, 0), z(h1))], SLATE
    )
    m.poly([(*site.at(*e[3]), z(h0)), (*site.at(*e[0]), z(h0)), (*site.at(0.6, 0), z(h1))], SLATE)
    # the low gable over the steps
    c, half = (s0 + s1) / 2, 2.0
    w = site.face((c - half, out - 0.5), (c + half, out - 0.5), WOOD)
    peak = [(0, z(h0)), (2 * half, z(h0)), (half, z(h0 + 0.85))]
    w.sheet(Polygon(peak), "trim")
    w.raised(Polygon([(0.55, z(h0 + 0.1)), (2 * half - 0.55, z(h0 + 0.1)), (half, z(h0 + 0.66))]),
             "wall", 0.03)  # fmt: skip
    for k in (0, 1):
        q = [
            (*site.at(c + (-half if k == 0 else half), out - 0.55), z(h0)),
            (*site.at(c, out - 0.55), z(h0 + 0.88)),
            (*site.at(c, -1.2), z(h0 + 0.88)),
        ]
        m.poly(q[::-1] if k == 0 else q, SLATE)
        m.poly(q if k == 0 else q[::-1], SLATE)
    posts = (a + 0.2, s0 - 0.25, s1 + 0.25, 8.2, b - 0.65, b - 0.2)
    for s in posts:
        pier(site, s, out + 0.17, z, floor, beam, s in (s0 - 0.25, s1 + 0.25))
    for s in (a + 0.2, b - 0.2):
        pier(site, s, -0.25, z, floor, beam, False)
    for p, q in (((a + 0.2, out + 0.17), (s0 - 0.25, out + 0.17)),
                 ((s1 + 0.25, out + 0.17), (b - 0.65, out + 0.17)),
                 ((a + 0.2, -0.25), (a + 0.2, out + 0.17)),
                 ((b - 0.2, out + 0.17), (b - 0.2, -0.25))):  # fmt: skip
        rail(site, p, q, floor)
    w = site.face((s1, out), (s1 + 0.5, out), WOOD)
    letters.write(w, "41", 0.17, 0.25, z(1.35), "deep", 0.05)
    with m.inferred():
        for s, r, h in ((6.4, 0.6, 1.2), (7.6, 0.7, 1.4), (8.9, 0.65, 1.1), (10.1, 0.7, 1.9),
                        (11.3, 0.6, 1.2), (0.0, 0.7, 1.3), (-1.0, 0.7, 1.1)):  # fmt: skip
            garden.bush(m, site.at(s, out - 0.75), z(-0.1), r, h)


def pier(site, s, d, z, floor, beam, double):
    """A panelled foot, a turned post (or two) and the brackets under the beam."""
    m, u = site.m, site.u
    wide = 0.28 if double else 0.17
    m.box(site.at(s, d), u, (wide, 0.17), z(floor), z(floor + 0.72), OLIVE)
    m.box(site.at(s, d), u, (wide + 0.05, 0.21), z(floor + 0.68), z(floor + 0.78), DEEP, True)
    for q in (-0.15, 0.15) if double else (0.0,):
        c = site.at(s + q, d)
        m.box(c, u, (0.075, 0.075), z(floor + 0.78), z(beam), OLIVE)
        m.box(c, u, (0.12, 0.12), z(beam - 0.5), z(beam - 0.38), DEEP, True)
        for k in (-0.2, 0.2):
            m.box(site.at(s + q + k, d), u, (0.13, 0.04), z(beam - 0.24), z(beam), OLIVE, True)


def rail(site, p, q, floor):
    m, z = site.m, site.z
    a, b = site.at(*p), site.at(*q)
    n = math.dist(a, b)
    u = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for h, t in ((0.12, 0.07), (0.62, 0.08)):
        m.box(c, u, (n / 2, 0.05), z(floor + h), z(floor + h + t), OLIVE, True)
    count = round(n / 0.2)
    for k in range(1, count):
        at = (a[0] + u[0] * n * k / count, a[1] + u[1] * n * k / count)
        m.box(at, u, (0.035, 0.035), z(floor + 0.19), z(floor + 0.62), DEEP, top=False)


def build(m, p):
    flats(m)
    house(m)
    # the tree before the south wing is a blue cedar, a kind that the plan has not: it has a broad
    # tree there, set against the wall
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], CEDAR) > 6]
    cedar(m, (*CEDAR, p.z(*CEDAR) - 0.05), 12.9)
    a, b = flats_site(m), house_site(m)
    path(
        m,
        p,
        [
            a.at(*q)
            for q in (
                (10.55, 9.4),
                (10.55, 5),
                (11.0, 3.5),
                (11.0, -1.5),
                (10.0, -7.4),
                (14.8, -7.4),
                (13.8, -1.5),
                (13.8, 3.5),
                (14.25, 5),
                (14.25, 9.4),
            )
        ],
        BRICKS,
    )
    path(m, p, b.rect(1.9, 4.5, -5.6, -4.2), PAVE)
    path(m, p, b.rect(2.5, 3.9, -15.4, -5.6), PAVE)
