"""The six corners, where Bloomfield Avenue meets Broad Street, Glenwood Avenue and Washington
Street: the two small squares with their curved brick walls, the white flagpole, the pots, the
crossings of white bars, the black signal masts with their signs, the gravel lot at the west corner,
and the words on the shops round the west square. And the strip of brick behind the curb of the
shopping streets.

Seen from the road in December 2026 (masts, signs, flagpole, walls, bars) and in the street in
October 2026 (paving, urns, pots, the lot); the curves of the walls and most feet are from the
state's aerial of 2020, within half a metre. UNVERIFIED: every height, the backs of the walls, the
urns' form, the plants' kinds, the lights that nobody saw from their front, the strip's width and
where it stops.
"""

import math

import garden
import monument
from forms import ring, turned
from letters import word, write
from looks import material, paint
from openings import Face
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from streetlines import ISLANDS, STREETS

PAVER = ("pavers", "herringbone_walk", "#a06d5f")
GRAVEL = ("gravel", "lot_gravel", "#968f82")
GROUND = {"brick": PAVER, "gravel": GRAVEL}  # layers of the ground beside those of the kit
BRICK = material("brick", "#8f5a45")
COPING = ("stone", "trim_c9c3b4", "#c9c3b4")
CREAM = ("", "trim_e6dfd0", "#e6dfd0")
DISC = ("brick", "disc_8a4a38", "#8a4a38")
BLACK, WHITE, RED = monument.BLACK, monument.WHITE, monument.RED
STREET_GREEN = ("metal", "sign_1f7a4d", "#1f7a4d")
BLUE = ("", "trim_2b3a75", "#2b3a75")
LEAF, LIME = garden.BODY, ("grass", "MY_shrub_mass", "#8fa53a")
DARK_RED = ("mulch", "leaves_74343f", "#74343f")
CLAY = ("", "trim_a9512f", "#a9512f")
# centre, radius outside, from and to in degrees, where a plaque stands on a rise of the coping
NORTH = ((-7.9, -346.5), 3.9, 100, 252, 172)
SOUTH = ((-30.3, -374.4), 3.9, 2, 150, 70)
LOW = ((-22.9, -377.3), 3.8, 180, 262, None)
WALLS = [NORTH, SOUTH, LOW]
PAVED = [  # concrete up to the shops
    Polygon([(-3, -328), (-13, -340), (-13, -350), (-7, -360), (-4, -361), (-0.5, -337),
             (-1, -328)]),
    Polygon([(-42, -381), (-34, -368), (-29, -365), (-25, -366), (-15, -385), (-22, -388)]),
    Polygon([(-43.5, -350), (-51.3, -357.8), (-46, -358.6), (-39.5, -350.5), (-42, -347)]),
]  # fmt: skip
LOT = Polygon([(-43.9, -350.1), (-51.3, -357.6), (-56, -356.4), (-78, -349.4), (-83, -349.5),
               (-78.1, -333), (-69.3, -333.3), (-66.2, -334.1), (-63.8, -332.6), (-60.8, -337.1),
               (-58.9, -335.6), (-56.6, -340.5)])  # fmt: skip
CLOTH = [(-82.4, -350.6), (-77.4, -334.4), (-69.6, -334.6)]  # the fence at the lot's back
ALONG = (0.45, -0.893)  # Bloomfield Avenue, the way to the south-east
# the crossings: the ends of their middle lines, the way the bars run (None: across the line)
CROSSINGS = [
    ((-26.5, -325.5), (-39.9, -337.9), ALONG),
    ((-23.2, -326.7), (-15.7, -342.2), None),
    ((-14.2, -349.9), (-26.6, -365.8), ALONG),
    ((-40.9, -352.7), (-31.1, -365.5), None),
    ((13.6, -385.0), (14.35, -398.2), None),
    ((-2.2, -407.3), (13.4, -400.6), ALONG),
    ((-57.0, -374.7), (-48.3, -385.4), None),
]
ONLY = [((-43.9, -314.6), ALONG)]  # the word on the lane, read by the driver who comes that way
FLAG, POT, POT_WEST = (-6.2, -344.8), (-7.0, -346.9), (-28.5, -368.7)
POT_NORTH, POT_SHOP = (-41.6, -348.8), (3.6, -379.4)
BENCHES = [((-4.5, -343.4), 184), ((-4.1, -347.3), 184), ((-6.7, -353.9), 190),
           ((-33.4, -381.0), 70), ((-27.9, -382.3), 70)]  # fmt: skip
