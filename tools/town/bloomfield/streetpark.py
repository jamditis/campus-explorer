"""Venner Park, the small paved square between Bloomfield Avenue, State Street and Liberty Street:
its ground with the bands of small pavers, State Street's stone setts beside it, the round bed
with the iron fountain, the brick beds, three flagpoles, two signs, the bus shelter, trees and
furniture; the terrace wall, the brick foot and the skylight of the grill across the street and the
planted slope south of it. And the tall sign of the shops at the six corners (the walls and
beds there: sixcorners.py).

Seen in the street, October 2026; places in the park are read from the state's aerial of 2020,
within a metre. The sign of the shops is from street-level photographs of 2018
(tools/kit/CREDITS.md). UNVERIFIED: sizes, how the slabs lie, the kinds of the plants, where the
benches, bins and lamps stand, the small lines of the two signs, and the panels of the shops' sign,
which stay blank.
"""

import math

import civic
import garden
import monument
from facade import Wall
from forms import ring, skin, turned
from letters import word, write
from looks import material
from openings import Face, bar
from shapely.geometry import LineString, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapes import areas, cdt

WHITE = ("metal", "trim_e9e9e4", "#e9e9e4")
BLACK = ("metal", "station_fence", "#232527")
CREAM = ("wood", "trim_ebe7d5", "#ebe7d5")
GREEN = ("wood", "trim_2f5a41", "#2f5a41")
RED = ("roof", "roof_8e3a36", "#8e3a36")
SIGN_RED = ("", "trim_b8323a", "#b8323a")
GOLD = ("metal", "trim_c79a3a", "#c79a3a")
YELLOW, BLOOM = ("", "trim_e8b92e", "#e8b92e"), ("", "trim_f1eee6", "#f1eee6")
IRON = ("metal", "trim_26302c", "#26302c")
BRICK = material("brick", "#6e3d35")
COPING = ("stone", "trim_b9b6ad", "#b9b6ad")
WATER = ("", "trim_4d5f62", "#4d5f62")
CLEAR = ("glass", "window", "#2b3640")
LIME = ("grass", "VP_shrub_mass", "#7f8f3a")
RUST = ("grass", "VR_shrub_mass", "#7a3b2e")
GROUND = {  # layers of the ground beside those of the kit
    "setts": ("pavers", "setts_grey", "#8b8a86"),
    "seam": ("concrete", "slab_seam", "#77746d"),
    "slab": ("concrete", "slab_pale", "#bab7ae"),
}
FOUNTAIN, BED, PAVED = (-133.2, -105.3), 4.2, 10.0  # its bed's radius, that of the round paving
PARK = Polygon([(-150, -98), (-146, -91.5), (-138, -88), (-117.6, -91), (-117.6, -105),
                (-120.5, -121), (-125, -131), (-128.4, -133.6), (-141, -118.5)])  # fmt: skip
STATE = Polygon([(-105, -95.6), (-121, -95.0), (-121, -110), (-128.4, -132.1), (-123.6, -139.9),
                 (-116, -131), (-108, -108)])  # fmt: skip
CURBS = STATE.buffer(1.5)  # no yellow paint on these curbs
WALLED = Polygon([(-137.4, -116.1), (-138.2, -112.5), (-122.0, -109.5), (-124.5, -120.6),
                  (-127.2, -128.4), (-129.6, -128.2)])  # fmt: skip
CORNER = Polygon([(-126.2, -94.9), (-121.4, -95.6), (-121.6, -98.6), (-125.4, -98.9)])
SLOPE = Polygon([(-119.4, -143.6), (-115.6, -134.6), (-111.8, -136.2), (-111.6, -142.8)])
GRILL = "1084096935"
SHELTER, ALONG = (-132.3, -121.7), (0.48, -0.877)  # the avenue's way to the south-east
POLES = [(157, 9.0, "white"), (138, 11.0, "states"), (117, 9.0, None)]  # degrees round the fountain
FLAGS, WELCOME = 11.7, 147.5  # their distance from the fountain; the sign's degrees
BOARD = (-136.0, -116.6)
TREES = [(-130.8, -97.9), (-136.6, -98.3), (-140.5, -102.6), (-140.3, -108.6), (-136.4, -112.4),
         (-130.3, -112.6), (-125.3, -107.3), (-126.4, -101.3), (-120.9, -104.2),
         (-127.5, -125.4)]  # fmt: skip
