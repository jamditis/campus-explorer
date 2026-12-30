"""The Civic Center, 84 Broad Street: Georgian Revival of about 1920, eleven bays of warm red brick
with pale stone, two rows of white windows, and a middle that stands forward: a glass door between
two tall windows, one long balcony before the three windows over them, and a stone gable.

Outline, parapet and the gable's height are from the 2023 scan, the walk from the 2020 aerial. The
front, the stair, the flagpole and the garden are after what was seen from the street in October
2026. UNVERIFIED: the letters in the stone band, the sides, the back and where the plants stand.
"""

import math

import garden
import letters
import towngreen
import windows
from greenkit import FLAT, GLASS, IRON
from houseparts import pierced, rod, wall
from looks import material
from quad import Frame
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapes import cdt

ID = "1126027208"
BRICK = material("brick", "#c46a48")
STONE = ("stone", "stone_cfc8b8", "#cfc8b8")
CREAM = ("stone", "stone_ddd2b8", "#ddd2b8")
GROOVE = ("stone", "stone_8f8771", "#8f8771")
CONCRETE = ("concrete", "stone_c2beb4", "#c2beb4")
LIME = ("", "trim_8f9a3e", "#8f9a3e")
WHITE = ("wood", "trim_f0eee6", "#f0eee6")
DOOR = ("wood", "door_2f3b36", "#2f3b36")
MATS = {"wall": BRICK, "case": STONE, "stone": STONE, "sash": WHITE, "glass": GLASS, "door": DOOR,
        "cream": CREAM, "groove": GROOVE, "iron": IRON}
LOW, WIDE, DEEP = 41.21, 27.4, 15.2
A, B, OUT = 9.95, 17.6, 1.2  # the middle: from, to, how far forward
MID = (A + B) / 2
FLOOR, CORNICE, TOP = 1.15, 7.55, 8.8
SIDE = [1.35, 3.75, 6.15, 8.55]
SIDE += [WIDE - s for s in SIDE[::-1]]
ROWS = ((2.05, 3.7), (5.15, 6.65))
BASE, BAND, PEAK = 0.75, 6.95, 9.95  # the stone foot; the band with letters; the gable
TREAD = 0.3


def z(h):
    return LOW + h


def frame(m=None):
    return Frame(m, (-12.18, -43.89), 84.4)


def footprint():
    f = frame()
    rects = [(0, WIDE, 0, DEEP), (A, B, -OUT, 0.1), (MID - 1.99, MID + 1.99, -6.3, -OUT + 0.1)]
    rects.append((WIDE - 0.1, WIDE + 1.3, 7.0, 8.6))
    return unary_union([f.ring([(a, c), (b, c), (b, d), (a, d)]) for a, b, c, d in rects]).buffer(0)


def plaza():
    f, mid = frame(), (A + B) / 2
    return f.ring([(mid - 1.6, -13.2), (mid + 1.6, -13.2), (mid + 1.6, -6.2), (mid - 1.6, -6.2)])


def face(f, a, b, mids, half=0.5):
    """A wall of two rows of windows on its stone foot, with band, cornice and parapet."""
    w = wall(f, a, b, MATS)
    cuts = (z(-0.4), z(4.6), z(TOP - 0.15))
    for (foot, head), (z0, z1) in zip(ROWS, zip(cuts, cuts[1:], strict=False), strict=True):
        holes = [(s - half, s + half, z(foot), z(head)) for s in mids]
        pierced(w, z0, z1, holes)
        for s in mids:
            sash(w, (s - half, s + half, z(foot), z(head)))
    trims(w)
    return w


def trims(w):
    feet(w)
    w.slab(0, w.len, z(CORNICE - 0.3), z(CORNICE), 0.06, "stone")
    w.slab(-0.0, w.len, z(CORNICE), z(CORNICE + 0.14), 0.2, "stone")
    w.slab(-0.0, w.len, z(CORNICE + 0.14), z(CORNICE + 0.26), 0.34, "stone")
    w.slab(0, w.len, z(TOP - 0.15), z(TOP), 0.1, "stone", back=-0.42)


def sash(w, hole, panes=(3, 4), depth=0.12):
    """A white sash window in the brick over a thin pale sill."""
    s0, s1, foot, head = hole
    windows.reveal(w, *hole, depth, "wall")
    w.flat(*hole, "glass", -depth)
    windows.frame(w, *hole, 0.03 - depth, 0.06, *panes, "sash", 0.032)
    half = (foot + head) / 2
    w.flat(s0, s1, half - 0.03, half + 0.03, "sash", 0.035 - depth)
    w.slab(s0 - 0.06, s1 + 0.06, foot - 0.08, foot, 0.06, "stone")


