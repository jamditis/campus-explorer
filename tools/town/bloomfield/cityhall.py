"""The town hall of Bloomfield (1940) at Municipal Plaza as it stands in October 2026: columns
between two wings, the clock tower, the plaza before it; the bridge to the police headquarters
(policehq.py) and the low rooms behind it.

`s` runs along the front from its east end, `d` behind it. Heights are from the 2023 scan.
UNVERIFIED: the west side, which firs hide, the back, seen from the air only, and the ends of the
low rooms, which lie outside the scan.
"""

import math

import civic
import garden
import letters
from civic import FLAT, GLASS, IRON, SLATE, Site, coping, laid, plain, sash, stripes
from forms import turned
from looks import material
from openings import Face, arch, bar, pane, ring_of
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

ID = "1202455691"
BRICK = material("brick", "#bb7a60")
BAND = material("brick", "#a9654e")
LIME = ("", "trim_cfc3ac", "#cfc3ac")  # limestone with sixty years of weather on it
WORN = ("", "trim_8f887b", "#8f887b")  # its balusters and urns, dark with soot
CUT = ("", "trim_8a8172", "#8a8172")
STEP = ("concrete", "trim_b9ab94", "#b9ab94")
DOOR = ("wood", "door_7a4a2a", "#7a4a2a")
WHITE = civic.WHITE
PINK = ("concrete", "trim_b58c80", "#b58c80")
PAVED = civic.PAVED
ASPHALT = ("asphalt", "drive_worn", "#66656a")
CANNA = ("", "trim_4d2f30", "#4d2f30")
BLUE_SPRUCE = ("grass", "BF_shrub_blue", "#8a9dc4")
RED, BLOOM = ("", "trim_b3262b", "#b3262b"), ("", "trim_f1eee6", "#f1eee6")
MATS = {**civic.MATS, "wall": BRICK, "band": BAND, "trim": LIME, "white": LIME, "worn": WORN,
        "cut": CUT, "step": STEP, "wood": DOOR, "paint": WHITE}  # fmt: skip
SIDE, DEEP, FLOOR, TOP = 9.0, 22.8, 1.3, 11.0
MID = 19.6  # the axis: door, tower and walk
LOW = -3.0  # the foot of the walls at the back, where the ground lies two metres lower


def site_of(m):
    return Site(m, (172.24, -532.89), (135.9, -547.56), 36.97)


REAR = [(148.05, -567.17), (154.78, -583.73), (155.74, -583.33), (159.36, -592.24),
        (171.15, -587.48), (165.46, -573.86), (157.73, -576.98), (152.94, -565.2)]  # fmt: skip
HOUSE = [(165.46, -573.86), (171.15, -587.48), (177.15, -585.06), (171.58, -571.38)]
BRIDGE = (-7.86, -3.9, 9.6, 14.0)  # over the walk to the car park
STAIR = (-3.9, 0.0, 8.0, 16.0)
TOWER = (2.6, 8.4, DEEP, 29.7)  # the square brick stairs behind the east wing


def footprint():
    h = site_of(None)
    rings = [h.rect(0, h.len, 0, DEEP), h.rect(8.6, 30.6, -4.4, 0), h.rect(*STAIR), h.rect(*TOWER),
             REAR, HOUSE]  # fmt: skip
    return unary_union([Polygon(r).buffer(0) for r in rings]).buffer(0.02)


def face(site, a, b):
    return site.face(a, b, MATS)


def balusters(site, a, b, h, tall, step, sides=6):
    """Turned stone balusters like vases, close together, between a foot and a rail."""
    m, z = site.m, site.z(h)
    p, q = site.at(*a), site.at(*b)
    long = math.dist(p, q)
    u = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    m.box(mid, u, (long / 2, 0.13), z, z + 0.15, LIME)
    m.box(mid, u, (long / 2, 0.15), z + tall - 0.15, z + tall, LIME, True)
    n = round(long / step)
    low, high = z + 0.15, z + tall - 0.15
    for k in range(n):
        t = long * (k + 0.5) / n
        c = (p[0] + u[0] * t, p[1] + u[1] * t)
        turned(m, c, [(0.075, low), (0.11, low + (high - low) * 0.35), (0.05, low + (high - low)
                      * 0.8), (0.08, high)], WORN, sides)  # fmt: skip


def urn(site, s, d, h, k=1.0):
    r = [(0.2, 0.0), (0.2, 0.08), (0.08, 0.14), (0.12, 0.26), (0.24, 0.56), (0.23, 0.8),
         (0.13, 0.9), (0.17, 0.96), (0.06, 1.12), (0.0, 1.2)]  # fmt: skip
    turned(site.m, site.at(s, d), [(x * k, site.z(h) + y * k) for x, y in r], WORN, 8)


def spread(w, text, tall, s0, s1, z, mat, out, **font):
    """`text` with its letters far apart, so that it fills the wall from s0 to s1."""
    wide = [letters.word(c, tall, **font)[1] if c != " " else tall * 0.55 for c in text]
    gap = (s1 - s0 - sum(wide)) / (len(text) - 1)
    s = s0
    for c, one in zip(text, wide, strict=True):
        if c != " ":
            letters.write(w, c, tall, s + one / 2, z, mat, out, **font)
        s += one + gap


def column(site, s, d, r, h0, h1):
    """A smooth round column; its head is a bell in one ring of upright leaves."""
    m, z, c = site.m, site.z, site.at(s, d)
    m.box(c, site.u, (r + 0.08, r + 0.08), z(h0), z(h0 + 0.12), LIME)
    turned(m, c, [(r + 0.06, z(h0 + 0.12)), (r + 0.04, z(h0 + 0.24)), (r, z(h0 + 0.28)),
                  (r * 0.86, z(h1 - 0.85)), (r * 0.9, z(h1 - 0.8)), (r * 0.84, z(h1 - 0.76)),
                  (r * 0.9, z(h1 - 0.45)), (r * 1.18, z(h1 - 0.14))], LIME, 16)  # fmt: skip
    for k in range(10):
        leaf_(m, c, (r * 0.93, r * 1.24), 2 * math.pi * k / 10, z(h1 - 0.76), z(h1 - 0.16), 0.085)
    m.box(c, site.u, (r * 1.2, r * 1.2), z(h1 - 0.14), z(h1), LIME, True)