BINS = [(-11.6, -353.0), (6.4, -381.2)]  # those of the streets' rules stand beside them
CABINET = (-24.6, -374.9)  # the grey-brown metal box
TREES = [(-5.4, -338.6, 4.6, 1.5, 3), (-6.0, -341.4, 4.4, 1.4, 0), (-6.4, -350.9, 4.3, 1.4, 0),
         (-6.6, -355.6, 4.6, 1.5, 3), (-35.6, -374.6, 5.0, 1.9, 0), (-22.6, -374.6, 4.8, 1.7, 3),
         (-1.6, -372.4, 5.0, 1.8, 0), (1.7, -377.6, 5.0, 1.8, 0)]  # fmt: skip
NEW_TREES = Polygon([(-45, -385), (-45, -330), (0, -330), (6.0, -377.0), (6.0, -384), (-16, -388)])
STRIP, SHOPPING = 0.9, ("Broad Street", "Bloomfield Avenue", "Washington Street", "Glenwood Avenue",
                        "Lackawanna Place")  # fmt: skip

# --- signals: here every mast is placed by hand (streetscape.py) ----------------------------------

AREA = box(-60, -415, 25, -315)
NW, SE = (-ALONG[0], -ALONG[1]), ALONG
# the foot, the end of the arm, the way the lights look, their shares of the arm, the signs
# (share of the arm, words, green or white)
ARMS = [
    ((-27.4, -322.4), (-35.0, -326.6), NW, (0.42, 0.68, 0.97), [(0.55, "Broad St", 1)]),
    ((-26.3, -368.7), (-18.9, -363.9), NW, (0.55, 0.97),
     [(0.2, "Glenwood Ave", 1), (0.76, "NO LEFT TURN", 0)]),
    ((-41.0, -351.5), (-36.6, -357.0), (0.79, 0.61), (0.7, 0.95),
     [(0.4, "NO LEFT TURN / NO TURN ON RED", 0)]),
    ((0.6, -376.7), (-6.4, -380.3), NW, (0.58, 0.97), [(0.77, "Washington St", 1)]),
    ((17.0, -398.4), (18.8, -391.4), (0.95, -0.31), (0.6, 0.95), [(0.3, "Bloomfield Ave", 1)]),
    ((-0.4, -412.3), (7.2, -408.3), NW, (0.42, 0.7, 0.97), [(0.55, "NO LEFT TURN", 0)]),
]  # fmt: skip
# posts without an arm: the foot, the ways their lights look, the way of the walk light
POSTS = [
    ((-14.9, -342.8), [SE, (0.79, 0.61)], (-0.45, 0.89)),
    ((-12.4, -351.6), [], (-0.62, -0.78)),
    ((-12.6, -391.2), [NW], (0.89, 0.45)),
    ((-3.9, -406.6), [], (0.92, 0.39)),
]
LAMPS = [((-24.3, -321.9), (-0.8, -0.6)), ((-39.0, -346.6), (0.89, -0.1)),
         ((-4.9, -365.6), (-0.893, -0.45)), ((-18.4, -381.7), (0.893, 0.45))]  # fmt: skip


def bars(a, b, way, wide=2.8, thick=0.6, gap=1.45):
    """The white bars of a crossing."""
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    w = way or (-u[1], u[0])
    lean = abs(u[0] * w[1] - u[1] * w[0])  # how much of the step counts across the bars
    n = round(d * lean / gap)
    out = []
    for k in range(n):
        s = d * (k + 0.5) / n
        c = (a[0] + u[0] * s, a[1] + u[1] * s)
        ends = [(c[0] + w[0] * e, c[1] + w[1] * e) for e in (-wide / 2, wide / 2)]
        out.append(LineString(ends).buffer(thick / 2, cap_style="flat"))
    return out