def middle(f):
    """The part that stands forward: a glass door between two tall windows, three windows over one
    long balcony, a stone band with letters and a stone gable with teeth."""
    w = wall(f, (A, -OUT), (B, -OUT), MATS)
    mid = w.len / 2
    door = (mid - 0.95, mid + 0.95, z(FLOOR), z(3.95))
    tall = [(mid + s - 0.62, mid + s + 0.62, z(2.0), z(3.95)) for s in (-2.45, 2.45)]
    over = [(mid - 2.95, mid - 1.95, z(5.0), z(6.65)), (mid - 1.15, mid + 1.15, z(5.0), z(6.65)),
            (mid + 1.95, mid + 2.95, z(5.0), z(6.65))]  # fmt: skip
    pierced(w, z(-0.4), z(4.5), [tall[0], door, tall[1]])
    pierced(w, z(4.5), z(BAND), over)
    for h in tall:
        sash(w, h, (4, 6))
        w.slab(h[0], h[1], z(FLOOR + 0.1), z(1.86), 0.04, "stone")
        w.flat(h[0] + 0.1, h[1] - 0.1, z(FLOOR + 0.2), z(1.76), "groove", 0.045)
        w.flat(h[0] + 0.13, h[1] - 0.13, z(FLOOR + 0.23), z(1.73), "stone", 0.05)
    sash(w, over[0])
    sash(w, over[2])
    a, b, foot, head = over[1]  # three sashes side by side
    windows.reveal(w, *over[1], 0.12, "wall")
    w.flat(*over[1], "glass", -0.12)
    for c, d, n in ((a, a + 0.52, 2), (a + 0.6, b - 0.6, 3), (b - 0.52, b, 2)):
        windows.frame(w, c, d, foot, head, -0.09, 0.055, n, 4, "sash", 0.032)
        w.flat(c, d, (foot + head) / 2 - 0.03, (foot + head) / 2 + 0.03, "sash", -0.085)
    for c in (a + 0.52, b - 0.6):
        w.slab(c, c + 0.08, foot, head, -0.04, "sash", back=-0.12)
    entrance(w, door)
    balcony(w, mid)
    crown(w, mid)
    for a, b in (((A, 0), (A, -OUT)), ((B, -OUT), (B, 0))):
        r = wall(f, a, b, MATS)
        r.flat(0, r.len, z(-0.4), z(BAND), "wall")
        r.flat(0, r.len, z(BAND), z(TOP), "cream")
        feet(r)
        r.slab(0, r.len, z(CORNICE), z(CORNICE + 0.26), 0.3, "cream")


def entrance(w, hole):
    """A white double door of glass under a top light."""
    s0, s1, foot, head = hole
    windows.reveal(w, *hole, 0.16, "stone")
    w.flat(*hole, "glass", -0.16)
    bar, mid = foot + 2.12, (s0 + s1) / 2
    windows.frame(w, s0, s1, bar, head, -0.13, 0.07, 4, 1, "sash", 0.035)
    for a, b in ((s0, mid - 0.01), (mid + 0.01, s1)):
        windows.frame(w, a, b, foot, bar, -0.13, 0.1, 1, 1, "sash")
        w.flat(a, b, foot, foot + 0.24, "sash", -0.125)
    for s in (mid - 0.16, mid + 0.13):
        w.slab(s, s + 0.03, foot + 0.85, foot + 1.25, -0.07, "iron", back=-0.13, under=True)
    for a in (s0 - 0.13, s1):
        w.slab(a, a + 0.13, foot, head, 0.04, "stone")
    w.slab(s0 - 0.13, s1 + 0.13, head, head + 0.16, 0.06, "stone")


def balcony(w, mid):
    """One long thin slab before the three upper windows, with a black iron rail."""
    s0, s1, out, floor = mid - 3.35, mid + 3.35, 0.85, z(4.72)
    w.slab(s0, s1, floor - 0.16, floor, out, "stone", under=True)
    for s in (s0 + 0.35, mid - 1.2, mid + 1.1, s1 - 0.45):  # what carries it
        w.slab(s, s + 0.1, floor - 0.42, floor - 0.16, 0.4, "stone", under=True)
    for h in (0.08, 0.9):
        w.slab(s0 + 0.04, s1 - 0.04, floor + h, floor + h + 0.035, out - 0.04, "iron",
               back=out - 0.075, under=True)  # fmt: skip
        for s in (s0 + 0.04, s1 - 0.075):
            w.slab(s, s + 0.035, floor + h, floor + h + 0.035, out - 0.04, "iron", under=True)
    n = 52
    for k in range(n + 1):
        s, half = s0 + 0.058 + (s1 - s0 - 0.116) * k / n, 0.02 if k % 13 == 0 else 0.008
        w.slab(s - half, s + half, floor, floor + 0.92, out - 0.058 + half, "iron",
               back=out - 0.058 - half)  # fmt: skip
    for s in (s0 + 0.058, s1 - 0.058):
        for k in range(1, 7):
            o = (out - 0.06) * k / 7
            w.slab(s - 0.008, s + 0.008, floor, floor + 0.92, o + 0.008, "iron", back=o - 0.008)


