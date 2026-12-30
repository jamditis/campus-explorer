"""The police headquarters of Bloomfield, joined to the town hall by a bridge (cityhall.py), as it
stands in October 2026: an eight-sided storey of smooth light concrete on piers over a lower one of
brick that stands back a metre, its entrance toward Municipal Plaza, low brick rooms behind.

The frame is the town hall's: `s` from east to west along its front, `d` behind it; so the front of
this one has its s below zero. Heights from the 2023 scan. UNVERIFIED: the places of the single
windows, the yard behind.
"""

import math

import cityhall
import civic
import garden
import letters
from civic import FLAT, GLASS, IRON, laid
from forms import turned
from looks import material
from openings import Face, bar, pane
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

BRICK = material("brick", "#c47f5f")
LOW_BRICK = material("brick", "#a57360")
PALE = ("concrete", "stone_cfc5b4", "#cfc5b4")  # the smooth storey
JOINT = ("concrete", "trim_a89f90", "#a89f90")
PIER = ("concrete", "trim_c4bcae", "#c4bcae")
RIM = ("metal", "trim_38393b", "#38393b")
CREAM = ("metal", "trim_ddd5c0", "#ddd5c0")
SIGN = ("metal", "trim_23417c", "#23417c")
GOLD = ("metal", "trim_c9a44a", "#c9a44a")
MATS = {**civic.MATS, "wall": BRICK, "low": LOW_BRICK, "pale": PALE, "joint": JOINT, "trim": PIER,
        "rim": RIM, "cream": CREAM, "sign": SIGN, "gold": GOLD, "glass": GLASS}  # fmt: skip
C, R = (-26.0, 12.95), 18.1  # the middle, and from it to each side
FLOOR, SOFFIT, ROOF, TOP = 1.1, 4.3, 8.75, 9.6
EAST = (-48.9, -40.5, 20.3, 32.6)  # the flat annex on Franklin Street
SOUTH = (-27.0, -12.3, 27.0, 35.2)
YARD = (-41.4, -27.0, 27.0, 35.2)


def eight(r):
    """The eight corners in (s, d), the first side toward the plaza, each next one farther west."""
    k = r * math.tan(math.pi / 8)
    q = [(-k, -r), (k, -r), (r, -k), (r, k), (k, r), (-k, r), (-r, k), (-r, -k)]
    return [(C[0] + s, C[1] + d) for s, d in q]


def footprint():
    h = cityhall.site_of(None)
    rings = [[h.at(*q) for q in eight(R)], h.rect(*EAST), h.rect(*SOUTH), h.rect(*YARD)]
    return unary_union([Polygon(r) for r in rings]).buffer(0.02)


def upper(site):
    """The smooth storey: thin joints, a few narrow dark windows far apart, a thin dark edge."""
    m, z = site.m, site.z
    ring = eight(R)
    for i in range(8):
        w = site.face(ring[i], ring[(i + 1) % 8], MATS)
        count = 0 if i == 0 else (4 if i in (6, 7) else 3)
        holes = []
        for k in range(count):
            h = pane(w.len * (k + 0.5) / count, 0.26, z(5.6), z(7.9))
            w.bars(h, [], 0.05, "rim", 0.16, 0.05)
            holes.append(h)
        w.skin([(0, z(SOFFIT)), (w.len, z(SOFFIT)), (w.len, z(TOP)), (0, z(TOP))], holes, "pale",
               0.16)  # fmt: skip
        n = 4
        for k in range(1, n):
            s = w.len * k / n
            w.flat(s - 0.012, s + 0.012, z(SOFFIT), z(TOP - 0.1), "joint", 0.004)
        w.slab(-0.02, w.len + 0.02, z(TOP - 0.1), z(TOP), 0.05, "rim")
    inner = eight(R - 0.45)
    for i in range(8):
        j = (i + 1) % 8
        a, b, c, d = (site.at(*q) for q in (ring[i], ring[j], inner[j], inner[i]))
        m.poly([(*a, z(TOP)), (*b, z(TOP)), (*c, z(TOP)), (*d, z(TOP))], RIM)
        m.poly([(*c, z(ROOF)), (*d, z(ROOF)), (*d, z(TOP)), (*c, z(TOP))], RIM)
        q = [site.at(*e) for e in (ring[i], ring[j])]
        r = [site.at(*e) for e in (eight(R - 1.6)[j], eight(R - 1.6)[i])]
        m.poly([(*e, z(SOFFIT)) for e in (q[1], q[0], r[1], r[0])], PIER)
        mid = eight(8.6)
        e, f = site.at(*mid[j]), site.at(*mid[i])
        m.poly([(*d, z(ROOF)), (*c, z(ROOF)), (*e, z(ROOF + 0.1)), (*f, z(ROOF + 0.1))], FLAT)
        m.poly([(*f, z(ROOF + 0.1)), (*e, z(ROOF + 0.1)), (*site.at(*C), z(11.1))], FLAT)
    c = site.at(*C)
    turned(m, c, [(1.1, z(10.75)), (1.05, z(11.15)), (0.75, z(11.6)), (0.0, z(11.85))],
           civic.WHITE, 14)  # fmt: skip
    grey = ("metal", "trim_a9aaa6", "#a9aaa6")
    with m.inferred():
        for s, d in ((-15.0, 20.0), (-13.4, 9.0), (-38.0, 6.0), (-33.0, 24.0)):
            site.block(s - 0.8, s + 0.8, d - 0.6, d + 0.6, ROOF - 0.1, ROOF + 1.0, grey)