def leaf_(m, c, rs, a, z0, z1, half):
    """One tall leaf of a column's head, a little away from the bell, its tip bent out."""
    u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    knee = z0 + (z1 - z0) * 0.72
    rows = [(rs[0], z0, half), (rs[0] + 0.03, knee, half), (rs[1] + 0.04, z1, half * 0.35)]
    pts = [[(c[0] + u[0] * r + v[0] * w * k, c[1] + u[1] * r + v[1] * w * k, h) for k in (-1, 1)]
           for r, h, w in rows]  # fmt: skip
    for (a0, b0), (a1, b1) in zip(pts, pts[1:], strict=False):
        m.poly([a0, b0, b1, a1], LIME)
        m.poly([a1, b1, b0, a0], WORN)


def wings(site):
    z, f = site.z, site.len
    for s0, s1 in ((0.0, SIDE), (f - SIDE, f)):
        w = face(site, (s0, 0), (s1, 0))
        holes = []
        for s in (2.75, 6.35) if s0 == 0 else (SIDE - 6.35, SIDE - 2.75):
            holes.append(sash(w, s, 0.62, z(6.3), z(8.45), (4, 4), "bronze"))
            holes.append(sash(w, s, 0.62, z(1.55), z(3.7), (4, 4), "bronze"))
            ring = ring_of(s, z(4.1), 0.85, 1.05).intersection(box(-9, z(4.1), 99, z(99)))
            w.raised(ring, "band", 0.03)
            for k in (-1.0, 0.0, 1.0):
                h = 4.02 if k else 5.05
                w.slab(s + k * 0.98 - 0.1, s + k * 0.98 + 0.1, z(h), z(h + 0.24), 0.05, "trim")
            for k in range(9):  # the little railing under the window
                q = s - 0.6 + 0.15 * k
                w.slab(q - 0.025, q + 0.025, z(0.55), z(1.35), 0.12, "trim", back=0.07)
            w.slab(s - 0.68, s + 0.68, z(1.35), z(1.43), 0.14, "trim")
        plain(w, z(-0.8), z(TOP), holes)
        stripes(w, z(0.5), z(9.2))
        w.slab(0, SIDE, z(0.2), z(0.45), 0.07, "trim")
        w.slab(-0.05, SIDE + 0.05, z(9.3), z(9.55), 0.12, "trim")
        w.slab(-0.2, SIDE + 0.2, z(9.75), z(10.05), 0.3, "trim")
    for a, b in (((SIDE, 0), (SIDE, 3.2)), ((f - SIDE, 3.2), (f - SIDE, 0))):
        face(site, a, b).flat(0, 3.2, z(-0.8), z(TOP), "wall")


def middle_bay(w, s, z):
    """The door in its stone case with half-columns and garlands; over it a French window on an
    iron balcony."""
    door = pane(s, 0.92, z(FLOOR), z(4.05))
    w.sheet(Polygon(door), "wood", -0.2)
    for k in (-1, 1):
        q = s + k * 0.47
        w.slab(q - 0.4, q + 0.4, z(FLOOR + 0.05), z(3.45), -0.12, "wood", -0.2)
        w.flat(s + k * 0.47 - 0.24, s + k * 0.47 + 0.24, z(2.55), z(3.15), "glass", -0.11)
        w.flat(s + k * 0.47 - 0.24, s + k * 0.47 + 0.24, z(1.6), z(2.3), "band", -0.115)
        w.slab(s + k * 0.1 - 0.02, s + k * 0.1 + 0.02, z(2.3), z(2.6), -0.06, "bronze", -0.12)
        w.slab(s + k * 1.15 - 0.2, s + k * 1.15 + 0.2, z(FLOOR), z(4.2), 0.06, "trim")
        turned(w.m, w.at(s + k * 1.15, 0, 0.08)[:2], [(0.17, z(FLOOR)), (0.14, z(1.55)),
               (0.13, z(3.85)), (0.19, z(4.1)), (0.19, z(4.2))], LIME, 10)  # fmt: skip
    w.slab(s - 1.42, s + 1.42, z(4.2), z(4.75), 0.2, "trim")
    for k in (-1, 0, 1):  # garlands
        turns = (-1, -0.5, 0, 0.5, 1)
        sag = [(s + k * 0.82 + 0.34 * t, z(4.62 - 0.22 * (1 - t * t))) for t in turns]
        w.raised(LineString(sag).buffer(0.05, cap_style="flat"), "worn", 0.25, 0.2)
    w.slab(s - 1.55, s + 1.55, z(4.75), z(4.95), 0.42, "trim")
    w.slab(s - 1.62, s + 1.62, z(4.95), z(5.1), 0.6, "trim")
    d = 0.55  # the balcony
    for h in (5.18, 5.95):
        w.slab(s - 1.5, s + 1.5, z(h), z(h + 0.05), d, "black", d - 0.04)
    for k in range(21):
        q = s - 1.48 + 2.96 * k / 20
        w.slab(q - 0.012, q + 0.012, z(5.18), z(5.98), d - 0.01, "black", d - 0.03)
    for e in (-1.48, 1.48):
        for h in (5.2, 5.97):
            bar(w.m, w.at(s + e, z(h), 0.0), w.at(s + e, z(h), d), 0.025, IRON)
    high = pane(s, 0.7, z(5.15), z(8.0))
    lines = [[(s + q, z(5.15)), (s + q, z(7.4))] for q in (-0.35, 0.0, 0.35)]
    lines += [[(s - 1, z(h)), (s + 1, z(h))] for h in (5.75, 6.3, 6.85, 7.4)]
    w.bars(high, lines, 0.05, "bronze", 0.18, 0.08)
    turned(w.m, w.at(s + 1.75, 0, 0.2)[:2], [(0.0, z(2.75)), (0.09, z(2.85)), (0.13, z(3.2)),
           (0.05, z(3.36)), (0.0, z(3.4))], IRON, 6)  # fmt: skip
    return [door, high]


