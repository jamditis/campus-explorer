"""The Green and the ground of the church at its north end: walks, the church's drive and forecourt,
the island of the Soldiers' and Sailors' Monument, and the monuments, stones and benches on them.

Every edge is read from the 2020 aerial (0.1 m) as straight runs and arcs; it takes the place of the
survey's outlines there, which follow the picture's cells. The Soldiers' and Sailors' Monument
(Sally James Farnham, 1912) is from a postcard, its scale from the width of its base in the aerial;
the stones, the bell and the slab are from photographs on Wikimedia Commons. UNVERIFIED: where the
stones of the memorial trees, the bell, the slab and the benches stand, and all their sizes.
"""

import math

import esplanade
from forms import turned
from openings import bar
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

# rough outlines, in the middle of the streets round them: inside, the ground is drawn anew
GREEN = [(5, -112), (30, 110), (37, 174), (88, 170), (85, 120), (78, 30), (66, -112)]
CHURCH = [(38, 173), (46, 297), (75.5, 297), (75.5, 281), (100, 281), (103.4, 254), (109.2, 246),
          (109.2, 242), (104, 230), (97, 208), (96.5, 173)]  # fmt: skip
WALKS = [  # width, line
    # beside Broad Street
    (1.9, [(36.4, 161.0), (33.2, 118.0), (30.6, 95.0), (28.0, 62.0), (25.0, 30.0), (21.8, -2.0),
           (19.0, -25.0), (16.3, -52.0)]),
    (2.6, [(16.4, -51.0), (13.9, -70.0), (12.8, -84.0), (12.6, -92.0)]),
    # beside Park Place
    (1.6, [(83.4, 164.0), (82.4, 150.0), (79.9, 105.0), (76.7, 75.0), (73.9, 44.0), (71.6, 20.0)]),
    (2.8, [(71.6, 22.0), (69.4, -9.0), (66.2, -30.0), (64.6, -50.0), (62.9, -75.0),
           (61.0, -104.5)]),
    (1.6, [(21.5, -103.8), (61.0, -106.9)]),  # beside Liberty Street
    # across it
    (1.4, [(33.0, 114.5), (41.0, 100.0), (47.0, 88.0), (52.2, 77.5), (55.8, 71.0), (63.8, 54.6),
           (72.8, 41.0)]),
    (1.3, [(24.9, 27.3), (72.0, 22.7)]),
    (1.6, [(17.6, -90.0), (27.2, -74.0), (42.0, -42.4), (46.2, -34.0), (56.6, -14.4), (62.2, -3.4),
           (68.8, 10.0)]),
    # the church: beside Broad Street, beside its drive, across its lawn
    (1.3, [(41.6, 183.0), (42.8, 206.0), (44.6, 228.0), (46.5, 248.0), (48.6, 266.0), (50.2, 280.0),
           (51.8, 298.0)]),
    (1.4, [(43.0, 179.2), (97.0, 174.9)]),
    (1.8, [(72.3, 251.5), (72.3, 281.0)]),
    (1.6, [(72.3, 280.5), (72.5, 283.0), (71.6, 286.0), (71.5, 291.0), (72.6, 294.0)]),
    (1.2, [(43.6, 216.4), (52.4, 218.4), (66.0, 223.4), (79.0, 227.8), (90.6, 231.2),
           (95.2, 241.0)]),
    (1.4, [(78.7, 226.8), (70.8, 216.0), (45.4, 184.4)]),
    (1.7, [(101.0, 254.0), (101.8, 279.0)]),
]  # fmt: skip
CORNERS = [
    [(11.2, -86.0), (14.2, -86.0), (20.4, -87.6), (17.0, -97.0), (22.4, -102.6), (22.0, -105.4),
     (17.0, -105.6), (12.0, -101.0)],  # the corner of Broad and Liberty Streets
    [(64.4, 5.2), (71.0, 5.2), (71.4, 13.0), (68.6, 13.0)],
    [(68.0, 43.0), (74.8, 43.6), (74.0, 37.6), (71.6, 38.4)],
    [(32.0, 110.4), (34.2, 110.4), (34.2, 117.6), (32.4, 117.6)],
    [(24.4, 25.0), (27.6, 26.6), (27.8, 28.0), (25.2, 30.0)],
    [(39.8, 176.8), (47.4, 176.8), (47.4, 180.0), (43.0, 180.4), (42.6, 186.0), (40.4, 186.0)],
    [(40.4, 166.8), (47.6, 166.8), (47.6, 169.4), (40.4, 169.4)],
]  # fmt: skip
DRIVE = 6.9, [(42.0, 223.6), (50.6, 227.8), (57.6, 234.4), (62.6, 242.4), (65.6, 251.0),
              (66.9, 260.0), (66.8, 272.0), (66.0, 286.0), (65.6, 300.0)]  # fmt: skip
