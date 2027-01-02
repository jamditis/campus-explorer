"""Park Avenue between Broad Street and the church: its strips of grass, the speed humps with their
white arrows, the centre line that is only painted before Broad Street and State Street, and what
stands beside it: wooden poles, signs, hedges, evergreens, bins, the lamps of the school's parking
lot. All seen in the street, December 2026; every place within about 3 m along the street.

A place here is (s, v): metres along the street's line from Broad Street, and metres to the north
(v > 0) or south (v < 0) of it. UNVERIFIED: the kinds of the trees; the words of a red board."""

import json
import math
from pathlib import Path

import looks
from facade import Wall
from letters import write
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union

STREETS = json.loads((Path(__file__).parent / "streets.json").read_text())["streets"]
LINE = LineString(max((s["line"] for s in STREETS if s["name"] == "Park Avenue"), key=len))
# metres from the line to the curb: [(s, metres)]
CURB = {
    1: [(16, 7.8), (72, 7.8), (88, 6.8), (104, 7.0), (128, 7.6), (160, 6.8), (184, 6.4),
        (256, 6.6), (272, 6.2), (312, 6.2), (328, 7.4), (384, 8.0)],
    -1: [(16, 3.6), (32, 4.0), (64, 4.0), (112, 5.0), (144, 5.0), (192, 6.0), (208, 4.4),
         (232, 4.4), (264, 4.8), (304, 5.6), (328, 5.6), (384, 4.8)],
}  # fmt: skip
GRASS = {  # runs of the strip at the curb and of the lawn behind the walk
    1: [(129, 143), (149, 176), (182, 262), (268, 298)],
    -1: [(40, 57), (65, 78), (84, 101), (128, 150), (153, 188), (207, 300)],
}
BARE = [(31, 88), (136, 402)]  # no centre line here
HUMPS = [60, 184]
YELLOW = [(-1, 42, 57), (-1, 65, 78), (-1, 84, 104), (1, 126, 136), (-1, 186, 192)]
TREES = [  # (x, y), kind, height, crown
    ((-118.9, 227.2), "WhitePine", 16.3, 3.6),
    ((-135.5, 230.6), "NorwaySpruce", 21.0, 3.8),
    ((-107.9, 230.6), "HoneyLocust", 9.0, 5.2),
    ((-88.1, 246.5), "Cherry", 6.2, 3.2),
    ((-107.6, 249.0), "Cherry", 6.5, 3.4),
    ((-271.1, 286.1), "NorwaySpruce", 17.0, 3.8),
    ((-238.2, 296.8), "NorwaySpruce", 13.5, 3.0),
    ((-199.0, 245.4), "Cherry", 8.0, 4.2),
    ((-206.5, 247.6), "Cherry", 8.2, 4.4),
]
POLES = [  # side, s, kind
    (1, 68, "utility_pole_lamp"), (1, 101, "utility_pole_lamp"), (1, 134, "utility_pole"),
    (1, 166, "utility_pole_transformer"), (1, 203, "utility_pole"),
    (1, 226, "utility_pole"), (1, 250, "utility_pole_transformer"), (1, 288, "utility_pole"),
    (-1, 189, "utility_pole_transformer"), (-1, 207, "utility_pole_lamp"),
    (-1, 238, "utility_pole_transformer"), (-1, 259, "utility_pole_lamp"),
    (-1, 290, "utility_pole_transformer"), (-1, 322, "utility_pole_lamp"),
    (-1, 356, "utility_pole"),
]  # fmt: skip
# the third stands beside the drive east of the flats, not in it: its place on the street is by eye
STUBS = [(1, 103.5, 7.6), (1, 126, 7.8), (1, 173.5, 7.2), (1, 263, 8.4), (-1, 204.5, 6.4),
         (-1, 261, 5.6)]  # fmt: skip
