"""The Civic Center, 84 Broad Street: Georgian Revival of about 1920, eleven bays of dark brick with
pale stone, two rows of windows, a middle that stands forward under a low gable, and an entrance
porch on white columns.

Outline, parapet, gable and the porch's height are from the 2023 scan, steps and walk from the 2020
aerial. The windows beside the middle, their lintels and the columns are after a photograph of the
Town Green in the district's National Register nomination (1977). UNVERIFIED: the windows in the
middle, the door, the sides and the back.
"""

import garden
from greenkit import FLAT, GLASS, IRON, boards, steps
from houseparts import pierced, pillar, rod, wall
from looks import material
from openings import arch
from quad import Frame
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapes import cdt

ID = "1126027208"
BRICK = material("brick", "#9c5e4a")
STONE = ("stone", "stone_cfc8b8", "#cfc8b8")
WHITE = ("wood", "trim_f0eee6", "#f0eee6")
DOOR = ("wood", "door_2f3b36", "#2f3b36")
MATS = {"wall": BRICK, "case": STONE, "stone": STONE, "sash": WHITE, "glass": GLASS, "door": DOOR}
LOW, WIDE, DEEP = 41.21, 27.4, 15.2
A, B, OUT = 9.95, 17.6, 1.2  # the middle: from, to, how far forward
PORCH = (10.6, 16.95, 2.7)  # the porch before it: from, to, its edge
FLOOR, CORNICE, TOP = 1.15, 7.55, 8.8
SIDE = [1.35, 3.75, 6.15, 8.55]
SIDE += [WIDE - s for s in SIDE[::-1]]
ROWS = ((1.95, 4.0), (5.2, 6.95))


def z(h):
    return LOW + h


def frame(m=None):
    return Frame(m, (-12.18, -43.89), 84.4)


def footprint():
    f = frame()
    rects = [(0, WIDE, 0, DEEP), (A, B, -OUT, 0.1), (PORCH[0], PORCH[1], -PORCH[2], -OUT + 0.1)]
    rects.append((WIDE - 0.1, WIDE + 1.3, 7.0, 8.6))
    return unary_union([f.ring([(a, c), (b, c), (b, d), (a, d)]) for a, b, c, d in rects]).buffer(0)


def plaza():
    f, mid = frame(), (A + B) / 2
    return f.ring([(mid - 1.6, -13.2), (mid + 1.6, -13.2), (mid + 1.6, -4.7), (mid - 1.6, -4.7)])


def window(w, mid, half, foot, head):
    """A sash window of twelve panes under a splayed stone lintel with its keystone."""
    from windows import frame as sash
    from windows import reveal

    s0, s1 = mid - half, mid + half
    reveal(w, s0, s1, foot, head, 0.14, "wall")
    w.flat(s0, s1, foot, head, "glass", -0.14)
    sash(w, s0, s1, foot, head, -0.11, 0.07, 3, 4, "sash", 0.035)
    w.slab(s0 - 0.1, s1 + 0.1, foot - 0.14, foot, 0.08, "stone")
    pts = [(s0 - 0.02, head), (s1 + 0.02, head), (s1 + 0.2, head + 0.36), (s0 - 0.2, head + 0.36)]
    w.m.poly([w.at(*p, 0.03) for p in pts], STONE)
    pts = [(mid - 0.1, head - 0.03), (mid + 0.1, head - 0.03), (mid + 0.17, head + 0.44),
           (mid - 0.17, head + 0.44)]  # fmt: skip
    w.m.poly([w.at(*p, 0.07) for p in pts], STONE)


def face(f, a, b, mids, half=0.55):
    """A wall of two rows of windows on its stone foot, with band, cornice and parapet."""
    w = wall(f, a, b, MATS)
    cuts = (z(-0.4), z(4.6), z(TOP - 0.15))
    for (foot, head), (z0, z1) in zip(ROWS, zip(cuts, cuts[1:], strict=False), strict=True):
        holes = [(s - half, s + half, z(foot), z(head)) for s in mids]
        pierced(w, z0, z1, holes)
        for s in mids:
            window(w, s, half, z(foot), z(head))
    trims(w)
    return w


def trims(w):
    w.slab(0, w.len, z(-0.4), z(FLOOR - 0.12), 0.08, "stone")
    w.slab(0, w.len, z(FLOOR - 0.12), z(FLOOR), 0.13, "stone")
    w.slab(0, w.len, z(CORNICE - 0.3), z(CORNICE), 0.06, "stone")
    w.slab(-0.0, w.len, z(CORNICE), z(CORNICE + 0.14), 0.2, "stone")
    w.slab(-0.0, w.len, z(CORNICE + 0.14), z(CORNICE + 0.26), 0.34, "stone")
    w.slab(0, w.len, z(TOP - 0.15), z(TOP), 0.1, "stone", back=-0.42)