ISLAND = [(6.4, -119.0), (7.6, -118.0), (9.0, -118.4), (10.2, -125.0), (13.0, -132.4),
          (16.2, -141.0), (18.6, -149.6), (18.2, -154.0), (15.6, -159.4), (13.6, -160.2),
          (10.6, -157.4), (7.6, -150.0), (6.3, -141.0), (6.2, -130.0)]  # fmt: skip
OLD_ISLAND = box(4.0, -160.5, 21.5, -131.5)  # where the map has it
SOLDIERS = (12.3, -148.6)
POLE = (37.0, -88.0)

STONE = ("", "stone_b5b1a8", "#b5b1a8")
BRONZE = ("metal", "trim_6b5136", "#6b5136")
GREENED = ("metal", "trim_6f8f7e", "#6f8f7e")
SLAB = ("", "stone_33383a", "#33383a")
PLATE = ("metal", "trim_4a3a28", "#4a3a28")
PAINT = ("", "trim_f1eee6", "#f1eee6")
RUBBLE = ("stone", "wall_stone_6d6158", "#6d6158")
CAP = ("concrete", "trim_77736c", "#77736c")
PAVER = ("brick", "wall_brick_84594b", "#84594b")
ROCKS = ["#8b8478", "#8d6f68", "#9b978d", "#7b6a64", "#93897a"]


def bend(line, r=5.0):
    """A line of points with its corners rounded to arcs."""
    out = [line[0]]
    for a, b, c in zip(line, line[1:], line[2:], strict=False):
        d0, d1 = math.dist(a, b), math.dist(b, c)
        k = min(r, d0 / 2.2, d1 / 2.2)
        p = [b[i] + (a[i] - b[i]) * k / d0 for i in (0, 1)]
        q = [b[i] + (c[i] - b[i]) * k / d1 for i in (0, 1)]
        for t in (0.0, 0.25, 0.5, 0.75, 1.0):
            out.append(tuple((1 - t) ** 2 * p[i] + 2 * t * (1 - t) * b[i] + t * t * q[i]
                             for i in (0, 1)))  # fmt: skip
    return [*out, line[-1]]


def ribbon(wide, line, r=5.0):
    return LineString(bend(line, r)).buffer(wide / 2, cap_style="flat", join_style="mitre")


def forecourt():
    """The church's concrete forecourt: a round before the tower, a walk along the front, two walks
    to the east, the stub of the old way south."""
    round_ = Point(85.6, 255.0).buffer(10.9, 24).intersection(box(70, 240, 97, 253.8))
    parts = [round_, box(71.4, 250.8, 99.0, 252.9), box(83.2, 238.9, 86.4, 247.0),
             ribbon(2.0, [(91.0, 247.6), (95.0, 244.4), (101.8, 238.8)]),
             ribbon(1.0, [(97.0, 243.9), (109.4, 243.1)]),
             ribbon(0.8, [(104.6, 243.4), (104.6, 238.0)]),
             ribbon(1.6, [(97.0, 249.0), (99.0, 251.6), (101.0, 255.4)], 2.0),
             Polygon([(95.0, 245.6), (99.6, 246.0), (99.0, 252.0), (95.0, 252.6)]),
             box(72.0, 278.6, 79.0, 280.6), Point(101.2, 280.2).buffer(2.3, 12)]  # fmt: skip
    old = ribbon(2.9, [(84.8, 239.2), (84.8, 228.6)])
    whole = unary_union(parts).buffer(0.7).buffer(-0.7)
    rings = [h for g in getattr(whole, "geoms", [whole]) for h in g.interiors]
    small = [Polygon(h) for h in rings if Polygon(h).area < 4]
    return unary_union([whole, old, *small])


