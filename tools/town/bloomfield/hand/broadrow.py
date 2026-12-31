"""Three frame houses of the late 19th century between the library and the school on the green: the
south one with its oriel over a low front with an arched door, the middle one and the north one with
their gables to the street behind closed porches.

Walls, eaves, ridges and porch roofs are from the 2023 scan. The fronts are after two photographs
of the Town Green in the district's National Register nomination (1977). Of the south and the middle
house as seen in the street, October 2026: the colours, the round hood on posts over the south one's
door and its shutters; the brick front with its band of windows, sign and awning, the paired window
and the cross-piece in the gable, the picket fence of the middle one. Later in October 2026, over
what was seen before: the open porch on square cream columns along the left half of the south house,
the sunburst in its hood, the tall glass of its dark door, a light wooden door behind an iron gate
at its far left end, a bay of two storeys on its north side, and there a low wing with a white door
of nine panes, brick steps and a black rail; the taupe boards of the middle house under a gable of
red shingles, its one wide window with dark red shutters, its brick steps with white rails, its open
wooden balcony in the south, its small cross gable in the north, one small brick stack right of the
ridge and behind the middle. Of the north house: the white-cream boards, the open balcony over the
glazed porch, the gabled hood at the right, the picket fence.
UNVERIFIED: the windows of the sides, backs and side gables, the words of the sign, the sizes of
what was seen, how far the porch, the bay and the north wing of the south house stand out (the scan
has nothing there), and the plants.
The grey ramp on the south side of the south house is at the edge of a photograph of the library
(October 2024): its rails and its landing at the low wing's corner are seen, its length, its foot
and the door that it leads to are guesses. The five steps with rails: seen, but not measured.
"""

import math

import garden
import letters
from greenkit import BLACK, FLAT, GLASS, SLAT, STONE, WHITE, boards, chimney, rows, steps
from houseparts import balustrade, cased, gable, gabled, pierced, shutters, wall
from looks import material
from quad import Frame
from shapely.ops import unary_union

ORIEL, SAGE, PALE = "1289161181", "1075610647", "1289161182"
IDS = {ORIEL, SAGE, PALE}
ROOF = ("shingle", "roof_5f5e60", "#5f5e60")
DOOR = ("wood", "door_4b2e2a", "#4b2e2a")
BASE = {"case": WHITE, "sash": WHITE, "glass": GLASS, "shutter": BLACK, "slat": SLAT, "door": DOOR,
        "stone": STONE, "roof": ROOF}  # fmt: skip
DARK = ("shingle", "roof_4d4e51", "#4d4e51")
TAN = {**BASE, "wall": material("siding", "#a59c8d"), "roof": DARK,
       "shutter": ("wood", "door_6f675e", "#6f675e"),
       "slat": ("wood", "door_5d564e", "#5d564e")}  # fmt: skip
SHUT = ("wood", "door_6b2a2b", "#6b2a2b")
RED = {**BASE, "wall": material("shingles", "#7d3a35"), "shutter": SHUT, "slat": SHUT,
       "door": ("wood", "door_6b2529", "#6b2529"),
       "sign": ("wood", "trim_ddd8c8", "#ddd8c8"), "ink": ("metal", "trim_26282b", "#26282b"),
       "cloth": ("wood", "door_6e2529", "#6e2529")}  # fmt: skip
BRICK = {**RED, "wall": material("brick", "#93493c")}
TAUPE = {**RED, "wall": material("siding", "#b0a391")}
SUN = ("wood", "trim_cdbf9f", "#cdbf9f")
SOFT = ("wood", "trim_ece5d2", "#ece5d2")
DARKDOOR = ("wood", "door_28302c", "#28302c")
BRICKSTEP = material("brick", "#8c4a3d")
GREY = ("metal", "trim_b9bbbb", "#b9bbbb")
OAK = ("wood", "door_c09a68", "#c09a68")
BROWN = ("wood", "trim_6f4f38", "#6f4f38")
PALE_STEP = ("concrete", "trim_a3a29d", "#a3a29d")
CREAM = {**BASE, "wall": material("siding", "#e6e1d2")}
# low, the main block (e0, e1, n0, n1), the closed porch (e0, e1, edge, top), the parts behind
TWO = {SAGE: (41.34, (-1.0, 7.5, -1.3, 20.3), (-0.4, 7.2, -3.6, 3.75)),
       PALE: (41.39, (13.2, 23.0, -1.3, 14.2), (14.0, 20.7, -3.7, 6.75))}  # fmt: skip
WING = (12.4, 14.0, 2.6, 5.4)  # the oriel house's low north wing
BEHIND = (12.4, 23.2, 14.2, 22.3)  # the north house's later part


def frame(key, m=None):
    if key == ORIEL:
        return Frame(m, (-1.04, 40.74), 84.3)
    return Frame(m, (-1.74, 58.79), 85.5)