def middle(f):
    """The part that stands forward: three tall round-headed windows over the porch, stone at its
    corners and a low gable."""
    w = wall(f, (A, -OUT), (B, -OUT), MATS)
    mid = w.len / 2
    tall = [arch(mid + s, 0.62, z(5.35), z(7.25)) for s in (-2.3, 0.0, 2.3)]
    doors = [(mid + s - h, mid + s + h, z(FLOOR), z(3.75)) for s, h in ((-2.3, 0.55), (0, 0.8),
                                                                       (2.3, 0.55))]  # fmt: skip
    pierced(w, z(-0.4), z(4.6), doors)
    shape = Polygon([(0, z(4.6)), (w.len, z(4.6)), (w.len, z(TOP)), (mid, z(9.95)), (0, z(TOP))])
    for h in tall:
        shape = shape.difference(Polygon(h))
    for t in cdt(shape):
        w.m.poly([w.at(*p) for p in t], BRICK)
    for h in tall:
        arched(w, h)
    for k, (a, b, foot, head) in enumerate(doors):
        w.flat(a, b, foot, head, "door" if k == 1 else "glass", -0.14)
        for s, turn in ((a, 1), (b, -1)):
            side = [w.at(s, foot), w.at(s, foot, -0.14), w.at(s, head, -0.14), w.at(s, head)]
            w.m.poly(side[::turn], STONE)
        w.m.poly([w.at(a, head, -0.14), w.at(b, head, -0.14), w.at(b, head), w.at(a, head)], STONE)
        for c in (a - 0.14, b):
            w.slab(c, c + 0.14, foot, head, 0.05, "stone")
        w.slab(a - 0.2, b + 0.2, head, head + 0.22, 0.09, "stone")
        s = (a + b) / 2
        w.flat(s - 0.02, s + 0.02, foot, head - 0.5, "sash", -0.11)
        w.flat(a, b, head - 0.53, head - 0.47, "sash", -0.11)
        if k == 1:
            w.flat(a + 0.05, b - 0.05, head - 0.44, head - 0.05, "glass", -0.12)
            for c in (a + 0.12, s + 0.08):
                w.flat(c, c + 0.6, foot + 1.0, head - 0.65, "glass", -0.12)
    trims_middle(w)
    for a, b in (((A, 0), (A, -OUT)), ((B, -OUT), (B, 0))):
        r = wall(f, a, b, MATS)
        r.flat(0, r.len, z(-0.4), z(TOP), "wall")
        trims_middle(r, False)


def trims_middle(w, front=True):
    w.slab(0, w.len, z(-0.4), z(FLOOR - 0.12), 0.08, "stone")
    w.slab(0, w.len, z(FLOOR - 0.12), z(FLOOR), 0.13, "stone")
    w.slab(0, w.len, z(CORNICE - 0.3), z(CORNICE), 0.06, "stone")
    w.slab(0, w.len, z(CORNICE), z(CORNICE + 0.26), 0.3, "stone")
    if front:
        boards(w, z(FLOOR), z(CORNICE - 0.3))
        for s in (0.0, w.len - 0.75):
            w.slab(s, s + 0.75, z(FLOOR), z(CORNICE - 0.3), 0.1, "stone")
        mid = w.len / 2
        for a, b in (
            ((-0.1, z(TOP - 0.02)), (mid, z(9.95))),
            ((mid, z(9.95)), (w.len + 0.1, z(TOP - 0.02))),
        ):
            low = [(a[0], a[1] - 0.28), (b[0], b[1] - 0.28), b, a]
            w.m.poly([w.at(*p, 0.25) for p in low], STONE)
            w.m.poly([w.at(*low[0], 0.0), w.at(*low[1], 0.0), w.at(*low[1], 0.25),
                      w.at(*low[0], 0.25)], STONE)  # fmt: skip


def arched(w, hole):
    from shapely.geometry import Point, box

    shape = Polygon(hole)
    s0, foot, s1, head = shape.bounds
    mid, half = (s0 + s1) / 2, (s1 - s0) / 2
    for t in cdt(shape):
        w.m.poly([w.at(*p, -0.14) for p in t], GLASS)
    pts = list(shape.exterior.coords)[:-1]
    for p, q in zip(pts, pts[1:] + pts[:1], strict=True):
        w.m.poly([w.at(*p), w.at(*q), w.at(*q, -0.14), w.at(*p, -0.14)][::-1], STONE)
    spring = head - half
    ring = Point(mid, spring).buffer(half + 0.2).difference(Point(mid, spring).buffer(half))
    for t in cdt(ring.intersection(box(s0 - 1, spring, s1 + 1, head + 1))):
        w.m.poly([w.at(*p, 0.04) for p in t], STONE)
    frame_ = shape.difference(shape.buffer(-0.07))
    bars = [box(mid - 0.02, foot, mid + 0.02, head), *(box(s0, h - 0.018, s1, h + 0.018)
            for h in (foot + 0.45, foot + 0.9, spring))]  # fmt: skip
    solid = unary_union([frame_, *bars]).intersection(shape)
    for part in getattr(solid, "geoms", [solid]):
        for t in cdt(part):
            w.m.poly([w.at(*p, -0.11) for p in t], WHITE)
    w.slab(s0 - 0.1, s1 + 0.1, foot - 0.14, foot, 0.08, "stone")