def arc(c, r, a0, a1, wide):
    pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / 8)),
            c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / 8)))
           for k in range(9)]  # fmt: skip
    return LineString(pts).buffer(wide / 2, cap_style="flat")


def walks():
    corner = arc((43.4, 160.4), 7.0, 180, 92, 1.9)  # Broad Street and Belleville Avenue
    north = ribbon(1.5, [(43.0, 167.4), (80.0, 164.6), (84.0, 163.4)], 3.0)
    lines = [ribbon(*w) for w in WALKS]
    return unary_union([corner, north, *lines, *[Polygon(c) for c in CORNERS], forecourt()])


def redraw(p, d):
    """The ground of the green, the church and the island in place of the survey's; and the trees
    that stood on a walk a step aside."""
    island = Polygon(ISLAND).buffer(-0.5).buffer(0.5, 8)
    d["road"] = d["road"].union(OLD_ISLAND).difference(island)
    area = unary_union([Polygon(GREEN), Polygon(CHURCH)]).difference(d["road"])
    paved = walks().intersection(area)
    drive = ribbon(*DRIVE).intersection(area).difference(paved)
    for k in ("lawn", "pave", "stall", "lot", "yard"):
        d[k] = d[k].difference(unary_union([area, OLD_ISLAND, island]))
    d["pave"], d["yard"] = d["pave"].union(paved), d["yard"].union(drive)
    d["lawn"] = unary_union([d["lawn"], area.difference(paved.union(drive)), island])
    hard = paved.union(drive)
    rows = []
    for t in p.d["trees"]:
        q = Point(t[0], t[1])
        if hard.buffer(0.5).contains(q):
            near = hard.buffer(0.8).boundary
            q = near.interpolate(near.project(q))
        if not OLD_ISLAND.contains(q):  # the island has one tree, at its north end
            rows.append([round(q.x, 2), round(q.y, 2), *t[2:]])
    rows.append([8.8, -128.0, 5.2, 2.6, 0])
    p.d["trees"] = rows
    return d


def square(m, c, u, profile, mat):
    """Square stages: (half the width, height) from below to above."""
    a = math.atan2(u[1], u[0]) + math.pi / 4
    turned(m, c, [(h * math.sqrt(2), z) for h, z in profile], mat, 4, a)