SIGNS = [  # side, s, kind, the way the driver looks who reads it
    (1, 229, "sign_hump", 282),
    *((1, s, "sign_no_parking", 282) for s in (20, 47, 70, 197, 214, 240, 254, 267)),
    *((-1, s, "sign_no_parking", 102) for s in (63, 98, 223, 246, 264, 284)),
]
HUMP_SIGNS = [(1, 64, 282), (1, 189, 282), (-1, 54, 102), (-1, 178, 102)]
HEDGES = [  # from, to (s, v), height
    ((186, 10.2), (190.6, 10.2), 0.8), ((193.6, 10.2), (195.7, 10.2), 0.8),
    ((197.7, 10.2), (199.5, 10.2), 0.8), ((250.3, 10.3), (250.3, 17.6), 1.5),
    ((206.5, -8.0), (220, -8.0), 0.8),
    ((241.5, -8.2), (247.0, -8.2), 1.3), ((251.5, -8.2), (257, -8.2), 1.3),
    ((262, -8.45), (285, -8.85), 1.75),
]  # fmt: skip
SHRUBS = [  # kind, (s, v), scale
    *(("shrub_round", (s, 10.2), 1.1) for s in (18.5, 20.2)),
    *(("shrub_low", (s, 11.4), 1.0) for s in range(24, 42, 2)),
    *(("shrub_round", q, k) for q, k in (((149.5, 11.6), 1.9), ((158.5, 11.7), 1.9))),
    *(("shrub_round", (s, 13.3), k) for s, k in ((166, 1.3), (172, 1.2), (173.6, 1.5),
                                                 (175.2, 1.4))),
    ("shrub_round", (206.0, 13.4), 2.0), ("shrub_low", (204.0, 13.6), 1.3),
    *(("shrub_round", (s, 11.0), 1.6) for s in (209.5, 246.0, 248.4)),
    *(("shrub_low", (s, 13.0), 1.2) for s in (212, 214, 233, 235)),
    ("arborvitae", (227.8, 14.8), 1.05), ("arborvitae", (230.8, -7.9), 0.8),
    ("shrub_round", (230.2, -8.3), 1.7),
]  # fmt: skip
CURBSIDE = [(-1, 172, "cart_recycle"), (-1, 209.4, "cart_recycle"), (-1, 210.3, "cart_recycle"),
            (-1, 211.2, "cart_recycle"), (-1, 213.6, "cabinet_utility"),
            (-1, 215, "cabinet_utility"), (1, 219.4, "cart_recycle"), (1, 220.3, "cart_recycle"),
            (1, 221.2, "cart_recycle"), (1, 234.0, "cart_recycle"), (1, 234.9, "cart_recycle"),
            (1, 128.6, "cabinet_utility")]  # fmt: skip
LOT_LAMPS = [(66, -13.0), (83, -13.5)]
BRICKS = [(183.3, -8.2), (186.1, -8.2)]  # low red posts beside the way to a door


def frame(s):
    a, b = LINE.interpolate(max(s - 1, 0)), LINE.interpolate(min(s + 1, LINE.length))
    d = a.distance(b)
    return LINE.interpolate(s), ((b.x - a.x) / d, (b.y - a.y) / d)


def at(s, v):
    q, u = frame(s)
    return q.x + u[1] * v, q.y - u[0] * v


def curb(side, s):
    row = CURB[side]
    for (a, v), (b, w) in zip(row, row[1:], strict=False):
        if s <= b:
            return v + (w - v) * max(0.0, (s - a) / (b - a))
    return row[-1][1]


def strip(side, s0, s1, v0, v1):
    """The ground from `v0` to `v1` metres behind the curb."""
    n = max(1, round((s1 - s0) / 6))
    row = [s0 + (s1 - s0) * k / n for k in range(n + 1)]
    ring = [at(s, side * (curb(side, s) + v0)) for s in row]
    return Polygon(ring + [at(s, side * (curb(side, s) + v1)) for s in reversed(row)]).buffer(0)