def painted(d):
    """The crossings as seen in 2026, in place of the two lines each that the aerial of 2020 had."""
    asphalt = d["road"] | d["white"] | d["yellow"]
    old = unary_union([LineString(q[:2]).buffer(2.05, cap_style="square") for q in CROSSINGS])
    new = [g for q in CROSSINGS for g in bars(*q)]
    for (x, y), u in ONLY:
        rows, wide = word("ONLY", 2.4)
        k = 2.2 / wide
        new += [Polygon([(x - u[1] * -s * k + u[0] * v, y + u[0] * -s * k + u[1] * v)
                         for s, v in r]).buffer(0.01) for r in rows]  # fmt: skip
    new = unary_union(new).intersection(asphalt)
    d["white"] = d["white"].difference(old) | new
    d["yellow"] = d["yellow"].difference(old | new)
    d["road"] = asphalt.difference(d["white"] | d["yellow"])


def redraw(d, center):
    """The ground layers `d` with the crossings, the squares and the brick; `center`: the shopping
    streets' area."""
    painted(d)
    street = d["road"] | d["white"] | d["yellow"]
    paved, gravel = unary_union(PAVED).difference(street), LOT.difference(street)
    for key in ("lawn", "yard", "lot", "pave"):
        d[key] = d[key].difference(gravel if key == "pave" else paved | gravel)
    d["pave"] = d["pave"] | paved.difference(gravel)
    lines = unary_union([LineString(s["line"]) for s in STREETS if s["name"] in SHOPPING])
    strip = street.intersection(center.buffer(20)).buffer(STRIP, join_style="mitre")
    brick = strip.intersection(lines.buffer(17)).intersection(center).intersection(d["pave"])
    brick = brick.difference(unary_union([Polygon(r) for k in ISLANDS.values() for r in k]))
    return {"brick": brick, "gravel": gravel, **d}


# --- the walls ------------------------------------------------------------------------------------


def round_wall(m, p, centre, r, a0, a1, plaque):
    z = p.z(*centre)
    n = max(6, round((a1 - a0) / 7))
    turn = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    at = lambda t, r: (centre[0] + r * math.cos(t), centre[1] + r * math.sin(t))  # noqa: E731
    from_mid = lambda t: r * (t - math.radians(plaque)) / 1.5  # noqa: E731
    top = [0.0 if plaque is None else 0.62 * math.exp(-(from_mid(t) ** 2)) for t in turn]
    top = [z + 0.72 + e for e in top]
    for foot, high, out, back, mat in ((-0.3, 0, 0, 0.36, BRICK), (0, 0.1, 0.05, 0.41, COPING)):
        low = [z + foot] * (n + 1) if mat is BRICK else top
        for k in range(n):
            a, b = at(turn[k], r + out), at(turn[k + 1], r + out)
            c, d = at(turn[k + 1], r - back), at(turn[k], r - back)
            up = top[k] + high, top[k + 1] + high
            m.poly([(*a, low[k]), (*b, low[k + 1]), (*b, up[1]), (*a, up[0])], mat)
            m.poly([(*c, low[k + 1]), (*d, low[k]), (*d, up[0]), (*c, up[1])], mat)
            if mat is COPING:
                m.poly([(*a, up[0]), (*b, up[1]), (*c, up[1]), (*d, up[0])], mat)
        for k, (e, f) in ((0, (r - back, r + out)), (n, (r + out, r - back))):
            e, f = at(turn[k], e), at(turn[k], f)
            m.poly([(*e, low[k]), (*f, low[k]), (*f, top[k] + high), (*e, top[k] + high)], mat)
    if plaque is None:
        return
    t = math.radians(plaque)
    u, (x, y) = (-math.sin(t), math.cos(t)), at(t, r + 0.02)
    a, b = ((x + u[0] * s, y + u[1] * s) for s in (-0.5, 0.5))
    w, c = Face(m, a, b, {"cream": CREAM, "disc": DISC}), (0.5, z + 0.8)
    disc = lambda k: Polygon(ring(c, k, 24))  # noqa: E731
    w.raised(disc(0.42), "disc", 0.06, -0.1)
    w.sheet(disc(0.42).difference(disc(0.37)) | disc(0.33).difference(disc(0.31)), "cream", 0.07)
    write(w, "B", 0.36, 0.5, z + 0.62, "cream", 0.07, face="DejaVu Serif")