def lower(site):
    """The ground storey: brick between plain square piers that carry the storey above."""
    m, z = site.m, site.z
    ring, outer = eight(R - 1.0), eight(R - 0.42)
    for i in range(8):
        w = site.face(ring[i], ring[(i + 1) % 8], MATS)
        holes = []
        if i == 0:
            s = w.len / 2 + 0.4
            door = pane(s, 1.75, z(FLOOR), z(3.75))
            lines = [[(s + q, z(FLOOR)), (s + q, z(3.75))] for q in (-0.92, 0.0, 0.92)]
            lines += [[(s - 2, z(3.25)), (s + 2, z(3.25))]]
            w.bars(door, lines, 0.09, "bronze", 0.2, 0.09)
            for q in (-0.12, 0.12):
                w.slab(s + q - 0.015, s + q + 0.015, z(2.0), z(2.5), -0.08, "cream", -0.15)
            for q in (-2.35, 2.35):  # round white lamps on the brick
                c = w.at(s + q, 0, 0.16)[:2]
                turned(m, c, [(0.0, z(2.9)), (0.13, z(2.96)), (0.18, z(3.08)), (0.13, z(3.2)),
                              (0.0, z(3.26))], ("glass", "lamp_globe", "#f3eedf"), 10)  # fmt: skip
            holes.append(door)
        else:
            for k in (1, 3) if i in (6, 7) else (2,):
                h = pane(w.len * (k + 0.5) / 5, 0.26, z(1.9), z(3.7))
                w.bars(h, [], 0.05, "rim", 0.16, 0.05)
                holes.append(h)
        w.skin([(0, z(-2.4)), (w.len, z(-2.4)), (w.len, z(SOFFIT)), (0, z(SOFFIT))], holes,
               "wall", 0.18)  # fmt: skip
        w.slab(0, w.len, z(-2.4), z(0.35), 0.07, "trim")
        a, b = outer[i], outer[(i + 1) % 8]
        for k in range(4):
            q = (a[0] + (b[0] - a[0]) * k / 4, a[1] + (b[1] - a[1]) * k / 4)
            if i == 0 and k in (2,):
                continue
            e = ((b[0] - a[0]), (b[1] - a[1]))
            long = math.hypot(*e)
            u = (site.u[0] * e[0] + site.v[0] * e[1], site.u[1] * e[0] + site.v[1] * e[1])
            m.box(site.at(*q), (u[0] / long, u[1] / long), (0.27, 0.27), z(-2.4), z(SOFFIT), PIER)