def footprint():
    out = []

    def add(key, *r):
        a, b, c, d = r
        out.append(frame(key).ring([(a, c), (b, c), (b, d), (a, d)]))

    add(ORIEL, 0, 12.4, 0.7, 14.6)
    add(ORIEL, 0, 12.4, 0.0, 0.8)
    add(ORIEL, 0.0, 10.2, -1.5, 0.1)
    add(ORIEL, 12.3, WING[1], WING[2], WING[3])
    add(ORIEL, 12.3, 13.2, 10.6, 13.0)
    add(ORIEL, 0.0, 7.0, 14.5, 19.8)
    add(ORIEL, 7.0, 12.4, 14.5, 20.6)
    add(ORIEL, -4.4, 0.1, 2.0, 7.8)
    for key, (_, r, p) in TWO.items():
        add(key, *r)
        add(key, p[0], p[1], p[2], r[2] + 0.1)
    add(PALE, *BEHIND)
    return unary_union(out).buffer(0)


def plaza():
    """The walks to the sidewalk."""
    rings = []
    for key, e, a in ((ORIEL, 6.9, -2.8), (SAGE, 5.9, -4.5), (PALE, 19.6, -4.6)):
        f = frame(key)
        rings.append(f.ring([(e - 0.7, -8.5), (e + 0.7, -8.5), (e + 0.7, a), (e - 0.7, a)]))
    return unary_union(rings)


def green():
    """The lawns before the middle and the north house, where the plan has worn asphalt."""
    f = frame(SAGE)
    lawns = [f.ring([(a, -7.6), (b, -7.6), (b, -3.5), (a, -3.5)]) for a, b in ((-1, 8), (13.2, 21))]
    return unary_union(lawns).difference(plaza())


def door(w, mid, foot, high=2.1, half=0.48, oval=False):
    """A panelled door with a light, in its casing; `oval`: with one tall oval of glass instead."""
    back = -0.1
    s0, s1, head = mid - half, mid + half, foot + high
    cased(w, (s0, s1, foot, head), (1, 1), sill=False)
    w.slab(s0 + 0.04, s1 - 0.04, foot, head - 0.04, -0.03, "door", back=back)
    if oval:
        turn = [math.tau * k / 20 for k in range(20)]
        for wide, tall, out, mat in ((0.25, 0.69, -0.02, "case"), (0.21, 0.65, -0.01, "glass")):
            w.m.poly([w.at(mid + wide * math.cos(t), foot + 1.2 + tall * math.sin(t), out)
                      for t in turn], w.mats[mat])  # fmt: skip
        return
    w.flat(s0 + 0.2, s1 - 0.2, foot + 1.1, head - 0.25, "glass", -0.025)
    for a, b in ((s0 + 0.16, mid - 0.05), (mid + 0.05, s1 - 0.16)):
        w.slab(a, b, foot + 0.2, foot + 0.9, -0.01, "door", back=-0.03)


def gate(w, mid, foot, high=2.06, half=0.44, out=0.05):
    """A black iron gate before a door: a thin frame, a rail and upright bars."""
    a, b, top, count = mid - half, mid + half, foot + high, round(2 * half / 0.12)
    for k in range(count + 1):
        s, r = a + (b - a) * k / count, 0.02 if k in (0, count) else 0.009
        w.slab(s - r, s + r, foot + 0.03, top, out, "gate", back=out - 0.02)
    for h in (0.03, 0.95, high - 0.04):
        w.slab(a, b, foot + h, foot + h + 0.04, out + 0.004, "gate", back=out - 0.02)


def plain(f, a, b, cuts, sizes, mats, every=2.9):
    """A side or back wall with windows at even distances."""
    w = wall(f, a, b, mats)
    n = max(1, round(w.len / every))
    mids = [w.len * (k + 0.5) / n for k in range(n)]
    rows(w, cuts, [[(s, *size) for s in mids] for size in sizes], panes=(2, 2))
    boards(w, cuts[0], cuts[-1] - 0.05)


def oriel(f, z):
    """The three-sided window of the upper floor, on a curved foot, under a small roof."""
    pts = [(1.0, 0.7), (1.35, 0.1), (3.75, 0.1), (4.1, 0.7)]
    for i, (a, b) in enumerate(zip(pts, pts[1:], strict=False)):
        w = wall(f, a, b, TAN)
        hole = (0.12, w.len - 0.12, z(5.0), z(6.95))
        pierced(w, z(4.7), z(7.2), [hole], "case")
        cased(w, hole, (4, 4) if i == 1 else (1, 4), wide=0.06)
        w.slab(0, w.len, z(4.7), z(4.85), 0.05, "case")
        w.slab(0, w.len, z(7.12), z(7.32), 0.1, "case")
    ring = [(e, n, z(7.32)) for e, n in pts]
    f.face([(pts[0][0] - 0.1, pts[0][1], z(7.3)), (pts[1][0] - 0.05, 0.0, z(7.3)),
            (pts[2][0] + 0.05, 0.0, z(7.3)), (pts[3][0] + 0.1, pts[3][1], z(7.3))],
           DARK)  # fmt: skip
    f.face([(e, n, h - 2.62) for e, n, h in ring], WHITE, (0, 0, -1))