def portico(site):
    m, z, f = site.m, site.z, site.len
    a, b = SIDE, f - SIDE
    w = face(site, (a, 3.2), (b, 3.2))  # the wall behind the columns
    one = w.len / 5
    holes = middle_bay(w, w.len / 2, z)
    for k in (0, 1, 3, 4):
        s = one * (k + 0.5)
        holes.append(sash(w, s, 0.6, z(6.0), z(8.0), (4, 4), "bronze", key=False))
        holes.append(sash(w, s, 0.6, z(2.0), z(4.2), (4, 4), "bronze"))
    plain(w, z(-0.8), z(10.0), holes)
    site.block(a - 0.4, b + 0.4, -1.0, 3.2, -0.8, FLOOR, STEP)
    lo, hi = a + 0.95, b - 0.95
    for k in range(3):  # four steps, a landing, four steps
        site.block(lo, hi, -1.0 - 0.32 * (k + 1), -1.0 - 0.32 * k + 0.02, -0.8,
                   FLOOR - 0.1625 * (k + 1), STEP)  # fmt: skip
    site.block(lo, hi, -3.1, -1.94, -0.8, FLOOR - 0.65, STEP)
    for k in range(3):
        site.block(lo, hi, -3.1 - 0.32 * (k + 1), -3.1 - 0.32 * k + 0.02, -0.8,
                   FLOOR - 0.65 - 0.1625 * (k + 1), STEP)  # fmt: skip
    for s0, s1 in ((a - 0.4, a + 0.95), (b - 0.95, b + 0.4)):  # brick walls with stone caps
        for d0, d1, h in ((-2.5, -0.98, 1.35), (-4.35, -2.5, 0.85)):
            site.block(s0, s1, d0, d1, -0.8, h, BRICK)
            site.block(s0 - 0.07, s1 + 0.07, d0 - 0.07, d1, h, h + 0.22,
                       LIME, True)  # fmt: skip
        q = site.at((s0 + s1) / 2, -3.45)
        lantern(m, q, z(1.07))
    for s in (MID - 0.55, MID + 0.55):  # the double rails in the middle
        way = [(-0.9, FLOOR), (-1.95, FLOOR - 0.65), (-3.1, FLOOR - 0.65), (-4.15, 0.0)]
        for h in (0.62, 0.92):
            for (d0, h0), (d1, h1) in zip(way, way[1:], strict=False):
                bar(m, (*site.at(s, d0), z(h0 + h)), (*site.at(s, d1), z(h1 + h)), 0.024, IRON)
        for d, h in way:
            m.box(site.at(s, d), site.u, (0.024, 0.024), z(h - 0.05), z(h + 0.93), IRON)
    at = [a + 0.32 + (b - a - 0.64) * k / 5 for k in range(6)]
    for k, s in enumerate(at):
        if k in (0, 5):  # square piers with the same leaves
            site.block(s - 0.3, s + 0.3, -0.1, 0.45, FLOOR, 8.6, LIME)
            site.block(s - 0.36, s + 0.36, -0.16, 0.5, 8.46, 8.6, LIME, True)
            w = face(site, (s - 0.3, -0.1), (s + 0.3, -0.1))
            for q in (0.1, 0.3, 0.5):
                shape = [(q - 0.08, z(7.85)), (q + 0.08, z(7.85)), (q + 0.08, z(8.3)), (q, z(8.44)),
                         (q - 0.08, z(8.3))]  # fmt: skip
                w.raised(Polygon(shape), "trim", 0.05)
        else:
            column(site, s, 0.15, 0.36, FLOOR, 8.6)
    for k in (0, 1, 3, 4):  # iron rails beside the middle bay, between small brick piers
        p, q = at[k] + 0.42, at[k + 1] - 0.42
        for s in (p + 0.16, q - 0.16):
            site.block(s - 0.16, s + 0.16, 0.0, 0.32, FLOOR, FLOOR + 0.95, BRICK)
            site.block(s - 0.2, s + 0.2, -0.04, 0.36, FLOOR + 0.95, FLOOR + 1.05, LIME, True)
        for h in (0.15, 0.88):
            bar(m, (*site.at(p + 0.3, 0.16), z(FLOOR + h)), (*site.at(q - 0.3, 0.16), z(FLOOR + h)),
                0.02, IRON)  # fmt: skip
        n = round((q - p - 0.6) / 0.16)
        for i in range(1, n):
            c = site.at(p + 0.3 + (q - p - 0.6) * i / n, 0.16)
            m.box(c, site.u, (0.01, 0.01), z(FLOOR + 0.15), z(FLOOR + 0.88), IRON, top=False)
    site.block(a - 0.05, b + 0.05, -0.25, 3.2, 8.6, 9.3, LIME, True)
    w = face(site, (a - 0.05, -0.25), (b + 0.05, -0.25))
    w.slab(0, w.len, z(8.84), z(8.88), 0.03, "trim")
    c = MID - a + 0.05
    spread(w, "BLOOMFIELD MVNICIPAL BVILDING", 0.27, c - one * 1.42, c + one * 1.42, z(8.95), "cut",
           0.012)  # fmt: skip
    n = 84
    for k in range(n):  # dentils
        q = w.len * (k + 0.5) / n
        w.slab(q - 0.065, q + 0.065, z(9.2), z(9.32), 0.1, "trim")
    site.block(a - 0.05, b + 0.05, -0.55, 3.2, 9.32, 9.6, LIME, True)
    for k, s in enumerate(at):
        site.block(s - 0.26, s + 0.26, -0.36, 0.16, 9.6, 10.75, LIME)
        urn(site, s, -0.1, 10.75, 1.1)
        if k:
            balusters(site, (at[k - 1] + 0.26, -0.1), (s - 0.26, -0.1), 9.6, 1.0, 0.34)


def lantern(m, c, foot):
    """A big black lantern on a short fluted post."""
    turned(m, c, [(0.2, foot), (0.17, foot + 0.12), (0.09, foot + 0.2), (0.075, foot + 1.0),
                  (0.14, foot + 1.12), (0.0, foot + 1.13)], IRON, 8)  # fmt: skip
    turned(m, c, [(0.17, foot + 1.12), (0.25, foot + 1.75), (0.0, foot + 1.76)],
           ("glass", "lamp_globe", "#f3eedf"), 6)  # fmt: skip
    turned(m, c, [(0.3, foot + 1.75), (0.13, foot + 1.98), (0.05, foot + 2.12), (0.0, foot + 2.2)],
           IRON, 6)  # fmt: skip