def entrance(site, p):
    """Toward the plaza: the name in black letters, the canopy, seven steps with rails, the ramp
    that runs along the front to the right behind a low concrete wall."""
    m, z = site.m, site.z
    ring = eight(R)
    w = site.face(ring[0], ring[1], MATS)
    mid = w.len / 2
    cityhall.spread(w, "BLOOMFIELD POLICE HEADQUARTERS", 0.5, 0.8, w.len - 0.8, z(7.6), "black",
                    0.03, bold=False)  # fmt: skip
    letters.write(w, "RALPH A. COLASANTI", 0.36, mid, z(6.55), "black", 0.03)
    letters.write(w, "LAW ENFORCEMENT BUILDING", 0.36, mid, z(5.9), "black", 0.03)
    s = -26.0 + 0.4  # the axis of the door
    front = C[1] - R
    site.block(s - 2.4, s + 2.4, front - 1.15, front + 0.9, 3.9, 4.75, PALE, True)
    site.block(s - 2.45, s + 2.45, front - 1.2, front - 1.1, 4.68, 4.8, RIM, True)
    land = front - 1.3
    site.block(s - 2.4, s + 3.4, land, front + 1.0, -0.6, FLOOR, civic.STEP)
    for k in range(6):
        site.block(s - 1.9, s + 1.5, land - 0.33 * (k + 1), land - 0.33 * k + 0.02, -0.6,
                   FLOOR - 0.157 * (k + 1), civic.STEP)  # fmt: skip
    for q in (-1.85, -0.2, 1.45):
        a = (*site.at(s + q, land + 0.3), z(FLOOR + 0.92))
        b, c = (*site.at(s + q, land), a[2]), (*site.at(s + q, land - 2.1), z(0.98))
        bar(m, a, b, 0.026, IRON)
        bar(m, b, c, 0.026, IRON)
        for e, h in ((0.28, FLOOR), (-1.0, FLOOR - 0.5), (-2.08, 0.0)):
            m.box(site.at(s + q, land + e), site.u, (0.024, 0.024), z(h - 0.05), z(h + 0.93), IRON)
    way = [(s + 3.4, land + 0.65), (-18.6, land + 0.65), (-8.3, land + 10.95)]
    long = [0.0]
    for a, b in zip(way, way[1:], strict=False):
        long.append(long[-1] + math.dist(a, b))
    up = lambda t: FLOOR + 0.03 - (FLOOR - 0.05) * t / long[-1]  # noqa: E731
    line = LineString(way)
    sides = [list(line.offset_curve(k, join_style="mitre").coords) for k in (0.65, -0.65)]
    for i in range(2):
        h0, h1 = z(up(long[i])), z(up(long[i + 1]))
        a, b, c, d = (site.at(*q) for q in (sides[0][i], sides[0][i + 1], sides[1][i + 1],
                                            sides[1][i]))  # fmt: skip
        r = [(*d, h0), (*c, h1), (*b, h1), (*a, h0)]
        turn = (c[0] - d[0]) * (b[1] - c[1]) > (c[1] - d[1]) * (b[0] - c[0])
        m.poly(r if turn else r[::-1], civic.STEP)
        for e, f in ((a, b), (d, c)):
            for g in (e, f):  # the wall down to the ground, about a metre over it
                assert len(g) == 2
            for v in (0.09, -0.09):
                n = math.dist(e, f)
                o = (-(f[1] - e[1]) / n * v, (f[0] - e[0]) / n * v)
                q = [(e[0] + o[0], e[1] + o[1], z(-0.5)), (f[0] + o[0], f[1] + o[1], z(-0.5)),
                     (f[0] + o[0], f[1] + o[1], h1 + 0.28), (e[0] + o[0], e[1] + o[1], h0 + 0.28)]
                m.poly(q if v < 0 else q[::-1], PIER)
            o = (-(f[1] - e[1]) / n * 0.09, (f[0] - e[0]) / n * 0.09)
            q = [(e[0] - o[0], e[1] - o[1], h0 + 0.28), (f[0] - o[0], f[1] - o[1], h1 + 0.28),
                 (f[0] + o[0], f[1] + o[1], h1 + 0.28), (e[0] + o[0], e[1] + o[1], h0 + 0.28)]
            m.poly(q, PIER)
            m.poly([(*f, z(-0.5)), (*f, h1 + 0.28), (*f, h1 + 0.28)], PIER)
            bar(m, (*e, h0 + 0.95), (*f, h1 + 0.95), 0.026, IRON)
            count = max(2, round(n / 1.5))
            for k in range(count + 1):
                t = k / count
                x = (e[0] + (f[0] - e[0]) * t, e[1] + (f[1] - e[1]) * t)
                g = h0 + (h1 - h0) * t
                m.box(x, site.u, (0.022, 0.022), g + 0.25, g + 0.95, IRON)
    laid(m, p, site.rect(s - 1.9, s + 1.5, -14.6, land - 1.9), civic.PAVED)
    laid(m, p, site.rect(-9.6, -6.4, -12.5, land + 12.0), civic.PAVED)
    with m.inferred():
        for s0, s1 in ((s - 6.4, s - 2.7), (s + 2.2, s + 6.4)):
            cityhall.in_bloom(m, site.rect(s0, s1, land - 2.0, land - 1.1), p.z)
        for k in range(6):
            for q in ((s - 3.0 - 1.15 * k, land + 0.5), (s + 3.0 + 1.1 * k, land - 0.65)):
                if q[0] > s + 8:
                    continue
                c = site.at(*q)
                garden.bush(m, c, p.z(*c), 0.55, 0.85, garden.HEDGE)
        c = site.at(s - 3.4, land - 3.2)  # the flag left of the door
        g = p.z(*c)
        turned(m, c, [(0.25, g - 0.1), (0.2, g + 0.15), (0.1, g + 0.2), (0.05, g + 10.5),
                      (0.0, g + 10.6)], civic.WHITE, 10)  # fmt: skip
        civic.flag(m, c, g + 10.3, math.radians(35))


