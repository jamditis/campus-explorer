"""Seibert Hall of Bloomfield's campus: three storeys of brick on a brownstone base, a slate mansard
with gabled dormers under a broad crown, an iron lace porch over two yellow doors, and the
college's bell between two stone piers before it.

The outline and the heights of the roof are the plan's (2023 scan). The west front is measured on
"Seibert Hall BC jeh.jpg" of Wikimedia Commons (17 March 2010, CC0), taken nearly square to it, with
the scan's length of the front as its scale. The quad side is in seibertquad.py. UNVERIFIED: the two
ends, which repeat the front's windows, the front porch's depth, the bell's place, and the bushes
along the front, which are those of 2010.
"""

import math

import garden
import seibertquad
import windows
from facade import Wall, bays_of
from letters import write
from looks import material
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from techcenter import GLASS

ID = "786595794"
RING = [(62.05, -138.11), (60.24, -158.12), (74.46, -159.41), (76.28, -139.39)]
BRICK = material("brick", "#a3685a")
BROWN = ("concrete", "trim_6f544b", "#6f544b")  # brownstone
SLATE, FLAT = ("shingle", "roof_555d63", "#555d63"), ("roof", "roof_8e8c86", "#8e8c86")
CREAM = ("plaster", "trim_d9cc98", "#d9cc98")
YELLOW = ("wood", "trim_d8c67e", "#d8c67e")
SASH = ("metal", "trim_5d5347", "#5d5347")
IRON = ("metal", "trim_2e3331", "#2e3331")
LEAD = ("metal", "trim_4e4c4b", "#4e4c4b")  # the porch's roof
PALE = ("concrete", "wall_b9b6ae", "#b9b6ae")
BRONZE = ("metal", "trim_4a5752", "#4a5752")
SIGN = ("plaster", "trim_efeee9", "#efeee9")
MATS = {"wall": BRICK, "trim": BROWN, "glass": GLASS, "sash": SASH, "cream": CREAM, "iron": IRON,
        "yellow": YELLOW, "sign": SIGN, "unit": seibertquad.UNIT, "shade": seibertquad.SHADE,
        "brown": seibertquad.BROWN}  # fmt: skip
LOW, FLOOR, TOP = 39.2, 41.62, 51.55  # the walls' foot, the base's top, the walls' top
EAVE, SLOPE, CROWN = 51.95, 55.05, 55.55  # the gutter, the slates' top, the roof
INSET, OUT = 1.35, 0.5  # how far the slates lean back, how far the eave stands out
STOREYS = [(FLOOR, 45.3, 42.5, 44.52), (45.3, 48.4, 46.1, 47.82), (48.4, TOP, 48.95, 50.5)]
COLUMNS = [1.62, 3.98, 6.3, 8.72, 11.2, 13.6, 16.08, 18.42]  # the windows' middles, from the north
DOORS = (6.24, 13.62)
WIDE = 0.98
PORCH, DEPTH = (5.35, 14.35), 2.4
BELL = (43.5, -149.0)
BUSHES = [
    (0.8, 0.5, 0.8),
    (1.9, 0.45, 0.6),
    (2.9, 0.45, 0.6),
    (4.1, 0.5, 1.2),
    (15.3, 0.6, 1.5),
    (16.6, 0.5, 0.9),
    (17.6, 0.5, 0.9),
    (18.8, 0.5, 0.9),
]  # along the front, radius, height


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
    """From the steps to the walk along the front, and round the bell."""
    x, y = spot(6.35, 4.6)
    ring = [(BELL[0] + 1.9 * math.cos(k * math.pi / 12), BELL[1] + 1.9 * math.sin(k * math.pi / 12))
            for k in range(24)]  # fmt: skip
    return unary_union([box(54.5, y - 1.1, x + 0.1, y + 1.1), Polygon(ring)])


def green():
    return seibertquad.lawn(*RING[2:4])


def wall(m, k, columns, doors=()):
    """`doors`: the places without a window on the ground floor."""
    a, b = RING[k], RING[(k + 1) % 4]
    w = Wall(m, a, b, MATS)
    cellar = [(s - 0.5, s + 0.5, 40.55, 41.2) for s in columns]
    windows.row(w, LOW, FLOOR, [], (), wall="trim")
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


def ring_out(d):
    """The outline, `d` metres wider on every side."""
    return list(Polygon(RING).buffer(d, join_style="mitre").exterior.coords)[:-1]