def end_posts(m, p, centre, r, a0, a1, _):
    """The brick posts at both ends of a wall, each with a pale urn full of plants."""
    z = p.z(*centre)
    for a in (a0 - 6, a1 + 6):
        t = math.radians(a)
        q = centre[0] + (r - 0.18) * math.cos(t), centre[1] + (r - 0.18) * math.sin(t)
        u = (math.cos(t), math.sin(t))
        m.box(q, u, (0.31, 0.31), z - 0.3, z + 0.95, BRICK)
        m.box(q, u, (0.37, 0.37), z + 0.95, z + 1.05, COPING, bottom=True)
        turned(m, q, [(0.18, z + 1.05), (0.09, z + 1.14), (0.12, z + 1.2), (0.3, z + 1.45),
                      (0.33, z + 1.5), (0.0, z + 1.5)], COPING, 12)  # fmt: skip
        garden.bush(m, q, z + 1.42, 0.3, 0.42, LEAF)


def pot(m, p, q, wide=0.55):
    """A big round pot of terracotta: dark red leaves within, lime-green ones that hang over it."""
    z, k = p.z(*q), wide / 0.55
    turned(m, q, [(0.34 * k, z - 0.1), (0.4 * k, z + 0.2), (0.53 * k, z + 0.7), (wide, z + 0.72),
                  (wide, z + 0.82), (0.0, z + 0.82)], CLAY, 16)  # fmt: skip
    for i in range(5):
        t = math.tau * i / 5
        c = q[0] + 0.4 * k * math.cos(t), q[1] + 0.4 * k * math.sin(t)
        garden.bush(m, c, z + 0.66, 0.22 * k, 0.34, LIME)
    garden.bush(m, q, z + 0.72, 0.38 * k, 0.75, DARK_RED)


def flagpole(m, p):
    z = p.z(*FLAG)
    turned(m, FLAG, [(0.2, z - 0.1), (0.2, z + 0.08), (0.085, z + 0.1), (0.045, z + 9.6),
                     (0.0, z + 9.62)], WHITE, 10)  # fmt: skip
    turned(m, FLAG, [(0.0, z + 9.6), (0.09, z + 9.69), (0.0, z + 9.78)], monument.YELLOW, 8)
    # the flag hangs half open on a day with little wind
    steps, long, high, top = 8, 1.5, 1.0, z + 9.35
    spots = [(FLAG[0] + 0.06 + long * 0.62 * k / steps, FLAG[1] - 0.1 * math.sin(k * 1.5),
              0.85 * (k / steps) ** 1.4) for k in range(steps + 1)]  # fmt: skip
    for k, ((x0, y0, d0), (x1, y1, d1)) in enumerate(zip(spots, spots[1:], strict=False)):
        for i in range(7):
            a, b = top - high * i / 7, top - high * (i + 1) / 7
            mat = monument.BLUE if k < 3 and i < 4 else RED if i % 2 == 0 else WHITE
            q = [(x0, y0, b - d0), (x1, y1, b - d1), (x1, y1, a - d1), (x0, y0, a - d0)]
            m.poly(q, mat)
            m.poly(q[::-1], mat)


# --- masts ----------------------------------------------------------------------------------------


class Dark:
    """The mesh, in which the steel and the housings of monument.py's masts are black."""

    def __init__(self, m):
        self.m = m

    def __getattr__(self, name):
        return getattr(self.m, name)

    def poly(self, pts, mat):
        self.m.poly(pts, BLACK if mat in (monument.ZINC, monument.YELLOW) else mat)

    def tris(self, pts, faces, mat, *rest):
        self.m.tris(pts, faces, BLACK if mat == monument.ZINC else mat, *rest)

    def box(self, c, u, half, z0, z1, mat, **more):
        mat = BLACK if mat in (monument.ZINC, monument.YELLOW) else mat
        self.m.box(c, u, half, z0, z1, mat, **more)