def porch(f, ground):
    a, b, out = PORCH
    mid = (a + b) / 2
    f.solid(a, b, -out, -OUT + 0.02, z(-0.4), z(FLOOR), STONE)
    for e in (a + 0.3, a + 0.95, mid - 1.25, mid + 1.25, b - 0.95, b - 0.3):
        pillar(f, (e, -out + 0.32), 0.17, z(FLOOR), z(4.25), WHITE)
    f.solid(a + 0.08, b - 0.08, -out + 0.08, -OUT + 0.01, z(4.25), z(4.75), WHITE, True)
    f.solid(a - 0.1, b + 0.1, -out - 0.1, -OUT + 0.01, z(4.75), z(5.05), WHITE, True)
    f.flats([(a - 0.05, b + 0.05, -out - 0.05, -OUT)], z(5.06), FLAT)
    foot, low = steps(f, mid, 1.6, out, z(FLOOR), ground, 7, mat=STONE)
    for e in (mid - 1.72, mid + 1.6):
        f.solid(e, e + 0.12, foot, -out, low - 0.3, low + 0.12, STONE)
    for e in (mid - 1.5, mid + 1.5):
        rod(f, (e, -out - 0.1, z(FLOOR + 0.85)), (e, foot + 0.2, low + 0.9), 0.022, IRON)
        for n, top in ((-out - 0.1, z(FLOOR + 0.85)), (foot + 0.2, low + 0.9)):
            f.solid(e - 0.022, e + 0.022, n - 0.022, n + 0.022, low - 0.1, top, IRON)


def court(f):
    """The side toward the library's court: plain brick, small sashes over thin pale sills, a small
    porch with a black rail."""
    w = wall(f, (WIDE, 0), (WIDE, DEEP), MATS)
    from windows import frame as sash

    mids = (2.2, 5.0, 10.6, 13.2)
    for z0, z1, foot, head in ((z(-0.4), z(4.6), z(2.2), z(3.7)), (z(4.6), z(TOP), z(5.3), z(6.7))):
        spots = [*mids, 7.8] if z0 > z(0) else mids
        holes = [(s - 0.42, s + 0.42, foot, head) for s in spots]
        pierced(w, z0, z1, holes)
        for s in spots:
            w.flat(s - 0.42, s + 0.42, foot, head, "glass", -0.12)
            sash(w, s - 0.42, s + 0.42, foot, head, -0.1, 0.05, 2, 2, "sash", 0.03)
            w.slab(s - 0.5, s + 0.5, foot - 0.07, foot, 0.06, "stone")
    w.slab(7.3, 8.3, z(FLOOR), z(FLOOR + 2.1), 0.05, "door")
    f.solid(WIDE, WIDE + 1.3, 7.0, 8.6, z(-0.4), z(FLOOR - 0.02), STONE)
    for e, n0, n1 in ((WIDE + 1.25, 7.05, 8.55),):
        rod(f, (e, n0, z(FLOOR + 0.9)), (e, n1, z(FLOOR + 0.9)), 0.022, IRON)
        for n in (n0, (n0 + n1) / 2, n1):
            post = (e - 0.022, e + 0.022, n - 0.022, n + 0.022)
            f.solid(*post, z(FLOOR - 0.1), z(FLOOR + 0.9), IRON)


def build(m, p):
    f = frame(m)
    face(f, (0, 0), (A, 0), SIDE[:4])
    face(f, (B, 0), (WIDE, 0), [s - B for s in SIDE[4:]])
    middle(f)
    with m.inferred():
        court(f)
        face(f, (WIDE, DEEP), (0, DEEP), [WIDE - s for s in (*SIDE[::-1],)])
        face(f, (0, DEEP), (0, 0), (2.2, 5.8, 9.4, 13.0))
    f.flats([(0.3, WIDE - 0.3, 0.3, DEEP - 0.3)], z(TOP - 0.45), FLAT)
    mid = (A + B) / 2  # the gable's roof runs back a few metres
    for e0, e1, way in ((A, mid, -1), (mid, B, 1)):
        h0, h1 = (TOP, 9.95) if way < 0 else (9.95, TOP)
        f.face([(e0, -OUT, z(h0)), (e1, -OUT, z(h1)), (e1, 3.6, z(h1)), (e0, 3.6, z(h0))], FLAT,
               (way, 0, 3))  # fmt: skip
    f.face([(A, 3.6, z(TOP - 0.45)), (B, 3.6, z(TOP - 0.45)), (B, 3.6, z(TOP)), (mid, 3.6, z(9.95)),
            (A, 3.6, z(TOP))], BRICK, (0, 1, 0))  # fmt: skip
    porch(f, p.z)
    with m.inferred():
        for e, r, h in ((1.0, 0.7, 1.2), (2.8, 0.6, 1.0), (4.9, 0.7, 1.2), (7.2, 0.6, 1.0),
                        (9.0, 0.7, 1.4), (18.7, 0.7, 1.4), (20.6, 0.6, 1.0), (22.8, 0.7, 1.2),
                        (24.8, 0.6, 1.0), (26.4, 0.7, 1.2)):  # fmt: skip
            q = f.at(e, -1.15)
            garden.bush(m, q, p.z(*q) - 0.05, r, h)