def corner(site, p):
    """At the corner of Franklin Street: a blue board with gold letters on two posts, a clipped
    hedge."""
    m = site.m
    c = (215.6, -513.6)
    f = (0.72, 0.694)  # it looks at the junction
    u = (-f[1], f[0])
    g = p.z(*c)
    a, b = ((c[0] + u[0] * k * 1.15, c[1] + u[1] * k * 1.15) for k in (1, -1))
    for q in (a, b):
        m.box(q, u, (0.06, 0.06), g - 0.2, g + 1.95, SIGN)
    for i, j in ((a, b), (b, a)):
        w = Face(m, i, j, MATS)
        w.slab(0, w.len, g + 0.75, g + 1.8, 0.04, "sign", back=0.0)
        for k, (text, tall) in enumerate((("BLOOMFIELD", 0.24), ("POLICE", 0.24),
                                          ("DEPARTMENT", 0.2))):  # fmt: skip
            letters.write(w, text, tall, w.len / 2, g + 1.48 - 0.31 * k, "gold", 0.05)
    with m.inferred():
        way = [site.at(-36.5, -9.4), site.at(-39.6, -8.0), site.at(-46.0, -1.4)]
        for a, b in zip(way, way[1:], strict=False):
            garden.hedge(m, a, b, p.z, 1.3, 1.2)


def annexes(site):
    """Flat rooms of plain red-brown brick behind and on Franklin Street."""
    z = site.z
    white = ("roof", "roof_d9d8d2", "#d9d8d2")
    for (s0, s1, d0, d1), top, roof in ((EAST, 4.8, white), (SOUTH, 5.8, white), (YARD, 4.7, FLAT)):
        ring = [(s0, d1), (s0, d0), (s1, d0), (s1, d1)]
        for i in range(4):
            a, b = ring[i], ring[(i + 1) % 4]
            w = site.face(a, b, MATS)
            holes = []
            if (s0, d0) == EAST[::2] and i == 0:  # toward Franklin Street
                door = pane(w.len - 1.1, 0.5, z(0.05), z(2.2))
                w.sheet(Polygon(door), "cream", -0.1)
                holes = [door]
                for s in (3.6, 8.4):
                    w.slab(s - 0.06, s + 0.06, z(-1.5), z(top), 0.14, "cream", 0.03)
            w.skin([(0, z(-3)), (w.len, z(-3)), (w.len, z(top)), (0, z(top))], holes, "low", 0.1)
            w.slab(0, w.len, z(top - 0.12), z(top), 0.05, "rim")
            back = site.face(b, a, MATS)
            back.flat(0, w.len, z(top - 0.4), z(top), "rim", 0.25)
        site.lid(s0, s1, d0, d1, top - 0.4, roof)
        for a, b, c, d in (
            (s0, s1, d0, d0 + 0.25),
            (s0, s1, d1 - 0.25, d1),
            (s0, s0 + 0.25, d0, d1),
            (s1 - 0.25, s1, d0, d1),
        ):
            site.lid(a, b, c, d, top, civic.WHITE)


def build(m, p):
    site = cityhall.site_of(m)
    upper(site)
    lower(site)
    entrance(site, p)
    corner(site, p)
    annexes(site)