POSTS = [(-143.1, -109.6), (-133.9, -125.0)]  # the large lamps on the avenue
SEATS, LAMPS = (94, 138, 182, 226, 270, 342), (100, 178, 262, 355)
MAST = ((-169.1, -98.7), (-160.6, -94.3))  # across the avenue from the round end: foot, arm's end
BINS = [(-127.6, -111.0), (-139.4, -113.6)]
SHOPS = (-34.5, -377.8)  # behind the curved wall, from two pictures from the road, December 2026
ROWS = [  # the white panels from the top: (words, colour) from left to right
    [("Super Foodtown", "#b5262f")], [("SOAR N BOUNCE", "#2b3a75")], [("LEVELUP MD", "#8a2f2c")],
    [("BUY RITE", "#c79a1e")], [], [("", ""), ("verizon", "#f1f0ea")],
    [("VARITAGE", "#2e3133"), ("KUMON", "#4a6f9a")], [("WNB FACTORY", "#2e3133"), ("", "")],
    [("RETAIL PARKING AVAILABLE", "#1b1c1e")], [("WELCOME", "#77797b")],
]  # fmt: skip


def on(r, degrees):
    t = math.radians(degrees)
    return FOUNTAIN[0] + r * math.cos(t), FOUNTAIN[1] + r * math.sin(t)


def by_shelter(s, t):
    """`s` along the avenue and `t` away from it, from the middle of the shelter."""
    u = ALONG
    return SHELTER[0] + u[0] * s - u[1] * t, SHELTER[1] + u[1] * s + u[0] * t


def walled():
    """The long bed behind the shelter and at its ends, hollow toward the round paving."""
    stand = Polygon([by_shelter(*q) for q in ((-3, -5), (3, -5), (3, 1.6), (-3, 1.6))])
    return max(areas(WALLED.difference(Point(FOUNTAIN).buffer(PAVED, 12) | stand)),
               key=lambda g: g.area)  # fmt: skip


def low_bed():
    """The green bed the flagpoles stand in."""
    turn = [106 + 7 * k for k in range(10)]
    return Polygon([on(12.7, a) for a in turn] + [on(10.6, a) for a in reversed(turn)])


def mend(d):
    """Three of the scan's boxes on the grill's roof are its skylight, which `grill` draws."""
    for b in d["buildings"]:
        if b["id"] == GRILL:
            b["body"] = [q for q in b["body"] if q[0][0][0] > -95 or q is b["body"][0]]


def redraw(d):
    """The ground layers `d` with the square's paving and State Street's setts."""
    asphalt = d["road"] | d["white"] | d["yellow"]
    setts = asphalt.intersection(STATE)
    d["yellow"] = d["yellow"].difference(setts)
    d["road"] = d["road"] | setts.difference(d["white"])
    park = PARK.difference(asphalt)
    for key in ("lawn", "yard", "lot"):
        d[key] = d[key].difference(park)
    green = low_bed().intersection(park)
    slope = SLOPE.intersection(d["yard"] | d["lot"] | d["lawn"])
    for key in ("yard", "lot"):
        d[key] = d[key].difference(slope)
    d["pave"], d["lawn"] = (d["pave"] | park).difference(green), d["lawn"] | green | slope
    band = park.intersection(asphalt.buffer(1.5)).difference(green)
    inner = park.difference(band | green)
    disc = Point(FOUNTAIN).buffer(PAVED, 12)
    seams = [disc.exterior, Point(FOUNTAIN).buffer(7.1, 12).exterior]
    seams += [LineString([on(BED, a), on(PAVED, a)]) for a in range(0, 360, 20)]
    u, v = ALONG, (-ALONG[1], ALONG[0])
    for k in range(-12, 13):  # outside the round, square to the avenue
        for a, b in ((u, v), (v, u)):
            c = FOUNTAIN[0] + a[0] * 2.4 * k, FOUNTAIN[1] + a[1] * 2.4 * k
            line = LineString([(c[0] + b[0] * e, c[1] + b[1] * e) for e in (-32, 32)])
            seams.append(line.difference(disc))
    seam = unary_union([g.buffer(0.025, cap_style="flat") for g in seams]).intersection(inner)
    seam = seam.difference(walled() | CORNER | Point(FOUNTAIN).buffer(BED - 0.1))
    d["brick"] = d["brick"].difference(green) | band
    return {"setts": setts.difference(d["white"]), "seam": seam, "slab": inner, **d}


