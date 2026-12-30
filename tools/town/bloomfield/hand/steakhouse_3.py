"""The old stone house of the restaurant on Franklin Street: the kit's house from its look in
looks/1_-3.json, and what a look cannot say, after the photographs of 2026 that the look names:
the board on two white posts before its west gable, stone on that gable alone, the lean-to with the
way in from the drive and white words on its north wall, the white windows of the gables under dark
red arches, the roofs of the dormers, and along the sidewalk the low slate wall, the picket fence and the three red
pillars. UNVERIFIED: how far the board stands from the wall; the length of the fence and the place
of its opening; the size of the lean-to and its east side."""

import math

import letters
import looks
import sides
from facade import Wall
from houses import OVER, House
from shapely.geometry import LineString, Point, Polygon

ID = "1238387536"
OUT, A, B, LOW, HIGH = 0.9, 2.6, 6.7, 0.5, 1.4  # from the wall; ends of the board, its heights
INK = "#5c1f2a"
RED, CAP, BOARDS = "#6a2529", "#6f7072", ("boards", "#4b545f")
# in the house's frame, behind the sidewalk of the plan, from the drive to the south
WALK = [(-3.3, 11.2), (-2.2, 6), (-1.5, 3), (-0.85, 0), (0.5, -6), (1.35, -9), (2.45, -12),
        (3.95, -15), (5.0, -17)]  # fmt: skip
FENCE, GATE, END = 14.4, 22.0, 29.0  # metres along it: the fence begins, its opening, its end
SHED = (5.6, 11.4, 2.6)  # the lean-to: from, to, how deep


def pickets(m, ground, line, colour, high=1.1, gaps=(), pitch=0.2):
    """A picket fence along `line` (of the plan), open at `gaps` [(middle, half)]."""
    mat = looks.paint(colour, "wood")
    cuts = [0.0, *(q for t, half in sorted(gaps) for q in (t - half, t + half)), line.length]
    for a, b in zip(cuts[::2], cuts[1::2], strict=True):
        n = max(1, round((b - a) / 2.2))
        at = [line.interpolate(a + (b - a) * k / n).coords[0] for k in range(n + 1)]
        for c in at:
            m.box(c, (1, 0), (0.05, 0.05), ground(*c) - 0.2, ground(*c) + high + 0.05, mat)
        for c, d in zip(at, at[1:], strict=False):
            long = math.dist(c, d)
            u, mid = ((d[0] - c[0]) / long, (d[1] - c[1]) / long), LineString([c, d]).centroid
            z = ground(mid.x, mid.y)
            for h in (0.25, high - 0.3):
                m.box((mid.x, mid.y), u, (long / 2, 0.02), z + h, z + h + 0.08, mat, bottom=True)
            k = max(2, round(long / pitch))
            for j in range(1, k):
                q = (c[0] + u[0] * long * j / k, c[1] + u[1] * long * j / k)
                z = ground(*q)
                m.box(q, u, (0.045, 0.03), z + 0.06, z + high, mat)


def street(h):
    """Slate wall, picket fence and pillars along the sidewalk."""
    line = LineString([h.xy(*q) for q in WALK])
    slate, red, cap = looks.paint("#6f6c66"), looks.paint(RED), looks.paint(CAP)

    def way(t):
        a, b = (line.interpolate(t + d).coords[0] for d in (-0.1, 0.1))
        return ((b[0] - a[0]) / 0.2, (b[1] - a[1]) / 0.2)

    n = 8
    for k in range(n):
        t, half = 0.3 + (FENCE - 0.3) * (k + 0.5) / n, (FENCE - 0.3) / n / 2 + 0.03
        c = line.interpolate(t).coords[0]
        h.m.box(c, way(t), (half, 0.17), h.ground(*c) - 0.3, h.ground(*c) + 0.4, slate)
    for t in (0.3, GATE - 1.1, GATE + 1.1):
        c = line.interpolate(t).coords[0]
        z = h.ground(*c)
        h.m.box(c, way(t), (0.3, 0.3), z - 0.3, z + 1.23, red)
        h.m.box(c, way(t), (0.33, 0.33), z + 1.23, z + 1.35, cap, bottom=True)
    run = LineString([line.interpolate(FENCE + 0.5 * k)
                      for k in range(round((END - FENCE) * 2) + 1)])  # fmt: skip
    with h.m.inferred():  # its length and the place of the opening
        pickets(h.m, h.ground, run, "#8d8579", gaps=[(GATE - FENCE, 1.4)])


