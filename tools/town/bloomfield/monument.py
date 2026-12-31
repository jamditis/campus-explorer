"""The Soldiers' and Sailors' Monument (Sally James Farnham, 1912) between Broad Street and Franklin
Street: its island, the green wedge east of it, and the masts, signs and beds on both.

Outlines, the feet of the masts and their arms are from the 2020 aerial (0.1 m); the figure, the
column, the hedges, the signs and the college's board are as seen from the road in December 2026,
the flowers and the row of flags as seen in October 2026, the front of the figure from a postcard.
UNVERIFIED: that the figure looks south, the back of the college's board, the words on the block
(only lines are drawn) and all heights but the column's.
"""

import math

import garden
from forms import ring, turned
from letters import word, write
from openings import Face
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ISLAND = [(6.4, -119.8), (7.4, -118.6), (8.6, -119.2), (9.4, -121.6), (12.1, -130.5),
          (16.0, -141.7), (18.0, -147.8), (18.5, -151.5), (18.3, -156.1), (17.4, -160.3),
          (15.8, -164.4), (15.2, -164.2), (11.2, -160.0), (8.7, -155.6), (7.1, -150.7),
          (6.3, -141.0), (6.2, -130.0)]  # fmt: skip
OLD_ISLAND = box(4.0, -160.5, 21.5, -131.5)  # where the map has it
WEDGE = [(25.5, -157.5), (24.9, -158.0), (21.5, -168.1), (31.7, -174.1), (32.2, -173.3),
         (26.1, -157.8)]  # fmt: skip
AREA = box(4.0, -175.0, 36.0, -117.5)  # here every mast is placed by hand (streetscape.py)
AT, U = (12.3, -148.6), (0.98, 0.2)  # the column, and the way its south face runs
FRONT = (0.2, -0.98)
STOP = [(10.0, -168.3), (14.5, -163.7)]  # the stop line, and the line between the two lanes
LANES = [(4.1, -152.5), (5.2, -155.7), (6.7, -159.2), (8.7, -162.2), (11.7, -165.7)]

# the feet of what stands at the curb, all on grass or walk (tests/py/test_town_green.py)
WEDGE_MAST = (23.9, -168.4), (16.5, -164.6)  # the foot, and where the arm ends
EAST_MAST = (33.6, -152.9), (25.9, -155.7)
NORTH_MAST = (7.7, -120.6), (11.2, -121.0)
CORNER_MAST = (20.0, -121.9)
SLIM_POST = (15.2, -162.4)
LIGHTS = [("lamp_cobra", (23.4, -165.4), (-0.94, 0.34)),
          ("lamp_cobra_banner", (7.7, -148.8), (-0.99, -0.12))]  # fmt: skip
NO_TURNS = (25.5, -159.8)
BOARD, BOARD_FACE = (25.7, -164.7), (0.6, -0.8)
NOTICE = (11.4, -135.2)
TREES = [(8.6, -128.3, 4.6, 3.1), (12.2, -140.4, 4.2, 1.2)]  # the low wide one and the young one

STONE = ("", "stone_d9d0bd", "#d9d0bd")
CUT = ("", "stone_a89f8d", "#a89f8d")
BRONZE = ("metal", "trim_352c26", "#352c26")
CURB = ("concrete", "stone_cfccc4", "#cfccc4")
ZINC = ("metal", "trim_9da2a5", "#9da2a5")
YELLOW = ("metal", "trim_signal", "#c79a1e")
BLACK = ("metal", "trim_1b1c1e", "#1b1c1e")
WHITE = ("", "trim_f1f0ea", "#f1f0ea")
RED = ("", "trim_b3202c", "#b3202c")
BLUE = ("", "trim_27407c", "#27407c")
LENS = [("", "signal_red", "#7a1512"), ("", "signal_yellow", "#7a5a10"),
        ("", "signal_green", "#1fae6b")]  # fmt: skip
PURPLE = ("mulch", "leaves_74343f", "#74343f")  # the viewer paints grass and "shrub_mass" green
YEW = ("grass", "MY_shrub_mass", "#2c4426")
PINK, SCARLET = ("", "trim_d98aa6", "#d98aa6"), garden.SCARLET
ORANGE, GOLD, WINE = (("", "trim_" + c[1:], c) for c in ("#d9792b", "#e0b32e", "#7a1f2c"))


# --- ground ---------------------------------------------------------------------------------------


def shape(outline):
    return Polygon(outline).buffer(-0.25).buffer(0.25, 4)


def paint(d):
    """The wedge as the aerial has it, the stop line and the curved line from Broad Street."""
    wedge, site = shape(WEDGE), Polygon(WEDGE).buffer(1.2)
    old = d["lawn"].intersection(site).difference(wedge)
    d["lawn"] = d["lawn"].difference(old).union(wedge)
    d["road"] = d["road"].union(old).difference(wedge)
    d["white"] = d["white"].difference(wedge)
    lane, stop = LineString(LANES), LineString(STOP)
    lines = lane.buffer(0.07, cap_style="flat") | stop.buffer(0.22, cap_style="flat")
    # the plan's pieces of the same two lines go
    near = unary_union([lane.buffer(1.3), stop.buffer(0.8)])
    d["road"] = d["road"] | d["white"].intersection(near)
    lines = lines.intersection(d["road"])
    d["white"] = d["white"].difference(near) | lines
    d["road"] = d["road"].difference(lines)
    return d