def spots():
    """(x, y, radius) of what the props keep away from."""
    return [
        (*FOUNTAIN, BED + 0.2),
        *((*on(FLAGS, a), 0.5) for a, *_ in POLES),
        (*on(FLAGS, WELCOME), 0.9),
        (*SHOPS, 1.9),
        *((*by_shelter(s, 0), 1.9) for s in (-1.5, 1.5)),
        *((*q, 0.4) for q in BINS),
        (*MAST[0], 0.6),
    ]


def raised(m, shape, z, high):
    """A bed in a brick wall `high` over the ground `z`, with a coping."""
    shape = orient(shape)
    out, inner = shape.buffer(0.05, join_style="mitre"), shape.buffer(-0.28, join_style="mitre")
    top = z + high + 0.09

    def sides(ring, z0, z1, mat):
        for a, b in zip(ring.coords, ring.coords[1:], strict=False):
            m.poly([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], mat)

    sides(shape.exterior, z - 0.35, z + high, BRICK)
    sides(orient(out).exterior, z + high, top, COPING)
    for t in cdt(out.difference(inner)):
        m.poly([(*q, top) for q in t], COPING)
    for g in areas(inner):
        sides(orient(g, -1).exterior, z + high - 0.12, top, COPING)
        for t in cdt(g):
            m.poly([(*q, z + high - 0.1) for q in t], garden.MULCH)


def scatter(shape, step, edge=0.6):
    """Spots over a bed, in rows that stand between each other."""
    inner = shape.buffer(-edge)
    x0, y0, x1, y1 = shape.bounds
    rows = range(int((y1 - y0) / step) + 1)
    out = [(x0 + step * (i + 0.5 * (j % 2)), y0 + step * j) for j in rows
           for i in range(int((x1 - x0) / step) + 2)]  # fmt: skip
    return [q for q in out if inner.contains(Point(q))]


def fountain(m, p):
    """The round bed in bloom and the iron fountain: a wide bowl on a foot, a small one over it."""
    z = p.z(*FOUNTAIN)
    raised(m, Point(FOUNTAIN).buffer(BED, 8), z, 0.5)
    leaf = Point(FOUNTAIN).buffer(BED - 0.45, 6).difference(Point(FOUNTAIN).buffer(1.3, 6))
    for t in cdt(leaf):
        m.poly([(*q, z + 0.47) for q in t], garden.BODY)
    for k in range(190):  # flowers, evenly over the ring
        q = on(math.sqrt(1.6**2 + (3.7**2 - 1.6**2) * (k + 0.5) / 190), k * 137.508)
        r, foot = 0.16 + 0.03 * math.sin(k * 1.9), z + 0.52
        tip = (*q, foot + 0.1 + 0.04 * math.sin(k * 5.1))
        rim = ring(q, r, 5, k)
        for a, b in zip(rim, rim[1:] + rim[:1], strict=True):
            m.poly([(*a, foot), (*b, foot), tip], BLOOM if k % 5 in (1, 3) else YELLOW)
    for k in range(9):
        garden.bush(m, on(2.0 + 1.3 * (k % 2), 40 * k + 12), z + 0.4, 0.34, 0.55)
    rim = [(1.35, 0.3), (1.35, 0.8), (1.12, 0.8), (1.12, 0.6)]
    turned(m, FOUNTAIN, [(r, z + h) for r, h in rim], COPING)
    m.poly([(*q, z + 0.68) for q in ring(FOUNTAIN, 1.15)], WATER)
    form = [(0.36, 0.0), (0.34, 0.1), (0.15, 0.22), (0.12, 0.5), (0.2, 0.62), (0.62, 0.78),
            (0.86, 0.96), (0.88, 1.02), (0.8, 1.0), (0.12, 0.86), (0.08, 1.0), (0.08, 1.3),
            (0.3, 1.42), (0.42, 1.55), (0.38, 1.55), (0.07, 1.46), (0.09, 1.68),
            (0, 1.8)]  # fmt: skip
    turned(m, FOUNTAIN, [(r, z + 0.62 + h) for r, h in form], IRON, 14)
    m.poly([(*q, z + 0.62 + 0.94) for q in ring(FOUNTAIN, 0.7, 14)], WATER)


