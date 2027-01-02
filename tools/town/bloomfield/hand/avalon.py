"""Avalon Bloomfield Station (2015) round its parking deck, between Glenwood Avenue, Washington
Street and Lackawanna Place. The courts, the towers' roofs and every height are the laser scan's;
the towers, the wings and the shop floor follow photographs of the owner and of 2015 (avalon_*.jpg,
renj/patch), measured on them with cameras fitted to the scan. The north-west corner, the walls to
the deck and what lies deep in the courts are in no photograph: UNVERIFIED."""

import math

import letters
import looks
from hand.royal import GLASS, Face, cap, footprint_of, grid, volume
from shapely.geometry import Polygon
from shapes import cdt

IDS = {"585960930", "585960931"}
LOW = 37.4
S, E, N = (-149.85, -491.92), (-62.46, -375.58), (-63.92, -369.82)
NW, W, SW = (-199.16, -326.67), (-206.14, -339.44), (-162.68, -484.77)
SILLS = [7.8, 11.0, 14.2, 17.4]
TOP, HIGH, TERRACE = 21.6, 23.1, 7.7
MATS = {
    "wall": looks.material("siding", "#c3c6c7"),
    "tan": looks.material("brick", "#bd9a72"),
    "stone": looks.material("concrete", "#d5cdbd"),
    "grey": looks.paint("#a9abab", "metal"),
    "orange": looks.material("siding", "#bd7431"),
    "white": looks.material("siding", "#dfdfda"),
    "cream": looks.material("siding", "#d5cfc3"),
    "maroon": looks.paint("#704f56", "metal"),
    "red": looks.paint("#8f4a44", "metal"),
    "board": looks.material("siding", "#a5a8a8"),
    "brick": looks.material("brick", "#93564a"),
    "cap": looks.paint("#d9d4c6"),
    "edge": looks.paint("#8d8f8e", "metal"),
    "pale": looks.paint("#e4e4e0"),
    "rail": looks.paint("#e4e6e6", "metal"),
    "frame": looks.paint("#eeeeea", "metal"),
    "steel": looks.paint("#6f7678", "metal"),
    "iron": looks.paint("#3b4043", "metal"),
    "dark": looks.paint("#1d1f21"),
    "navy": looks.paint("#2a3a5c", "metal"),
    "green": looks.paint("#4d8a4a", "metal"),
    "ink": looks.paint("#46494b", "metal"),
    "deck": looks.material("concrete", "#c3bcae"),
    "handle": looks.paint("#b9bcbe", "metal"),
    "glass": GLASS,
    "magenta": looks.paint("#a8336b"),
    "signred": looks.paint("#c3262f"),
    "teal": looks.paint("#1f8f96"),
    "yellow": looks.paint("#d9b23a", "metal"),
    "food_red": looks.paint("#a34a32"),
    "food_orange": looks.paint("#b9773c"),
    "food_blue": looks.paint("#2a4f9a"),
}
ROOF = ("plaster", "roof_d2d2ce", "#d2d2ce")
FLOOR = ("concrete", "roof_b3aa9d", "#b3aa9d")


def unit(a, b):
    d = math.dist(a, b)
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def street(a, b):
    """(metres along a street's side, metres into the block) -> a place in the plan"""
    u = unit(a, b)
    return lambda s, d=0.0: (a[0] + u[0] * s - u[1] * d, a[1] + u[1] * s + u[0] * d)


GLEN, WASH, LACK = street(S, E), street(N, NW), street(W, SW)


def cornice(w, a, b, high=0.0):
    w.flat(a, b, 20.0, 22.7 + high, "tan")
    w.slab(a, b, 21.0 + high, 21.5 + high, 0.14, "cap")
    w.slab(a, b, 21.5 + high, 22.6 + high, 0.28, "cap")


def tower(w, groups, glass, out=0.0, z0=-1.0, sills=SILLS, food=()):
    """A face of a corner tower in tan brick: `groups` = [[(from, to, lights or 0 for orange
    boards)]], grey sheets between the windows of a group; `glass` = the shop windows, `food` = the
    colours of the pictures in their lower panes."""
    n = w.len
    w.flat(0, n, z0, 20.0, "tan")
    w.slab(0, n, z0, 1.35, 0.07, "stone")
    w.flat(0, n, 6.75, 6.83, "stone", 0.02)
    cornice(w, 0, n)
    for group in groups:
        a, b = group[0][0], group[-1][1]
        w.flat(a - 0.12, b + 0.12, sills[0] - 0.12, 19.95, "stone", 0.01)
        w.flat(a, b, sills[0], 19.85, "grey", 0.02)
        for p, q, lights in group:
            if not lights:
                w.flat(p, q, sills[0], 19.85, "orange", 0.05)
                continue
            for z in sills:
                w.win(p, q, z, z + 2.3, lights, (0.2, 0.62), out=0.035)
    for p, q in glass:
        w.flat(p, q, 1.35, 6.35, "stone", 0.01)
        shop(w, p, q)
        n = max(2, round(q - p))
        wide = (q - p - 0.06) / n
        for k in range(n if food else 0):
            a = p + 0.06 + wide * k
            w.flat(a, a + wide - 0.06, 1.41, 3.3, food[k % len(food)], 0.065)