def name_plate(m, at, look, top, text, green):
    """A street's name, white on green, or an order, black on white; both sides can be read."""
    rows = text.split(" / ")
    high = 0.36 if green else 0.12 + 0.22 * len(rows)
    wide = max(word(r, 0.17 if green else 0.14)[1] for r in rows) + 0.24
    u = (-look[1], look[0])
    m.box(at, u, (wide / 2, 0.015), top - high, top, STREET_GREEN if green else WHITE, bottom=True)
    for way in (1, -1) if green else (1,):
        c = (at[0] + look[0] * 0.015 * way, at[1] + look[1] * 0.015 * way)
        a, b = ((c[0] + u[0] * s * way, c[1] + u[1] * s * way) for s in (-wide / 2, wide / 2))
        w = Face(m, a, b, {"ink": WHITE if green else BLACK})
        for k, r in enumerate(rows):
            write(w, r, 0.17 if green else 0.14, wide / 2,
                  top - (0.27 if green else 0.23) - 0.22 * k, "ink", 0.006)  # fmt: skip


def masts(m, p):
    m = Dark(m)
    for foot, end, look, lights, signs in ARMS:
        z = monument.pole(m, p, foot, 6.6)
        low = monument.arm(m, foot, end, z + 5.9, look, lights)
        for s, text, green in signs:
            q = (foot[0] + (end[0] - foot[0]) * s, foot[1] + (end[1] - foot[1]) * s)
            m.box(q, look, (0.02, 0.02), low(s) - 0.14, low(s), BLACK)
            name_plate(m, q, look, low(s) - 0.12, text, green)
        monument.walk_light(m, foot, z, look, True)
    for foot, looks, walk in POSTS:
        z = monument.pole(m, p, foot, 4.9 if looks else 4.3, 0.1)
        for n in looks:
            q = (foot[0] + n[0] * 0.3, foot[1] + n[1] * 0.3)
            for h in (z + 3.75, z + 4.75):
                m.box(((foot[0] + q[0]) / 2, (foot[1] + q[1]) / 2), n, (0.15, 0.025), h, h + 0.05,
                      BLACK, bottom=True)  # fmt: skip
            monument.head(m, q, z + 4.82, n)
        monument.walk_light(m, foot, z, walk, True)


def feet():
    """The feet of the masts and posts that are drawn here."""
    return [q[0] for q in ARMS + POSTS]


# --- the shops round the west square --------------------------------------------------------------

PUB = (-13.8, -393.2), (-21.6, -385.9)  # the fronts, from their left ends, as in the plan
JEWELRY = (-6.9, -406.2), (-13.8, -393.2)
PICKINS = (-1.1, -417.1), (-6.9, -406.2)
SCHOOL = (-21.6, -385.9), (-33.5, -382.2)
SALON = (-40.1, -380.1), (-54.8, -400.3)
CORNER = (-43.6, -350.0), (-39.9, -344.7)
INKS = {
    "white": paint("#efeee8"), "red": paint("#b5262f"), "blue": paint("#2b3a75"),
    "slat": paint("#77797b"), "post": paint("#1f2021", "metal"), "box": paint("#8d8f8f"),
    "pale": paint("#d9d6cc"), "black": paint("#1c1d1f"), "gold": paint("#5a4a22"),
    "curtain": paint("#dcd8d2"), "pink": paint("#c65f8d"),
}  # fmt: skip


def leaning(w, text, high, s, line, z, mat, **font):
    """`text` on a sloped awning: `line` is its (out, height) at the wall and at its lower edge."""
    (o0, z0), (o1, z1) = line
    out = lambda h: o0 + (o1 - o0) * (h - z0) / (z1 - z0) + 0.03  # noqa: E731
    for t in word(text, high, **font)[0]:
        w.m.poly([w.at(s + x, z + y, out(z + y)) for x, y in t], w.mats[mat])