def gable(line, foot):
    """The outline of a wall in (d, height) from its foot up to `line`."""
    return Polygon([(line[0][0], foot), (line[-1][0], foot), *line[::-1]])


CROSS = [(2.4, 11.0), (3.8, 11.0), (9.7, 14.3), (9.9, 15.95), (13.9, 15.95), (14.1, 14.4),
         (17.8, 12.35), (DEEP, 12.35)]  # fmt: skip
END = [(0, TOP), (7.8, TOP), (9.9, 12.2), (10.0, 13.85), (13.95, 13.85), (14.05, 12.4),
       (16.3, TOP), (DEEP, TOP)]  # fmt: skip


def standing(site, s, line, foot, thick=0.42):
    """A brick wall across the roof at s with both faces, its stone capping and its ends."""
    z = site.z
    for s_, way in ((s - thick / 2, -1), (s + thick / 2, 1)):
        a, b = (0, DEEP), (DEEP, 0)
        w = face(site, (s_, a[1]), (s_, a[0])) if way < 0 else face(site, (s_, b[1]), (s_, b[0]))
        flip = (lambda d: DEEP - d) if way < 0 else (lambda d: d)
        g = gable([(d, z(h)) for d, h in line], z(foot))
        w.sheet(Polygon([(flip(d), h) for d, h in g.exterior.coords[:-1]]), "wall")
        cap = LineString([(flip(d), z(h) - 0.08) for d, h in line]).buffer(0.08, cap_style="flat",
                                                                    join_style="mitre")
        w.raised(cap, "trim", 0.07)
    for a, d in ((s + thick / 2, DEEP), (s - thick / 2, line[0][0])):  # its two ends
        b = 2 * s - a
        w = face(site, (a, d), (b, d))
        w.flat(0, thick, z(foot), z(line[-1][1] if d == DEEP else line[0][1]), "wall")
    for (d0, h0), (d1, h1) in zip(line, line[1:], strict=False):
        r = [(s - thick / 2 - 0.07, d0, h0), (s + thick / 2 + 0.07, d0, h0),
             (s + thick / 2 + 0.07, d1, h1), (s - thick / 2 - 0.07, d1, h1)]  # fmt: skip
        site.m.poly([(*site.at(e, d), z(h)) for e, d, h in r], LIME)


def roofs(site):
    m, z, f = site.m, site.z, site.len
    slopes = ((SIDE, f - SIDE, (2.5, 10.0), (11.9, 14.85), (17.4, 12.0)),
              (0.3, SIDE, (7.4, 10.6), (12.1, 12.95), (16.7, 10.6)),
              (f - SIDE, f - 0.3, (7.4, 10.6), (12.1, 12.95), (16.7, 10.6)))  # fmt: skip
    for s0, s1, *line in slopes:
        for (d0, h0), (d1, h1) in zip(line, line[1:], strict=False):
            q = [(*site.at(s0, d0), z(h0)), (*site.at(s1, d0), z(h0)), (*site.at(s1, d1), z(h1)),
                 (*site.at(s0, d1), z(h1))]  # fmt: skip
            m.poly(q, SLATE)
    tan = ("roof", "roof_9a9484", "#9a9484")
    site.lid(SIDE, f - SIDE, 0.0, 2.6, 9.95, tan)
    site.lid(SIDE, f - SIDE, 17.3, DEEP - 0.3, 12.0, tan)
    for s0, s1 in ((0.3, SIDE), (f - SIDE, f - 0.3)):
        site.lid(s0, s1, 0.3, DEEP - 0.3, 10.6, tan)
    for s in (SIDE, f - SIDE):
        standing(site, s, CROSS, 9.5)
    for a, b in ((0, SIDE), (f - SIDE, f)):
        for d0, d1 in ((0, 0.35), (DEEP - 0.35, DEEP)):
            site.block(a, b, d0, d1, 10.4, TOP, BRICK)
            r = (a - 0.05, b + 0.05, d0 - 0.05, d1 + 0.05)
            site.block(*r, TOP - 0.02, TOP + 0.08, LIME, True)
    site.block(SIDE, f - SIDE, DEEP - 0.35, DEEP, 11.9, 12.32, BRICK)
    site.block(SIDE, f - SIDE, DEEP - 0.4, DEEP + 0.05, 12.3, 12.4, LIME, True)
    with m.inferred():  # the round fan on the east wing
        c = site.at(3.0, 21.0)
        m.box(c, site.u, (1.3, 1.3), z(10.6), z(12.7), ("metal", "trim_a9aaa6", "#a9aaa6"))
        turned(m, c, [(1.1, z(12.7)), (1.05, z(13.35)), (0.0, z(13.36))], IRON, 14)


def body(site):
    z, f, m = site.z, site.len, site.m
    with m.inferred():
        for a, b in (((0, DEEP), (0, 0)), ((f, 0), (f, DEEP))):
            w = face(site, a, b)
            on = (lambda d: DEEP - d) if a[1] else (lambda d: d)
            holes = [sash(w, on(d), 0.62, z(h), z(h + 2.15), (4, 4), "bronze")
                     for d in (2.0, 4.6, DEEP - 4.4, DEEP - 1.8) for h in (1.55, 6.3)]  # fmt: skip
            c = on(12.0)
            light = arch(c, 0.62, z(8.3), z(10.6))
            w.bars(light, [[(c, z(8)), (c, z(11))], [(c - 1, z(9.0)), (c + 1, z(9.0))],
                           [(c - 1, z(9.7)), (c + 1, z(9.7))]], 0.05, "bronze", 0.18)  # fmt: skip
            w.surround(light, 0.14, 0.05, "trim")
            g = gable([(d, z(h)) for d, h in END], z(LOW))
            outline = [(on(d), h) for d, h in g.exterior.coords[:-1]]
            w.skin(outline, [*holes, light], depth=0.18)
            cap = LineString([(on(d), z(h) - 0.1) for d, h in END[1:-1]])
            w.raised(cap.buffer(0.1, cap_style="flat", join_style="mitre"), "trim", 0.08)
            for s0, s1 in ((on(0), on(7.6)), (on(16.6), on(DEEP))):
                w.slab(min(s0, s1), max(s0, s1), z(9.3), z(9.55), 0.12, "trim")
                w.slab(min(s0, s1), max(s0, s1), z(9.75), z(10.05), 0.3, "trim")
            stripes(w, z(0.5), z(9.2))
            back = face(site, b, a)
            over = gable([(d, z(h)) for d, h in END], z(10.0))
            flip = [(w.len - on(d), h) for d, h in over.exterior.coords[:-1]]
            back.sheet(Polygon(flip), "wall", 0.3)
            for (d0, h0), (d1, h1) in zip(END, END[1:], strict=False):
                s0, s1 = (-0.08, 0.3) if a[1] else (f - 0.3, f + 0.08)
                r = [(s0, d0, h0), (s1, d0, h0), (s1, d1, h1), (s0, d1, h1)]
                m.poly([(*site.at(e, d), z(h)) for e, d, h in r], LIME)
        rear(site)