def shop(w, p, q, z0=1.35, z1=6.35, frame="frame", head=0.78):
    """Shop glass with bars; its top row is a grey sheet."""
    n = max(2, round((q - p) / 1.0))
    w.win(p, q, z0, z1, n, (0.4, head), frame=frame, out=0.03)
    w.flat(p + 0.06, q - 0.06, z0 + (z1 - z0) * head + 0.08, z1 - 0.06, "grey", 0.065)


def shoprow(w, a, b, step=4.4, top=8.5, sign=True, doors=None, half=1.7):
    """The low row of shops before a court: tan brick, stone surrounds, a white rail over it."""
    w.flat(a, b, -1.0, top, "tan")
    w.slab(a, b, -1.0, 0.6, 0.06, "stone")
    w.slab(a, b, top - 0.2, top, 0.1, "stone", back=-0.3)
    n = max(1, round((b - a) / step))
    for k in range(n):
        s = a + (b - a) * (k + 0.5) / n
        h = min(half, (b - a) / n / 2 - 0.45)
        w.flat(s - h - 0.18, s + h + 0.18, 0.6, 5.7, "stone", 0.02)
        w.win(s - h, s + h, 0.65, 3.9, 4, (0.35, 0.7), frame="iron", out=0.035)
        w.flat(s - h, s + h, 3.9, 5.5, "steel" if sign else "grey", 0.045)
        if k in doors if doors is not None else k % 3 == 1:
            w.enter(s, w.ground, min(1.9, 2 * h - 0.2), "iron")
    w.slab(a, b, top + 0.72, top + 0.8, -0.12, "rail", back=-0.2)
    for k in range(round((b - a) / 1.2) + 1):
        s = min(a + 1.2 * k, b - 0.06)
        w.slab(s, s + 0.06, top, top + 0.72, -0.13, "rail", back=-0.19, under=False)


def edge(w, a, b, z=TOP):
    """The thin flat roof that stands out over a wing."""
    w.slab(a, b, z - 0.28, z + 0.02, 0.7, "edge", back=-0.3)


def wing(w, wall, cols, base=6.0, sills=SILLS):
    """A wing in boards or sheets over a tan shop floor; `cols` = [(middle, lights)], 0 lights is
    an orange strip."""
    n = w.len
    w.flat(0, n, base, TOP, wall)
    for z in (*sills, 20.6):
        w.flat(0, n, z - 0.45, z - 0.41, "edge", 0.012)
    for s, lights in cols:
        if not lights:
            w.flat(s - 0.3, s + 0.3, sills[0] - 0.4, 20.6, "orange", 0.02)
            continue
        h = {1: 0.42, 2: 0.85, 3: 1.3}[lights]
        for z in sills:
            w.win(s - h, s + h, z + 0.1, z + 1.95, lights, 0.42)
    edge(w, 0, n)


def under(w, a, b, base=6.0, step=4.4, awning=False):
    """The shop floor under a wing."""
    w.flat(a, b, -1.0, base, "tan")
    w.slab(a, b, -1.0, 0.7, 0.06, "stone")
    n = max(1, round((b - a) / step))
    for k in range(n):
        s = a + (b - a) * (k + 0.5) / n
        h = min(1.6, (b - a) / n / 2 - 0.5)
        shop(w, s - h, s + h, 0.75, base - 0.7, head=0.72)
        if k % 3 == 1 or n == 1:
            w.enter(s, w.ground, min(1.9, 2 * h - 0.2), "iron")
        if awning and k % 3 != 2:
            put = w.m.poly
            face = [
                w.at(s - h, 3.6, 1.1),
                w.at(s + h, 3.6, 1.1),
                w.at(s + h, 4.7),
                w.at(s - h, 4.7),
            ]
            put(face, MATS["navy"])
            put([w.at(q, z, o - 0.02) for q, z, o in ((s - h, 3.6, 1.1), (s - h, 4.7, 0.05),
                 (s + h, 4.7, 0.05), (s + h, 3.6, 1.1))], MATS["navy"])  # fmt: skip
            for q, turn in ((s - h, 1), (s + h, -1)):
                tri = [w.at(q, 3.6), w.at(q, 3.6, 1.1), w.at(q, 4.7)]
                put(tri[::turn], MATS["navy"])