def oriel_house(m, ground):
    f, low = frame(ORIEL, m), 41.26
    z = lambda h: low + h  # noqa: E731
    w = wall(f, (0, 0.7), (12.4, 0.7), TAN)
    pierced(w, z(4.0), z(7.4), [(7.7, 8.8, z(5.1), z(6.85)), (10.0, 11.1, z(5.1), z(6.85))])
    for s in (8.25, 10.55):
        cased(w, (s - 0.55, s + 0.55, z(5.1), z(6.85)), (3, 4))
        shutters(w, (s - 0.55, s + 0.55, z(5.1), z(6.85)), 0.38, 0.1)
    boards(w, z(4.4), z(7.3))
    oriel(f, z)
    top = z(4.15)
    lows = ((0, 0.0, 5.9, 0.0, (1.6, 4.2)), (5.9, -1.5, 10.2, -1.5, (3.1,)),
            (10.2, 0.0, 12.4, 0.0, (1.1,)))  # fmt: skip
    for a, n0, b, n1, mids in lows:
        p = wall(f, (a, n0), (b, n1), TAN)
        holes = [(s - 0.4, s + 0.4, z(1.35), z(3.1)) for s in mids]
        enter = a == 5.9
        pierced(p, z(-0.4), top, [*holes, *([(0.5, 1.5, z(0.75), z(2.85))] if enter else [])])
        for h in holes:
            cased(p, h, (3, 4), wide=0.09)
            shutters(p, h, 0.36, 0.1)
        boards(p, z(-0.4), top - 0.1)
        p.slab(0, p.len, top - 0.3, top, 0.08, "case")
        if enter:
            door(wall(f, (a, n0), (b, n1), TAN | {"door": DARKDOOR}), 1.0, z(0.75), oval=True)
            for s in (0.32, 1.56):
                p.slab(s, s + 0.14, z(0.75), z(3.0), 0.06, "case")
    for a, b in (((5.9, 0.0), (5.9, -1.5)), ((10.2, -1.5), (10.2, 0.0))):
        p = wall(f, a, b, TAN)
        p.flat(0, p.len, z(-0.4), top, "wall")
        p.slab(0, p.len, top - 0.3, top, 0.08, "case")
    open_porch(f, z, top)
    lean = ((-0.25, 10.35, -1.8), (10.35, 12.65, -0.3))
    for a, b, n in lean:  # the low roof over the front
        f.solid(a, b, n, 0.7, top, top + 0.16, WHITE, True)
        f.face([(a, n, top + 0.17), (b, n, top + 0.17), (b, 0.7, z(4.85)), (a, 0.7, z(4.85))], DARK,
               (0, -1, 2))  # fmt: skip
    for e, n, way in ((-0.25, -1.8, -1), (10.35, -1.8, 1), (12.65, -0.3, 1)):
        f.face([(e, n, top + 0.16), (e, 0.7, top + 0.16), (e, 0.7, z(4.85))], WHITE, (way, 0, 0))
    hood(f, 6.9, -1.5, z)
    f.solid(6.0, 7.8, -2.6, -1.5, z(-0.5), z(0.75), PALE_STEP, True)
    steps(f, 6.9, 0.95, 2.6, z(0.75), ground, 6, mat=PALE_STEP)
    for e in (6.0, 7.8):
        foot = ground(*f.at(e, -4.0)) + 0.05
        balustrade(f, (e, -2.6), (e, -4.0), z(0.75), foot, WHITE, WHITE, 0.14, 0.85)
        f.solid(e - 0.05, e + 0.05, -4.05, -3.95, foot - 0.2, foot + 0.95, WHITE)
    cuts, sizes = [z(-0.4), z(4.2), z(7.4)], ((0.42, z(1.35), z(3.1)), (0.42, z(5.1), z(6.85)))
    with m.inferred():
        north_wall(f, z, cuts)
        side_wing(f, z, ground)
        plain(f, (12.4, 14.6), (0, 14.6), cuts, sizes, TAN)
        plain(f, (0, 14.6), (0, 0.7), cuts, sizes, TAN)
        for a, b in (((12.4, 0.0), (12.4, 0.7)), ((0, 0.7), (0, 0.0))):
            wall(f, a, b, TAN).flat(0, 0.7, z(-0.4), top, "wall")
        plain(f, (0, 19.8), (0, 14.6), cuts, sizes, TAN)
        plain(f, (7.0, 19.8), (0, 19.8), cuts, sizes, TAN)
        plain(f, (7.0, 14.6), (7.0, 19.8), cuts, sizes, TAN)
        f.solid(-0.2, 7.2, 14.6, 20.0, z(6.75), z(6.95), WHITE, True)
        f.flats([(-0.15, 7.15, 14.6, 19.95)], z(6.96), FLAT)
        plain(f, (12.4, 14.6), (12.4, 20.6), cuts[:2], sizes[:1], TAN)
        plain(f, (12.4, 20.6), (7.0, 20.6), cuts[:2], sizes[:1], TAN)
        f.solid(7.0, 12.6, 14.6, 20.8, z(4.2), z(4.4), WHITE, True)
        f.flats([(7.0, 12.55, 14.6, 20.75)], z(4.41), FLAT)
        w = wall(f, (-4.4, 2.0), (0, 2.0), {**TAN, "door": OAK, "gate": BLACK})
        hole = (2.5, 3.7, z(1.2), z(2.9))
        pierced(w, z(-0.4), z(3.5), [(0.47, 1.43, z(0.75), z(2.85)), hole])
        door(w, 0.95, z(0.75))
        gate(w, 0.95, z(0.75), out=0.02)
        cased(w, hole, (2, 2))
        boards(w, z(-0.4), z(3.45))
        ramp(f, z(0.75), ground)
        for a, b in (((-4.4, 7.8), (-4.4, 2.0)), ((0, 7.8), (-4.4, 7.8))):
            plain(f, a, b, [z(-0.4), z(3.5)], ((0.6, z(1.2), z(2.9)),), TAN, 2.2)
        gable(f, (-4.4, 7.8), (-4.4, 2.0), z(3.5), z(4.4), TAN)
        gabled(f, (-4.4, 0.0, 2.0, 7.8), 0.25, z(3.5), z(4.4), DARK, WHITE, "e", 0.16)
    # one ridge along the street, a gable of the same height toward it at the north end
    ends = (((12.4, 0.7), (12.4, 14.6), z(10.4)), ((0, 14.6), (0, 0.7), z(10.4)))
    hole = (6.45, 7.45, z(8.0), z(9.4))
    with m.inferred():
        for a, b, peak in ends:
            cased(gable(f, a, b, z(7.4), peak, TAN, hole=hole), hole, (3, 4))
    gabled(f, (0, 12.4, 0.7, 14.6), 0.35, z(7.45), z(10.45), DARK, WHITE, "e", 0.18, 0.25)
    cross(f, 9.6, 2.75, 0.62, z(7.42), z(10.3), 7.6, TAN)
    chimney(f, 10.9, 6.6, z(9.4), z(11.0), (0.4, 0.55))
    with m.inferred():
        chimney(f, 5.2, 8.0, z(9.4), z(11.0), (0.4, 0.55))
        bushes(f, ground, ((0.8, -2.2, 0.6, 1.1), (2.6, -2.2, 0.55, 1.0), (4.4, -2.2, 0.5, 0.9),
                           (9.2, -2.2, 0.6, 1.1), (11.5, -0.8, 0.7, 1.3)))  # fmt: skip