def chevrons():
    """Two arrows of paint, one in the other, in each lane of a hump: they point the way of the
    traffic."""
    out = []
    for s in HUMPS:
        for v, way in ((2.6, 1), (-1.4, -1)):
            for back, half in ((0.0, 1.5), (0.95, 0.9)):
                tip = s - way * back
                ring = [(tip, v), (tip - way * 1.1, v + half), (tip - way * 1.6, v + half),
                        (tip - way * 0.6, v), (tip - way * 1.6, v - half),
                        (tip - way * 1.1, v - half)]  # fmt: skip
                out.append(Polygon([at(*q) for q in ring]).buffer(0))
    return unary_union(out)


def redraw(d):
    """The ground layers `d` with this street's grass and paint."""
    paint = unary_union([
        Polygon([at(a, -2.5), at(b, -2.5), at(b, 2.5), at(a, 2.5)])
        for lo, hi in BARE for a, b in pieces(lo, hi)
    ])  # fmt: skip
    d["road"] = d["road"] | (d["yellow"] & paint)
    d["yellow"] = d["yellow"].difference(paint)
    arrows = chevrons().intersection(d["road"])
    d["road"], d["white"] = d["road"].difference(arrows), d["white"] | arrows
    green = unary_union([
        strip(side, a, b, v0, v1)
        for side, runs in GRASS.items() for a, b in runs for v0, v1 in ((0.0, 1.35), (3.0, 5.2))
    ]) & d["pave"]  # fmt: skip
    d["pave"], d["lawn"] = d["pave"].difference(green), d["lawn"] | green
    return d


def pieces(a, b, step=12):
    n = max(1, round((b - a) / step))
    return [(a + (b - a) * k / n, a + (b - a) * (k + 1) / n) for k in range(n)]


def grown(d):
    """The evergreens and the wide low trees, in place of what the survey has at their spots."""
    for q, kind, high, crown in TREES:
        if kind in d["kinds"]:
            d["trees"] = [t for t in d["trees"] if math.dist(t[:2], q) > 2.6]
            d["trees"].append([*q, high, crown, d["kinds"].index(kind)])


def facing(m, q, look, wide, mats):
    """A wall `wide` metres broad whose middle stands at `q`, read by who looks `look` degrees."""
    a = math.radians(look)
    u = (math.cos(a), -math.sin(a))
    ends = [(q[0] + u[0] * k, q[1] + u[1] * k) for k in (-wide / 2, wide / 2)]
    return Wall(m, *ends, mats)


COLORS = {"yellow": "#dfa420", "ink": "#1d1e1f", "post": "#8d9293", "white": "#efefec",
          "red": "#b3262b", "brown": "#7d2f2a", "blade": "#8f493d",
          "wood": "#6d4a35", "back": "#9a9d9e"}  # fmt: skip


def panel(w, z0, z1, mat, s0=0.0, s1=None):
    w.slab(s0, w.len if s1 is None else s1, z0, z1, 0.04, mat, back=0.02)
    s1 = w.len if s1 is None else s1
    w.m.poly([w.at(s1, z0, 0.02), w.at(s0, z0, 0.02), w.at(s0, z1, 0.02), w.at(s1, z1, 0.02)],
             w.mats["back"])  # fmt: skip