def signs_pharmacy_row(w, a, b):
    """The three shops between the middle and the east tower, from their left."""
    s = [a + (b - a) * (k + 0.5) / 3 for k in range(3)]
    letters.write(w, "PHARMD RX", 0.36, s[0], 4.85, "pale", 0.08)
    w.flat(s[0] - 2.3, s[0] + 2.3, 3.93, 4.65, "magenta", 0.07)
    letters.write(w, "PHARMACY", 0.5, s[0], 4.04, "pale", 0.085)
    letters.write(w, "VERIZON", 0.5, s[2], 4.45, "pale", 0.08)


def signs_washington(w, a, b):
    s = [a + (b - a) * (k + 0.5) / 5 for k in range(5)]
    letters.write(w, "VARITAGE", 0.55, s[0], 4.7, "pale", 0.08)
    letters.write(w, "BREW WORKS", 0.28, s[0], 4.25, "pale", 0.08)
    w.flat(s[1] - 1.5, s[1] + 1.5, 4.3, 5.1, "pale", 0.06)
    letters.write(w, "KUMON", 0.46, s[1], 4.47, "ink", 0.08)


# ------------------------------------------------------------------ the sides, each from its left
def south_glen(w):
    """The south tower to Glenwood Avenue: 18.5 m."""
    tower(w, [[(1.6, 3.6, 2)], [(5.4, 7.6, 2), (7.6, 9.0, 0), (9.0, 11.0, 2)],
              [(13.0, 14.6, 2), (14.6, 15.3, 0), (15.3, 17.2, 2)]],
          [(1.6, 3.6), (5.4, 10.9), (13.0, 17.2)], food=("food_blue", "food_red"))  # fmt: skip


def south_face(w):
    """Its narrow face to the crossing: a middle part stands forward under a higher roof."""
    food = ("food_red", "food_orange")
    tower(w, [[(1.0, 2.9, 2)], [(12.0, 13.7, 2)]], [(1.0, 2.8), (12.0, 13.7)], food=food)
    f = w.part(3.5, 11.4, 0.45)
    tower(f, [[(0.85, 1.6, 0), (1.6, 4.5, 3), (4.5, 6.2, 0), (6.2, 7.1, 1)]], [(0.85, 7.1)],
          food=food)  # fmt: skip
    cornice(f, 0, f.len, 0.45)
    for s, turn in ((0, -1), (f.len, 1)):
        face = [f.at(s, -1), f.at(s, -1, -0.45), f.at(s, 23.1, -0.45), f.at(s, 23.1)]
        w.m.poly(face[::turn], MATS["tan"])
    f.slab(-0.7, f.len + 0.7, 23.15, 23.6, 0.95, "cap", back=-6.0)


def south_lack(w):
    """Its face to Lackawanna Place, the last 8.6 m of that side."""
    tower(w, [[(2.7, 5.3, 3), (5.3, 6.8, 0), (6.8, 7.5, 1)]], [(2.7, 6.8)])


def east_glen(w):
    """The east tower to Glenwood Avenue: 18.7 m, columns two and three by three."""
    tower(w, [[(1.7, 4.0, 2), (4.0, 5.3, 0), (5.3, 7.5, 2)],
              [(9.5, 11.6, 2), (11.6, 12.6, 0), (12.6, 14.4, 2), (14.4, 15.9, 0), (15.9, 17.6, 2)]],
          [(2.3, 7.2), (9.7, 12.3), (14.1, 17.5)])  # fmt: skip


def east_face(w):
    tower(w, [[(1.0, 2.1, 0), (2.1, 5.0, 4)]], [])
    w.flat(1.0, 5.0, 0.0, 6.35, "pale", 0.03)
    w.win(1.0, 5.0, 0.1, 3.9, 4, 0.72, out=0.05)
    w.slab(1.0, 5.0, 4.0, 5.2, 0.2, "grey")
    letters.write(w, "LEVELUP MD", 0.42, 3.0, 4.42, "pale", 0.22)
    letters.write(w, "AVALON", 0.62, 3.25, 21.72, "ink", 0.34)
    w.slab(0.85, 1.55, 21.68, 22.38, 0.33, "ink")
    w.slab(0.5, 5.4, 20.35, 20.43, 0.75, "edge", back=0.67)
    for s in (0.6, 2.95, 5.24):  # what holds the bar
        w.slab(s, s + 0.06, 20.36, 20.42, 0.7, "edge", back=-0.1)


def east_wash(w):
    tower(w, [[(2.0, 4.9, 2), (4.9, 6.2, 0), (6.2, 9.4, 3), (9.4, 10.6, 0), (10.6, 12.2, 1)]],
          [(2.0, 6.4), (9.6, 12.2)])  # fmt: skip