def leanto(h):
    """The wooden lean-to at the foot of the north gable, open to the west, with its ramp's wall."""
    x0, x1, deep = SHED
    y0 = max(p.y1 for p in h.parts if p.kind == "ridge_y") - OVER
    y1, floor = y0 + deep, h.low + h.base
    foot = min(h.ground(*h.xy(x, y1)) for x in (x0 - 2, x1)) - 0.3
    high, low = h.low + 3.55, h.low + 2.75
    mats = {
        "wall": looks.material(*BOARDS),
        "red": looks.paint(RED),
        "dark": looks.paint("#1b1c20"),
        "cream": looks.paint("#d8cfb8"),
        "roof": looks.paint(CAP),
        "step": h.mats["floor"],
        "ink": looks.paint("#eeece6"),
    }
    north = Wall(h.m, h.xy(x1, y1), h.xy(x0, y1), mats)
    west = Wall(h.m, h.xy(x0, y1), h.xy(x0, y0), mats)
    east = Wall(h.m, h.xy(x1, y0), h.xy(x1, y1), mats)
    north.flat(0, north.len, foot, low, "wall")
    for text, tall, z in (("ENTRANCE", 0.08, 2.24), ("THINK OF", 0.3, 1.75), ("SOMEONE", 0.3, 1.38),
                          ("YOU LOVE", 0.3, 1.01)):  # fmt: skip
        letters.write(north, text, tall, 0.55 * north.len, floor + z, "ink", bold=False, wide=0.9)
    for w, za, zb in ((west, low, high), (east, high, low)):
        h.m.poly([w.at(0, foot), w.at(w.len, foot), w.at(w.len, zb), w.at(0, za)], mats["wall"])
    west.flat(0.35, 2.3, floor, floor + 2.15, "dark", 0.02)
    for s in (0.35, 1.3, 2.2):
        west.slab(s, s + 0.1, floor, floor + 2.15, 0.05, "cream")
    top = lambda x, y, d: (*h.xy(x, y), high + 0.12 - (high - low) * (y - y0) / deep - d)  # noqa: E731
    a, b, c, d = (x0 - 0.3, y0), (x1 + 0.3, y0), (x1 + 0.3, y1 + 0.3), (x0 - 0.3, y1 + 0.3)
    h.m.poly([top(*q, 0) for q in (a, b, c, d)], mats["roof"])
    h.m.poly([top(*q, 0.22) for q in (d, c, b, a)], mats["wall"])
    for p, q in ((b, c), (c, d), (d, a)):  # its red edge
        h.m.poly([top(*p, 0.22), top(*q, 0.22), top(*q, 0), top(*p, 0)], mats["red"])
    for k in range(3):  # the steps, and the wall beside them
        z = floor - 0.02 - 0.16 * k
        mid = h.xy(x0 - 0.5 - 0.3 * k, (y0 + y1) / 2)
        h.m.box(mid, h.u, (0.5, deep / 2 - 0.1), foot, z, mats["step"])
    h.m.box(h.xy(x0 - 0.95, y1 - 0.08), h.u, (0.95, 0.08), foot, floor + 1.0, mats["wall"])
    h.m.box(h.xy(x0 - 1.95, y1 - 0.08), h.u, (0.07, 0.12), foot, floor + 1.05, mats["red"])


def gables(h):
    """The windows of three gables again in white, for a look has one colour for them and for the
    red boards; over the middle one a blank half circle in a dark red arch; deep boards along the
    roof."""
    from hand_franklinhouses_3 import arch  # byhand.py has loaded every module by now

    mid = next(p for p in h.parts if p.kind == "ridge_y")
    wing = min((p for p in h.parts if p.kind == "ridge_x"), key=lambda p: p.x0)
    mats = h.mats | {"red": h.mats["trim"], "trim": h.mats["frame"]}
    for p, s, fill in ((mid, "s", "#414a53"), (mid, "n", "#414a53"), (wing, "w", "#8a5539")):
        name, (a, b) = h.name_of(s), p.side(s)
        w = Wall(h.m, h.xy(*a), h.xy(*b), mats | {"fill": looks.paint(fill)})
        w = Wall(h.m, w.at(0, 0, 0.02)[:2], w.at(w.len, 0, 0.02)[:2], w.mats)
        eaves, (lo, hi) = h.low + min(p.z(*a), p.z(*b)), h.extent[s]
        for at, kind, more in sides.items(h.look["windows"][name]["attic"]):
            c, wide, tall = lo + (hi - lo) * at - h.line(p, s)[0], more["w"], more["h"]
            z = eaves + more["sill"]
            sides.flat_window(w, c, z, wide, tall, h.look, kind)
            if kind != "sash":
                continue
            for k in range(1, n := 5 if name == "back" else 3):
                q = c - wide / 2 + wide * k / n
                w.flat(q - 0.012, q + 0.012, z, z + tall, "frame", 0.03)
            for k in (1, 3):
                w.flat(c - wide / 2, c + wide / 2, z + tall * k / 4 - 0.012,
                       z + tall * k / 4 + 0.012, "frame", 0.03)  # fmt: skip
            half, top = wide / 2 + 0.1, z + tall + 0.1
            high = 0.36 if name == "back" else half
            middle, oval = c, top + high + 0.7
            arch(w, c, top, half, high, "fill", 0.02)
            arch(w, c, top, half, high, "red", 0.045, 0.22)
        if name == "back":  # a blank oval over it
            for low in (0, math.pi):
                turn = [low + math.pi * k / 8 for k in range(9)]
                for r, t in zip(turn, turn[1:], strict=False):
                    ring = [(i * math.cos(q), j * math.sin(q))
                            for i, j, q in ((0.3, 0.34, r), (0.4, 0.44, r), (0.4, 0.44, t),
                                            (0.3, 0.34, t))]  # fmt: skip
                    w.m.poly([w.at(middle + x, oval + y, 0.03) for x, y in ring], w.mats["red"])
        a, b = p.side(s, inset=False)
        w, top = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), p.ridge(a, b)
        line = [(0, p.z(*a)), (math.dist(a, top), p.z(*top)), (w.len, p.z(*b))]
        for (c, y), (d, z) in zip(line, line[1:], strict=False):
            q = [(c, y - 0.36), (d, z - 0.36), (d, z), (c, y)]
            w.m.poly([w.at(e, h.low + f, 0.012) for e, f in q], w.mats["trim"])