def open_porch(f, z, top):
    """Along the left half of the oriel house's front: a floor, square columns, a low balustrade."""
    f.solid(0, 5.9, -1.5, 0.0, z(-0.5), z(0.75), PALE_STEP, True)
    spots, n = (0.12, 2.0, 3.9, 5.78), -1.38
    for e in spots:
        f.solid(e - 0.11, e + 0.11, n - 0.11, n + 0.11, z(0.75), top - 0.25, SOFT)
        for z0, z1 in ((z(0.75), z(0.9)), (top - 0.4, top - 0.25)):
            f.solid(e - 0.15, e + 0.15, n - 0.15, n + 0.15, z0, z1, SOFT, True)
    f.solid(0, 5.9, -1.5, -1.26, top - 0.28, top, SOFT, True)
    f.solid(0, 0.24, -1.5, 0.0, top - 0.28, top, SOFT, True)
    for a, b in zip(spots, spots[1:], strict=False):
        balustrade(f, (a + 0.1, n), (b - 0.1, n), z(0.75), z(0.75), SOFT, SOFT, 0.16, 0.65)
    balustrade(f, (0.12, -0.02), (0.12, n + 0.1), z(0.75), z(0.75), SOFT, SOFT, 0.16, 0.65)


def north_wall(f, z, cuts):
    """The long north wall of the oriel house: single windows, and a square bay of two storeys."""
    w = wall(f, (12.4, 0.7), (12.4, 14.6), TAN)
    low, high = (0.42, z(1.35), z(3.1)), (0.42, z(5.1), z(6.85))
    rows(w, cuts, [[(7.4, *low)], [(4.6, *high)]], panes=(2, 2))
    boards(w, cuts[0], cuts[-1] - 0.05)
    for a, b in (((12.4, 10.6), (13.2, 10.6)), ((13.2, 10.6), (13.2, 13.0)),
                 ((13.2, 13.0), (12.4, 13.0))):  # fmt: skip
        s = wall(f, a, b, TAN)
        holes = [[(s.len / 2, *q)] if s.len > 1 else [] for q in (low, high)]
        rows(s, [z(-0.4), z(4.2), z(7.1)], holes, panes=(2, 2))
        boards(s, z(-0.4), z(7.05))
    f.solid(12.4, 13.35, 10.45, 13.15, z(7.1), z(7.25), WHITE, True)
    f.flats([(12.4, 13.3, 10.5, 13.1)], z(7.26), DARK)


def side_wing(f, z, ground):
    """The low wing on the north side: a white door of nine panes to the street, a small dark
    hipped canopy over it, five steps of red brick and a black rail."""
    e0, e1, n0, n1 = WING
    top, mid = z(3.35), (e0 + e1) / 2
    w = wall(f, (e0, n0), (e1, n0), TAN)
    s0, s1, foot, head = 0.32, 1.28, z(0.75), z(2.85)
    pierced(w, z(-0.4), top, [(s0, s1, foot, head)])
    cased(w, (s0, s1, foot, head), (3, 3), sill=False)
    w.slab(s0 + 0.04, s1 - 0.04, foot, foot + 0.75, -0.02, "case", back=-0.09)
    for a, b in (((e1, n0), (e1, n1)), ((e1, n1), (e0, n1))):
        wall(f, a, b, TAN).flat(0, math.dist(a, b), z(-0.4), top, "wall")
    f.solid(e0, e1 + 0.15, n0, n1 + 0.15, top, top + 0.14, WHITE, True)
    f.flats([(e0, e1 + 0.1, n0, n1 + 0.1)], top + 0.15, DARK)
    a, b, n, z0, z1 = e0 + 0.02, e1 + 0.18, n0 - 1.0, z(3.0), z(3.5)
    f.solid(a, b, n, n0, z0 - 0.12, z0, WHITE, True)
    f.face([(a, n, z0), (b, n, z0), (b - 0.6, n0, z1), (a + 0.6, n0, z1)], DARK, (0, -1, 2))
    f.face([(b, n, z0), (b, n0, z0), (b - 0.6, n0, z1)], DARK, (1, 0, 2))
    f.face([(a, n0, z0), (a, n, z0), (a + 0.6, n0, z1)], DARK, (-1, 0, 2))
    f.solid(mid - 0.75, mid + 0.75, n0 - 1.0, n0, z(-0.6), foot, BRICKSTEP, True)
    end, low = steps(f, mid, 0.75, 1.0 - n0, foot, ground, 5, mat=BRICKSTEP)
    for e in (mid - 0.7, mid + 0.7):
        for p, q, h0, h1 in ((n0 - 0.05, n0 - 1.0, foot, foot), (n0 - 1.0, end, foot, low + 0.05)):
            balustrade(f, (e, p), (e, q), h0, h1, BLACK, BLACK, 0.16, 0.85)