def curb(m, p, outline):
    """The pale stone round a green."""
    edge = shape(outline)
    outer, inner = (list(g.exterior.coords)[:-1] for g in (edge.buffer(0.02), edge.buffer(-0.17)))
    line = Polygon(inner).exterior
    if not Polygon(outer).exterior.is_ccw:
        outer = outer[::-1]
    for a, b in zip(outer, outer[1:] + outer[:1], strict=True):
        c, d = (line.interpolate(line.project(Point(q))).coords[0] for q in (b, a))
        za, zb = p.z(*a) + 0.012, p.z(*b) + 0.012  # level with the grass behind it
        m.poly([(*a, za - 0.2), (*b, zb - 0.2), (*b, zb), (*a, za)], CURB)
        m.poly([(*a, za), (*b, zb), (*c, zb), (*d, za)], CURB)


# --- smooth forms ---------------------------------------------------------------------------------


def loft(m, rings, mat):
    """A smooth closed skin through rings of as many points, each seen anticlockwise from its end;
    the first and the last ring are closed."""
    n = len(rings[0])
    pts = [q for r in rings for q in r]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            faces += [(a, b, b + n), (a, b + n, a + n)]
    last = (len(rings) - 1) * n
    faces += [(0, i + 1, i) for i in range(1, n - 1)]
    faces += [(last, last + i, last + i + 1) for i in range(1, n - 1)]
    sums = [[0.0, 0.0, 0.0] for _ in pts]
    for f in faces:
        a, b, c = (pts[i] for i in f)
        u, v = ([k[i] - a[i] for i in range(3)] for k in (b, c))
        w = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        for i in f:
            for k in range(3):
                sums[i][k] += w[k]
    normals = []
    for s in sums:
        d = math.hypot(*s)
        normals.append(tuple(k / d for k in s) if d > 1e-12 else (0.0, 0.0, 1.0))
    m.tris(pts, faces, mat, normals)


def tube(m, line, radii, mat, n=8):
    """A round pipe or limb along points that do not run straight up."""
    rings = []
    for k, q in enumerate(line):
        a, b = line[max(k - 1, 0)], line[min(k + 1, len(line) - 1)]
        d = math.dist(a, b)
        t = [(b[i] - a[i]) / d for i in range(3)]
        flat = math.hypot(t[0], t[1]) or 1.0
        s = (-t[1] / flat, t[0] / flat, 0.0) if flat > 1e-6 else (0.0, 1.0, 0.0)
        up = (t[1] * s[2] - t[2] * s[1], t[2] * s[0] - t[0] * s[2], t[0] * s[1] - t[1] * s[0])
        rings.append([tuple(q[i] + radii[k] * (s[i] * math.cos(w) + up[i] * math.sin(w))
                            for i in range(3))
                      for w in (2 * math.pi * j / n for j in range(n))])  # fmt: skip
    loft(m, rings, mat)


def wreath(m, at, u, v, big, thick, mats, n=16, k=6):
    """A ring of leaves in the plane of the unit vectors u and v (three numbers each)."""
    w = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])

    def spot(i, j):
        t, s = 2 * math.pi * i / n, 2 * math.pi * j / k
        r = thick * (1.0 + 0.22 * (-1) ** i)
        out = big + r * math.cos(s)
        return tuple(at[c] + (u[c] * math.cos(t) + v[c] * math.sin(t)) * out
                     + w[c] * r * math.sin(s) for c in range(3))  # fmt: skip

    for i in range(n):
        for j in range(k):
            m.poly([spot(i, j), spot(i + 1, j), spot(i + 1, j + 1), spot(i, j + 1)],
                   mats[i % len(mats)])  # fmt: skip


# --- the monument ---------------------------------------------------------------------------------


def square(m, c, profile, mat):
    """Square stages: (half the width, height) from below to above."""
    a = math.atan2(U[1], U[0]) + math.pi / 4
    turned(m, c, [(h * math.sqrt(2), z) for h, z in profile], mat, 4, a)