def rear(site):
    """The back: five arched windows over square ones between brick piers, white garage doors at
    the ground on the west half, two windows a storey in each wing, the stairs' square tower."""
    m, z, f = site.m, site.z, site.len
    for s0, s1, top in ((0.0, SIDE, TOP), (SIDE, f - SIDE, 12.32), (f - SIDE, f, TOP)):
        w = face(site, (s1, DEEP), (s0, DEEP))
        holes = []
        if s0 == SIDE:
            one = w.len / 5
            for k in range(5):
                s = one * (k + 0.5)
                hole = arch(s, 0.95, z(6.2), z(9.4))
                lines = [[(s + q, z(6)), (s + q, z(9.4))] for q in (-0.45, 0.0, 0.45)]
                lines += [[(s - 1, z(h)), (s + 1, z(h))] for h in (7.0, 7.75, 8.45)]
                w.bars(hole, lines, 0.05, "bronze", 0.18, 0.08)
                w.surround(hole, 0.22, 0.03, "band", z(8.4))
                w.slab(s - 1.05, s + 1.05, z(6.06), z(6.2), 0.07, "trim")
                holes.append(hole)
                holes.append(sash(w, s, 0.95, z(2.1), z(4.5), (4, 4), "bronze"))
                w.slab(one * k - 0.35 if k else 0, one * k + 0.35, z(LOW), z(11.2), 0.12, "wall")
                if k < 3:  # the west half is at the left from behind
                    g = pane(s, 1.3, z(-2.05), z(0.75))
                    w.sheet(Polygon(g), "paint", -0.12)
                    for i in range(1, 4):
                        h = z(-2.05 + 0.7 * i)
                        w.flat(s - 1.3, s + 1.3, h - 0.02, h + 0.02, "cut", -0.11)
                    holes.append(g)
            w.slab(w.len - 0.35, w.len, z(LOW), z(11.2), 0.12, "wall")
            w.slab(0, w.len, z(11.2), z(11.45), 0.14, "trim")
        else:
            for s in (2.4, 6.6) if s0 else (1.0,):
                for h in (1.55, 6.3):
                    holes.append(sash(w, s, 0.62, z(h), z(h + 2.15), (4, 4), "bronze"))
        plain(w, z(LOW), z(top), holes)
    s0, s1, d0, d1 = TOWER
    for a, b in (((s0, d0), (s0, d1)), ((s0, d1), (s1, d1)), ((s1, d1), (s1, d0))):
        w = face(site, b, a)
        holes = []
        if a[1] == b[1]:
            door = pane(1.4, 0.95, z(-0.65), z(1.6))
            w.bars(door, [[(1.4, z(-1)), (1.4, z(1.6))]], 0.08, "bronze", 0.18, 0.1)
            holes = [door]
            q = site.rect(s1 - 2.8, s1 - 0.1, d1, d1 + 1.4)
            m.prism(q, z(2.0), z(2.18), GLASS, True)
        plain(w, z(LOW), z(TOP), holes)
        w.slab(0, w.len, z(TOP - 0.12), z(TOP + 0.02), 0.06, "trim")
    coping(site, [(s0, d0 - 0.1), (s1, d0 - 0.1), (s1, d1), (s0, d1)], 10.4, TOP, BRICK, LIME)
    site.lid(s0 + 0.3, s1 - 0.3, d0, d1 - 0.3, 10.45, FLAT)