def soldiers(m, p):
    """A stepped granite base, a fluted column and the bronze woman with the flag."""
    c, z, u = SOLDIERS, p.z(*SOLDIERS), (0.98, 0.2)
    square(m, c, u, [(1.6, z - 0.3), (1.6, z + 0.34), (1.0, z + 0.34), (1.0, z + 0.58),
                     (0.8, z + 0.58), (0.74, z + 0.84), (0.53, z + 0.88), (0.5, z + 1.72),
                     (0.6, z + 1.78), (0.6, z + 1.92), (0.42, z + 2.0), (0.42, z + 2.14),
                     (0.0, z + 2.14)], STONE)  # fmt: skip
    turned(m, c, [(0.38, z + 2.14), (0.38, z + 2.24), (0.3, z + 2.32)], STONE, 20)
    n = 40  # the flutes: every second point lies deeper
    rows = []
    for r, h in ((0.29, z + 2.32), (0.275, z + 4.2), (0.235, z + 6.45)):
        rows.append(([(c[0] + (r if k % 2 else r * 0.9) * math.cos(2 * math.pi * k / n),
                       c[1] + (r if k % 2 else r * 0.9) * math.sin(2 * math.pi * k / n))
                      for k in range(n)], h))  # fmt: skip
    for (a, h0), (b, h1) in zip(rows, rows[1:], strict=False):
        for k in range(n):
            j = (k + 1) % n
            m.poly([(*a[k], h0), (*a[j], h0), (*b[j], h1), (*b[k], h1)], STONE)
    square(m, c, u, [(0.24, z + 6.45), (0.36, z + 6.62), (0.42, z + 6.64), (0.42, z + 6.8),
                     (0.0, z + 6.8)], STONE)  # fmt: skip
    f = z + 6.8
    turned(m, c, [(0.27, f), (0.25, f + 0.12), (0.2, f + 0.35), (0.24, f + 0.7), (0.17, f + 1.02),
                  (0.2, f + 1.3), (0.1, f + 1.47), (0.06, f + 1.52), (0.1, f + 1.6),
                  (0.1, f + 1.72), (0.0, f + 1.8)], BRONZE, 10)  # fmt: skip
    west, side = (-0.98, -0.2), (-0.2, 0.98)
    at = lambda a, b, h: (c[0] + west[0] * a + side[0] * b,  # noqa: E731
                          c[1] + west[1] * a + side[1] * b, f + h)  # fmt: skip
    bar(m, at(0.05, 0.16, 1.32), at(0.25, 0.55, 1.5), 0.045, BRONZE)  # the arm with the wreath
    bar(m, at(0.25, 0.55, 1.5), at(0.3, 0.8, 1.62), 0.035, BRONZE)
    wreath = [(0.05, f + 1.58), (0.13, f + 1.62), (0.05, f + 1.66)]
    turned(m, at(0.3, 0.86, 0)[:2], wreath, BRONZE, 8)
    bar(m, at(0.05, -0.16, 1.3), at(0.1, -0.34, 1.12), 0.045, BRONZE)
    bar(m, at(0.12, -0.42, 0.4), at(0.1, -0.2, 2.5), 0.022, BRONZE)  # the staff, and the flag on it
    fold = []
    for k in range(6):
        s = k / 5
        out = 0.3 + 0.36 * math.sin(math.pi * min(s + 0.15, 1))
        fold.append((at(0.1 - 0.06 * s, -0.22 - 0.02 * s, 2.35 - 1.5 * s),
                     at(0.02 + 0.09 * (k % 2), -out, 2.0 - 1.7 * s)))  # fmt: skip
    for (a, b), (e, g) in zip(fold, fold[1:], strict=False):
        m.poly([a, b, g, e], BRONZE)
        m.poly([e, g, b, a], BRONZE)


def boulder(m, p, at, size, turn, mat, seed=1):
    """A field stone `size` = (length, depth, height), each its own shape by its seed."""
    z, n, rows = p.z(*at), 11, 5
    ca, sa = math.cos(turn), math.sin(turn)

    def q(i, k):
        t, up = 2 * math.pi * i / n, math.pi / 2 * k / rows
        w = 1 + 0.13 * math.sin(3.1 * i + 1.7 * seed + 0.9 * k)
        w += 0.07 * math.sin(5.3 * i * seed + k)
        r = math.cos(up) ** 0.55 * w if k < rows else 0.0
        a, b = r * math.cos(t) * size[0] / 2, r * math.sin(t) * size[1] / 2
        h = size[2] * math.sin(up) ** 0.8 * (1 + 0.06 * math.sin(2.3 * i + seed) * (k < rows))
        return (at[0] + a * ca - b * sa, at[1] + a * sa + b * ca, z - 0.08 + h)

    for k in range(rows):
        for i in range(n):
            j = (i + 1) % n
            face = [q(i, k), q(j, k), q(j, k + 1), q(i, k + 1)]
            m.poly(face if k < rows - 1 else [face[0], face[1], q(0, rows)], mat)