def ramp(f, deck, ground):
    """A landing before the low south wing and a grey ramp down along its side to the back."""
    e0, e1, e2, n0, n1, n2, thick = -5.75, -4.5, -2.8, 0.55, 1.95, 11.0, 0.12
    foot = ground(*f.at((e0 + e1) / 2, n2)) + 0.03
    f.solid(e0, e2, n0, n1, deck - thick, deck, GREY, True)
    top = [(e0, n1, deck), (e1, n1, deck), (e1, n2, foot), (e0, n2, foot)]
    under = [(e, n, h - thick) for e, n, h in top]
    f.face(top, GREY)
    f.face(under, GREY, (0, 0, -1))
    for i, j, way in ((0, 3, -1), (1, 2, 1)):
        f.face([under[i], under[j], top[j], top[i]], GREY, (way, 0, 0))
    a, b, c, d = e0 + 0.05, e1 - 0.05, e2 - 0.05, n0 + 0.05
    for p, q, h in (((a, n1), (a, d), deck), ((a, d), (c, d), deck), ((c, d), (c, n1), deck),
                    ((a, n1), (a, n2), foot), ((b, n1), (b, n2), foot)):  # fmt: skip
        balustrade(f, p, q, deck, h, GREY, GREY, 0.12, 1.0)
        count = max(1, round(math.dist(p, q) / 1.6))
        for k in range(count + 1):
            e, n = (p[i] + (q[i] - p[i]) * k / count for i in (0, 1))
            f.solid(e - 0.04, e + 0.04, n - 0.04, n + 0.04, ground(*f.at(e, n)) - 0.2,
                    deck + (h - deck) * k / count + 1.02, GREY)  # fmt: skip


def hood(f, mid, n, z, half=0.95, deep=1.1, rise=0.72):
    """The small porch over the door: a half-round white roof on two posts."""
    a, foot, count = n - deep, z(3.0), 14
    for e in (mid - half + 0.1, mid + half - 0.1):
        f.solid(e - 0.1, e + 0.1, a + 0.02, a + 0.22, z(0.75), foot - 0.1, SOFT)
    turns = [math.pi * k / count for k in range(count + 1)]
    line = [(mid + (half + 0.08) * math.cos(t), foot + rise * math.sin(t)) for t in turns]
    inner = [(mid + (half - 0.14) * math.cos(t), foot - 0.1 + (rise - 0.12) * math.sin(t))
             for t in turns]  # fmt: skip
    rays = [mid, foot - 0.02]
    for i, (p, q) in enumerate(zip(inner, inner[1:], strict=False)):  # the sunburst
        f.face([(rays[0], a + 0.06, rays[1]), (p[0], a + 0.06, p[1]), (q[0], a + 0.06, q[1])],
               SOFT if i % 2 else SUN, (0, -1, 0))  # fmt: skip
    for (e, h), (g, k), (p, q), (r, s) in zip(line, line[1:], inner, inner[1:], strict=False):
        f.face([(e, a, h), (g, a, k), (g, n, k), (e, n, h)], SOFT, (e - mid, 0, 1))
        f.face([(p, a, q), (r, a, s), (r, n, s), (p, n, q)], SOFT, (mid - p, 0, -1))
        f.face([(e, a, h), (g, a, k), (r, a, s), (p, a, q)], SOFT, (0, -1, 0))
    for e0, e1 in ((mid - half - 0.08, mid - half + 0.14), (mid + half - 0.14, mid + half + 0.08)):
        f.solid(e0, e1, a, n, foot - 0.12, foot + 0.02, SOFT, True)


def cross(f, mid, half, n, foot, peak, back, mats):
    """A gable toward the street whose roof runs back into the main one."""
    w = gable(f, (mid - half, n), (mid + half, n), foot, peak, mats,
              hole=(half - 0.4, half + 0.4, foot + 0.45, foot + 1.7))  # fmt: skip
    cased(w, (half - 0.4, half + 0.4, foot + 0.45, foot + 1.7), (2, 2), wide=0.09)
    slope, over = (peak - foot) / half, 0.28
    for way in (-1, 1):
        e, h = mid + way * (half + over), foot - slope * over
        f.face([(e, n - over, h + 0.06), (mid, n - over, peak + 0.06), (mid, back, peak + 0.06),
                (e, n + 0.4, h + 0.06)], DARK, (way, 0, 1))  # fmt: skip
        f.face([(e, n - over, h - 0.14), (mid, n - over, peak - 0.14), (mid, n - over, peak + 0.06),
                (e, n - over, h + 0.06)], WHITE, (0, -1, 0))  # fmt: skip
        f.face([(e, n - over, h - 0.14), (mid, n - over, peak - 0.14), (mid, n, peak - 0.14),
                (e, n, h - 0.14)], WHITE, (-way, 0, -1))  # fmt: skip