def low_rooms(site):
    """Behind the west end: a flat link and a flat block with white roofs, a small brick house
    with a slate roof between shaped gables."""
    m, z = site.m, site.z
    white = ("roof", "roof_d9d8d2", "#d9d8d2")
    with m.inferred():
        ring = REAR if Polygon(REAR).exterior.is_ccw else REAR[::-1]
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            w = Face(m, a, b, MATS)
            n = int(w.len / 4.5)
            holes = [sash(w, w.len * (k + 0.5) / n, 0.6, z(-0.5), z(1.0), (4, 2), "bronze")
                     for k in range(n)]  # fmt: skip
            plain(w, z(LOW - 0.6), z(2.35), holes)
            w.slab(0, w.len, z(2.2), z(2.4), 0.05, "paint")
        for t in cdt(Polygon(ring)):
            m.poly([(*q, z(1.85)) for q in t], white)
        inner = list(Polygon(ring).buffer(-0.3, join_style="mitre").exterior.coords)[:-1]
        for a, b in zip(inner, [*inner[1:], inner[0]], strict=True):
            m.poly([(*b, z(1.8)), (*a, z(1.8)), (*a, z(2.4)), (*b, z(2.4))], WHITE)
        rim = Polygon(ring).buffer(0.03, join_style="mitre").difference(Polygon(inner))
        for t in cdt(rim):
            m.poly([(*q, z(2.4)) for q in t], WHITE)
        a, b, c, d = HOUSE  # north-west, south-west, south-east, north-east
        eave, high = 0.9, 4.6
        for p, q, end in ((a, b, True), (b, c, False), (c, d, True), (d, a, False)):
            w = Face(m, p, q, MATS)
            mid = w.len / 2
            if end:
                line = [(0, eave), (0, 1.5), (1.4, 1.7), (mid - 2.2, 4.0), (mid - 1.2, 4.2),
                        (mid - 1.1, 5.1), (mid + 1.1, 5.1), (mid + 1.2, 4.2), (mid + 2.2, 4.0),
                        (w.len - 1.4, 1.7), (w.len, 1.5), (w.len, eave)]  # fmt: skip
                shape = [(0, z(LOW - 0.6)), (w.len, z(LOW - 0.6))]
                shape += [(s, z(h)) for s, h in line[::-1]]
                hole = arch(mid, 0.8, z(-0.4), z(1.9))
                w.bars(hole, [[(mid, z(-1)), (mid, z(2))], [(mid - 1, z(0.8)), (mid + 1, z(0.8))]],
                       0.05, "bronze", 0.18)  # fmt: skip
                w.skin(shape, [hole], depth=0.18)
                back = Face(m, q, p, MATS)
                back.sheet(Polygon([(w.len - s, z(h)) for s, h in line]), "wall", 0.35)
                cap = LineString([(s, z(h) - 0.08) for s, h in line[1:-1]]).buffer(
                    0.08, cap_style="flat", join_style="mitre")
                w.raised(cap, "trim", 0.06, -0.4)
            else:
                n = 2
                holes = [sash(w, w.len * (k + 0.5) / n, 0.6, z(-1.0), z(0.5), (4, 4), "bronze")
                         for k in range(n)]  # fmt: skip
                plain(w, z(LOW - 0.6), z(eave), holes)
        half = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)  # noqa: E731
        e, g = half(a, b), half(d, c)
        for p, q, r, s in ((a, d, g, e), (c, b, e, g)):
            pts = [(*p, z(eave)), (*q, z(eave)), (*r, z(high)), (*s, z(high))]
            up = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[1][1]) > (pts[1][1] - pts[0][1]) * (
                pts[2][0] - pts[1][0])
            m.poly(pts if up else pts[::-1], ("shingle", "roof_7b8480", "#7b8480"))


def bridge(site):
    """The way to the police headquarters: only the upper floor, of brick panels and pale strips of
    windows; one walks under it to the car park."""
    m, z = site.m, site.z
    dark = {**MATS, "wall": material("brick", "#96604d")}
    s0, s1, d0, d1 = BRIDGE
    for a, b in (((s0, d0), (s1, d0)), ((s1, d1), (s0, d1))):
        w = site.face(a, b, dark)
        holes = []
        for k in range(3):
            s = w.len * (k + 0.5) / 3
            h = pane(s, 0.24, z(4.5), z(7.1))
            w.bars(h, [[(s - 1, z(5.8)), (s + 1, z(5.8))]], 0.05, "paint", 0.12, 0.06)
            holes.append(h)
        plain(w, z(4.1), z(7.6), holes, 0.12)
        w.slab(0, w.len, z(3.8), z(4.1), 0.06, "trim")
        w.slab(0, w.len, z(7.55), z(7.8), 0.08, "paint")
    site.face((s0, d1), (s0, d0), dark).flat(0, d1 - d0, z(3.8), z(7.8), "wall")
    site.block(s0, s1, d0, d1, 3.8, 4.0, LIME, True)
    white = ("roof", "roof_d9d8d2", "#d9d8d2")
    site.block(s0, s1, d0, d1, 7.5, 7.78, white)
    with m.inferred():
        e0, e1, g0, g1 = STAIR
        for a, b in (((e0, g0), (e1, g0)), ((e1, g1), (e0, g1)), ((e0, g1), (e0, g0))):
            w = site.face(a, b, dark)
            holes = []
            if a[1] == b[1]:
                h = pane(w.len / 2, 0.24, z(4.5), z(7.1))
                w.bars(h, [[(0, z(5.8)), (9, z(5.8))]], 0.05, "paint", 0.12, 0.06)
                holes = [h]
            plain(w, z(-0.9), z(7.6), holes, 0.12)
            w.slab(0, w.len, z(7.55), z(7.8), 0.08, "paint")
        site.block(e0, e1, g0, g1, 7.5, 7.78, white)


def tower(site):
    """The clock tower: brick, a band of stone, balusters with urns, the storey of the four dials,
    an open eight-sided lantern, a small stone dome like a bell with a dark finial."""
    m, z = site.m, site.z
    s, d, h = MID, 12.2, 2.2
    c, turn = site.at(s, d), math.atan2(site.u[1], site.u[0])
    site.block(s - h, s + h, d - h, d + h, 11.0, 14.5, BRICK)
    site.block(s - h - 0.04, s + h + 0.04, d - h - 0.04, d + h + 0.04, 14.05, 14.5, LIME, True)
    for k, (z0, z1) in enumerate(((14.5, 14.7), (14.7, 14.9))):
        o = h + 0.13 * (k + 1)
        site.block(s - o, s + o, d - o, d + o, z0, z1, LIME, True)
    ring = [(s - h, d - h), (s + h, d - h), (s + h, d + h), (s - h, d + h)]
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        balusters(site, a, b, 14.9, 0.9, 0.36, 4)
        site.block(a[0] - 0.21, a[0] + 0.21, a[1] - 0.21, a[1] + 0.21, 14.9, 15.95, LIME)
        urn(site, *a, 15.95, 0.95)
    half, cut = 1.68, 0.42
    out = [(-half + cut, -half), (half - cut, -half), (half, -half + cut), (half, half - cut),
           (half - cut, half), (-half + cut, half), (-half, half - cut), (-half, -half + cut)]
    pts = lambda grow: [site.at(s + a * grow, d + b * grow) for a, b in out]  # noqa: E731
    for grow, z0, z1 in ((1.0, 14.9, 18.0), (1.06, 18.0, 18.15), (1.14, 18.15, 18.3),
                         (0.78, 18.3, 18.65)):  # fmt: skip
        m.prism(pts(grow), z(z0), z(z1), LIME, True)
    for i in range(4):
        a, b = (site.at(s + x, d + y) for x, y in (out[2 * i], out[2 * i + 1]))
        civic.dial(Face(m, a, b, MATS), z(16.75), "nwse"[i])
    r, a0 = 1.08 / math.cos(math.pi / 8), turn + math.pi / 8
    eight = [(c[0] + r * math.cos(a0 + math.pi * k / 4), c[1] + r * math.sin(a0 + math.pi * k / 4))
             for k in range(8)]  # fmt: skip
    for k in range(8):
        w, back = (Face(m, eight[k + i - 8], eight[k + 1 - i - 8], MATS) for i in (0, 1))
        hole = Polygon(arch(w.len / 2, w.len * 0.31, z(18.8), z(21.0), 6))
        wall = Polygon(pane(w.len / 2, w.len / 2, z(18.65), z(21.4)))
        w.sheet(wall.difference(hole), "trim")
        back.sheet(wall.difference(hole), "trim", 0.2)
        w.rim(hole, "trim", -0.2, 0.0)
    turned(m, c, [(1.1, z(18.65)), (0.0, z(18.66))], LIME, 8, a0)
    turned(m, c, [(0.0, z(21.35)), (r, z(21.35)), (r + 0.09, z(21.4)), (r + 0.16, z(21.58)),
                  (r + 0.16, z(21.66)), (r, z(21.7))], LIME, 8, a0)  # fmt: skip
    dome = [(1.12, 21.68), (1.06, 21.95), (0.9, 22.25), (0.6, 22.5), (0.34, 22.68), (0.24, 22.9)]
    turned(m, c, [(x, z(h)) for x, h in dome], LIME, 8, a0)
    for k in range(8):  # its ribs
        a = a0 + math.pi * k / 4
        rib = [(c[0] + (x + 0.02) * math.cos(a), c[1] + (x + 0.02) * math.sin(a), z(h + 0.02))
               for x, h in dome]  # fmt: skip
        for p, q in zip(rib, rib[1:], strict=False):
            bar(m, p, q, 0.035, LIME)
    turned(m, c, [(0.24, z(22.88)), (0.16, z(23.0)), (0.07, z(23.1)), (0.13, z(23.25)),
                  (0.05, z(23.4)), (0.0, z(24.1))], IRON, 8, a0)  # fmt: skip