def plaque(m, p, at, face, wide, high, low, lean, mat, thick=0.03):
    """A bronze plate that looks the way `face` (radians), its foot `low` over the ground at `at`,
    leaning back by `lean` metres over its height."""
    f = (math.cos(face), math.sin(face))
    u, z = (-f[1], f[0]), p.z(*at) + low
    pt = lambda s, h, o: (at[0] + u[0] * s + f[0] * (o - lean * h / high),  # noqa: E731
                          at[1] + u[1] * s + f[1] * (o - lean * h / high), z + h)  # fmt: skip
    w = wide / 2
    ring = [(-w, 0), (w, 0), (w, high), (-w, high)]
    m.poly([pt(s, h, thick) for s, h in ring], mat)
    for (a, b), (c, d) in zip(ring, ring[1:] + ring[:1], strict=True):
        m.poly([pt(a, b, -0.05), pt(c, d, -0.05), pt(c, d, thick), pt(a, b, thick)], mat)


def flagpole(m, p):
    """The white pole on the green with the stone of 11 September 2001 at its foot."""
    x, y = POLE
    z = p.z(x, y)
    turned(m, POLE, [(0.75, z - 0.1), (0.75, z + 0.1), (0.24, z + 0.12), (0.24, z + 0.5),
                     (0.17, z + 0.54), (0.14, z + 6.0), (0.07, z + 13.4), (0.0, z + 13.4)],
           PAINT, 14)  # fmt: skip
    turned(m, POLE, [(0.0, z + 13.4), (0.13, z + 13.55), (0.0, z + 13.7)],
           ("metal", "trim_c79a3a", "#c79a3a"), 10)  # fmt: skip
    colours = (("", "flag_a8222e", "#a8222e"), PAINT)
    way, tall, long = (0.82, 0.57), 1.8, 3.2
    for i in range(13):
        for k in range(8):
            s0, s1 = long * k / 8, long * (k + 1) / 8
            if i < 7 and k < 3:
                mat = ("", "flag_27305c", "#27305c")
            else:
                mat = colours[i % 2]
            quad = []
            for s, h in ((s0, i + 1), (s1, i + 1), (s1, i), (s0, i)):
                w, t = 0.16 * math.sin(s * 2.6) * min(1.0, s), s + 0.1
                quad.append((x + way[0] * t - way[1] * w, y + way[1] * t + way[0] * w,
                             z + 13.2 - tall * h / 13 - 0.12 * s))  # fmt: skip
            m.poly(quad, mat)
            m.poly(quad[::-1], mat)
    c = (x - 0.75, y - 0.95)
    m.box(c, (0.79, -0.62), (0.52, 0.11), z - 0.1, z + 0.72, ("", "stone_a9a9a6", "#a9a9a6"))


def bell(m, p, at, face):
    """The bell of the German Presbyterian Church between two stone piers on a round brick step."""
    f = (math.cos(face), math.sin(face))
    u, z = (-f[1], f[0]), p.z(*at)
    turned(m, at, [(1.5, z - 0.1), (1.5, z + 0.14), (1.22, z + 0.14), (1.22, z + 0.28)], PAVER, 28)
    turned(m, at, [(1.22, z + 0.28), (0.0, z + 0.3)], CAP, 28)
    for k in (-1, 1):
        for d, half, top in ((1.02, 0.3, 1.75), (1.52, 0.3, 0.95)):
            c = (at[0] + u[0] * k * d, at[1] + u[1] * k * d)
            m.box(c, u, (half, 0.34), z - 0.2, z + top, RUBBLE)
            m.box(c, u, (half + 0.05, 0.4), z + top, z + top + 0.09, CAP, True)
        c = (at[0] + u[0] * k * 1.02 + f[0] * 0.34, at[1] + u[1] * k * 1.02 + f[1] * 0.34)
        plaque(m, p, c, face, 0.44, 0.4, 1.2, 0.0, PLATE)
    turned(m, at, [(0.6, z + 0.78), (0.58, z + 0.84), (0.47, z + 1.05), (0.4, z + 1.4),
                   (0.36, z + 1.66), (0.2, z + 1.78), (0.0, z + 1.8)], GREENED, 20)  # fmt: skip
    turned(m, at, [(0.0, z + 0.95), (0.6, z + 0.78)], PLATE, 20)
    m.box(at, u, (0.75, 0.05), z + 1.8, z + 1.92, PLATE, True)