def corner_wash(w):
    """The north-west tower (UNVERIFIED): like its two sisters."""
    n = w.len
    tower(w, [[(1.6, 4.0, 2), (4.0, 5.2, 0), (5.2, 7.4, 2)],
              [(n - 7.6, n - 5.2, 2), (n - 5.2, n - 4.0, 0), (n - 4.0, n - 1.6, 2)]],
          [(1.8, 7.2), (n - 7.4, n - 1.8)])  # fmt: skip


def middle(w):
    """The tower over the entrance, from Glenwood Avenue's metre 93.4 to 106: three floors over a
    gallery of dark glass; the slats of the sunshade run on under the wing beside it."""
    n = w.len
    tower(w, [[(0.9, 3.2, 2), (3.2, 3.8, 0), (3.8, 5.2, 1)],
              [(6.4, 8.2, 2), (8.2, 8.9, 0), (8.9, 11.4, 3)]], [], sills=SILLS[1:])  # fmt: skip
    for a, b in ((0.6, 5.4), (6.4, 11.6)):
        w.win(a, b, 6.9, 10.4, 5, (0.33, 0.66), frame="iron", out=0.05)
    shop(w, 6.6, n - 0.9, 0.3, 5.2, "iron")
    w.win(1.0, 5.4, 0.1, 4.4, 4, 0.7, frame="iron", out=0.05)
    w.enter(3.2, w.ground, 2.1, "iron")
    w.slab(6.6, n - 0.9, 4.35, 5.05, 0.1, "dark")
    letters.write(w, "Bacio Nero", 0.42, (5.7 + n) / 2, 4.5, "pale", 0.12)
    w.slab(0.4, 6.0, 5.1, 5.45, 2.0, "iron")
    for s in (0.7, 5.6):  # the rods that hold the canopy
        rod = [w.at(s, 5.45, 1.8), w.at(s + 0.05, 5.45, 1.8), w.at(s + 0.05, 7.2, 0.06),
               w.at(s, 7.2, 0.06)]  # fmt: skip
        w.m.poly(rod, MATS["iron"])
        w.m.poly(rod[::-1], MATS["iron"])
    letters.write(w, "AVALON", 0.5, 3.2, 5.5, "ink", 1.9)


def glen_white(w):
    """The wing left of it, from metre 64.3: paired windows, at its end the gallery and the gate."""
    cols = [(1.7 + 3.45 * k, 2 if k % 4 else 3) for k in range(8)]
    g = w.len - 10.5
    f = w.part(0, g)
    wing(f, "white", [c for c in cols if c[0] < g - 0.8])
    under(f, 0, g - 2.6, awning=True)
    f = w.part(g, w.len)
    wing(f, "white", [(1.6, 2), (4.9, 2), (8.2, 2)], 10.8, SILLS[1:])
    f.flat(0, f.len, 6.0, 10.8, "tan")
    f.win(0.4, f.len - 0.4, 6.9, 10.4, 9, (0.33, 0.66), frame="iron", out=0.05)
    f = w.part(g - 2.6, w.len)  # the way in lies where the roadway bends to it on the aerial
    f.pierced(-1.0, 6.0, [(0.4, 7.4, -0.05, 3.9)], "tan", 5.0)
    f.slab(0.2, 7.6, 3.95, 5.15, 0.15, "green")
    letters.write(f, "GARAGE", 0.6, 3.9, 4.25, "pale", 0.17)


def shade(w):
    """The sunshade of steel slats along the top of the gallery."""
    for k in range(6):
        o = 0.35 + 0.25 * k
        w.slab(0, w.len, 10.72, 10.8, o + 0.14, "steel", back=o)
    w.slab(0, w.len, 10.5, 10.85, 1.9, "steel", back=1.78)
    for k in range(9):
        s = (w.len - 0.12) * k / 8
        w.slab(s, s + 0.12, 10.5, 10.72, 1.8, "steel")


def glen_cream(w):
    """The wing between the two southern courts: 25.8 m with two orange strips."""
    wing(w, "cream", [(2.3, 3), (6.0, 1), (8.6, 2), (10.1, 0), (13.4, 1), (15.8, 2), (17.2, 0),
                      (20.0, 2), (23.6, 3)])  # fmt: skip
    under(w, 0, w.len, awning=True)


def wash_white(w):
    n = w.len
    k = round(n / 3.7)
    wing(w, "white", [(n * (i + 0.5) / k, 2 if i % 3 else 3) for i in range(k)])
    under(w, 0, n)