def hump_sign(m, z, q, look, mats):
    """A yellow diamond, SPEED HUMP, over a plate with an arrow to the road."""
    w = facing(m, q, look, 1.08, mats)
    m.box(q, w.u, (0.03, 0.02), z - 0.2, z + 3.2, mats["post"])
    c, h = w.len / 2, 0.54
    mid = z + 2.9
    ring = [(c, mid - h), (c + h, mid), (c, mid + h), (c - h, mid)]
    m.poly([w.at(s, y, 0.04) for s, y in ring], mats["yellow"])
    m.poly([w.at(s, y, 0.03) for s, y in ring[::-1]], mats["back"])
    write(w, "SPEED", 0.13, c, mid + 0.04, "ink", 0.05)
    write(w, "HUMP", 0.13, c, mid - 0.17, "ink", 0.05)
    panel(w, z + 1.98, z + 2.3, "yellow", c - 0.3, c + 0.3)
    tip = [(c - 0.2, z + 2.03), (c - 0.02, z + 2.08), (c - 0.15, z + 2.21)]
    m.poly([w.at(s, y, 0.05) for s, y in tip], mats["ink"])
    bar = [(c - 0.1, z + 2.1), (c - 0.06, z + 2.06), (c + 0.2, z + 2.21), (c + 0.16, z + 2.26)]
    m.poly([w.at(s, y, 0.05) for s, y in bar], mats["ink"])


def no_entry(m, z, q, look, mats):
    """DO NOT ENTER on the pole at Jersey Street, which comes out here one way."""
    w = facing(m, q, look, 0.76, mats)
    c, mid, r = 0.38, z + 2.35, 0.35
    panel(w, mid - 0.38, mid + 0.38, "white")
    turn = [math.tau * k / 18 for k in range(18)]
    m.poly([w.at(c + r * math.cos(t), mid + r * math.sin(t), 0.05) for t in turn], mats["red"])
    w.flat(c - 0.26, c + 0.26, mid - 0.05, mid + 0.05, "white", 0.06)
    write(w, "DO NOT", 0.1, c, mid + 0.11, "white", 0.06)
    write(w, "ENTER", 0.1, c, mid - 0.21, "white", 0.06)


def blades(m, z, q, mats):
    """The two red-brown blades with the names of the streets at the corner."""
    m.box(q, (1, 0), (0.03, 0.03), z - 0.2, z + 2.95, mats["ink"])
    for text, z0, look in (("Jersey St", 2.68, 282), ("Park Ave", 2.45, 270)):
        for turn in (look, look + 180):
            w = facing(m, q, turn, 0.86, mats)
            w.slab(0, w.len, z + z0, z + z0 + 0.2, 0.02, "blade", back=-0.001)
            write(w, text, 0.11, w.len / 2, z + z0 + 0.045, "white", 0.03)


def lawn_board(m, z, q, mats):
    """A red-brown board on two posts on the lawn between two apartment houses."""
    w = facing(m, q, 282, 1.3, mats)
    for s in (0.05, w.len - 0.05):
        m.box(w.at(s, 0)[:2], w.u, (0.05, 0.05), z - 0.2, z + 1.25, mats["brown"])
    w.slab(0.1, w.len - 0.1, z + 0.45, z + 1.15, 0.03, "brown", back=-0.03)
    for y in (0.92, 0.78, 0.6):
        w.flat(0.35, w.len - 0.35, z + y, z + y + 0.05, "white", 0.04)


def lot_lamp(m, z, q, mats):
    """A dark square post with a flat box of a lamp."""
    m.box(q, (1, 0), (0.07, 0.07), z - 0.2, z + 6.6, mats["ink"])
    m.box((q[0], q[1] + 0.35), (1, 0), (0.18, 0.42), z + 6.55, z + 6.75, mats["ink"], bottom=True)


def yellow_curb(m, p, mat):
    edge = p.props.road.boundary
    for side, s0, s1 in YELLOW:
        n = max(1, round((s1 - s0) / 1.5))
        rows = []
        for k in range(n + 1):
            s = s0 + (s1 - s0) * k / n
            q = nearest_points(edge, Point(at(s, side * curb(side, s))))[0]
            _, u = frame(s)
            out = (u[1] * side, -u[0] * side)
            rows.append([(q.x + out[0] * e, q.y + out[1] * e) for e in (-0.02, 0.15)])
        for (a, b), (c, e) in zip(rows, rows[1:], strict=False):
            if not 0.2 < math.dist(a, c) < 3:
                continue
            up = [(*q, p.z(*q) + 0.012) for q in (a, c, e, b)]
            foot = [(*q, p.z(*q) - 0.15) for q in (a, c)]
            m.poly(up[::side], mat)
            m.poly([foot[0], foot[1], up[1], up[0]][::side], mat)