def pub(m, p, z):
    """White letters on the black brick, the terrace closed with grey slats, boxes of flowers."""
    w = Face(m, *PUB, INKS)
    write(w, "Six Points Pub", 0.62, w.len * 0.52, z + 3.45, "white", 0.15, 1.0,
          face="DejaVu Serif")  # fmt: skip
    w.flat(w.len * 0.45 - 0.55, w.len * 0.45 + 0.55, z + 7.35, z + 7.7, "pale", 0.1)
    write(w, "LOBBATO", 0.13, w.len * 0.45, z + 7.46, "black", 0.11)
    deep, a, b = 2.0, 1.9, w.len - 0.2
    foot = min(p.z(*w.at(s, 0, deep)[:2]) for s in (a, b))
    corners = [(a, 0.05), (a, deep), (b, deep), (b, 0.05)]
    for (s0, o0), (s1, o1) in zip(corners, corners[1:], strict=False):
        e = Face(m, w.at(s1, 0, o1)[:2], w.at(s0, 0, o0)[:2], INKS)
        e = e if e.n[0] * w.n[0] + e.n[1] * w.n[1] > -0.5 else e
        n = max(1, round(e.len / 1.6))
        for k in range(n + 1):
            s = min(max(e.len * k / n, 0.05), e.len - 0.05)
            e.m.box(e.at(s, 0)[:2], e.u, (0.05, 0.05), foot - 0.15, foot + 2.0, INKS["post"])
        for k in range(11):
            h = foot + 0.12 + 0.165 * k
            e.m.box(e.at(e.len / 2, 0)[:2], e.u, (e.len / 2, 0.012), h, h + 0.12, INKS["slat"],
                    bottom=True)  # fmt: skip
    for k in range(4):
        s = a + (b - a) * (k + 0.5) / 4
        c = w.at(s, 0, deep + 0.28)[:2]
        m.box(c, w.u, (0.75, 0.2), foot - 0.1, foot + 0.42, INKS["box"])
        garden.flowers(m, [w.at(s + 0.22 * i, 0, deep + 0.28)[:2] for i in range(-3, 4)],
                       lambda x, y: foot + 0.4, [garden.SCARLET, garden.BLOOM], 0.14)  # fmt: skip


def shop_words(m, rows):
    z = lambda key: rows[key]["low"]  # noqa: E731
    serif = {"face": "DejaVu Serif"}
    if "786603419" in rows:
        w, low = Face(m, *JEWELRY, INKS), z("786603419")
        line = [(0.0, low + 4.1), (0.8, low + 2.9)]  # the black awning of its look
        leaning(w, "Jewelry", 0.5, w.len * 0.61, line, low + 3.35, "white", **serif)
        line = [(0.0, low + 4.05), (1.0, low + 2.95)]
        leaning(w, "TAXI", 0.42, w.len * 0.21, line, low + 3.2, "gold")
        w.slab(w.len * 0.46, w.len * 0.78, low + 2.05, low + 2.35, 0.03, "black", back=-0.1)
        write(w, "WE BUY GOLD AND DIAMONDS", 0.16, w.len * 0.62, low + 2.12, "white", 0.045)
    if "786603420" in rows:
        w, low = Face(m, *PICKINS, INKS), z("786603420")
        for text, h in (("easy", 6.0), ("pickins", 4.85)):
            for out in (0.05, 0.12, 0.19):  # raised letters
                write(w, text, 0.85, w.len * 0.55, low + h, "red", out)
    if "786603417" in rows:
        w, low = Face(m, *SCHOOL, INKS), z("786603417")
        mid = w.len * 0.03 + w.len * 0.43 * 0.65
        write(w, "UNIVERSAL", 0.26, mid, low + 3.22, "red", 0.17)
        write(w, "MARTIAL ARTS", 0.15, mid, low + 2.97, "blue", 0.17)
    if "786603416" in rows:  # white curtains and pink posters behind the salon's glass
        w, low = Face(m, *SALON, INKS), z("786603416")
        for s, mat in ((1.2, "pink"), (3.4, "curtain"), (5.3, "curtain"), (9.4, "pink"),
                       (11.6, "curtain")):  # fmt: skip
            w.flat(s, s + 1.3, low + 0.75, low + 2.45, mat, 0.08)
    if "1238417684" in rows:
        w, low = Face(m, *CORNER, INKS), z("1238417684")
        line = [(0.0, low + 3.65), (1.35, low + 2.4)]
        leaning(w, "MOON LIGHT", 0.32, w.len * 0.6, line, low + 3.0, "white")
        leaning(w, "SMOKE SHOP", 0.32, w.len * 0.6, line, low + 2.55, "white")