def cannas(m, c, z, r=0.75, n=16):
    """Tall dark-leaved cannas with red heads."""
    for k in range(n):
        a, q = k * 2.4, r * math.sqrt((k + 0.4) / n)
        x, y = c[0] + q * math.cos(a), c[1] + q * math.sin(a)
        high = 1.15 + 0.25 * math.sin(k * 1.9)
        for i in range(4):
            t = a + 1.7 * i
            u = (math.cos(t), math.sin(t))
            h0 = z + high * (0.15 + 0.18 * i)
            foot, tip = (x, y, h0), (x + u[0] * 0.34, y + u[1] * 0.34, h0 + 0.42)
            e0, e1 = ((x + u[0] * 0.18 - u[1] * e, y + u[1] * 0.18 + u[0] * e, h0 + 0.24)
                    for e in (0.09, -0.09))  # fmt: skip
            m.poly([foot, e1, tip, e0], CANNA)
            m.poly([foot, e0, tip, e1], CANNA)
        if k % 2:
            m.box((x, y), (1, 0), (0.05, 0.05), z + high, z + high + 0.2, RED)


def in_bloom(m, ring, z, step=0.42):
    """A bed full of low red and white flowers."""
    g = Polygon(ring)
    inner = g.buffer(-0.22)
    x0, y0, x1, y1 = g.bounds
    spots = []
    for i in range(int((x1 - x0) / step) + 1):
        for j in range(int((y1 - y0) / step) + 1):
            q = (x0 + step * (i + 0.5 * (j % 2)), y0 + step * j)
            if inner.contains(Point(q)):
                spots.append(q)
    garden.bed(m, ring, z, 0.05)
    garden.flowers(m, spots, z, [RED, RED, BLOOM], 0.15)


def forecourt(site, p):
    """The plaza: a walk of smooth red-pink slabs, two wide, between light ones; two beds in bloom;
    the walk under the bridge; the flag at the left on its rough stone."""
    m, z = site.m, site.z
    beds = [(13.7, 17.4, -11.0, -6.8), (21.8, 25.6, -11.0, -6.8)]
    whole = Polygon(site.rect(9.4, 31.6, -12.9, -4.0))
    strip = Polygon(site.rect(MID - 1.55, MID + 1.55, -12.9, -4.0))
    holes = unary_union([Polygon(site.rect(*b)) for b in beds])
    for part, mat in ((whole.difference(holes.union(strip)), PAVED), (strip, PINK)):
        for t in cdt(part.segmentize(2.0)):
            m.poly([(x, y, p.z(x, y) + 0.04) for x, y in t], mat)
    joint = lambda s0, s1, d0, d1: laid(m, p, site.rect(s0, s1, d0, d1), CUT, 0.047)  # noqa: E731
    joint(MID - 0.012, MID + 0.012, -12.9, -4.4)
    for k in range(6):
        joint(MID - 1.55, MID + 1.55, -12.9 + 1.42 * k - 0.012, -12.9 + 1.42 * k + 0.012)
    laid(m, p, site.rect(-6.6, -5.1, -12.5, 22.0), PAVED)
    for s0, s1, d0, d1 in beds:
        in_bloom(m, site.rect(s0, s1, d0, d1), p.z)
        c = site.at((s0 + s1) / 2, -8.9)
        cannas(m, c, p.z(*c))
    way = [(9.4, -9.3), (4.0, -9.3), (4.0, -1.6), (9.2, -1.6)]
    with m.inferred():  # the height of the ramp
        ramp(site, p, way, 0.7, FLOOR)
    c = site.at(1.7, -7.1)
    g = p.z(*c)
    stone = ("stone", "stone_8c857a", "#8c857a")
    rough = [(0.75, g - 0.3), (0.66, g + 0.3), (0.5, g + 0.9), (0.3, g + 1.25), (0.0, g + 1.3)]
    turned(m, c, rough, stone, 7)
    turned(m, c, [(0.12, g + 1.2), (0.09, g + 6), (0.05, z(12)), (0.0, z(12.1))], WHITE, 10)
    civic.flag(m, c, z(11.8), math.radians(35))
    civic.missing(m, c, z(10.1), math.radians(35))
    for s, high in ((2.4, 6.4), (36.8, 6.2)):  # a blue spruce before the outer bay of each wing
        q = site.at(s, -2.7)
        garden.cypress(m, q, p.z(*q), 1.75, high, BLUE_SPRUCE, 18, 26)
    q = site.at(-4.3, -10.8)  # the white board that shows the way, its words not read
    g = p.z(*q)
    m.box(q, site.u, (0.05, 0.05), g - 0.2, g + 2.3, WHITE)
    m.box(q, site.u, (0.55, 0.03), g + 1.1, g + 1.9, WHITE, True)
    turned(m, q, [(0.08, g + 2.3), (0.13, g + 2.55), (0.0, g + 2.75)], WHITE, 6)
    q = site.at(35.2, -11.4)  # a white notice board on two posts, on the west lawn
    g = p.z(*q)
    with m.inferred():
        for k in (-0.7, 0.7):
            m.box(site.at(35.2 + k, -11.4), site.u, (0.05, 0.05), g - 0.2, g + 2.0, WHITE)
        m.box(q, site.u, (0.68, 0.05), g + 0.9, g + 1.9, WHITE, True)
    way = LineString([site.at(36.2, -13.4), site.at(40.0, -6.0), site.at(42.0, 4.0)])
    walk = way.buffer(0.75, cap_style="flat")
    laid(m, p, list(walk.exterior.coords)[:-1], PAVED)