def lack(m, a, b, bays, way=7.4):
    """A stretch of Lackawanna Place: bays of maroon sheets with a pale top floor, grey boards in
    the joints between; `bays` = [(from, to, [(middle, lights)])] as seen from the street. In its
    first `way` metres a way in for cars runs under the wing (0: none)."""
    w = Face(m, a, b, LOW, MATS)
    under(w, way, w.len, 6.0, 4.8)
    w.flat(0, w.len, 6.0, TOP, "board")
    for p, q, cols in bays:
        f = w.part(p, q, 0.9)
        n = f.len
        if p < way:
            gate = f.part(0, way)
            gate.pierced(-1.0, 5.7, [(0.5, way - 0.8, 0.1, 4.6)], "tan", 6.0)
            under(f, way, n, 5.7, 4.8)
            f.slab(way - 0.65, way + 0.75, 1.9, 3.2, 0.1, "pale")
            for k, text in enumerate(("SERVICE &", "DELIVERY", "ENTRANCE")):
                letters.write(f, text, 0.2, way + 0.05, 2.82 - 0.36 * k, "ink", 0.12)
        else:
            under(f, 0, n, 5.7, 4.8)
        f.flat(0, n, 5.7, 17.0, "maroon")
        f.flat(0, n, 17.0, 20.1, "board")
        f.flat(0, n, 20.1, TOP + 0.3, "cream")
        f.slab(0, n, TOP, TOP + 0.32, 0.12, "edge", back=-3.0)
        for s, lights in cols:
            h = {1: 0.42, 2: 0.85, 3: 1.3}[lights]
            f.flat(s - h, s + h, 7.6, 17.0, "grey", 0.012)
            for z in SILLS:
                f.win(s - h, s + h, z + 0.1, z + 2.05, lights, 0.42)
        for s, turn in ((0, -1), (n, 1)):
            for z0, z1, mat in ((-1, 5.7, "tan"), (5.7, 17, "red"), (17, TOP + 0.3, "cream")):
                face = [f.at(s, z0), f.at(s, z0, -0.9), f.at(s, z1, -0.9), f.at(s, z1)]
                m.poly(face[::turn], MATS[mat])
    return w


def court(w):
    """The walls of a court: grey boards with windows, over the terrace."""
    grid(w, TERRACE - 0.1, TOP, [z - 0.7 for z in SILLS], 4.3, 1.8, "wall", 1.95, 0.75, 2, 0)


def balconies(places):
    def draw(w):
        w.flat(0, w.len, TERRACE - 0.1, TOP, "wall")
        for a, b in places:
            for k, z in enumerate(SILLS):
                w.doors(a + 0.3, b - 0.3, z - 0.55)
                if k:
                    w.balcony(a, b, z - 0.55, 1.5)
            w.slab(b - 0.16, b, TERRACE, SILLS[3] + 0.4, 1.5, "pale", back=1.34)
        s = 1.4
        while s < w.len - 1.2:
            if all(s + 1.0 < a or s - 1.0 > b for a, b in places):
                for z in SILLS:
                    w.win(s - 0.85, s + 0.85, z + 0.05, z + 2.0, 2, 0.42)
            s += 3.0
        edge(w, 0, w.len)

    return draw


def middle_side(w):
    """The entrance tower's flank to the terrace: one broad field of orange boards."""
    n = w.len
    tower(w, [[(0.8, 1.7, 1), (1.7, n - 1.9, 0), (n - 1.9, n - 1.0, 1)]], [], z0=7.5,
          sills=SILLS[1:])  # fmt: skip
    w.win(0.6, n - 0.6, 7.9, 10.4, 6, (0.4, 0.8), frame="iron", out=0.05)


def tan_flank(w):
    w.flat(0, w.len, TERRACE - 0.1, 22.7, "tan")


def lounge(w):
    w.flat(0, w.len, TERRACE - 0.1, TOP, "white")
    for k in range(max(1, round(w.len / 3.4))):
        s = w.len * (k + 0.5) / max(1, round(w.len / 3.4))
        for z in SILLS[1:]:
            w.win(s - 0.85, s + 0.85, z, z + 1.95, 2, 0.42)
    w.win(0.3, w.len - 0.3, 7.9, 10.6, 6, (0.4, 0.8), frame="iron")
    edge(w, 0, w.len)


INNER = [(-193.2, -381.7), (-180.4, -377.8), (-128.6, -360.8), (-117.2, -364.7),
         (-113.5, -378.2), (-110.3, -377.3), (-103.6, -399.8), (-106.1, -400.5), (-103.0, -410.9),
         (-115.0, -425.8), (-162.8, -439.9), (-166.7, -426.6), (-178.6, -430.1)]  # fmt: skip
OUTER = [S, E, N, NW, W, *INNER, SW]
DECK = [(-189.0, -396.0), (-178.6, -430.1), (-122.0, -413.3), (-109.5, -409.3), (-103.7, -399.8),
        (-110.4, -377.3), (-115.3, -372.1)]  # fmt: skip