def bushes(f, ground, spots):
    for e, n, r, h in spots:
        p = f.at(e, n)
        garden.bush(f.m, p, ground(*p) - 0.05, r, h)


def gabled_house(m, ground, key, mats):
    """A house of three bays with its gable to the street."""
    low, (e0, e1, n0, n1), (p0, p1, edge, top) = TWO[key]
    f = frame(key, m)
    z = lambda h: low + h  # noqa: E731
    wide = e1 - e0
    eave, peak = z(7.45), z(10.15 if key == PALE else 10.0)
    high = top > 5
    w = wall(f, (e0, n0), (e1, n0), mats)
    mids = (1.5, wide / 2, wide - 1.5)
    upper = [(s - 0.42, s + 0.42, z(5.0), z(6.75)) for s in mids]
    w.flat(0, wide, z(-0.4), z(4.2), "wall")
    pierced(w, z(4.2), eave, upper)
    for h in upper:
        cased(w, h, (1, 2) if key == SAGE else (2, 2))
        if not high:
            shutters(w, h, 0.38, 0.1)
    boards(w, z(-0.4), eave - 0.1)
    if key == SAGE:
        hole = (wide / 2 - 0.8, wide / 2 + 0.8, eave + 0.3, eave + 1.42)
        cased(gable(f, (e0, n0), (e1, n0), eave, peak, RED, hole=hole), hole, (1, 2), pair=True)
        half, h = (wide / 2 + 0.35) * 0.32, eave + (peak - eave) * 0.68
        f.solid(e0 + wide / 2 - half, e0 + wide / 2 + half, n0 - 0.33, n0 - 0.23, h, h + 0.16,
                WHITE, True)  # fmt: skip
        f.solid(e0 + wide / 2 - 0.07, e0 + wide / 2 + 0.07, n0 - 0.33, n0 - 0.23, h, peak - 0.1,
                WHITE, True)  # fmt: skip
    else:
        hole = (wide / 2 - 0.45, wide / 2 + 0.45, eave + 0.45, eave + 1.75)
        cased(gable(f, (e0, n0), (e1, n0), eave, peak, mats, hole=hole), hole, (2, 2))
    gabled(f, (e0, e1, n0, n1), 0.35, eave, peak + 0.05, ROOF, WHITE, "n", 0.18, 0.3)
    porch(f, z, BRICK if key == SAGE else mats, key, n0)
    if key == SAGE:
        shopfront(f, z, ground)
    else:
        for a, b in (((13.4, -7.35), (18.7, -7.35)), ((20.5, -7.35), (22.8, -7.35))):
            pickets(f, a, b, ground)
    mid = p0 + (6.3 if key == SAGE else 5.6)
    if key == SAGE:
        end, foot = steps(f, mid, 0.75, -edge, z(0.75), ground, 6, mat=BRICKSTEP)
        for e in (mid - 0.7, mid + 0.7):
            balustrade(f, (e, edge - 0.05), (e, end), z(0.75), foot + 0.05, WHITE, WHITE, 0.14)
    else:
        steps(f, mid, 0.75, -edge, z(0.75), ground, 4)
    cuts, sizes = [z(-0.4), z(4.2), eave], ((0.42, z(1.35), z(3.1)), (0.42, z(5.0), z(6.75)))
    with m.inferred():
        if key == SAGE:
            middle_sides(f, z, cuts, sizes, ground)
        else:
            plain(f, (e1, n0), (e1, n1), cuts, sizes, mats, 3.4)
            plain(f, (e0, n1), (e0, n0), cuts, sizes, mats, 3.4)
        if key == SAGE:
            plain(f, (e1, n1), (e0, n1), cuts, sizes, mats)
            gable(f, (e1, n1), (e0, n1), eave, peak, mats)
            chimney(f, 5.0, 11.5, z(8.4), z(10.9), (0.3, 0.3))
        else:
            a, b, c, d = BEHIND
            for p, q in (((b, c), (b, d)), ((b, d), (a, d)), ((a, d), (a, c)), ((a, c), (b, c))):
                plain(f, p, q, cuts, sizes, mats, 3.4)
            for p, q in (((b, c), (b, d)), ((a, d), (a, c))):
                gable(f, p, q, eave, z(10.6), mats)
            gabled(f, BEHIND, 0.3, eave, z(10.65), ROOF, WHITE, "e", 0.18, 0.25)
            chimney(f, 20.9, 1.2, z(7.8), z(9.7), (0.35, 0.5))
        spots = ((p0 + 0.7, 0.55, 1.0), (p0 + 2.4, 0.6, 1.1), (p0 + 4.2, 0.5, 0.9))
        if key == PALE:
            spots = ((p0 + 0.7, 0.55, 1.0), (p0 + 2.4, 0.6, 1.1), (p0 + 4.0, 0.5, 0.9))
        bushes(f, ground, [(e, edge - 0.75, r, h) for e, r, h in spots])