def column(m, p):
    c, z = AT, p.z(*AT)
    square(m, c, [(1.5, z - 0.3), (1.5, z + 0.1), (0.86, z + 0.1), (0.86, z + 0.36),
                  (0.62, z + 0.4), (0.56, z + 0.46), (0.54, z + 1.66), (0.66, z + 1.74),
                  (0.66, z + 1.86), (0.45, z + 1.9), (0.45, z + 2.12), (0.0, z + 2.12)],
           STONE)  # fmt: skip
    turned(m, c, [(0.42, z + 2.12), (0.44, z + 2.18), (0.4, z + 2.24), (0.35, z + 2.27),
                  (0.35, z + 2.31), (0.0, z + 2.32)], STONE, 24)  # fmt: skip
    n, rows = 40, []  # the flutes: every second point lies deeper
    for r, h in ((0.31, z + 2.31), (0.295, z + 4.2), (0.25, z + 6.34)):
        rows.append(([(c[0] + r * w * math.cos(2 * math.pi * k / n),
                       c[1] + r * w * math.sin(2 * math.pi * k / n))
                      for k in range(n) for w in (1 if k % 2 else 0.89,)], h))  # fmt: skip
    for (a, h0), (b, h1) in zip(rows, rows[1:], strict=False):
        for k in range(n):
            j = (k + 1) % n
            m.poly([(*a[k], h0), (*a[j], h0), (*b[j], h1), (*b[k], h1)], STONE)
    turned(m, c, [(0.25, z + 6.34), (0.27, z + 6.37), (0.27, z + 6.42), (0.38, z + 6.58)],
           STONE, 24)  # fmt: skip
    square(m, c, [(0.2, z + 6.58), (0.43, z + 6.58), (0.43, z + 6.78), (0.0, z + 6.8)], STONE)
    v = (-U[1], U[0])
    west = (-U[0], -U[1])
    for k, (u, out) in enumerate(((U, FRONT), (v, U), (west, v), (FRONT, west))):
        a, b = ((c[0] + out[0] * 0.55 + u[0] * s, c[1] + out[1] * 0.55 + u[1] * s)
                for s in (-0.5, 0.5))  # fmt: skip
        w = Face(m, a, b, {"cut": CUT})
        for i in range(3 if k == 0 else 9):  # the cut words, as lines
            s, end = 0.12 + 0.05 * (i * 3 % 4), 0.88 - 0.05 * (i * 5 % 4)
            top = z + 1.56 - 0.115 * i
            for j in range(7):
                long = 0.06 + 0.035 * ((i * 5 + j * 3 + k) % 4)
                if s + long > end:
                    break
                w.flat(s, s + long, top - 0.045, top, "cut", 0.012)
                s += long + 0.035
    at = (c[0] + FRONT[0] * 0.62, c[1] + FRONT[1] * 0.62, z + 0.98)
    wreath(m, at, (*U, 0.0), (0.0, 0.0, 1.0), 0.21, 0.075, [PINK, garden.BODY, WHITE, RED], 16, 5)
    figure(m, z + 6.78)