def beds(m, p):
    """The long bed at the shelter with its shrubs, the hedge in its bed at State Street, the green
    round the flagpoles."""
    long = walled()
    z = p.z(*long.centroid.coords[0])
    raised(m, long, z, 0.65)
    for k, q in enumerate(scatter(long, 1.45, 0.75)):
        if math.dist(q, BOARD) < 0.9 or math.dist(q, TREES[-1]) < 0.8:
            continue
        if k % 4 == 2:
            garden.cypress(m, q, z + 0.55, 0.42, 1.35, garden.BODY, 9, 7)
        else:
            garden.bush(m, q, z + 0.5, 0.55, 0.8 + 0.1 * math.sin(k * 2.3))
    z = p.z(*CORNER.centroid.coords[0])
    raised(m, CORNER, z, 0.4)
    core = orient(CORNER.buffer(-0.5, join_style="mitre")).exterior.coords[:-1]
    m.prism(core, z + 0.25, z + 1.15, ("grass", "SW_foliage_hedge_lime", "#7f8f3a"))
    for k in range(12):
        a, r = 109 + 4.9 * k, (11.1, 12.1)[k % 2]
        q = on(r, a)
        if min(abs(a - WELCOME), *(abs(a - b) for b, *_ in POLES)) > 2.2:
            garden.bush(m, q, p.z(*q) - 0.03, 0.42, 0.6, LIME)
    for a in (112.5, 127, 143, 152.5, 163):
        q = on(11.3, a)
        garden.grass(m, q, p.z(*q), 0.4, 1.2, garden.BODY,
                     ("grass", "trim_b8a878", "#b8a878"), 18)  # fmt: skip
    for a in range(104, 173, 8):
        q = on(13.0, a)
        low = p.z(*q)
        m.prism(ring(q, 0.07, 6), low - 0.1, low + 0.75, BLACK)


def pole(m, z0, q, high, cloth):
    m.prism(ring(q, 0.13, 8), z0 - 0.1, z0 + 0.25, WHITE)
    low, head = ring(q, 0.07, 8), ring(q, 0.042, 8)
    skin(m, low, head, z0 + 0.25, z0 + high, WHITE)
    top = z0 + high
    ball = [(0, -0.02), (0.09, 0.05), (0.09, 0.12), (0, 0.19)]
    turned(m, q, [(r, top + h) for r, h in ball], GOLD, 8)
    if cloth == "states":
        civic.flag(m, q, top - 0.25, math.radians(62), 2.2)
    if cloth != "white":
        return
    u = (0.47, 0.88)
    for k in range(6):
        row = []
        for s in (1.7 * k / 6, 1.7 * (k + 1) / 6):
            w = 0.12 * math.sin(3 * s) * min(1, s)
            row.append((q[0] + u[0] * (s + 0.05) - u[1] * w, q[1] + u[1] * (s + 0.05) + u[0] * w))
        four = [(*row[0], top - 1.35), (*row[1], top - 1.35), (*row[1], top - 0.25),
                (*row[0], top - 0.25)]  # fmt: skip
        m.poly(four, BLOOM)
        m.poly(four[::-1], BLOOM)


def shelter(m, p):
    """Black posts, a bench, a low hip roof of ribbed metal; of the clear walls at the back and the
    ends only the frames."""
    z, u, at = p.z(*SHELTER), ALONG, by_shelter
    m.box(SHELTER, u, (2.75, 1.45), z - 0.4, z + 0.05, COPING)
    for s in (-2.6, -0.87, 0.87, 2.6):
        for t in (-1.3, 1.3) if abs(s) > 1 else (1.3,):
            m.box(at(s, t), u, (0.06, 0.06), z, z + 2.45, BLACK)
    walls = [(at(0, 1.3), (2.6, 0.012)), *((at(s, 0.2), (0.012, 1.1)) for s in (-2.6, 2.6))]
    for c, half in walls:
        for h in (0.26, 1.2, 2.2):
            m.box(c, u, tuple(max(e, 0.03) for e in half), z + h, z + h + 0.05, BLACK, True)
    m.box(at(0, 0.95), u, (1.7, 0.2), z + 0.46, z + 0.52, BLACK, True)
    for s in (-1.4, 0, 1.4):
        m.box(at(s, 0.95), u, (0.04, 0.16), z + 0.05, z + 0.46, BLACK)
    m.box(SHELTER, u, (2.7, 1.4), z + 2.45, z + 2.6, BLACK, True)
    eave, top = z + 2.6, z + 3.45
    low = [(*at(*q), eave) for q in ((-3.1, -1.75), (3.1, -1.75), (3.1, 1.75), (-3.1, 1.75))]
    high = [(*at(s, 0), top) for s in (-1.4, 1.4)]
    m.poly(low[::-1], BLACK)
    m.poly([low[0], low[1], high[1], high[0]], RED)
    m.poly([low[2], low[3], high[0], high[1]], RED)
    m.poly([low[1], low[2], high[1]], RED)
    m.poly([low[3], low[0], high[0]], RED)
    for k in range(-5, 6):  # the ribs of the two long slopes
        s = 0.56 * k
        up = min(1.0, (3.1 - abs(s)) / 1.7)
        for way in (-1, 1):
            a, b = at(s, 1.75 * way), at(s, 1.75 * way * (1 - up))
            bar(m, (*a, eave + 0.02), (*b, eave + 0.85 * up + 0.02), 0.025, RED)