def middle_sides(f, z, cuts, sizes, ground):
    """The long walls of the middle house: single windows; in the south the open wooden
    balcony with its stair, in the north a small gable of red shingles, both near the back."""
    e0, e1, n0, n1 = TWO[SAGE][1]
    long, eave = n1 - n0, cuts[-1]
    w = wall(f, (e1, n0), (e1, n1), TAUPE)
    rows(w, cuts, [[(long * t, *q) for t in ts] for ts, q in
                   zip(((0.25, 0.6), (0.15, 0.45, 0.78)), sizes, strict=True)], panes=(1, 2))
    boards(w, cuts[0], eave - 0.05)
    a, b, peak, back = 13.0, 16.2, eave + 1.35, e1 - 2.4
    gable(f, (e1 + 0.02, a), (e1 + 0.02, b), eave - 0.1, peak, RED)
    mid, over = (a + b) / 2, 0.3
    for n, way in ((a - 0.2, -1), (b + 0.2, 1)):
        foot = eave - 0.25
        f.face([(e1 + over, n, foot), (e1 + over, mid, peak + 0.06), (back, mid, peak + 0.06),
                (e1 - 0.1, n, foot)], ROOF, (0, way, 1))  # fmt: skip
        f.face([(e1 + over, n, foot - 0.18), (e1 + over, mid, peak - 0.12),
                (e1 + over, mid, peak + 0.06), (e1 + over, n, foot)], WHITE, (1, 0, 0))  # fmt: skip
    w = wall(f, (e0, n1), (e0, n0), TAUPE)  # from the back to the street
    rows(w, cuts, [[(long * t, *q) for t in ts] for ts, q in
                   zip(((0.35, 0.6, 0.85), (0.45, 0.65, 0.86)), sizes, strict=True)], panes=(1, 2))
    boards(w, cuts[0], eave - 0.05)
    n2, n3, out, deck = 14.6, 18.2, e0 - 1.5, z(4.1)
    s = n1 - (n2 + n3) / 2
    w.slab(s - 0.55, s + 0.55, deck, deck + 2.15, 0.05, "case")
    w.slab(s - 0.45, s + 0.45, deck, deck + 2.05, 0.07, "door")
    f.solid(out, e0, n2, n3, deck - 0.2, deck, BROWN, True)
    for n in (n2 + 0.06, n3 - 0.06):
        f.solid(out, out + 0.12, n - 0.06, n + 0.06, ground(*f.at(out, n)) - 0.2, deck + 1.0, BROWN)
    line = out + 0.06
    balustrade(f, (line, n3), (line, n2), deck, deck, BROWN, BROWN, 0.14, 0.95)
    balustrade(f, (e0, n3 - 0.06), (line, n3 - 0.06), deck, deck, BROWN, BROWN, 0.14, 0.95)
    foot, count = ground(*f.at(line, n2 - 4.0)) + 0.05, 15  # the stair runs down to the street
    for k in range(1, count):
        n, h = n2 - 4.0 * k / count, deck + (foot - deck) * k / count
        f.solid(out, e0 - 0.45, n, n + 0.3, h - 0.06, h, BROWN, True)
    for e in (line, e0 - 0.45):
        balustrade(f, (e, n2), (e, n2 - 4.0), deck, foot, BROWN, BROWN, 0.2, 0.9)


def shopfront(f, z, ground):
    """The middle house: the pale sign over the windows, the awning over the door, the fence."""
    p0, p1, edge, _ = TWO[SAGE][2]
    w = wall(f, (p0, edge), (p1, edge), BRICK)
    w.slab(0.35, 5.5, z(3.12), z(3.6), 0.08, "sign")
    letters.fill(w, 0.35, 5.5, z(3.12), z(3.6), "ink", 0.095)
    a, b, top, low, out = 5.62, 6.98, z(3.55), z(3.0), 0.95
    at, put = w.at, lambda *q: [w.m.poly(list(r), w.mats["cloth"]) for r in (q, q[::-1])]
    put(at(a, low, out), at(b, low, out), at(b, top, 0.02), at(a, top, 0.02))
    put(at(a, low - 0.2, out), at(b, low - 0.2, out), at(b, low, out), at(a, low, out))
    for s in (a, b):
        put(at(s, low, 0.02), at(s, low, out), at(s, top, 0.02))
    line = -7.35
    for a, b in ((-0.9, 5.0), (6.8, 7.8)):
        pickets(f, (a, line), (b, line), ground)
    for e in (-0.9, 7.8):
        pickets(f, (e, line), (e, edge - 0.1), ground)


def pickets(f, a, b, ground, high=1.0):
    """A white picket fence from a to b."""
    long = math.dist(a, b)
    u = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
    along = tuple(q - p for p, q in zip(f.at(0, 0)[:2], f.at(*u)[:2], strict=True))
    spot = lambda s: f.at(a[0] + u[0] * s, a[1] + u[1] * s)[:2]  # noqa: E731
    n, posts = round(long / 0.16), max(1, round(long / 2.2))
    for k in range(posts):
        c = spot(long * (k + 0.5) / posts)
        for h in (0.2, 0.7):
            f.m.box(c, along, (long / posts / 2, 0.02), ground(*c) + h, ground(*c) + h + 0.07,
                    WHITE, bottom=True)  # fmt: skip
    for k in range(posts + 1):
        c = spot(long * k / posts)
        f.m.box(c, along, (0.05, 0.05), ground(*c) - 0.2, ground(*c) + high + 0.08, WHITE)
    for k in range(1, n):
        c = spot(long * k / n)
        f.m.box(c, along, (0.04, 0.012), ground(*c) + 0.06, ground(*c) + high - 0.04, WHITE)