def figure(m, foot):
    """The winged woman: l metres to her left, f before her, h over the head of the column."""

    def at(s, f, h):
        return (AT[0] + U[0] * s + FRONT[0] * f, AT[1] + U[1] * s + FRONT[1] * f, foot + h)

    def body(rows, folds, deep, n=24):
        """Rings (height, middle l, f, half widths l, f, share of the folds)."""
        rings = []
        for h, ml, mf, wl, wf, share in rows:
            ring_ = []
            for i in range(n):
                t = 2 * math.pi * i / n
                r = 1 + deep * share * math.sin(folds * t + 2.2 * h)
                ring_.append(at(ml - wl * r * math.cos(t), mf + wf * r * math.sin(t), h))
            rings.append(ring_)
        if Polygon([q[:2] for q in rings[len(rings) // 2]]).exterior.is_ccw is False:
            rings = [r[::-1] for r in rings]
        loft(m, rings, BRONZE)

    body([(-0.02, 0, 0, 0.3, 0.29, 0), (0.09, 0, 0, 0.28, 0.27, 0), (0.1, 0, 0, 0.2, 0.2, 0)],
         4, 0.0, 16)  # fmt: skip
    body([(0.06, 0.06, -0.08, 0.27, 0.26, 1), (0.2, 0.05, -0.06, 0.24, 0.22, 1),
          (0.45, 0.03, -0.02, 0.2, 0.18, 1), (0.7, 0.0, 0.02, 0.19, 0.17, 0.8),
          (0.92, -0.02, 0.03, 0.2, 0.165, 0.6), (1.06, -0.02, 0.02, 0.18, 0.14, 0.4),
          (1.2, 0.0, 0.0, 0.135, 0.11, 0.3), (1.34, 0.01, 0.01, 0.16, 0.135, 0.2),
          (1.44, 0.01, 0.0, 0.175, 0.11, 0.1), (1.51, 0.01, -0.01, 0.13, 0.075, 0),
          (1.55, 0.01, 0.0, 0.055, 0.055, 0), (1.63, 0.01, 0.02, 0.05, 0.055, 0)],
         9, 0.13, 36)  # fmt: skip
    # her head, with the hair in a knot
    body([(1.6, 0.01, 0.04, 0.03, 0.04, 0), (1.64, 0.01, 0.04, 0.07, 0.08, 0),
          (1.72, 0.01, 0.02, 0.088, 0.11, 0), (1.79, 0.01, 0.0, 0.08, 0.105, 0),
          (1.84, 0.01, -0.01, 0.04, 0.06, 0)], 5, 0.0, 12)  # fmt: skip
    body([(1.67, 0.01, -0.12, 0.02, 0.02, 0), (1.72, 0.01, -0.13, 0.05, 0.05, 0),
          (1.78, 0.01, -0.12, 0.02, 0.02, 0)], 5, 0.0, 8)  # fmt: skip
    # the end of the dress that the wind takes behind her
    body([(0.1, 0.26, -0.3, 0.05, 0.03, 0), (0.25, 0.24, -0.26, 0.12, 0.06, 1),
          (0.5, 0.15, -0.16, 0.12, 0.08, 1), (0.8, 0.07, -0.08, 0.06, 0.06, 0)],
         5, 0.2, 14)  # fmt: skip
    # her right arm at the staff, her left arm bent, with the wreath
    tube(m, [at(-0.12, 0, 1.44), at(-0.25, 0.09, 1.34), at(-0.36, 0.12, 1.4),
             at(-0.4, 0.07, 1.62)], [0.06, 0.05, 0.042, 0.035], BRONZE)  # fmt: skip
    tube(m, [at(0.12, 0, 1.45), at(0.27, 0.06, 1.38), at(0.42, 0.12, 1.42), at(0.53, 0.2, 1.6),
             at(0.57, 0.22, 1.66)], [0.06, 0.05, 0.045, 0.035, 0.03], BRONZE)  # fmt: skip
    wreath(m, at(0.68, 0.24, 1.76), (*U, 0.0), (0.0, 0.0, 1.0), 0.13, 0.032, [BRONZE])
    # the flag: its staff, the cloth that hangs close to it and the corner that blows out
    tube(m, [at(-0.34, 0.06, 0.2), at(-0.4, 0.05, 1.7), at(-0.445, 0.04, 2.86)], [0.022] * 3,
         BRONZE, 6)  # fmt: skip
    turned(m, at(-0.447, 0.04, 0)[:2], [(0.01, foot + 2.82), (0.04, foot + 2.9), (0, foot + 3.05)],
           BRONZE, 6)  # fmt: skip
    body([(0.72, -0.27, -0.02, 0.03, 0.03, 0), (0.9, -0.3, -0.03, 0.09, 0.06, 1),
          (1.15, -0.37, -0.04, 0.14, 0.09, 1), (1.45, -0.43, -0.04, 0.17, 0.1, 1),
          (1.8, -0.45, -0.03, 0.165, 0.1, 1), (2.15, -0.45, 0.0, 0.135, 0.085, 1),
          (2.45, -0.45, 0.02, 0.09, 0.06, 0.8), (2.7, -0.445, 0.035, 0.045, 0.035, 0.4),
          (2.84, -0.445, 0.04, 0.024, 0.024, 0)], 6, 0.2, 22)  # fmt: skip
    body([(1.12, -0.74, -0.1, 0.03, 0.02, 0), (1.22, -0.7, -0.09, 0.1, 0.035, 1),
          (1.4, -0.6, -0.06, 0.13, 0.05, 1), (1.62, -0.5, -0.04, 0.08, 0.05, 0)],
         4, 0.2, 14)  # fmt: skip
    # her left wing opens to the side, the right one sweeps back behind the flag
    wing(m, at, [(0.04, -0.09, 1.36), (0.24, -0.15, 1.66), (0.52, -0.2, 1.84), (0.82, -0.25, 1.72),
                 (1.05, -0.29, 1.45), (1.24, -0.32, 1.12)], 1)  # fmt: skip
    wing(m, at, [(-0.03, -0.09, 1.36), (-0.2, -0.24, 1.7), (-0.42, -0.45, 1.95),
                 (-0.66, -0.68, 1.92), (-0.84, -0.88, 1.68), (-0.98, -1.04, 1.36)], -1)  # fmt: skip


def wing(m, at, spine, side):
    """A wing whose upper edge runs along `spine`; its feathers hang from it, longest in the
    middle, and end in round tips."""
    rings, n = [], 30
    for _ in range(3):  # round its corners
        cut = [tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
               for a, b in zip(spine, spine[1:], strict=False) for t in (0.25, 0.75)]  # fmt: skip
        spine = [spine[0], *cut[1:-1], spine[-1]]
    line = LineString(spine)
    chord = [0.16, 0.42, 0.62, 0.55, 0.36, 0.03]
    for k in range(n + 1):
        t = k / n
        q = line.interpolate(t, normalized=True)
        i = min(int(t * 5), 4)
        c = chord[i] + (chord[i + 1] - chord[i]) * (t * 5 - i)
        c *= 0.86 + 0.14 * abs(math.sin(t * 7.5 * math.pi))
        lean = 0.32 * c * (0.7 - t)  # the feathers spread like a fan
        thick = 0.05 * (1 - 0.75 * t)
        rows = ((0.0, 0.0), (0.12, 1.0), (0.5, 0.5), (1.0, 0.12))
        front = [(s, thick * w) for s, w in rows]
        back = [(s, -thick * w) for s, w in rows[:0:-1]]
        rings.append([at(q.x - side * lean * s, q.y + w, q.z - c * s) for s, w in front + back])
    loft(m, rings if side > 0 else [r[::-1] for r in rings], BRONZE)


# --- masts and signs ------------------------------------------------------------------------------


def unit(a, b):
    d = math.dist(a, b)
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def pole(m, p, foot, top, wide=0.13):
    """A steel pole on a square base that narrows upward; returns the ground's height."""
    z = p.z(*foot)
    turned(m, foot, [(0.4, z - 0.2), (0.38, z + 0.02), (0.27, z + 0.72), (0.0, z + 0.74)],
           ZINC, 4, math.pi / 4)  # fmt: skip
    turned(m, foot, [(wide, z + 0.7), (wide * 0.78, z + top - 0.05), (0.0, z + top)], ZINC, 12)
    return z


def head(m, at, top, look):
    """A light with three lenses that looks along the unit vector `look`, its top at `top`."""
    n, u = look, (-look[1], look[0])
    m.box(at, u, (0.17, 0.1), top - 1.05, top, YELLOW, bottom=True)
    face = (at[0] + n[0] * 0.115, at[1] + n[1] * 0.115)
    m.box(face, u, (0.19, 0.015), top - 1.07, top + 0.02, BLACK, bottom=True)
    a, b = ((face[0] + n[0] * 0.015 + u[0] * s, face[1] + n[1] * 0.015 + u[1] * s)
            for s in (-0.2, 0.2))  # fmt: skip
    w = Face(m, a, b, {"black": BLACK, **{str(i): c for i, c in enumerate(LENS)}})
    for i in range(3):
        z = top - 0.19 - 0.335 * i
        w.sheet(Polygon(ring((0.2, z), 0.115, 12)), str(i), 0.006)
        arc = [(0.2 + 0.14 * math.cos(t), z + 0.14 * math.sin(t))
               for t in (math.pi * (k / 6 * 1.2 - 0.1) for k in range(7))]  # fmt: skip
        for q, r in zip(arc, arc[1:], strict=False):  # the visor, seen from both sides
            pts = [w.at(*q, 0), w.at(*r, 0), w.at(*r, 0.17), w.at(*q, 0.2)]
            m.poly(pts, BLACK)
            m.poly(pts[::-1], BLACK)


def arm(m, foot, end, z, look, shares):
    """The double arm: two pipes that rise and meet, with struts, and the lights that hang from
    them; returns the height of the lower pipe at a share of the arm."""
    high = lambda s: z + 0.8 * (1 - (1 - s) ** 2)  # noqa: E731
    low = lambda s: high(s) - 0.12 - 0.85 * (1 - s) ** 1.3  # noqa: E731
    spot = lambda s, h: (foot[0] + (end[0] - foot[0]) * s,  # noqa: E731
                         foot[1] + (end[1] - foot[1]) * s, h)  # fmt: skip
    steps = [k / 8 for k in range(9)]
    for f in (high, low):
        tube(m, [spot(s, f(s)) for s in steps], [0.055 - 0.02 * s for s in steps], ZINC, 7)
    for s in (0.3, 0.6, 0.985):
        m.box(spot(s, 0)[:2], unit(foot, end), (0.02, 0.02), low(s), high(s), ZINC)
    for s in shares:
        q = spot(s, 0)[:2]
        m.box(q, look, (0.025, 0.025), low(s) - 0.14, low(s), ZINC)
        head(m, q, low(s) - 0.12, look)
    return low


def plate(m, at, look, wide, low, high, ink, off=0.0):
    """A sign that looks along `look`, white with a grey back; `ink(wall, middle)` writes on it."""
    u = (-look[1], look[0])
    c = (at[0] + look[0] * off, at[1] + look[1] * off)
    m.box(c, u, (wide / 2, 0.012), low, high, ZINC, bottom=True)
    a, b = ((c[0] + u[0] * s, c[1] + u[1] * s) for s in (-wide / 2, wide / 2))
    w = Face(m, a, b, {"white": WHITE, "black": BLACK, "red": RED})
    w.flat(0, wide, low, high, "white", 0.016)
    ink(w, wide / 2)


def words(lines, low, step, high=0.09, ink="black"):
    """An `ink` for plate: lines of words, the first one on top."""

    def draw(w, mid):
        for k, line in enumerate(reversed(lines)):
            write(w, line, high, mid, low + step * k, ink, 0.022)

    return draw


def no_left(low):
    """An `ink` for plate: the arrow to the left in the red ring with its bar."""

    def draw(w, mid):
        z = low + 0.38
        disc = lambda r: Polygon(ring((mid, z), r, 20))  # noqa: E731
        arrow = [(0.13, -0.2), (0.13, 0.12), (-0.08, 0.12), (-0.08, 0.2), (-0.22, 0.07),
                 (-0.08, -0.06), (-0.08, 0.03), (0.05, 0.03), (0.05, -0.2)]  # fmt: skip
        w.sheet(Polygon([(mid + a, z + b) for a, b in arrow]), "black", 0.02)
        bar = LineString([(mid - 0.22, z + 0.22), (mid + 0.22, z - 0.22)]).buffer(0.028, 1)
        w.sheet(disc(0.33).difference(disc(0.27)) | bar, "red", 0.026)

    return draw


def no_entry(low):
    """An `ink` for plate: the red disc with the white bar."""

    def draw(w, mid):
        w.sheet(Polygon(ring((mid, low + 0.38), 0.35, 20)), "red", 0.02)
        write(w, "DO NOT", 0.085, mid, low + 0.5, "white", 0.026)
        write(w, "ENTER", 0.085, mid, low + 0.18, "white", 0.026)
        w.flat(mid - 0.25, mid + 0.25, low + 0.33, low + 0.43, "white", 0.026)

    return draw


def walk_light(m, foot, z, look, button):
    """The walk signal at the side of a pole, and the button for it."""
    u = (-look[1], look[0])
    q = (foot[0] + look[0] * 0.27, foot[1] + look[1] * 0.27)
    m.box(foot, look, (0.2, 0.03), z + 2.75, z + 2.81, ZINC, bottom=True)
    m.box(q, u, (0.21, 0.09), z + 2.57, z + 2.99, YELLOW, bottom=True)
    face = (q[0] + look[0] * 0.095, q[1] + look[1] * 0.095)
    m.box(face, u, (0.18, 0.008), z + 2.6, z + 2.96, BLACK, bottom=True)
    hand = (face[0] + look[0] * 0.01 + u[0] * 0.04, face[1] + look[1] * 0.01 + u[1] * 0.04)
    m.box(hand, u, (0.07, 0.004), z + 2.68, z + 2.88, ("", "sign_d9552b", "#d9552b"))
    if button:
        m.box((foot[0] + look[0] * 0.14, foot[1] + look[1] * 0.14), u, (0.07, 0.04), z + 1.0,
              z + 1.2, BLACK, bottom=True)  # fmt: skip


def masts(m, p):
    south = (0.3, -0.954)
    # at the south tip of the wedge: its lights stop those who come from Broad Street
    foot, end = WEDGE_MAST
    z, u = pole(m, p, foot, 6.6), unit(foot, end)
    look = (u[1], -u[0])
    low = arm(m, foot, end, z + 6.2, look, (0.56, 0.95))
    q = (foot[0] + (end[0] - foot[0]) * 0.76, foot[1] + (end[1] - foot[1]) * 0.76)
    h = low(0.76)
    red = words(["NO", "TURN", "ON RED"], h - 0.66, 0.2, 0.11)
    m.box(q, look, (0.02, 0.02), h - 0.1, h + 0.05, ZINC)
    plate(m, q, look, 0.62, h - 0.76, h - 0.02, red, 0.03)
    # at the curb of the college's lawn, for Franklin Street
    foot, end = EAST_MAST
    z, u = pole(m, p, foot, 6.6), unit(foot, end)
    arm(m, foot, end, z + 6.2, (-u[1], u[0]), (0.56, 0.95))
    # at the north end of the island
    foot, end = NORTH_MAST
    z = pole(m, p, foot, 6.0)
    arm(m, foot, end, z + 5.6, south, (0.95,))
    m.box((foot[0] + south[0] * 0.15, foot[1] + south[1] * 0.15), south, (0.15, 0.03), z + 3.9,
          z + 3.96, ZINC, bottom=True)  # fmt: skip
    head(m, (foot[0] + south[0] * 0.3, foot[1] + south[1] * 0.3), z + 4.2, south)
    plate(m, foot, south, 0.66, z + 2.2, z + 2.96, no_left(z + 2.2), 0.15)
    # at the corner of the college's lawn, where Franklin Street meets Liberty Street
    foot, north = CORNER_MAST, (-south[0], -south[1])
    z = pole(m, p, foot, 6.6)
    plate(m, foot, south, 0.76, z + 4.2, z + 4.96, no_left(z + 4.2), 0.15)
    plate(m, foot, north, 0.76, z + 3.3, z + 4.06, no_entry(z + 3.3), 0.15)
    walk_light(m, foot, z, (-0.99, -0.14), True)
    # the slim post at the south tip of the island
    foot = SLIM_POST
    z = p.z(*foot)
    turned(m, foot, [(0.3, z - 0.2), (0.28, z + 0.02), (0.17, z + 0.34), (0.0, z + 0.36)],
           ZINC, 4, math.pi / 4)  # fmt: skip
    turned(m, foot, [(0.06, z + 0.3), (0.055, z + 4.4), (0.0, z + 4.43)], ZINC, 10)
    west = (-0.6, 0.8)
    out = (foot[0] + west[1] * 0.42, foot[1] - west[0] * 0.42)
    mid = ((foot[0] + out[0]) / 2, (foot[1] + out[1]) / 2)
    tube(m, [(*foot, z + 3.7), (*mid, z + 3.98), (*out, z + 4.02)], [0.03] * 3, ZINC, 6)
    head(m, out, z + 4.02, west)
    for low_, text in ((2.62, ["NO", "TURNS"]), (2.12, ["ONE", "WAY"])):
        plate(m, foot, south, 0.4, z + low_, z + low_ + 0.44,
              words(text, z + low_ + 0.08, 0.16, 0.07), 0.07)  # fmt: skip
    # the sign at the north tip of the wedge
    z = p.z(*NO_TURNS)
    turned(m, NO_TURNS, [(0.035, z - 0.2), (0.035, z + 2.75), (0.0, z + 2.76)], ZINC, 6)
    plate(m, NO_TURNS, south, 0.61, z + 2.05, z + 2.75,
          words(["NO", "TURNS"], z + 2.2, 0.24, 0.105), 0.05)  # fmt: skip
    for q in feet():
        if p.props:
            p.props.hold(*q, 0.6)
    for kind, q, way in LIGHTS:
        if p.props:
            p.props.put(kind, *q, math.atan2(way[1], way[0]), 0.4, always=True)


def feet():
    """The feet of the masts and posts that are drawn here."""
    return [WEDGE_MAST[0], EAST_MAST[0], NORTH_MAST[0], CORNER_MAST, SLIM_POST, NO_TURNS]


def college(m, p):
    """The college's board: white with a waved top, a black ring round a red B, on dark posts."""
    z, n = p.z(*BOARD), BOARD_FACE
    u, wide = (-n[1], n[0]), 1.6
    for s in (-wide / 2 + 0.06, wide / 2 - 0.06):
        m.box((BOARD[0] + u[0] * s, BOARD[1] + u[1] * s), u, (0.06, 0.06), z - 0.3, z + 1.0, BLACK)
    top = [(wide * k / 12, z + 2.72 + 0.09 * math.sin(2 * math.pi * k / 12)) for k in range(13)]
    field = Polygon([(0, z + 1.2), (wide, z + 1.2), *reversed(top)])
    band = LineString(top).buffer(0.03, 2, cap_style="flat")
    mats = {"white": WHITE, "black": BLACK, "red": RED}
    for way in (1, -1):
        a, b = ((BOARD[0] + n[0] * 0.05 * way + u[0] * s * way,
                 BOARD[1] + n[1] * 0.05 * way + u[1] * s * way)
                for s in (-wide / 2, wide / 2))  # fmt: skip
        w = Face(m, a, b, mats)
        flip = (lambda g: g) if way > 0 else mirrored(wide)
        w.raised(flip(field), "white", 0.0, -0.05)
        w.raised(flip(band), "black", 0.015, -0.05)
        w.raised(Polygon([(0, z + 0.95), (wide, z + 0.95), (wide, z + 1.2), (0, z + 1.2)]),
                 "black", 0.0, -0.05)  # fmt: skip
        c = (0.78, z + 2.07)
        big, small = (Polygon(ring(c, r, 32)) for r in (0.5, 0.42))
        gap = Polygon([c, (c[0] + 0.9, c[1] + 0.12), (c[0] + 0.9, c[1] - 0.9), (c[0], c[1] - 0.9)])
        w.sheet(big.difference(small).difference(gap), "black", 0.012)
        for t in word("B", 0.52, face="DejaVu Serif")[0]:  # it leans, as in script
            m.poly([w.at(c[0] + 0.24 * e + x - 0.06, z + 1.81 + e, 0.02) for x, e in t], RED)
        for k, letter in enumerate("BLOOMFIELD"):  # along the open part of the ring
            t = math.radians(-84 + 9.2 * k)
            for tri in word(letter, 0.062)[0]:
                m.poly([w.at(c[0] + (0.49 - e) * math.cos(t) - x * math.sin(t),
                             c[1] + (0.49 - e) * math.sin(t) + x * math.cos(t), 0.012)
                        for x, e in tri], BLACK)  # fmt: skip
        if way > 0:
            write(w, "THANK YOU", 0.075, wide / 2, z + 1.3, "black", 0.012)
            write(w, "BROOKDALE SHOPRITE", 0.085, wide / 2, z + 1.035, "white", 0.012, 0.92)


def mirrored(wide):
    """The other side of a shape on a board."""
    return lambda g: Polygon([(wide - s, z) for s, z in reversed(g.exterior.coords[:-1])])


def notice(m, p):
    """The small white board on two posts with round knobs."""
    z, n = p.z(*NOTICE), (0.8, -0.6)
    u = (-n[1], n[0])
    ends = [(NOTICE[0] + u[0] * s, NOTICE[1] + u[1] * s) for s in (-0.55, 0.55)]
    for q in ends:
        m.box(q, u, (0.045, 0.045), z - 0.2, z + 1.05, WHITE)
        turned(m, q, [(0.02, z + 1.04), (0.06, z + 1.1), (0.0, z + 1.17)], WHITE, 8)
    m.box(NOTICE, u, (0.52, 0.02), z + 0.35, z + 0.95, WHITE, bottom=True)
    for a, b in (ends, ends[::-1]):
        w = Face(m, a, b, {"green": garden.GREEN, "gold": GOLD})
        for k, (s, mat) in enumerate(((0.3, "green"), (0.38, "gold"), (0.34, "green"))):
            w.flat(0.55 - s, 0.55 + s, z + 0.76 - 0.15 * k, z + 0.84 - 0.15 * k, mat, 0.026)


# --- planting -------------------------------------------------------------------------------------


def row(m, p, a, b, half, high, mat):
    """A trimmed hedge with a soft, uneven outline from a to b, `half` its half width."""
    u, n, rings = unit(a, b), max(2, round(math.dist(a, b) / 0.36)), []
    for k in range(n + 1):
        q = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
        z, end = p.z(*q), 0.72 if k in (0, n) else 1.0
        ring_ = []
        for i in range(9):
            t = math.pi * i / 8
            w = end * (1 + 0.07 * math.sin(2.1 * k + 1.3 * i) + 0.06 * math.sin(3.7 * i - 1.1 * k))
            out = half * w * math.copysign(abs(math.cos(t)) ** 0.6, math.cos(t))
            ring_.append((q[0] + u[1] * out, q[1] - u[0] * out,
                          z - 0.05 + high * w * math.sin(t) ** 0.6))  # fmt: skip
        rings.append(ring_[::-1])
    loft(m, rings, mat)


def patch(m, p, c, r, mats, n):
    """A round bed of low flowers."""
    garden.bed(m, ring(c, r, 14), p.z)
    spots = [(c[0] + (r - 0.18) * math.sqrt((k + 0.5) / n) * math.cos(k * 2.39996),
              c[1] + (r - 0.18) * math.sqrt((k + 0.5) / n) * math.sin(k * 2.39996))
             for k in range(n)]  # fmt: skip
    garden.flowers(m, spots, p.z, mats, 0.14)


def flags(m, p):
    """Small flags in a row behind the curb on the side of Franklin Street."""
    line = LineString([(10.4, -126.6), (11.6, -130.6), (15.1, -140.6), (16.6, -145.2)])
    for k in range(10):
        q = line.interpolate(k / 9, normalized=True).coords[0]
        z, u = p.z(*q), (0.28, 0.96)
        m.box(q, u, (0.008, 0.008), z - 0.05, z + 0.62, garden.IRON)
        for way in (1, -1):
            a, b = q, (q[0] + u[0] * 0.3, q[1] + u[1] * 0.3)
            a, b = (a, b) if way > 0 else (b, a)
            w = Face(m, a, b, {"white": WHITE, "red": RED, "blue": BLUE})
            w.flat(0, 0.3, z + 0.42, z + 0.61, "white", 0.004)
            for i in range(4):
                w.flat(0, 0.3, z + 0.42 + 0.054 * i, z + 0.447 + 0.054 * i, "red", 0.007)
            s = 0.0 if way > 0 else 0.17
            w.flat(s, s + 0.13, z + 0.51, z + 0.61, "blue", 0.01)


def plant(m, p):
    ground = p.z
    # round the foot of the column: yews with flowers between them
    for k in range(8):
        t = math.atan2(U[1], U[0]) + math.pi / 4 * (k + 0.5)
        q = (AT[0] + 2.45 * math.cos(t), AT[1] + 2.45 * math.sin(t))
        garden.bush(m, q, ground(*q), 0.68, 1.15 + 0.06 * math.sin(k * 2.1), YEW)
    around = [(AT[0] + r * math.cos(t), AT[1] + r * math.sin(t))
              for r, n in ((3.3, 28), (1.95, 12))
              for t in (2 * math.pi * k / n for k in range(n))]  # fmt: skip
    garden.flowers(m, around, ground, [SCARLET, PINK, WHITE], 0.15)
    # the south part: purple-red along both curbs, green within, red and white at the tip
    garden.bed(m, [(7.6, -151.2), (9.1, -155.4), (11.5, -159.6), (14.0, -160.2), (9.6, -150.8)],
               ground)  # fmt: skip
    garden.bed(m, [(18.1, -151.5), (17.0, -151.5), (15.8, -159.8), (17.2, -160.0), (18.0, -156.0)],
               ground)  # fmt: skip
    row(m, p, (8.5, -151.3), (12.6, -159.2), 0.62, 1.0, PURPLE)
    row(m, p, (17.5, -152.0), (16.5, -159.2), 0.6, 0.95, PURPLE)
    row(m, p, (10.4, -152.4), (13.2, -157.7), 0.5, 0.75, garden.BODY)
    tip = shape(ISLAND).buffer(-0.35).intersection(box(5, -166, 20, -160.3))
    garden.in_bloom(m, list(tip.exterior.coords)[:-1], ground)
    # the north part: the trees' rings, the board, the flags, bushes at the end
    for x, y, *_ in TREES:
        garden.bed(m, ring((x, y), 0.95, 14), ground)
    notice(m, p)
    flags(m, p)
    row(m, p, (7.4, -122.4), (8.1, -124.6), 0.5, 0.75, PURPLE)
    # the wedge
    bed = [(BOARD[0] + 1.35 * math.cos(t), BOARD[1] + 0.95 * math.sin(t))
           for t in (2 * math.pi * k / 16 for k in range(16))]  # fmt: skip
    garden.bed(m, bed, ground)
    side = (0.8, 0.6)
    for k, s in enumerate((-0.95, 0.0, 0.95)):
        q = (BOARD[0] + side[0] * s - 0.25, BOARD[1] + side[1] * s + 0.3)
        garden.grass(m, q, ground(*q), 0.42, 0.85 + 0.1 * (k % 2), ("grass", "blade_7d8a4a",
                     "#7d8a4a"), ("grass", "blade_c4ab7c", "#c4ab7c"), 34)  # fmt: skip
    for c, r, mats, n in (((29.6, -171.3), 1.15, [ORANGE, GOLD], 24),
                          ((27.0, -169.9), 0.95, [GOLD, WINE], 18),
                          ((25.5, -161.6), 0.6, [WINE, ORANGE], 9)):  # fmt: skip
        patch(m, p, c, r, mats, n)


def build(m, p):
    with m.inferred():
        curb(m, p, ISLAND)
        curb(m, p, WEDGE)
        column(m, p)
        masts(m, p)
        college(m, p)
        plant(m, p)