def hoods(h):
    """The roofs of the dormers stand out over their windows, with a dark red edge."""
    red, f, o, e = h.mats["trim"], 0.25, 0.15, 0.16
    for spec in h.look["dormers"]:
        x0, x1, y0, y1, s, top = h.dormer_row(spec)
        a, b = ((x0, y0), (x1, y0)) if s == "s" else ((x1, y1), (x0, y1))
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        zt, m = h.low + top + 0.03, w.len / 2
        zl = zt - 0.6 * (m + o)
        for side in (-1, 1):
            put = lambda q, mat, side=side: w.m.poly(  # noqa: E731
                [w.at(m + side * c, z, d) for c, z, d in (q if side > 0 else q[::-1])], mat)  # fmt: skip
            roof = [(0, zt, f), (m + o, zl, f), (m + o, zl, -0.8), (0, zt, -0.8)]
            put(roof, h.mats["roof"])
            put([(c, z - e, d) for c, z, d in roof[::-1]], red)
            put([(0, zt - e, f), (m + o, zl - e, f), (m + o, zl, f), (0, zt, f)], red)
            put([(m + o, zl - e, f), (m + o, zl - e, -0.8), (m + o, zl, -0.8), (m + o, zl, f)], red)


def board(h):
    """Cream, its corners cut, with a rim and the name in dark red."""
    foot = h.ground(*h.xy(-OUT, (A + B) / 2))
    w = Wall(h.m, h.xy(-OUT, B), h.xy(-OUT, A), {
        "post": looks.paint("#eeebe2"), "board": looks.paint("#ece3c6"),
        "ink": looks.paint(INK)})  # fmt: skip
    z0, z1, c = foot + LOW, foot + HIGH, 0.22
    for s in (0.3, w.len - 0.3):
        h.m.box(w.at(s, 0, -0.06)[:2], w.u, (0.05, 0.05), foot - 0.2, z1 + 0.12, w.mats["post"])
    for i, o, mat in ((0.0, 0.0, "ink"), (0.03, 0.012, "board")):
        q = [(c, z0 + i), (w.len - c, z0 + i), (w.len - i, z0 + c), (w.len - i, z1 - c),
             (w.len - c, z1 - i), (c, z1 - i), (i, z1 - c), (i, z0 + c)]  # fmt: skip
        w.m.poly([w.at(s, z, o) for s, z in q], w.mats[mat])
        if not i:  # its back
            w.m.poly([w.at(s, z, -0.02) for s, z in q[::-1]], w.mats["board"])
    m = w.len / 2
    for text, high, z in (("BLOOMFIELD", 0.27, 0.5), ("STEAK & SEAFOOD", 0.13, 0.31),
                          ("HOUSE", 0.08, 0.19),
                          ("LUNCH - DINNER - COCKTAILS", 0.06, 0.08)):  # fmt: skip
        letters.write(w, text, high, m, z0 + z, "ink", 0.025, face="DejaVu Serif")


def skirts(h):
    """The stone of the west gable down to the ground, and stucco on the two ends of the middle part
    that stand out beyond it: a look has one wall for a whole side."""
    mats = {"stone": looks.material(*h.look["walls"]["left.1"]), "wall": h.mats["base"]}
    mid = next(p for p in h.parts if p.kind == "ridge_y")
    n, f = 0.5 + OVER, 11.5 - OVER  # the fronts of the two wings
    west = mid.x0 + mid.over["w"]
    for x, y0, y1, z0, z1, mat in ((OVER, f, n, -0.4, h.base, "stone"),
                                   (west, n, mid.y0 + OVER, -0.4, 3.76, "wall"),
                                   (west, mid.y1 - OVER, f, -0.4, 3.76, "wall")):  # fmt: skip
        w = Wall(h.m, h.xy(x, y0), h.xy(x, y1), mats)
        w.flat(0, w.len, h.low + z0, h.low + z1, mat, 0.015)


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    known = looks.table(__file__.rsplit("/hand/", 1)[0])[ID]
    b = b | {"look": looks.of(b, known)}
    b = looks.shaped(b, known) if "says" not in b else b
    road = p.shape("road")
    h = House(m, b, looks.home_mats(b, known), p.z,
              lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0])))
        skirts(h)
    gables(h)
    hoods(h)
    board(h)
    street(h)
    with m.inferred():
        leanto(h)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