def crown(w, mid):
    """The stone over the upper windows: a band with cut letters, a cornice and the gable, both
    with teeth, and a small window."""
    feet(w)
    w.slab(0, w.len, z(BAND), z(BAND + 0.08), 0.07, "cream", under=True)
    w.flat(0, w.len, z(BAND), z(CORNICE), "cream")
    with w.m.inferred():  # there are letters; nobody has read them
        letters.write(w, "BLOOMFIELD CIVIC CENTER", 0.27, mid, z(BAND + 0.2), "groove", 0.012)
    w.slab(-0.05, w.len + 0.05, z(CORNICE + 0.1), z(CORNICE + 0.26), 0.32, "cream", under=True)
    hole = (mid - 0.36, mid + 0.36, z(8.3), z(9.05))
    shape = Polygon([(0, z(CORNICE)), (w.len, z(CORNICE)), (w.len, z(TOP)), (mid, z(PEAK)),
                     (0, z(TOP))])  # fmt: skip
    for t in cdt(shape.difference(Polygon([hole[::2], hole[1:3], hole[1::2], (hole[0], hole[3])]))):
        w.m.poly([w.at(*q) for q in t], CREAM)
    windows.reveal(w, *hole, 0.12, "cream")
    w.flat(*hole, "glass", -0.12)
    windows.frame(w, *hole, -0.09, 0.055, 2, 2, "sash", 0.032)
    w.slab(hole[0] - 0.08, hole[1] + 0.08, hole[2] - 0.08, hole[2], 0.06, "cream")
    n = round(w.len / 0.3)
    for k in range(n):  # the teeth
        s = w.len * (k + 0.5) / n
        w.slab(s - 0.08, s + 0.08, z(CORNICE - 0.04), z(CORNICE + 0.1), 0.18, "cream", under=True)
        up = z(PEAK) - (z(PEAK) - z(TOP)) * abs(s - mid) / mid - 0.24
        w.slab(s - 0.08, s + 0.08, up - 0.17, up + 0.04, 0.14, "cream", under=True)
    for a, b in (((-0.15, z(TOP - 0.03)), (mid, z(PEAK))),
                 ((mid, z(PEAK)), (w.len + 0.15, z(TOP - 0.03)))):  # fmt: skip
        low = [(a[0], a[1] - 0.22), (b[0], b[1] - 0.22), b, a]
        w.m.poly([w.at(*q, 0.3) for q in low], CREAM)
        for c, d in ((low[1], low[0]), (a, b)):  # its foot and its top
            w.m.poly([w.at(*c, 0.3), w.at(*d, 0.3), w.at(*d, 0.0), w.at(*c, 0.0)], CREAM)


def feet(w):
    w.slab(0, w.len, z(-0.4), z(BASE - 0.1), 0.06, "stone")
    w.slab(0, w.len, z(BASE - 0.1), z(BASE), 0.1, "stone")


def stair(f, ground):
    """Two flights with a landing between them, side walls of concrete and four black rails."""
    mid, half, deck = (A + B) / 2, 1.75, OUT + 1.3
    f.solid(mid - half, mid + half, -deck, -OUT + 0.02, z(-0.4), z(FLOOR), CONCRETE)
    foot0 = -deck - 4 * TREAD - 1.3 - 4 * TREAD
    low = ground(*f.at(mid, foot0))
    rise = (z(FLOOR) - low) / 8
    n, high = -deck, z(FLOOR)
    for k in range(1, 8):
        high = z(FLOOR) - k * rise
        long = 1.3 if k == 4 else TREAD
        f.solid(mid - half, mid + half, n - long, n + 0.01, low - 0.4, high, CONCRETE)
        n -= long
    land = -deck - 3 * TREAD  # where the landing begins
    for e in (mid - half - 0.24, mid + half):  # the side walls step down with the flights
        for n0, n1, top in ((land - 0.1, -OUT, z(FLOOR) + 0.12), (land - 1.4, land - 0.1,
                            z(FLOOR) - 4 * rise + 0.5), (n - 0.15, land - 1.4,
                            z(FLOOR) - 4 * rise + 0.12)):  # fmt: skip
            f.solid(e, e + 0.24, n0, n1, low - 0.4, top, CONCRETE)
    line = [(-deck + 0.1, z(FLOOR)), (land, z(FLOOR) - 4 * rise), (land - 1.3, z(FLOOR) - 4 * rise),
            (n - 0.1, low)]  # fmt: skip
    for e in (mid - half + 0.1, mid - 0.55, mid + 0.55, mid + half - 0.1):
        for h in (0.45, 0.9):
            for (n0, z0), (n1, z1) in zip(line, line[1:], strict=False):
                rod(f, (e, n0, z0 + h), (e, n1, z1 + h), 0.02, IRON)
        for n0, z0 in line:
            f.solid(e - 0.022, e + 0.022, n0 - 0.022, n0 + 0.022, z0 - 0.15, z0 + 0.92, IRON)