def footprint():
    return footprint_of(OUTER, DECK, [W, SW, (-115, -425.8), (-117.2, -364.7)])


FLOORS, GAP, BEAM, STOREY = [-1.0, 4.0, 7.27, 10.53], 3.35, 2.05, 3.26  # the deck's storeys
ROOF_DECK, PARAPET = 13.8, 15.18


def bays(w, out):
    """What one sees in the open bays of the deck: each floor from end to end, up to the beam."""
    for k, z in enumerate(FLOORS):
        top = GAP + STOREY * k
        ring = [(0, z), (w.len, z), (w.len, top), (0, top)]
        w.m.poly([w.at(*q, out) for q in ring], looks.OPENING)


def beams(w, a, b, mat, back):
    """The parapets of the floors between a and b; yields where each begins."""
    for k in range(4):
        z = GAP + STOREY * k
        w.slab(a, b, z, z + BEAM, 0.0, mat, back=back)
        yield z


def street_wall(w):
    """The deck to Lackawanna Place (frames of 2018; where its parts end is fitted to them, the
    heights are the scan's): a brick stair house, an open bay, pale panels in a higher brick frame,
    a wider open bay. No car goes in or out here: louvres over a low wall on the ground floor."""
    n = w.len
    bays(w, -1.4)
    for a, b in ((5.4, 14.2), (23.8, n - 1.2)):
        for z in beams(w, a, b, "stone", -1.4):
            w.flat(a + 0.5, b - 0.5, z + 0.5, z + 1.5, "brick", 0.02)
        w.slab(a, b, -1.0, 1.9, 0.05, "stone", back=-0.3)
        w.flat(a, b, 1.9, GAP, "dark", -0.12)
        for i in range(7):
            w.slab(a, b, 1.96 + 0.2 * i, 2.04 + 0.2 * i, -0.04, "iron", back=-0.1)
        k = round((b - a) / 1.3)
        for i in range(k + 1):
            s = a + (b - a - 0.08) * i / k
            w.slab(s, s + 0.08, 1.9, GAP, 0.0, "iron", back=-0.1)
    # the stair house: a dark window on each floor
    w.slab(0, 5.4, 1.9, 17.0, 0.1, "brick", back=-6.0)
    w.slab(0, 5.4, -1.0, 1.9, 0.14, "stone", back=-1.4)
    w.slab(0, 5.4, 17.0, 17.2, 0.16, "stone", back=-6.0)
    for k in range(4):
        w.win(2.9, 4.3, 2.9 + STOREY * k, 5.2 + STOREY * k, 2, 0.5, frame="iron", out=0.1)
    # the frame in the middle
    a, b, c, d = 14.2, 15.7, 21.3, 23.8
    w.slab(a, d, -1.0, 1.9, 0.14, "stone", back=-1.4)
    for p, q, z0, z1 in ((a, b, 1.9, 16.4), (c, d, 1.9, 16.4), (b, c, 6.85, 8.85),
                         (b, c, 15.3, 16.4)):  # fmt: skip
        w.slab(p, q, z0, z1, 0.14, "brick", back=-0.4)
    for z0, z1 in ((1.9, 6.85), (8.85, 15.3)):
        w.slab(b, c, z0, z1, 0.06, "stone", back=-0.4)
        w.flat(b, c, (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03, "deck", 0.07)  # a joint
    for z in (6.75, 8.8, 16.3):
        w.slab(a if z > 16 else b - 0.1, d if z > 16 else c + 0.1, z, z + 0.16, 0.22, "stone",
               back=-0.4)  # fmt: skip
    w.slab(n - 1.2, n, -1.0, PARAPET, 0.16, "deck", back=-1.4)


def court_wall(w, k, n):
    """Bay `k` of `n` toward the court, the one way in and out of the deck on this side: cars leave
    on the left and come in on the right (the flats' own plan; the boards after photographs of the
    opening in 2013). Where along the wall it lies is read off that plan."""
    a, b = w.len * k / n + 0.6, w.len * (k + 1) / n
    for p, q in ((0, a), (b, w.len)):
        w.slab(p, q, -1.0, 1.7, 0.0, "deck", back=-0.3)
    half = (b - a) / 2
    boards = (a + half / 2, "signred", "EXIT ONLY"), (b - half / 2, "teal", "ENTRANCE")
    for s, mat, text in boards:
        w.slab(s - 1.7, s + 1.7, 3.5, 4.05, 0.12, mat)
        letters.write(w, text, 0.34, s, 3.61, "pale", 0.14)
        w.slab(s - 1.6, s + 1.6, 2.95, 3.07, 0.2, "yellow", back=0.08)
        for q in (s - 1.3, s + 1.3):  # its hangers
            w.slab(q - 0.02, q + 0.02, 3.07, 3.52, 0.16, "iron", back=0.1)


def parking(m):
    """The deck: four floors with open bays under the parked roof."""
    b = DECK[1]
    street_wall(Face(m, DECK[0], b, LOW, MATS))
    with m.inferred():
        for p, q in zip(DECK[1:], [*DECK[2:], DECK[0]], strict=True):
            v = Face(m, p, q, LOW, MATS)
            bays(v, -0.8)
            for _ in beams(v, 0, v.len, "deck", -0.8):
                pass
            n = max(2, round(v.len / 9))
            for k in range(n + 1):
                s = (v.len - 0.6) * k / n
                v.slab(s, s + 0.6, -1.0, PARAPET, 0.05, "deck", back=-0.8)
            if q == DECK[0]:
                court_wall(v, 5, n)
        way = unit(b, DECK[2])  # the stair house
        m.box((-115.0, -415.0), way, (5.4, 2.2), LOW - 1.0, LOW + 19.0, MATS["tan"])
    # the parked roof, its north half falling to the east as the scan has it
    p, q, r = DECK[:3]
    z = LOW + ROOF_DECK
    for t in cdt(Polygon(DECK)):
        m.poly([(*c, z) for c in t], FLOOR)
    white = looks.paint("#d9d9d4")
    u = unit(q, r)
    for row in (0.17, 0.5, 0.83):
        c = (q[0] + (p[0] - q[0]) * row, q[1] + (p[1] - q[1]) * row)
        for k in range(20):
            d = 4.5 + 2.7 * k
            line = [
                (c[0] + u[0] * (d + i) - u[1] * j, c[1] + u[1] * (d + i) + u[0] * j)
                # fmt: skip
                for i, j in ((-0.05, -2.5), (0.05, -2.5), (0.05, 2.5), (-0.05, 2.5))
            ]
            m.poly([(*e, z + 0.02) for e in line], white)


def build(m, p):
    Face.ground = staticmethod(p.z)
    glen = Face(m, S, E, LOW, MATS)
    wash = Face(m, N, NW, LOW, MATS)
    side = Face(m, W, SW, LOW, MATS)
    # to the streets, on the ground
    south_glen(glen.part(0, 18.6))
    shoprow(glen, 18.6, 33.2)
    glen_cream(glen.part(33.2, 59.0))
    shoprow(glen, 59.0, 64.3, 5.3)
    glen_white(glen.part(64.3, 93.4))
    middle(glen.part(93.4, 106.0))
    shade(glen.part(82.9, 106.6))
    shoprow(glen, 106.0, 126.8, 6.93, doors={0, 2}, half=2.45)
    signs_pharmacy_row(glen, 106.0, 126.8)
    east_glen(glen.part(126.8, glen.len))
    east_face(Face(m, E, N, LOW, MATS))
    east_wash(wash.part(0, 15.0))
    shoprow(wash, 15.0, 36.4, 4.4, doors={0, 1, 4})
    signs_washington(wash, 15.0, 36.4)
    wash_white(wash.part(36.4, 76.6))
    shoprow(wash, 76.6, 84.6, 4.0)
    wash_white(wash.part(84.6, 108.0))
    south_face(Face(m, SW, S, LOW, MATS))
    n = side.len
    south_lack(side.part(n - 8.6, n))
    lack(m, side.at(n - 57.0, 0)[:2], side.at(n - 8.6, 0)[:2], [
        (0.0, 18.0, [(1.6, 2), (4.6, 2), (7.6, 2), (10.6, 2), (13.6, 2), (16.4, 2)]),
        (19.6, 33.0, [(22.0 - 19.6, 3), (26.4 - 19.6, 2), (30.6 - 19.6, 3)]),
        (34.8, 45.8, [(1.9, 3), (5.5, 2), (9.0, 3)]),
    ])  # fmt: skip
    v = side.part(n - 11.0, n - 8.6)
    for z in SILLS:
        v.win(0.35, 1.9, z + 0.1, z + 2.05, 2, 0.42)
    parking(m)
    for t in cdt(Polygon(DECK)):  # the ground floor of the deck, seen through its open bays
        m.poly([(*q, p.z(*q) - 0.15) for q in t], MATS["deck"])
    with m.inferred():
        shoprow(wash, 108.0, 122.6, 4.8)
        corner_wash(wash.part(122.6, wash.len))
        corner_wash(Face(m, NW, W, LOW, MATS))
        corner_wash(side.part(0, 16.0))
        lack(m, side.at(16.0, 0)[:2], side.at(44.2, 0)[:2], [
            (0.6, 13.0, [(2.2, 3), (6.2, 2), (10.2, 3)]),
            (14.6, 27.4, [(2.2, 3), (6.4, 2), (10.6, 3)]),
        ], way=0)  # fmt: skip
        for a, b in zip(OUTER[6:17], OUTER[7:18], strict=True):
            grid(Face(m, a, b, LOW, MATS), -1, TOP, [0.6, 4.0, *(z - 0.7 for z in SILLS)], 5.2,
                 1.8, "wall", 1.8, 0.85, 1, 0)  # fmt: skip
        # the wing's end over the deck stands 0.45 m behind the street wall: close the step, a
        # centimetre behind the end of the deck's last pier, or the sky shows through
        a, b = INNER[-1], side.at(n - 57.0, 0)[:2]
        end = Face(m, (a[0], a[1] - 0.01), (b[0], b[1] - 0.01), LOW, MATS)
        end.flat(0, end.len, -1, TOP, "wall")
    for t in cdt(Polygon(OUTER)):  # the terraces on the ground floor
        m.poly([(*q, LOW + TERRACE) for q in t], FLOOR)
    # the upper floors: every wall that the streets' sides above have not drawn
    g, h = GLEN, WASH
    no = False
    ring = [
        (S, no), (g(18.6), tan_flank), (g(19.1, 5.0), court), (g(24.0, 14.5), court),
        (g(32.0, 27.5), court), (g(36.0, 26.5), court), (g(46.6, 18.0), balconies([(3.0, 6.0)])),
        (g(34.7, 9.5), court), (g(33.2), no), (g(59.0), court), (g(59.0, 6.4), court),
        (g(64.3, 6.4), court), (g(64.3), no), (g(106.0), middle_side), (g(106.0, 7.0), lounge),
        (g(110.0, 10.0), court), (g(111.6, 17.0), court), (g(114.7, 15.7), court),
        (g(114.7, 12.0), balconies([(2.6, 5.6), (9.2, 12.2)])), (g(126.8), no), (E, no), (N, no),
        (h(15.0), court), (h(29.4, 13.3), court), (h(30.5, 16.8), court), (h(32.8, 16.0), court),
        (h(36.4, 6.6), court), (h(36.4), no), (h(76.6), court), (h(76.6, 8.0), court),
        (h(81.4, 8.7), court), (h(84.6), no), (h(108.0), court), (h(108.0, 5.8), court),
        (h(104.7, 14.4), court), (h(96.4, 19.0), court), (h(106.5, 27.0), court),
        (h(111.2, 28.0), court), (h(121.6, 8.5), court), (h(122.6), no), (NW, no),
        *[(q, no) for q in OUTER[4:]],
    ]  # fmt: skip
    seen = {1, 6, 13, 14, 18}
    pts = [q for q, _ in ring]
    volume(m, LOW, [(q, no) for q in pts], TERRACE, TOP, MATS, ROOF, 0.5, "edge")
    for k, (a, draw) in enumerate(ring):
        w = Face(m, a, pts[(k + 1) % len(pts)], LOW, MATS)
        if draw and k in seen:
            draw(w)
        elif draw:
            with m.inferred():
                draw(w)
    # the roofs of the towers, higher than the wings and standing out
    towers = [
        [S, g(18.6), g(16.6, 12.0), LACK(n - 8.6, 9.0), LACK(n - 8.6), SW],
        [g(93.4), g(106.0), g(106.0, 7.0), g(93.4, 7.0)],
        [g(126.8), E, N, h(15.0), h(15.0, 6.0), g(126.8, 6.0)],
        [h(122.6), NW, W, LACK(16.0), LACK(16.0, 9.0), h(122.6, 9.0)],
    ]
    for k, t in enumerate(towers):
        with m.inferred(lambda mat, k=k: k == 3):
            for i, (a, b) in enumerate(zip(t, [*t[1:], t[0]], strict=True)):
                w = Face(m, a, b, LOW, MATS)
                if (k, i) in {(0, 1), (0, 2), (0, 3), (1, 1), (1, 2), (1, 3), (2, 3), (2, 4),
                              (2, 5), (3, 3), (3, 4), (3, 5)}:  # fmt: skip
                    cornice(w, 0, w.len)
            cap(m, t, LOW + 22.6, LOW + HIGH, 0.8, MATS["cap"])
            for tri in cdt(Polygon(t)):
                m.poly([(*q, LOW + 22.9) for q in tri], ROOF)
    with m.inferred():
        for a, b, c in ((-181, -372, 23.4), (-113, -374, 24.6), (-160, -444, 23.8)):
            m.box((a, b), unit(S, E), (2.4, 1.6), LOW + 21, LOW + c, MATS["board"])
        for s, d in ((40, 22), (52, 14), (70, 6), (80, 6), (118, 22), (132, 12), (8, 24)):
            m.box(g(s, d), unit(S, E), (1.2, 0.8), LOW + 21, LOW + 22.4, MATS["edge"])