def porch(f, z, mats, key, n0):
    """The closed porch: a row of windows over boards; the north house's has a second floor."""
    p0, p1, edge, top = TWO[key][2]
    way_in = 6.3 if key == SAGE else 5.6
    w = wall(f, (p0, edge), (p1, edge), mats)
    free = (0.35, way_in - 0.75)
    n = round((free[1] - free[0]) / 0.95)
    pane = (free[1] - free[0]) / n
    holes = [(free[0] + pane * k + 0.09, free[0] + pane * (k + 1) - 0.09, z(1.45), z(3.0))
             for k in range(n)]  # fmt: skip
    if key == SAGE:  # one wide window between two narrow ones
        holes = [(a, b, z(1.45), z(3.0)) for a, b in ((1.4, 1.95), (2.1, 3.9), (4.05, 4.6))]
    first = z(3.4)
    pierced(w, z(-0.4), first, [*holes, (way_in - 0.48, way_in + 0.48, z(0.75), z(2.85))])
    for h in holes:
        cased(w, h, (1, 2) if key == SAGE else (2, 3), wide=0.07)
    if key == SAGE:
        shutters(w, (1.4, 4.6, z(1.45), z(3.0)), 0.4, 0.1)
    door(w, way_in, z(0.75))
    if top > 5:
        balcony(f, z, (p0, p1, edge, n0), top)
        entrance(f, z, p0 + way_in, edge)
    boards(w, z(-0.4), first - 0.05 if top > 5 else z(top) - 0.05)
    for a, b in (((p1, edge), (p1, n0)), ((p0, n0), (p0, edge))):
        s = wall(f, a, b, mats)
        cut = [(0.45, s.len - 0.35, z(1.45), z(3.0))]
        pierced(s, z(-0.4), first, cut)
        cased(s, cut[0], (2, 2) if key == SAGE else (3, 3), wide=0.07)
        boards(s, z(-0.4), first - 0.05 if top > 5 else z(top) - 0.05)
    out, rise = 0.25, 0.55
    f.solid(p0 - out, p1 + out, edge - out, n0, z(top) - 0.12, z(top) + 0.06, WHITE, True)
    a, b, n, foot, head = p0 - out, p1 + out, edge - out, z(top) + 0.07, z(top) + rise
    f.face([(a, n, foot), (b, n, foot), (b - 0.9, n0, head), (a + 0.9, n0, head)], ROOF, (0, -1, 2))
    f.face([(b, n, foot), (b, n0, foot), (b - 0.9, n0, head)], ROOF, (1, 0, 2))
    f.face([(a, n0, foot), (a, n, foot), (a + 0.9, n0, head)], ROOF, (-1, 0, 2))


def balcony(f, z, box, top):
    """The open upper floor of the north house's porch: floor, posts under the roof, white rail."""
    a, b, n0, n1 = box
    f.solid(a - 0.1, b + 0.1, n0 - 0.1, n1, z(3.4), z(3.65), WHITE, True)
    for k in range(4):
        e = a + 0.07 + (b - a - 0.14) * k / 3
        f.solid(e - 0.07, e + 0.07, n0, n0 + 0.14, z(3.65), z(top) - 0.12, WHITE)
    count, side = round((b - a) / 0.15), round((n1 - n0) / 0.15)
    for low, high in ((3.75, 3.82), (4.5, 4.58)):
        f.solid(a, b, n0 + 0.04, n0 + 0.1, z(low), z(high), WHITE, True)
        for e in (a + 0.04, b - 0.1):
            f.solid(e, e + 0.06, n0, n1, z(low), z(high), WHITE, True)
    for k in range(1, count):
        e = a + (b - a) * k / count
        f.solid(e - 0.018, e + 0.018, n0 + 0.05, n0 + 0.09, z(3.82), z(4.5), WHITE)
    for k in range(1, side):
        n = n0 + (n1 - n0) * k / side
        for e in (a + 0.05, b - 0.09):
            f.solid(e, e + 0.04, n - 0.018, n + 0.018, z(3.82), z(4.5), WHITE)


def entrance(f, z, mid, edge, half=0.85, deep=1.0):
    """The small gabled hood on two posts over the north house's door."""
    n = edge - deep
    for e in (mid - half, mid + half):
        f.solid(e - 0.06, e + 0.06, n + 0.04, n + 0.16, z(-0.6), z(2.98), WHITE)
    gable(f, (mid - half, n), (mid + half, n), z(2.98), z(3.5), CREAM)
    gabled(f, (mid - half, mid + half, n, edge), 0.12, z(2.98), z(3.52), ROOF, WHITE, "n", 0.1)


def build(m, p):
    oriel_house(m, p.z)
    gabled_house(m, p.z, SAGE, TAUPE)
    gabled_house(m, p.z, PALE, CREAM)