def arched(m, at, face, wide, foot, top, mats, ink):
    """A board with a round top on two posts that looks along `face`; `ink(side)` writes on it."""
    d = math.hypot(*face)
    n = (face[0] / d, face[1] / d)
    u = (-n[1], n[0])
    for s in (-wide / 2 + 0.08, wide / 2 - 0.08):
        m.box((at[0] + u[0] * s, at[1] + u[1] * s), u, (0.05, 0.04), foot[0], foot[1] + 0.1,
              mats["post"])  # fmt: skip
    rise = wide * 0.22
    shape = [(0, foot[1]), (wide, foot[1])]
    shape += [(wide / 2 + wide / 2 * math.cos(t), top - rise + rise * math.sin(t))
              for t in (math.pi * k / 10 for k in range(11))]  # fmt: skip
    for way in (1, -1):
        a, b = ((at[0] + n[0] * 0.05 * way + u[0] * s * way, at[1] + n[1] * 0.05 * way
                 + u[1] * s * way) for s in (-wide / 2, wide / 2))  # fmt: skip
        w = Face(m, a, b, mats)
        w.raised(Polygon(shape), "field", 0.0, -0.05)
        ink(w)


def disc(w, s, z, r, mat, out, n=18):
    w.sheet(Polygon(ring((s, z), r, n)), mat, out)


def boards(m, p):
    """WELCOME between the flagpoles, VENNER PARK on the bed beside the shelter."""
    q = on(FLAGS, WELCOME)
    z = p.z(*q)

    def welcome(w):
        write(w, "WELCOME", 0.135, 0.6, z + 1.5, "ink", 0.012)
        disc(w, 0.6, z + 1.08, 0.32, "red", 0.01)
        disc(w, 0.6, z + 1.08, 0.255, "field", 0.016)
        for t in word("B", 0.32, face="DejaVu Serif")[0]:  # it leans, as in script
            lean = [(0.56 + a + 0.25 * b, z + 0.92 + b) for a, b in t]
            m.poly([w.at(*q, 0.022) for q in lean], SIGN_RED)
        w.flat(0.2, 1.0, z + 0.54, z + 0.62, "ink", 0.012)

    mats = {"post": WHITE, "field": CREAM, "ink": BLACK, "red": SIGN_RED}
    face = (q[0] - FOUNTAIN[0], q[1] - FOUNTAIN[1])
    arched(m, q, face, 1.2, (z - 0.3, z + 0.4), z + 1.9, mats, welcome)
    y = p.z(*BOARD) + 0.55

    def venner(w):
        disc(w, 0.8, y + 1.32, 0.2, "gold", 0.01)
        disc(w, 0.8, y + 1.32, 0.13, "ink", 0.016)
        write(w, "VENNER PARK", 0.15, 0.8, y + 0.84, "ink", 0.012)
        w.flat(0.35, 1.25, y + 0.62, y + 0.68, "ink", 0.012)

    mats = {"post": BLACK, "field": GREEN, "ink": CREAM, "gold": GOLD}
    arched(m, BOARD, (-0.93, 0.1), 1.6, (y - 0.3, y + 0.45), y + 1.65, mats, venner)