# --- all of it ------------------------------------------------------------------------------------


def fence(m, p):
    """The green cloth on the fence at the back of the gravel lot."""
    green = paint("#2f5b43", "plaster")
    for a, b in zip(CLOTH, CLOTH[1:], strict=False):
        n = max(1, round(math.dist(a, b) / 2.5))
        q = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
        for c in q:
            z = p.z(*c)
            m.box(c, (1, 0), (0.03, 0.03), z - 0.2, z + 1.85, monument.ZINC)
        for c, d in zip(q, q[1:], strict=False):
            pts = [(*c, p.z(*c) + 0.05), (*d, p.z(*d) + 0.05), (*d, p.z(*d) + 1.8),
                   (*c, p.z(*c) + 1.8)]  # fmt: skip
            m.poly(pts, green)
            m.poly(pts[::-1], green)


def build(m, p):
    rows = {b["id"]: b for b in p.d["buildings"]}
    with m.inferred():
        for wall in WALLS:
            round_wall(m, p, *wall)
        for wall in WALLS[:2]:
            end_posts(m, p, *wall)
        for q in (POT, POT_WEST, POT_NORTH, POT_SHOP):
            pot(m, p, q, 0.55 if q in (POT, POT_WEST) else 0.45)
        flagpole(m, p)
        for q in BINS:
            z = p.z(*q)
            garden.bin_(m, q, z)
            turned(m, q, [(0.285, z + 0.66), (0.285, z + 0.74)], monument.YELLOW, 8)
        z = p.z(*CABINET)
        m.box(CABINET, ALONG, (0.45, 0.28), z - 0.1, z + 1.35, ("metal", "trim_7d776c", "#7d776c"))
        masts(m, p)
        fence(m, p)
        if "786603418" in rows:
            pub(m, p, rows["786603418"]["low"])
        shop_words(m, rows)


def spots():
    """(x, y, radius) of what the props keep away from."""
    out = [(*q, 0.7) for q in (FLAG, POT, POT_WEST, POT_NORTH, POT_SHOP, CABINET)]
    out += [(*q, 0.5) for q in feet() + BINS]
    for (x, y), r, a0, a1, _ in WALLS:
        out += [(x + r * math.cos(t), y + r * math.sin(t), 0.45)
                for t in (math.radians(a) for a in range(a0, a1 + 1, 12))]  # fmt: skip
    return out


def furnish(x):
    """The benches, the grey street lamps at the corners, the small trees of the squares."""
    d, n = x.p.d, 0
    d["trees"][:] = [t for t in d["trees"] if not NEW_TREES.contains(Point(t[:2]))]
    kinds = [d["kinds"].index(k) for k in ("HoneyLocust", "RedMaple")]
    for *q, kind in TREES:
        d["trees"].append([*q, kinds[kind == 3]])
        x.hold(*q[:2], 0.45)
    for q, way in LAMPS:
        n += x.put("lamp_cobra_banner", *q, math.atan2(way[1], way[0]), 0.4, always=True)
        x.hold(*q, 6.0)  # no second lamp of the streets' rules beside it
    for k in range(8):  # no tree stands on the walk from the pub to the theatre
        x.hold(-11.3 + 1.65 * k, -393.6 - 3.0 * k, 1.2)
    for q, look in BENCHES:
        n += x.put("bench", *q, math.radians(look), 0.6, always=True)
    return n