def slab(m, p, at, face):
    """The black granite slab of VFW Post 711 with its bronze table."""
    f = (math.cos(face), math.sin(face))
    u, z = (-f[1], f[0]), p.z(*at)
    m.box(at, u, (0.75, 0.3), z - 0.2, z + 0.12, CAP)
    w = 0.56
    shape = [(-w, 0.12), (w, 0.12), (w, 1.75), (0.38, 1.82), (0.24, 1.98), (-0.24, 1.98),
             (-0.38, 1.82), (-w, 1.75)]  # fmt: skip
    pt = lambda s, h, o: (at[0] + u[0] * s + f[0] * o,  # noqa: E731
                          at[1] + u[1] * s + f[1] * o, z + h)  # fmt: skip
    m.poly([pt(s, h, 0.12) for s, h in shape], SLAB)
    m.poly([pt(s, h, -0.12) for s, h in shape[::-1]], SLAB)
    for (a, b), (c, d) in zip(shape, shape[1:] + shape[:1], strict=True):
        m.poly([pt(a, b, -0.12), pt(c, d, -0.12), pt(c, d, 0.12), pt(a, b, 0.12)], SLAB)
    plaque(m, p, (at[0] + f[0] * 0.12, at[1] + f[1] * 0.12), face, 0.8, 0.95, 0.25, 0.0, PLATE)


STONES = [
    (30.5, 41.0),
    (40.0, -18.0),
    (66.0, -18.0),
    (33.0, -57.0),
    (45.0, -74.0),
    (47.0, 112.0),
    (55.0, 77.0),
    (62.0, 40.0),
]  # fmt: skip  a memorial tree near each
BENCHES = [(2, 0.3, 1), (5, 0.25, 1), (5, 0.5, -1), (5, 0.78, 1), (7, 0.12, 1), (7, 0.3, -1),
           (7, 0.48, 1), (7, 0.66, -1), (7, 0.84, 1), (6, 0.3, 1), (6, 0.72, -1)]  # fmt: skip


def build(m, p):
    with m.inferred():
        soldiers(m, p)
        flagpole(m, p)
        brown = ("concrete", "rock_85796a", "#85796a")
        boulder(m, p, (23.4, -94.2), (1.9, 1.1, 1.45), 2.3, brown, 2)  # Joseph Bloomfield, 1928
        plaque(m, p, (22.87, -94.82), math.radians(-131), 0.95, 0.8, 0.28, 0.24, GREENED)
        bell(m, p, (53.4, -141.5), math.pi)
        slab(m, p, (38.4, -128.6), math.radians(150))
        for i, s in enumerate(STONES):
            x, y = min(((t[0], t[1]) for t in p.d["trees"]), key=lambda t, s=s: math.dist(t, s))
            a = math.radians(-100 + 40 * math.sin(i * 2.1))
            at = (x + 1.35 * math.cos(a), y + 1.35 * math.sin(a))
            c = ROCKS[i % len(ROCKS)]
            rock = ("concrete", "rock_" + c[1:], c)
            boulder(m, p, at, (0.95, 0.7, 0.42), a + math.pi / 2, rock, i + 1)
            foot = (at[0] + 0.43 * math.cos(a), at[1] + 0.43 * math.sin(a))
            plaque(m, p, foot, a, 0.36, 0.26, 0.1, 0.16, GREENED if i % 2 else PLATE)
        for i, share, side in BENCHES:
            wide, line = WALKS[i]
            g = LineString(line)
            a, b = (g.interpolate(share + e, normalized=True) for e in (-0.002, 0.002))
            d = a.distance(b)
            u = ((b.x - a.x) / d * side, (b.y - a.y) / d * side)
            off = wide / 2 + 0.55
            esplanade.bench(m, p, (a.x - u[1] * off, a.y + u[0] * off), u)