def board(m, p, at, face, wide, foot, top, mats):
    """A two-sided board on two posts that looks along `face`; returns both sides as walls."""
    d = math.hypot(*face)
    u = (-face[1] / d, face[0] / d)
    z = p.z(*at)
    ends = [(at[0] + u[0] * s, at[1] + u[1] * s) for s in (-wide / 2, wide / 2)]
    for q in ends:
        m.box(q, u, (0.09, 0.09), z - 0.3, z + top + 0.05, mats["post"])
    m.box(at, u, (wide / 2, 0.06), z + foot, z + top, mats["field"], True)
    n = (face[0] / d * 0.06, face[1] / d * 0.06)
    a, b = ends
    return z, [Wall(m, (a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), mats),
               Wall(m, (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1]), mats)]  # fmt: skip


def signs(m, p):
    """The tall sign of the shops at the six corners: a dark head with a round top, white panels
    between two black posts. UNVERIFIED: its back, whose small
    names are left out, and their order."""
    inks = {c: ("plaster", "sign_" + c[1:], c) for r in ROWS for _, c in r if c}
    mats = inks | {"post": BLACK, "field": ("metal", "trim_3a3d42", "#3a3d42"), "light": CREAM,
                   "white": WHITE, "red": ("plaster", "sign_b5262f", "#b5262f")}  # fmt: skip
    wide = 3.4
    z, sides = board(m, p, SHOPS, (0.0, 1.0), wide, 2.7, 8.1, mats)
    for s in (-wide / 2, wide / 2):
        m.box((SHOPS[0] + s, SHOPS[1]), (1, 0), (0.14, 0.14), z - 0.3, z + 8.2, BLACK)
    for w in sides:
        north = w.n[1] > 0
        f, mid = Face(m, w.at(0, 0)[:2], w.at(wide, 0)[:2], mats), wide / 2
        f.raised(Point(mid, z + 7.95).buffer(0.62).intersection(box(0, z + 8.1, wide, z + 9)),
                 "field", 0.0, -0.06)  # fmt: skip
        f.sheet(Point(mid, z + 8.12).buffer(0.3).difference(Point(mid, z + 8.12).buffer(0.26)),
                "light", 0.02)  # fmt: skip
        write(f, "BS", 0.2, mid, z + 8.02, "light", 0.02, face="DejaVu Serif")
        write(f, "THE SHOPS AT", 0.09, mid, z + 7.66, "light", 0.02)
        write(f, "BLOOMFIELD", 0.27, mid, z + 7.3, "light", 0.02, face="DejaVu Serif")
        write(f, "STATION", 0.27, mid, z + 6.93, "light", 0.02, face="DejaVu Serif")
        top = z + 6.8
        for row in ROWS:
            cells = max(1, len(row))
            for k in range(cells):
                a = 0.2 + (wide - 0.4) * k / cells
                e = 0.2 + (wide - 0.4) * (k + 1) / cells - (0.03 if k < cells - 1 else 0)
                text, ink = row[k] if row else ("", "")
                f.flat(a, e, top - 0.36, top, "red" if text == "verizon" else "white", 0.02)
                if text and north:
                    high = min(0.17, 0.85 * (e - a) / word(text, 1.0)[1])
                    write(f, text, high, (a + e) / 2, top - 0.18 - high / 2, ink, 0.035)
            top -= 0.405