def level(inner, z):
    return [(*p, z) for p in inner]


def roof(m):
    """The eave, the slates, the crown that stands out over them, and the chimney."""
    m.prism(ring_out(OUT - 0.1), TOP, EAVE - 0.12, CREAM, True)
    m.prism(ring_out(OUT), EAVE - 0.12, EAVE, CREAM, True)
    foot, head = ring_out(0.25), ring_out(0.25 - INSET)
    foot = [min(foot, key=lambda p, c=c: math.dist(p, c)) for c in RING]
    head = [min(head, key=lambda p, c=c: math.dist(p, c)) for c in RING]
    for i in range(4):
        j = (i + 1) % 4
        m.poly([(*foot[i], EAVE), (*foot[j], EAVE), (*head[j], SLOPE), (*head[i], SLOPE)], SLATE)
        lip = [min(ring_out(0.3 - INSET + 0.35), key=lambda p, c=c: math.dist(p, c)) for c in RING]
        m.poly([(*head[i], SLOPE), (*head[j], SLOPE), (*lip[j], CROWN - 0.12),
                (*lip[i], CROWN - 0.12)], CREAM)  # fmt: skip
        m.poly([(*lip[i], CROWN - 0.12), (*lip[j], CROWN - 0.12), (*lip[j], CROWN),
                (*lip[i], CROWN)], CREAM)  # fmt: skip
    m.poly(level(lip, CROWN), FLAT)
    m.box((69.4, -148.6), (0.09, 0.996), (0.75, 0.4), CROWN - 0.1, 56.85, PALE)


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
    """The college's bell between two piers of stone, on a round step of brick."""
    z, (x, y) = ground(*BELL), BELL
    disc = lambda r, n=24: [(x + r * math.cos(2 * math.pi * k / n),  # noqa: E731
                             y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]  # fmt: skip
    m.prism(disc(1.6), z - 0.2, z + 0.14, material("brick", "#7d5546"))
    stone = ("square_block", "wall_8b8172", "#8b8172")
    for way in (-1, 1):
        m.box((x, y + way * 0.95), (1.0, 0.0), (0.4, 0.3), z - 0.2, z + 1.5, stone)
        m.box((x, y + way * 0.95), (1.0, 0.0), (0.46, 0.36), z + 1.5, z + 1.62, BROWN, True)
        m.box((x, y + way * 1.55), (1.0, 0.0), (0.4, 0.32), z - 0.2, z + 0.85, stone)
        m.box((x, y + way * 1.55), (1.0, 0.0), (0.46, 0.38), z + 0.85, z + 0.97, BROWN, True)
    shape = [(0.55, 0.42), (0.53, 0.5), (0.42, 0.75), (0.34, 1.05), (0.31, 1.28), (0.22, 1.42),
             (0.0, 1.47)]  # fmt: skip
    for (r, h), (q, i) in zip(shape, shape[1:], strict=False):
        a, b = disc(r, 16), disc(q, 16)
        for k in range(16):
            n = (k + 1) % 16
            m.poly([(*a[k], z + h), (*a[n], z + h), (*b[n], z + i), (*b[k], z + i)], BRONZE)
    m.poly([(*p, z + 0.42) for p in disc(0.55, 16)][::-1], IRON)
    m.box((x, y), (0.0, 1.0), (0.7, 0.06), z + 1.42, z + 1.56, IRON, True)
    for way in (-1, 1):
        m.box((x, y + way * 0.62), (0.0, 1.0), (0.05, 0.06), z + 1.0, z + 1.5, IRON, True)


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
    with m.inferred():
        for k in (1, 3):
            a, b = RING[k], RING[(k + 1) % 4]
            long = math.dist(a, b)
            w = wall(m, k, bays_of(long, 2.6)[0])
            for s in (2.6, long / 2, long - 2.6):
                dormer(w, s)
        seibertquad.side(m, *RING[1:3], FLOOR, 38.9, ground)
        porch(Wall(m, *RING[:2], MATS), ground)
    roof(m)


def build(m, p):
    building(m, p.z)
    with m.inferred():
        bell(m, p.z)
        seibertquad.flowers(m, *RING[2:4], p.z)
        for s, r, high in BUSHES:
            at = spot(s, 1.0)
            garden.bush(m, at, p.z(*at) - 0.05, r, high)
