"""The Green and the ground of the church at its north end: walks, the church's drive and forecourt,
the monuments, stones and benches on them (the Soldiers' and Sailors' Monument: monument.py).

Every edge is read from the 2020 aerial (0.1 m) as straight runs and arcs; it takes the place of the
survey's outlines there, which follow the picture's cells. The stones and the slab
are from photographs on Wikimedia Commons. UNVERIFIED: where the stones of the memorial trees, the
slab and the benches stand, and all their sizes.
"""

import math

import esplanade
import garden
import looks
import monument
from forms import turned
from openings import Face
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
    # the church: beside Broad Street, beside its drive, the walks east of it
    (1.3, [(41.6, 183.0), (42.8, 206.0), (44.6, 228.0), (46.5, 248.0), (48.6, 266.0), (50.2, 280.0),
           (51.8, 298.0)]),
    (1.4, [(43.0, 179.2), (97.0, 174.9)]),
    (1.8, [(72.3, 251.5), (72.3, 281.0)]),
    (1.6, [(72.3, 280.5), (72.5, 283.0), (71.6, 286.0), (71.5, 291.0), (72.6, 294.0)]),
    (1.7, [(101.0, 254.0), (101.8, 279.0)]),
]  # fmt: skip
CORNERS = [
    [(11.2, -83.0), (15.0, -82.5), (21.6, -81.6), (23.9, -83.2), (21.6, -91.0), (21.2, -97.0),
     (22.4, -102.6), (22.0, -105.4),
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
POLE = (37.0, -88.0)
WAR = (28.6, 12.8)  # the war monument
SPRUCE = (52.0, 33.0)
# flowering cherries (pink in the aerial of April 2020) and blue spruces: where each crown stands in
# that picture, its radius, and its height (UNVERIFIED)
SEEN = [(46.0, 32.0, 7.6, 9.0, "Cherry"), (36.5, -101.0, 4.4, 6.5, "Cherry"),
        (45.0, -89.5, 2.4, 4.0, "Cherry"), (81.3, 162.5, 3.4, 5.5, "Cherry"),
        (98.4, 230.5, 7.0, 8.5, "Cherry"), (68.5, 293.2, 5.2, 7.0, "Cherry"),
        (65.6, 14.6, 2.3, 7.0, "BlueSpruce"), (50.2, -9.8, 3.4, 11.0, "BlueSpruce"),
        (46.0, -73.8, 2.2, 6.5, "BlueSpruce"), (68.3, 150.2, 2.2, 6.0, "BlueSpruce")]  # fmt: skip

GREENED = ("metal", "trim_6f8f7e", "#6f8f7e")
SLAB = ("", "stone_33383a", "#33383a")
PLATE = ("metal", "trim_4a3a28", "#4a3a28")
BRONZE = ("metal", "trim_8a6a3c", "#8a6a3c")
IRON = ("metal", "trim_1f2123", "#1f2123")
METER = ("metal", "trim_8d9296", "#8d9296")
RED = ("", "trim_b8323a", "#b8323a")
GRANITE = ("concrete", "stone_c4c2bb", "#c4c2bb")
PAINT = ("", "trim_f1eee6", "#f1eee6")
CAP = ("concrete", "trim_77736c", "#77736c")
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
    to the east, the broad straight walk south to Beach Street."""
    round_ = Point(85.6, 255.0).buffer(10.9, 24).intersection(box(70, 240, 97, 253.8))
    parts = [round_, box(71.4, 250.8, 99.0, 252.9), box(83.2, 238.9, 86.4, 247.0),
             ribbon(2.0, [(91.0, 247.6), (95.0, 244.4), (101.8, 238.8)]),
             ribbon(1.0, [(97.0, 243.9), (109.4, 243.1)]),
             ribbon(0.8, [(104.6, 243.4), (104.6, 238.0)]),
             ribbon(1.6, [(97.0, 249.0), (99.0, 251.6), (101.0, 255.4)], 2.0),
             Polygon([(95.0, 245.6), (99.6, 246.0), (99.0, 252.0), (95.0, 252.6)]),
             box(72.0, 278.6, 79.0, 280.6), Point(101.2, 280.2).buffer(2.3, 12)]  # fmt: skip
    south = [ribbon(3.0, [(84.8, 239.4), (84.8, 175.6)]),
             Polygon([(81.0, 175.9), (88.6, 175.3), (86.3, 180.6), (83.3, 180.6)]),
             Polygon([(83.3, 236.0), (86.3, 236.0), (87.6, 240.6), (82.0, 240.6)])]  # fmt: skip
    whole = unary_union(parts).buffer(0.7).buffer(-0.7)
    rings = [h for g in getattr(whole, "geoms", [whole]) for h in g.interiors]
    small = [Polygon(h) for h in rings if Polygon(h).area < 4]
    return unary_union([whole, *south, *small])


def arc(c, r, a0, a1, wide):
    pts = [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * k / 8)),
            c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * k / 8)))
           for k in range(9)]  # fmt: skip
    return LineString(pts).buffer(wide / 2, cap_style="flat")


def walks():
    corner = arc((43.4, 160.4), 7.0, 180, 92, 1.9)  # Broad Street and Belleville Avenue
    north = ribbon(1.5, [(43.0, 167.4), (80.0, 164.6), (84.0, 163.4)], 3.0)
    lines = [ribbon(*w) for w in WALKS]
    pads = [Polygon(pad(*b)) for b in BENCHES if b[0] < 2]
    return unary_union([corner, north, *lines, *pads, *[Polygon(c) for c in CORNERS], forecourt()])


def seat(i, share, side):
    """The middle of a bench beside walk `i` and the way along it; it looks at the walk."""
    wide, line = WALKS[i]
    g = LineString(line)
    a, b = (g.interpolate(share + e, normalized=True) for e in (-0.002, 0.002))
    d = a.distance(b)
    u = ((b.x - a.x) / d * side, (b.y - a.y) / d * side)
    off = wide / 2 + 0.55
    return (a.x - u[1] * off, a.y + u[0] * off), u


def pad(i, share, side):
    """The concrete under a bench that looks at Broad Street."""
    (x, y), u = seat(i, share, side)
    return [(x + u[0] * s - u[1] * t, y + u[1] * s + u[0] * t)
            for s, t in ((-1.15, -0.8), (1.15, -0.8), (1.15, 0.5), (-1.15, 0.5))]  # fmt: skip


# kinds of the green's trees, how high and how wide each is beside the survey's crown (UNVERIFIED)
PARK = [("PinOak", 1.1, 0.95), ("SugarMaple", 1, 1), ("LondonPlane", 1.12, 1.1),
        ("AmericanBeech", 1, 0.95), ("HoneyLocust", 0.92, 1), ("RedMaple", 0.85, 0.85),
        ("TulipPoplar", 1.25, 0.8), ("Sweetgum", 1.02, 0.75), ("WhitePine", 1.1, 0.7),
        ("Cherry", 0.6, 0.72)]  # fmt: skip


def grown(trees):
    """The trees of the green: few old ones with broad crowns, open lawn between them, a spruce in
    the middle. A tree less than 9 m from a higher one is not drawn (UNVERIFIED which)."""
    ring, keep, rest = Polygon(GREEN), [], []
    for t in sorted(trees, key=lambda t: -t[2]):
        if not ring.contains(Point(t[0], t[1])):
            rest.append(t)
        elif t[2] > 7 and all(math.dist(t[:2], k[:2]) > 9 for k in [*keep, [*SPRUCE], [*WAR]]):
            keep.append([t[0], t[1], max(t[2], 13.0), max(4.6, min(8.5, t[2] * 0.36)), *t[4:]])
    # an old park has many kinds: each the one that those round it have not
    for i, t in enumerate(keep):
        near = [k[4] for k in sorted(keep[:i], key=lambda k, t=t: math.dist(t[:2], k[:2]))[:5]]
        kind, k, wide = next(q for q in PARK[i % len(PARK) :] + PARK if q[0] not in near)
        t[2:5] = [round(t[2] * k, 1), round(t[3] * wide, 1), kind]
    return rest + keep


def redraw(p, d):
    """The ground of the green, the church and the island in place of the survey's; and the trees
    that stood on a walk a step aside."""
    island, old = monument.shape(monument.ISLAND), monument.OLD_ISLAND
    d["road"] = d["road"].union(old).difference(island)
    area = unary_union([Polygon(GREEN), Polygon(CHURCH)]).difference(d["road"])
    paved = walks().intersection(area)
    drive = ribbon(*DRIVE).intersection(area).difference(paved)
    for k in ("lawn", "pave", "stall", "lot", "yard"):
        d[k] = d[k].difference(unary_union([area, old, island]))
    d["pave"], d["yard"] = d["pave"].union(paved), d["yard"].union(drive)
    d["lawn"] = unary_union([d["lawn"], area.difference(paved.union(drive)), island])
    hard = paved.union(drive)
    rows = []
    for t in grown(p.d["trees"]):
        q = Point(t[0], t[1])
        if hard.buffer(0.5).contains(q):
            near = hard.buffer(0.8).boundary
            q = near.interpolate(near.project(q))
        if not old.contains(q):
            rows.append([round(q.x, 2), round(q.y, 2), *t[2:]])
    rows += [[*t, 0] for t in monument.TREES]
    rows.append([*SPRUCE, 11.0, 3.4, "NorwaySpruce"])  # its kind was seen
    rows.append([33.6, -92.0, 4.6, 1.9, 0])  # the small trimmed one at the pole
    far = lambda t: all(math.dist(t[:2], q[:2]) > max(3.0, 0.8 * q[2]) for q in SEEN)  # noqa: E731
    p.d["trees"] = [t for t in rows if far(t)]
    p.d["trees"] += [[x, y, high, r, kind] for x, y, r, high, kind in SEEN]
    return d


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


def black_flag(m, p, at, high, size=1.0, colour="#1d1e20"):
    """A plain flag, `high` its upper edge over the ground: black, as a rule."""
    (x, y), z, cloth = at, p.z(*at), looks.paint(colour, "metal")
    way, long, tall = (0.82, 0.57), 1.5 * size, 0.85 * size
    for k in range(6):
        quad = []
        for s, h in ((long * k / 6, tall), (long * (k + 1) / 6, tall), (long * (k + 1) / 6, 0),
                     (long * k / 6, 0)):  # fmt: skip
            v, t = 0.1 * math.sin(s * 3.2) * min(1.0, s), s + 0.1
            quad.append((x + way[0] * t - way[1] * v, y + way[1] * t + way[0] * v,
                         z + high - h - 0.12 * s))  # fmt: skip
        m.poly(quad, cloth)
        m.poly(quad[::-1], cloth)


def flagpole(m, p, at=POLE, top=13.4, size=1.0, fly=0.2, steel=None):
    """A white pole (or one of `steel`) with the flag, `top` metres high; the flag hangs `fly` under
    the top, None: no flag. On the green also the stone of 11 September 2001 at its foot."""
    x, y = at
    z = p.z(x, y)
    foot = 0.3 if at == POLE else 0.75
    turned(m, at, [(foot, z - 0.1), (foot, z + 0.1), (0.24, z + 0.12), (0.24, z + 0.5),
                     (0.17, z + 0.54), (0.14, z + 6.0), (0.07, z + top), (0.0, z + top)]
           if not steel else [(0.16, z - 0.1), (0.16, z + 0.06), (0.075, z + 0.08), (0.07, z + 2.5),
                              (0.04, z + top), (0.0, z + top)],
           steel or PAINT, 14)  # fmt: skip
    turned(m, at, [(0.0, z + top), (0.13, z + top + 0.15), (0.0, z + top + 0.3)],
           ("metal", "trim_c79a3a", "#c79a3a"), 10)  # fmt: skip
    if fly is None:
        return
    colours = (("", "flag_a8222e", "#a8222e"), PAINT)
    way, tall, long = (0.82, 0.57), 1.8 * size, 3.2 * size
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
                             z + top - fly - tall * h / 13 - 0.12 * s))  # fmt: skip
            m.poly(quad, mat)
            m.poly(quad[::-1], mat)
    if at != POLE:
        return
    ring = [(x + 1.7 * math.cos(math.pi * k / 10), y + 1.7 * math.sin(math.pi * k / 10))
            for k in range(20)]  # fmt: skip
    garden.bed(m, ring, p.z, 0.1)
    spots = [(x + r * math.cos(2.4 * k), y + r * math.sin(2.4 * k))
             for k, r in enumerate([0.5 + 0.024 * j for j in range(46)])]  # fmt: skip
    garden.flowers(m, spots, p.z, [garden.BODY, PAINT, garden.BODY, RED], 0.17)
    c = (x - 1.1, y - 1.4)
    m.box(c, (0.79, -0.62), (0.52, 0.11), z - 0.1, z + 0.72, ("", "stone_a9a9a6", "#a9a9a6"))


def slab(m, p, at, face):
    """The dark stone of VFW Post 711 with raised shoulders, the seals of the services in a row and
    a bronze plate under them, and beside it three poles of steel in one bed of bark: a black flag,
    the highest with the flag well below its top, and a yellow one."""
    f = (math.cos(face), math.sin(face))
    u, z = (-f[1], f[0]), p.z(*at)
    pt = lambda s, h, o: (at[0] + u[0] * s + f[0] * o,  # noqa: E731
                          at[1] + u[1] * s + f[1] * o, z + h)  # fmt: skip
    there = lambda s, o: pt(s, 0, o)[:2]  # noqa: E731
    turns = [math.tau * k / 24 for k in range(24)]
    garden.bed(m, [there(4.6 * math.cos(t) + 1.9, 1.35 * math.sin(t) - 0.1) for t in turns],
               p.z, 0.05)  # fmt: skip
    m.box(at, u, (0.62, 0.3), z - 0.2, z + 0.1, CAP)
    w, deep = 0.48, 0.2
    shape = [(-w, 0.1), (w, 0.1), (w, 1.8), (0.4, 1.83), (0.31, 1.93), (0.2, 2.06), (0.07, 2.12),
             (-0.07, 2.12), (-0.2, 2.06), (-0.31, 1.93), (-0.4, 1.83), (-w, 1.8)]  # fmt: skip
    m.poly([pt(s, h, deep) for s, h in shape], SLAB)
    m.poly([pt(s, h, -deep) for s, h in shape[::-1]], SLAB)
    for (a, b), (c, d) in zip(shape, shape[1:] + shape[:1], strict=True):
        m.poly([pt(a, b, -deep), pt(c, d, -deep), pt(c, d, deep), pt(a, b, deep)], SLAB)
    seal = ("", "stone_8d9294", "#8d9294")
    for s, h, r in ((0, 1.95, 0.1), *((0.168 * k, 1.5, 0.073) for k in range(-2, 3)),
                    (0, 1.33, 0.073)):  # fmt: skip
        m.poly([pt(s + r * math.cos(math.tau * k / 16), h + r * math.sin(math.tau * k / 16),
                   deep + 0.012) for k in range(16)], seal)  # fmt: skip
    for h, half in ((1.77, 0.3), (1.69, 0.38), (1.62, 0.26)):  # the lines over the seals
        m.poly([pt(a, b, deep + 0.006) for a, b in ((-half, h), (half, h), (half, h + 0.03),
                                                    (-half, h + 0.03))], seal)  # fmt: skip
    plaque(m, p, (at[0] + f[0] * deep, at[1] + f[1] * deep), face, 0.72, 1.0, 0.2, 0.0, PLATE)
    for k in range(9):  # the names on the plate
        for a, b in ((-0.29, -0.03), (0.03, 0.29)):
            h = 0.29 + 0.075 * k
            m.poly([pt(c, d, deep + 0.036) for c, d in ((a, h), (b, h), (b, h + 0.025),
                                                        (a, h + 0.025))], BRONZE)  # fmt: skip
    # from the left of somebody who reads the plate to the right
    for s, o, top, fly in ((-0.95, -0.25, 6.4, None), (1.3, -0.35, 9.0, 3.0),
                           (3.6, -0.3, 7.8, None)):  # fmt: skip
        flagpole(m, p, there(s, o), top, 0.62, fly, METER)
    black_flag(m, p, there(-0.95, -0.25), 6.2, 0.95)
    black_flag(m, p, there(3.6, -0.3), 7.6, 0.95, "#d8cb7c")
    m.box(there(1.3, 0.1), u, (0.3, 0.2), z - 0.1, z + 0.36, CAP)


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
BENCHES = [(0, 0.17, 1), (0, 0.29, 1), (0, 0.42, 1), (0, 0.55, 1), (0, 0.77, 1), (0, 0.9, 1),
           (1, 0.12, 1), (2, 0.3, 1), (5, 0.25, 1), (5, 0.5, -1), (5, 0.78, 1),
           (7, 0.12, 1), (7, 0.3, -1), (7, 0.48, 1), (7, 0.66, -1), (7, 0.84, 1),
           (6, 0.3, 1), (6, 0.72, -1)]  # fmt: skip


def build(m, p):
    with m.inferred():
        flagpole(m, p)
        brown = ("concrete", "rock_85796a", "#85796a")
        boulder(m, p, (23.4, -94.2), (1.9, 1.1, 1.45), 2.3, brown, 2)  # Joseph Bloomfield, 1928
        plaque(m, p, (22.87, -94.82), math.radians(-131), 0.95, 0.8, 0.28, 0.24, GREENED)
        slab(m, p, (38.4, -128.6), math.radians(205))
        for i, s in enumerate(STONES):
            x, y = min(((t[0], t[1]) for t in p.d["trees"]), key=lambda t, s=s: math.dist(t, s))
            a = math.radians(-100 + 40 * math.sin(i * 2.1))
            at = (x + 1.35 * math.cos(a), y + 1.35 * math.sin(a))
            c = ROCKS[i % len(ROCKS)]
            rock = ("concrete", "rock_" + c[1:], c)
            boulder(m, p, at, (0.95, 0.7, 0.42), a + math.pi / 2, rock, i + 1)
            foot = (at[0] + 0.43 * math.cos(a), at[1] + 0.43 * math.sin(a))
            plaque(m, p, foot, a, 0.36, 0.26, 0.1, 0.16, GREENED if i % 2 else PLATE)
        for b in BENCHES:
            esplanade.bench(m, p, *seat(*b))
        war(m, p)
        bollards(m, p)
        meters(m, p)
        for x, y in ((14.6, -88.4), (19.0, -99.6)):
            if p.props.put("planter_town", x, y, 0, 0.7):
                z = p.z(x, y) + 0.5
                spots = [(x + 0.3 * math.cos(1.05 * k), y + 0.3 * math.sin(1.05 * k))
                         for k in range(6)]  # fmt: skip
                garden.flowers(m, spots, lambda *_, z=z: z, [PAINT], 0.16)
        p.props.put("newsbox", 13.2, -93.6, math.pi, 0.5)


def war(m, p):
    """The war monument: a slab of light granite on two steps, a man with one arm up cut in it, that
    looks at Broad Street between two clipped blocks of hedge."""
    c, u, z = WAR, (0.09, 0.996), p.z(*WAR)  # u runs north along it, it looks west
    m.box(c, u, (1.6, 0.95), z - 0.2, z + 0.18, GRANITE, True)
    m.box(c, u, (1.25, 0.65), z + 0.18, z + 0.36, GRANITE, True)
    m.box(c, u, (0.85, 0.26), z + 0.36, z + 2.95, GRANITE)
    side = (-u[1], u[0])
    a, b = ((c[0] + side[0] * 0.26 + u[0] * k, c[1] + side[1] * 0.26 + u[1] * k)
            for k in (0.85, -0.85))  # fmt: skip
    w = Face(m, a, b, {"wall": GRANITE, "deep": ("", "stone_a5a39c", "#a5a39c")})
    g = z + 0.62
    limb = lambda r, *q: LineString([(0.85 + s, g + h) for s, h in q]).buffer(r, 4)  # noqa: E731
    man = unary_union([Point(0.85, g + 1.62).buffer(0.115, 6),
                       limb(0.17, (0, 1.32), (0, 0.9)), limb(0.06, (0, 1.6), (0, 1.35)),
                       limb(0.085, (-0.06, 0.85), (-0.13, 0.06)),
                       limb(0.085, (0.06, 0.85), (0.15, 0.06)),
                       limb(0.055, (0.15, 1.38), (0.32, 1.7), (0.3, 2.05)),
                       limb(0.055, (-0.16, 1.38), (-0.27, 1.08), (-0.24, 0.8))])  # fmt: skip
    w.raised(Polygon([(0.2, g - 0.02), (1.5, g - 0.02), (1.5, g + 2.2), (0.2, g + 2.2)])
             .difference(man.buffer(0.03)), "deep", 0.012)  # fmt: skip
    w.raised(man, "wall", 0.07)
    for k in (-1, 1):
        e = [(c[0] + u[0] * k * s, c[1] + u[1] * k * s) for s in (2.0, 4.6)]
        garden.hedge(m, *e, p.z, 1.7, 1.75)
    p.props.hold(*c, 4.5)


def bollards(m, p):
    """Black iron posts with ball tops along the side toward Park Place."""
    wide, line = WALKS[3]
    g = LineString(line)
    k = g.project(Point(70.2, 0.0))
    while k < g.length - 8:
        a, b = g.interpolate(k), g.interpolate(k + 0.5)
        k += 2.5
        d = a.distance(b)
        off = wide / 2 + 0.3
        q = (a.x + (b.y - a.y) / d * off, a.y - (b.x - a.x) / d * off)  # on the lawn's side
        z = p.z(*q)
        turned(m, q, [(0.1, z - 0.1), (0.1, z + 0.12), (0.06, z + 0.16), (0.055, z + 0.82),
                      (0.08, z + 0.85), (0.05, z + 0.88), (0.085, z + 0.96), (0.0, z + 1.05)],
               IRON, 8)  # fmt: skip


def meters(m, p):
    """Single parking meters on dark posts along the curb of Broad Street."""
    road = p.shape("road")
    edge, white = road.boundary, p.shape("white")
    for i in (0, 1):
        g = LineString(WALKS[i][1])
        for k in range(int(g.length // 6.6)):
            a = g.interpolate(3 + 6.6 * k)
            c = edge.interpolate(edge.project(a))
            d = c.distance(a)
            if not 0.6 < d < 4 or c.x > a.x or abs(a.y + 66) < 9 or white.distance(c) < 5:
                continue
            q = (c.x + (a.x - c.x) / d * 0.45, c.y + (a.y - c.y) / d * 0.45)
            if not p.props.clear(*q, 0.3):
                continue
            face = math.atan2(a.y - c.y, a.x - c.x)  # it looks at who stands on the walk
            p.props.put("meter_single", *q, face, 0.3)