def grill(m, p):
    """Across State Street: the low terrace wall before the grill, the brick foot of its front, the
    sloped skylight on its flat roof; the shrubs and two cone evergreens south of it."""
    a, b = (-107.2, -96.9), (-110.7, -115.9)
    n = math.dist(a, b)
    u = ((b[0] - a[0]) / n, (b[1] - a[1]) / n)
    at = lambda s, t: (a[0] + u[0] * s + u[1] * t, a[1] + u[1] * s - u[0] * t)  # noqa: E731
    for s0, s1 in ((1.0, 8.9), (11.1, 18.4)):  # open before the door
        c = at((s0 + s1) / 2, 1.5)
        z = p.z(*c)
        m.box(c, u, ((s1 - s0) / 2, 0.12), z - 0.3, z + 0.75, BRICK)
        m.box(c, u, ((s1 - s0) / 2 + 0.04, 0.17), z + 0.75, z + 0.83, COPING, True)
    w = Face(m, a, b, {"foot": BRICK})
    for s0, s1 in ((0.95, 0.445 * n), (0.555 * n, n - 0.95)):
        w.slab(s0, s1, 39.7, 40.85, 0.06, "foot")
    c, v, z = (-104.0, -113.4), (0.8, 0.6), 43.75
    side = (-v[1], v[0])
    low, high = ([(c[0] + v[0] * s + side[0] * t, c[1] + v[1] * s + side[1] * t) for s in (-5, 5)]
                 for t in (-1.2, 1.2))  # fmt: skip
    pane = [(*low[0], z + 0.5), (*low[1], z + 0.5), (*high[1], z + 3.4), (*high[0], z + 3.4)]
    m.poly(pane, CLEAR)
    m.poly([(*low[0], z), (*low[1], z), (*low[1], z + 0.5), (*low[0], z + 0.5)], WHITE)
    m.poly([(*high[1], z), (*high[0], z), (*high[0], z + 3.4), (*high[1], z + 3.4)], WHITE)
    for i, way in ((0, -1), (1, 1)):
        end = [(*low[i], z), (*high[i], z), (*high[i], z + 3.4), (*low[i], z + 0.5)]
        m.poly(end[::way], WHITE)
    for k in range(9):
        e = k / 8
        p0, p1 = (tuple(r[0][j] + (r[1][j] - r[0][j]) * e for j in (0, 1)) for r in (low, high))
        bar(m, (*p0, z + 0.53), (*p1, z + 3.43), 0.04, WHITE)
    for k, q in enumerate(scatter(SLOPE, 1.5)):
        garden.bush(m, q, p.z(*q) - 0.05, 0.6, 0.85, RUST if k % 3 == 1 else garden.BODY)
    for q in ((-112.6, -137.2), (-112.4, -141.8)):
        garden.cypress(m, q, p.z(*q), 0.6, 3.4, garden.BODY, 10, 10)


def mast(m, p):
    """The grey signal mast across from the round end: a double arm with one yellow light, which
    looks at those who come down the avenue (its way is a guess)."""
    foot, end = MAST
    z, u = monument.pole(m, p, foot, 6.6), monument.unit(foot, end)
    monument.arm(m, foot, end, z + 6.2, (-u[1], u[0]), (0.95,))


def build(m, p):
    with m.inferred():
        mast(m, p)
        fountain(m, p)
        beds(m, p)
        for a, high, cloth in POLES:
            q = on(FLAGS, a)
            pole(m, p.z(*q), q, high, cloth)
        shelter(m, p)
        boards(m, p)
        for q in BINS:
            z = p.z(*q)
            garden.bin_(m, q, z)
            turned(m, q, [(0.285, z + 0.62), (0.285, z + 0.74)], YELLOW, 8)
        if any(b["id"] == GRILL for b in p.d["buildings"]):  # a square is built without far ones
            grill(m, p)
        signs(m, p)


def plant(p):
    """The square's broad trees, in place of the survey's, in their square pits, those of State
    Street as broad; the benches round the fountain and the small lamps. The kind stands for one
    with small leaves that turn orange-red."""
    d, x, state = p.d, p.props, STATE.buffer(5)
    maple = d["kinds"].index("RedMaple")
    rest = [t for t in d["trees"] if not PARK.contains(Point(t[:2]))]
    for t in rest:
        if state.contains(Point(t[:2])):
            t[2:5] = max(t[2], 8.6), max(t[3], 3.9), maple
    bed = walled()
    for k, q in enumerate(TREES):
        d["trees"].append([*q, round(9.2 + 0.45 * (k * 3 % 5), 2), (4.1, 4.25, 4.4)[k % 3], maple])
        if not bed.contains(Point(q)):
            x.put("grate_tree", *q, 0, 0.6, always=True)
    mine = d["trees"][-len(TREES) :]
    d["trees"][:] = rest + mine
    n = len(TREES)
    for a in SEATS:
        n += x.put("bench", *on(5.6, a), math.radians(a + 180), 0.6, always=True)
    for a in LAMPS:
        n += x.put("lamp_goose", *on(9.4, a), math.radians(a + 180), 0.3, 0.74, always=True)
    over = math.atan2(-ALONG[0], ALONG[1])  # their arms reach over the avenue
    for q in POSTS:
        n += x.put("lamp_goose", *q, over, 0.5, always=True)
    return n


def keep(x):
    """No hydrant, bin, pot, meter or young tree of the streets' rules stands in the square."""
    x0, y0, x1, y1 = PARK.bounds
    for i in range(int((x1 - x0) / 2) + 1):
        for j in range(int((y1 - y0) / 2) + 1):
            if PARK.contains(Point(x0 + 2 * i, y0 + 2 * j)):
                x.hold(x0 + 2 * i, y0 + 2 * j, 1.2)
    return 0