def hut(f, ground):
    """The small hut with a white roof in the paved yard behind."""
    low = ground(*f.at(20.0, 22.0))
    f.solid(18.6, 21.4, 20.8, 23.2, low - 0.2, low + 2.3, STONE)
    f.solid(18.4, 21.6, 20.6, 23.4, low + 2.3, low + 2.45, WHITE, True)
    f.solid(19.6, 20.5, 20.76, 20.8, low, low + 2.0, DOOR)


def kerb(f, p):
    """At the kerb a black newspaper box and the blue sign of the county road, 509."""
    if p.props:
        p.props.put("newsbox", *f.at(9.6, -13.25), math.atan2(*f.N[::-1]), 0.4)
    e, n = 20.5, -13.3
    low = p.z(*f.at(e, n))
    f.solid(e - 0.025, e + 0.025, n - 0.025, n + 0.025, low - 0.2, low + 2.75, STONE)
    mats = {"blue": ("", "trim_27407c", "#27407c"), "yellow": ("", "trim_e2c33c", "#e2c33c")}
    for way in (1, -1):  # it looks up and down the street
        w = wall(f, (e + 0.03 * way, n - 0.3 * way), (e + 0.03 * way, n + 0.3 * way), mats)
        w.flat(0, w.len, low + 2.1, low + 2.7, "blue")
        letters.write(w, "509", 0.22, w.len / 2, low + 2.28, "yellow", 0.006)


def garden_(m, f, p):
    """Shrubs and a hedge that nearly hide the foot of the walls, a lawn bed with stones and flowers
    right of the walk, a red maple and a flagpole."""
    for e, n, r, h, mat in ((0.6, -1.3, 0.9, 1.5, LIME), (2.3, -1.5, 0.8, 1.2, garden.BODY),
                            (3.9, -1.2, 0.95, 1.7, LIME), (5.7, -1.4, 0.8, 1.3, garden.BODY),
                            (7.3, -1.3, 0.95, 1.6, LIME), (9.0, -1.9, 0.75, 1.2, LIME),
                            (10.7, -2.7, 0.65, 1.0, garden.BODY), (17.0, -2.7, 0.7, 1.1, LIME),
                            (18.6, -1.7, 0.95, 1.6, LIME), (20.5, -1.3, 0.8, 1.2, garden.BODY),
                            (22.2, -1.4, 0.95, 1.6, LIME), (24.0, -1.2, 0.8, 1.3, garden.BODY),
                            (25.9, -1.4, 0.95, 1.5, LIME)):  # fmt: skip
        q = f.at(e, n)
        garden.bush(m, q, p.z(*q) - 0.05, r, h, mat)
    for a, b in ((0.5, 10.2), (17.4, 26.8)):
        garden.hedge(m, f.at(a, -3.4), f.at(b, -3.4), p.z, 0.7, 0.75)
    c = (19.3, -8.6)
    ring = [f.at(c[0] + 2.7 * math.cos(math.tau * k / 24), c[1] + 1.5 * math.sin(math.tau * k / 24))
            for k in range(24)]  # fmt: skip
    garden.in_bloom(m, ring, p.z, 0.42)
    for k in range(9):
        t = math.tau * k / 9 + 0.3
        q = f.at(c[0] + 2.75 * math.cos(t), c[1] + 1.55 * math.sin(t))
        rock = ("concrete", "rock_9b978d", "#9b978d")
        towngreen.boulder(m, p, q, (0.6, 0.42, 0.3), t, rock, k + 1)
    red = p.d["kinds"].index("RedMaple")
    p.d["trees"].append([*(round(c, 1) for c in f.at(4.6, -5.2)), 6.4, 2.5, red])
    towngreen.flagpole(m, p, f.at(8.9, -5.6), 12.6, 0.85)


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
    stair(f, p.z)
    with m.inferred():
        garden_(m, f, p)
        hut(f, p.z)
        kerb(f, p)