def plant(s, m, p, paint):
    """`s`: the streets' rules (props.Streets), which hang the wires."""
    x, n = s.x, 0
    if x.road.distance(LINE) > 0.5 or not p.window.intersects(LINE.buffer(14)):
        return 0
    inside = lambda q: p.window.contains(Point(q))  # noqa: E731
    mats = {k: looks.paint(v) for k, v in COLORS.items()}
    beside = lambda side, k, off: at(k, side * (curb(side, k) + off))  # noqa: E731

    def turn(side, k):  # along the street, with the street on the left
        _, u = frame(k)
        return math.atan2(u[1] * side, u[0] * side)

    for side in (1, -1):
        row = [(beside(side, k, 0.7), turn(side, k), kind) for e, k, kind in POLES if e == side]
        for q, t, kind in row:
            if inside(q):
                n += x.put(kind, *q, t, 0.4, always=True)
        s.wires += [((a, t), (b, u)) for (a, t, _), (b, u, _) in zip(row, row[1:], strict=False)
                    if math.dist(a, b) < 58 and (inside(a) or inside(b))]  # fmt: skip
    for side, k, high in STUBS:
        q = beside(side, k, 0.85)
        if inside(q):
            m.box(q, (1, 0), (0.13, 0.13), p.z(*q) - 0.3, p.z(*q) + high, mats["wood"])
            x.hold(*q, 0.3)
    for side, k, look in HUMP_SIGNS:
        q = beside(side, k, 0.65)
        if inside(q):
            hump_sign(m, p.z(*q), q, look, mats)
            x.hold(*q, 0.3)
    for side, k, kind, look in SIGNS:
        q = beside(side, k, 0.6)
        n += inside(q) and x.put(kind, *q, math.radians(270 - look), 0.25)
    q = beside(-1, 204.35, 0.85)
    if inside(q):
        no_entry(m, p.z(*q), (q[0] + 0.16, q[1] - 0.03), 282, mats)
        q = beside(-1, 208.4, 1.0)
        blades(m, p.z(*q), q, mats)
    q = at(202.0, 12.2)
    if inside(q):
        with m.inferred():
            lawn_board(m, p.z(*q), q, mats)
    for q in (at(*k) for k in BRICKS):
        if inside(q):
            m.box(q, frame(184.7)[1], (0.32, 0.32), p.z(*q) - 0.2, p.z(*q) + 0.95,
                  looks.material("brick", "#8a4f40"))  # fmt: skip
    for q in (at(*k) for k in LOT_LAMPS):
        if inside(q):
            lot_lamp(m, p.z(*q), q, mats)
    for side, k, kind in CURBSIDE:
        q = beside(side, k, 0.75)
        n += inside(q) and x.put(kind, *q, turn(side, k) + math.pi / 2, 0.35)
    for a, b, high in HEDGES:
        (x0, y0), (x1, y1), k = at(*a), at(*b), high / 1.1
        d = math.dist((x0, y0), (x1, y1))
        c = max(1, round(d / (1.9 * k)))
        for i in range(c):
            q = (x0 + (x1 - x0) * (i + 0.5) / c, y0 + (y1 - y0) * (i + 0.5) / c)
            if inside(q):
                way = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
                n += x.put("hedge", *q, way, 0.3, k, always=True)
    for kind, spot, k in SHRUBS:
        q = at(*spot)
        n += inside(q) and x.put(kind, *q, spot[0], 0.4 * k, k)
    yellow_curb(m, p, paint)
    # the yards here are known: no usual fences and bushes before these houses
    p.homes = [h for h in p.homes if LINE.distance(Point(h[1])) > 24
               or not 100 < LINE.project(Point(h[1])) < 300]  # fmt: skip
    return n