def ramp(site, p, way, half, rise):
    """The ramp round its small lawn: low walls and square piers of red brick with stone caps, a
    black rail with thin bars."""
    m, z = site.m, site.z
    long = [0.0]
    for a, b in zip(way, way[1:], strict=False):
        long.append(long[-1] + math.dist(a, b))
    start = p.z(*site.at(*way[0])) + 0.03
    up = lambda t: start + (z(rise) - start) * t / long[-1]  # noqa: E731
    line = LineString(way)
    sides = [list(line.offset_curve(k, join_style="mitre").coords) for k in (half, -half)]
    for i in range(len(way) - 1):
        h0, h1 = up(long[i]), up(long[i + 1])
        a, b, c, d = (site.at(*q) for q in (sides[0][i], sides[0][i + 1], sides[1][i + 1],
                                            sides[1][i]))  # fmt: skip
        ring = [(*d, h0), (*c, h1), (*b, h1), (*a, h0)]
        turn = (c[0] - d[0]) * (b[1] - c[1]) > (c[1] - d[1]) * (b[0] - c[0])
        m.poly(ring if turn else ring[::-1], STEP)
        for q, r in ((a, b), (d, c)):
            e = math.dist(q, r)
            u = ((r[0] - q[0]) / e, (r[1] - q[1]) / e)
            n = max(1, round(e / 1.9))
            for k in range(n):  # in level lengths, each a little higher
                t0, t1 = k / n, (k + 1) / n
                mid = [q[j] + (r[j] - q[j]) * (t0 + t1) / 2 for j in (0, 1)]
                top = h0 + (h1 - h0) * t1 + 0.12
                m.box(mid, u, (e / n / 2, 0.11), min(p.z(*q), p.z(*r)) - 0.3, top, BRICK)
                m.box(mid, u, (e / n / 2, 0.15), top, top + 0.07, LIME, True)
                x = [(q[j] + (r[j] - q[j]) * t0, q[j] + (r[j] - q[j]) * t1) for j in (0, 1)]
                f0, f1 = ((x[0][j], x[1][j], top + 0.72) for j in (0, 1))
                bar(m, f0, f1, 0.022, IRON)
                for i_ in range(1, 12):
                    y = [f0[j] + (f1[j] - f0[j]) * i_ / 12 for j in (0, 1)]
                    m.box(y, u, (0.008, 0.008), top + 0.07, top + 0.72, IRON, top=False)
            for t in (0.0, 1.0):
                y = [q[j] + (r[j] - q[j]) * t for j in (0, 1)]
                h = h0 + (h1 - h0) * t
                m.box(y, u, (0.2, 0.2), p.z(*y) - 0.3, h + 0.85, BRICK)
                m.box(y, u, (0.25, 0.25), h + 0.85, h + 0.95, LIME, True)


def car_park(site, p):
    """Asphalt behind, from the police headquarters to the west lawn, with white lines."""
    m = site.m
    ring = Polygon([site.at(*q) for q in ((-12.0, 21.0), (0.2, 21.0), (0.2, DEEP), (29.0, DEEP),
                                          (29.0, 47), (-47, 47), (-47, 36.0), (-12.4, 36.0))])
    ring = ring.difference(footprint().buffer(0.01))
    for g in getattr(ring, "geoms", [ring]):
        for t in cdt(g.segmentize(3.0)):
            m.poly([(x, y, p.z(x, y) + 0.03) for x, y in t], ASPHALT)
    for k in range(7):
        laid(m, p, site.rect(10.6 + 2.7 * k, 10.7 + 2.7 * k, 30.5, 35.0), WHITE, 0.05)


def planted(p):
    """A tall dark fir at the west wing, full
    round trees on the west lawn; none on the ways."""
    h, d = site_of(None), p.d
    if not d.get("trees") or getattr(p, "_cityhall", False):
        return
    p._cityhall = True
    kinds = d["kinds"]
    if "NorwaySpruce" not in kinds:
        kinds.append("NorwaySpruce")
    gone = Polygon(h.rect(-7.6, 37.0, -14.0, 24.0))
    d["trees"] = [t for t in d["trees"] if not gone.contains(Point(t[:2]))]
    fir = kinds.index("NorwaySpruce")
    for s, e, high, r, k in ((41.4, 0.6, 19.0, 3.6, fir), (44.0, 7.5, 18.0, 3.6, fir),
                             (15.6, -10.2, 3.2, 1.0, 0), (23.7, -10.2, 3.2, 1.0, 0)):  # fmt: skip
        d["trees"].append([*h.at(s, e), high, r, k])


def hall(m, p):
    site = site_of(m)
    wings(site)
    portico(site)
    body(site)
    roofs(site)
    tower(site)
    bridge(site)
    low_rooms(site)
    forecourt(site, p)
    car_park(site, p)


def build(m, p):
    planted(p)
    hall(m, p)
