"""Bloomfield High School (looks/-1_1.json): the house of 1911 on Broad Street with its nine bays
between ten engaged Ionic columns, the wings round its court behind it, the low halls to State
Street, the great hall at Park Avenue, and the two additions of 2002-2007 whose long walls are
curved, one at each end, each with a tower of glass.

The front of 1911: National Register nomination of Bloomfield Green, photograph of 1977. Outlines
and heights: the 2023 scan and the 2020 aerial. The forecourt: the 2020 aerial. The colours, the
windows, the entrance under the red letters, the glass and what stands before the walls are as seen
by eye in October 2026. Seen in December 2026: the doors, the shutters and the arched window on
State Street, the walls on Park Avenue, the red container, the gate and the south addition on Broad
Street: limestone in courses, a tall wall of glass at its north corner, the entrance between square
piers under the red name, a second strip of glass, and a blind end. UNVERIFIED: every
size of a window, a panel or a sign, the places along the south curve (within 3 m), and the inner
court."""

import json
import math
from pathlib import Path

import build as town
import civic
import forms
import garden
import letters
import looks
import sides
from facade import Wall
from letters import write
from openings import bar
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ID = "1231077357"
FILE = Path(__file__).parent.parent / "looks" / "-1_1.json"
FRONT = [(-16.04, 304.79), (10.8, 301.85), (16.44, 353.41), (-10.12, 356.45)]
COURT = [(-30.6, 319.3), (-14.6, 317.5), (-11.5, 344.7), (-27.6, 346.5)]
NORTH = [
    (0.2, 354.6),
    (0.4, 364.6),
    (-2.5, 369.4),
    (-7.1, 374.6),
    (-11, 378),
    (-15, 380.8),
    (-19, 383.0),
    (-23.2, 384.8),
    # fmt: skip
    (-27.2, 386.1),
    (-31.4, 386.9),
    (-36.2, 387.4),
    (-41.2, 387.3),
    (-44.2, 360.4),
    (-10.1, 356.4),
]
SOUTH = [
    (1.3, 265.2),
    (20.4, 262.9),
    (18.8, 248.4),
    (26.1, 247.4),
    (26.9, 252),
    (27.4, 257),
    (27.5, 262),
    (27.2, 267),
    # fmt: skip
    (26.6, 272),
    (25.6, 277),
    (24.2, 282),
    (22.5, 287),
    (20.4, 291.8),
    (17.7, 296.6),
    (5.0, 296.8),
]


def resampled(ring, i, j, n):
    """The curve between two corners of a ring as `n` straight pieces of one length."""
    line = LineString(ring[i : j + 1])
    return [
        *ring[:i],
        *(line.interpolate(k / n, normalized=True).coords[0] for k in range(n + 1)),
        *ring[j + 1 :],
    ]


NORTH, SOUTH = resampled(NORTH, 1, 11, 8), resampled(SOUTH, 3, 13, 8)
GLASSNORTH = [(-3.6, 366.0), (0.9, 365.6), (1.3, 370.2), (-3.3, 370.7)]
CURVES = {
    "north": (1, 9, (0, 1, 2, 3, 4, 5, 6, 7)),
}  # its pieces, and which have a low row


# name -> (outline, height)
BODIES = {
    "front": (FRONT, 19.7),
    "wings": ([(-49.7, 309.6), (-16.04, 304.79), COURT[1], COURT[0], COURT[3], COURT[2],
    (-10.12, 356.45), (-44.2, 360.4)], 20.4),
    "court": (COURT, 16.4),
    "north": (NORTH, 17.5),
    "south": (SOUTH, 19.8),
    "gym": ([(-24.46, 231.27), (17.92, 226.42), (22.0, 262.6), (-11.6, 266.46), (-15.0, 234.6),
             (-24.1, 235.6)], 21.0),
    "gymstrip": ([(-24.1, 235.6), (-15.0, 234.6), (-11.6, 266.46), (-20.6, 267.5)], 17.3),
    "gymwest": ([(-20.6, 267.5), (1.3, 265.0), (3.0, 280.9), (-18.4, 283.9)], 16.8),
    "halls": ([(-52.36, 243.3), (-52.75, 237.03), (-24.79, 234.1), (-18.43,
    283.93), (3.0, 281.0),
               (5.0, 296.7), (-2.17, 296.36), (-1.43, 303.17), (-16.04, 304.79),
               (-46.04, 308.76), (-46.55, 303.56), (-46.9, 285.6), (-46.8, 279.62),
               (-56.4, 280.5), (-57.3, 273.0), (-49.5, 272.2)], 11.7),
    # the low strip along State Street, north and south of a small court
    "hallswest": ([(-46.55, 303.56), (-58.82, 304.74), (-60.53, 286.9), (-46.9, 285.6)], 7.9),
    "hallssouth": ([(-65.89, 244.01), (-52.36, 243.3), (-49.5, 272.2), (-57.3, 273.0),
               (-56.4, 280.5), (-62.04, 281.01)], 7.9),
    "cornernorth": ([(-47.63, 353.59), (-44.95, 353.3), (-44.25, 359.85), (-46.81, 360.13)], 19.4),
    "corner": ([(-55.42, 309.69), (-49.6, 309.1), (-48.7, 318.6), (-54.46, 319.2)], 21.0),
    "pylon": ([(-53.4, 243.6), (-53.4, 236.6), (-49.6, 236.2), (-49.6, 243.2)], 13.4),
    "glassnorth": (GLASSNORTH, 17.9),
}  # fmt: skip

GUESSED = ("court", "gymwest", "gymstrip")  # what nobody saw from the street


def one_each(ring, name, front, low, high):
    """A row of windows for each side of the kit: one in the middle of each piece of the curve."""
    extent, mids = {}, []
    for k, (a, b) in enumerate(zip(ring, [*ring[1:], ring[0]], strict=True)):
        d = math.dist(a, b)
        side = sides.side_of(((b[1] - a[1]) / d, (a[0] - b[0]) / d), front)
        x, y = front
        for _ in range(sides.ORDER.index(side)):
            x, y = -y, x
        t = sorted(q[1] * x - q[0] * y for q in (a, b))
        lo, hi = extent.get(side, t)
        extent[side] = min(lo, t[0]), max(hi, t[1])
        mids.append((k, side, sum(t) / 2))
    i, j, some = CURVES[name]
    out = {s: {"1": [], "+": []} for s in sides.ORDER}
    for k, side, t in mids:
        if name == "north" and k == j:  # the straight wall to State Street
            (lo, hi), half = extent[side], math.dist(ring[k], ring[k + 1]) / 2
            # blank brick below: only the upper rows have windows here
            out[side]["+"] += [
                [(t + half * s - lo) / (hi - lo), "pair", high] for s in (-0.72, -0.24, 0.24, 0.72)
            ]
        if i <= k < j:
            at = (t - extent[side][0]) / (extent[side][1] - extent[side][0])
            out[side]["+"].append([at, "pair", high])
            if k - i in some:
                out[side]["1"].append([at, "pair", low])
    return out


def footprint():
    """The ground under the walls as they are drawn here."""
    return unary_union([Polygon(r).buffer(0) for r, _ in BODIES.values()]).buffer(-0.15)


def joints(m, low, known, mats):
    """The sunk joints of the ground floor's stones: they end at the windows and the doors."""
    q, floor = known["joints"], known["levels"][1]
    for side, a, b in (("left", 0, 1), ("front", 1, 2), ("right", 2, 3)):
        f = Wall(m, FRONT[a], FRONT[b], mats)
        for z in q["z"]:
            cuts, s = [], 0.0
            for at, kind, more in known["windows"][side]["2"]:
                w, high, sill, _ = sides.size(kind, more)
                edge = 0.45 if more.get("arch") else 0.1  # the arch has stones round it
                if floor + sill - 0.15 < z + q["high"] and z < floor + sill + high + edge:
                    cuts.append((at * f.len - w / 2 - edge, at * f.len + w / 2 + edge))
            for c, d in [*sorted(cuts), (f.len, f.len)]:
                f.flat(s, c, low + z, low + z + q["high"], "joint", 0.015)
                s = max(s, d)


def dress(m, p, low, mats):
    """The columns, the name, the arches' stones, the stair and the red roof of the house of
    1911."""
    f = Wall(m, FRONT[1], FRONT[2], mats)
    a, bay = 0.155 * f.len, 0.69 * f.len / 9
    for k in range(10):
        s = a + bay * k
        x, y, _ = f.at(s, 0, 0.2)
        forms.column(m, (x, y), 0.46, low + 7.75, low + 15.35, mats["trim"], 14)
        f.slab(s - 0.62, s + 0.62, low + 15.05, low + 15.5, 0.78, "trim")  # the volutes' block
        f.slab(s - 0.6, s + 0.6, low + 7.5, low + 7.78, 0.8, "trim")
    f.slab(0.14 * f.len, 0.86 * f.len, low + 15.5, low + 16.5, 0.55, "trim")  # the beam over them
    f.slab(a + 2.6 * bay, a + 6.4 * bay, low + 15.62, low + 16.42, 0.62, "wall")
    letters.write(f, "BLOOMFIELD HIGH SCHOOL", 0.5, a + 4.5 * bay, low + 15.78, "ink", 0.64)
    for s0, s1 in (
        (0.0, 0.14 * f.len),
        (0.86 * f.len, f.len),
    ):  # a sunk panel and a shield on each end
        c, h = (s0 + s1) / 2, (s1 - s0) / 2 - 1.3
        for q in ((c - h, c + h, 8.3, 8.45), (c - h, c + h, 14.6, 14.75), (c - h, c - h + 0.15, 8.45, 14.6),  # noqa: E501
                  (c + h - 0.15, c + h, 8.45, 14.6)):  # fmt: skip
            f.slab(q[0], q[1], low + q[2], low + q[3], 0.42, "trim")
        f.slab(c - 0.45, c + 0.45, low + 14.9, low + 15.9, 0.5, "trim")
    for k in range(9):  # a carved panel under each upper window
        s = a + bay * (k + 0.5)
        for z in (7.72, 11.72):
            f.slab(s - 1.0, s + 1.0, low + z, low + z + 0.5, 0.1, "trim")
            f.slab(s - 0.8, s + 0.8, low + z + 0.12, low + z + 0.38, 0.15, "base")
    for s0, s1 in ((0.0, 0.14 * f.len), (0.86 * f.len, f.len)):  # corner strips of stone
        for s in (s0, s1 - 0.9):
            f.slab(s, s + 0.9, low + 7.6, low + 16.5, 0.46, "trim")
    for k in (3, 4, 5):  # stones round the three arches: a key and the line where they spring
        s = a + bay * (k + 0.5)
        half, top = 1.0, low + 6.65
        ring = [
            (half * math.cos(math.pi * j / 8), top - half + half * math.sin(math.pi * j / 8))
            for j in range(9)
        ]
        big = [(1.42 * x, top - half + 1.42 * (z - top + half)) for x, z in ring]
        for (x0, z0), (x1, z1), (x2, z2), (x3, z3) in zip(
            ring, ring[1:], big[1:], big, strict=False
        ):
            m.poly(
                [
                    f.at(s + x0, z0, 0.1),
                    f.at(s + x3, z3, 0.1),
                    f.at(s + x2, z2, 0.1),
                    f.at(s + x1, z1, 0.1),
                ],
                mats["trim"],
            )
        f.slab(s - 0.17, s + 0.17, top + 0.02, top + 0.62, 0.2, "trim")
    mid, half, rise, n = a + 4.5 * bay, 1.5 * bay, 2.9, 12
    f.slab(mid - half, mid + half, low - 0.4, low + rise, 1.6, "stair")
    for k in range(n):  # the wide stair between two walls of stone
        f.slab(mid - half + 0.5, mid + half - 0.5, low - 0.5, low + rise * (1 - (k + 1) /
        (n + 1)), 1.6 + 0.34 * (k + 1),
               "stair", back=1.6 + 0.34 * k)  # fmt: skip
    for s in (mid - half, mid + half - 0.5):
        f.slab(s, s + 0.5, low - 0.5, low + rise + 0.55, 2.4, "wall")
        f.slab(s, s + 0.5, low - 0.5, low + 1.2, 6.2, "wall", back=2.4)
        for k in range(3):  # pots with red flowers on the cheeks
            x, y, _ = f.at(s + 0.25, 0, 3.0 + 1.3 * k)
            z = low + 1.2
            forms.turned(m, (x, y), [(0.14, z), (0.22, z + 0.32), (0.0, z + 0.3)], POT, 8)
            spots = [(x + 0.1 * math.cos(2 * j), y + 0.1 * math.sin(2 * j)) for j in range(3)]
            garden.flowers(m, spots, lambda *_, z=z: z + 0.25, [REDS], 0.14)
    for k in range(6):  # six rails of iron down the stair
        s = mid - half + 0.8 + (2 * half - 1.6) * k / 5
        z0, z1, o0, o1 = low + rise + 0.95, low + 1.05, 1.7, 1.6 + 0.34 * n
        rod(m, f.at(s, z0, o0), f.at(s, z1, o1), 0.035, INK)
        rod(m, f.at(s, z0 - 0.75, o0), f.at(s, z1 - 0.75, o1), 0.02, INK)
        for j in range(9):
            o = o0 + (o1 - o0) * j / 8
            z = z0 + (z1 - z0) * j / 8
            rod(m, f.at(s, z - 0.95, o), f.at(s, z, o), 0.022 if j % 4 else 0.04, INK)
    for k in (3, 4, 5):  # cream doors, a balcony of stone over each arch
        s = a + bay * (k + 0.5)
        f.slab(s - 1.0, s + 1.0, low + 2.95, low + 5.6, 0.03, "cream")
        for v in (-0.5, 0.5):
            f.flat(s + v - 0.3, s + v + 0.3, low + 3.9, low + 5.3, "glass", 0.04)
        f.slab(s - 0.015, s + 0.015, low + 2.95, low + 5.6, 0.05, "ink")
        f.slab(s - 1.2, s + 1.2, low + 7.35, low + 7.5, 0.75, "trim")
        f.slab(s - 1.2, s + 1.2, low + 8.1, low + 8.25, 0.8, "trim", back=0.6)
        for v in range(8):
            t = s - 1.1 + 2.2 * v / 7
            f.slab(t - 0.07, t + 0.07, low + 7.5, low + 8.1, 0.76, "trim", back=0.62)
    # the hip roof of red tiles that looks over the parapet
    o = [(-14.2, 317.3), (3.4, 315.4), (6.6, 343.6), (-11.0, 345.5)]
    u = ((o[2][0] - o[1][0]) / 28.4, (o[2][1] - o[1][1]) / 28.4)
    c0, c1 = (((o[i][0] + o[j][0]) / 2, (o[i][1] + o[j][1]) / 2) for i, j in ((0, 1), (2, 3)))
    z0, z1 = low + 22.7, low + 26.7  # as the scan has it, on a low storey over the flat roof
    m.poly([(*k, low + 19.5) for k in FRONT], mats["flat"])
    c = (sum(k[0] for k in o) / 4, sum(k[1] for k in o) / 4)
    m.box(c, u, (13.8, 8.5), low + 19.4, z0 + 0.1, mats["wall"], top=False)
    m.box(c, u, (14.2, 8.85), z0 - 0.12, z0, mats["trim"], bottom=True)
    e, g = (
        (c0[0] + u[0] * 8.5, c0[1] + u[1] * 8.5, z1),
        (c1[0] - u[0] * 8.5, c1[1] - u[1] * 8.5, z1),
    )
    q = [(*k, z0) for k in o]
    for face in ([q[0], q[1], e], [q[1], q[2], g, e], [q[2], q[3], g], [q[3], q[0], e, g]):
        m.poly(face, mats["tiles"])


INK = ("metal", "trim_1f2123", "#1f2123")
RED = ("", "trim_b3202c", "#b3202c")
WINE = ("", "trim_6e1420", "#6e1420")
REDS = ("", "leaf_c22f3a", "#c22f3a")
WHITE = ("", "trim_f0eee8", "#f0eee8")
CREAM = ("plaster", "trim_ece3cd", "#ece3cd")
POT = ("concrete", "trim_a8553a", "#a8553a")
STEEL = ("metal", "trim_8b8f92", "#8b8f92")
DRESS = {"glass": ("glass", "glass", "#3c4850"), "dark": ("metal", "trim_2b2f33", "#2b2f33"),
         "shade": ("", "trim_30302f", "#30302f"), "steel": STEEL, "red": RED, "wine": WINE,
         "ink": looks.paint("#9d2b38"), "white": WHITE,
         "pale": ("plaster", "wall_a9c6c0", "#a9c6c0"),
         "alu": ("metal", "trim_b9bfc0", "#b9bfc0"),
         "stone": ("concrete", "wall_ded8ca", "#ded8ca"),
         "tan": ("concrete", "wall_b99c72", "#b99c72"),
         "light": ("concrete", "wall_dbc8a4", "#dbc8a4"),
         "brick": looks.material("brick", "#cda171"), "footing": looks.material("brick", "#a58564"),
         "door": ("", "trim_4a4d50", "#4a4d50"),
         "reddoor": ("", "trim_a3262b", "#a3262b"), "green": ("metal", "trim_2f5a43", "#2f5a43"),
         "yellow": ("", "trim_d8b12c", "#d8b12c"),
         "gold": ("", "trim_e0a53a", "#e0a53a")}  # fmt: skip


def rod(m, a, b, half, mat):
    """A square bar from a to b, upright ones too."""
    if math.dist(a[:2], b[:2]) > 0.01:
        return bar(m, a, b, half, mat)
    m.box(a[:2], (1, 0), (half, half), min(a[2], b[2]), max(a[2], b[2]), mat)


def wall(m, a, b):
    return Wall(m, a, b, DRESS)


def glazed(w, s0, s1, z0, z1, across, up, bars="dark", out=0.05, pale=()):
    """A field of glass on a wall with its bars; `pale`: the rows (from below) that are panels."""
    high = (z1 - z0) / up
    for k in range(up):
        w.flat(s0, s1, z0 + high * k, z0 + high * (k + 1), "pale" if k in pale else "glass", out)
    for k in range(across + 1):
        s = s0 + (s1 - s0) * k / across
        w.slab(s - 0.035, s + 0.035, z0, z1, out + 0.06, bars)
    for k in range(up + 1):
        w.slab(s0, s1, z0 + high * k - 0.035, z0 + high * k + 0.035, out + 0.05, bars)


def bands(w, s0, s1, low, n=4, step=4.6, first=1.0):
    """Long bands of glass, one over the other, a thin sunshade of metal over each."""
    for k in range(n):
        z = low + first + step * k
        glazed(w, s0, s1, z, z + 2.5, max(2, round((s1 - s0) / 1.4)), 2)
        w.slab(s0 - 0.1, s1 + 0.1, z + 2.62, z + 2.7, 0.95, "alu")


def panel(w, s0, s1, z0, z1, lines, mat="wine"):
    """A picture panel of the school: its name in white, a stripe of gold and flame red."""
    w.slab(s0, s1, z0, z1, 0.16, mat)
    w.slab(s0, s1, z0 + 0.05, z0 + 0.16, 0.17, "gold")
    step = (z1 - z0 - 0.3) / len(lines)
    for k, text in enumerate(lines):
        size = min(step * 0.6, (s1 - s0) / len(text) * 0.98)
        letters.write(w, text, size, (s0 + s1) / 2, z1 - step * (k + 0.85), "white", 0.175)


def doors(w, s, z, n=2, high=2.2, mat="dark", glass=True):
    """`n` leaves side by side round s."""
    w.slab(s - 0.5 * n - 0.08, s + 0.5 * n + 0.08, z, z + high + 0.08, 0.04, mat)
    for k in range(n):
        c = s - 0.5 * n + 0.5 + k
        if glass:
            w.flat(c - 0.38, c + 0.38, z + 0.25, z + high - 0.12, "glass", 0.05)
        w.slab(c + 0.32, c + 0.36, z + 0.85, z + 1.25, 0.1, "steel", back=0.05)


def written(m, ring, i, j, mid, text, high, z, mat, **font):
    """Letters fixed to the curve, each square to the wall where it stands."""
    line = LineString(ring[i : j + 1])
    wide = [0.4 * high if c == " " else letters.word(c, high, **font)[1] for c in text]
    gap = 0.16 * high
    s = mid - (sum(wide) + gap * (len(text) - 1)) / 2
    for letter, own in zip(text, wide, strict=True):
        a, b = (line.interpolate(s + own / 2 + v).coords[0] for v in (-0.5, 0.5))
        s += own + gap
        if letter != " ":
            w = wall(m, a, b)
            letters.write(w, letter, high, w.len / 2, z, mat, 0.16, free=True, raised=0.1, **font)


def pane(w, s0, s1, z0, z1, every=1.25, floors=()):
    """A wall of glass in thin white bars, a white strip at each floor."""
    w.flat(s0, s1, z0, z1, "sky", 0.1)
    for s, t in ((s0, s0 + 0.09), (s1 - 0.09, s1)):
        w.slab(s, t, z0, z1, 0.17, "frame")
    for a, b in ((z0, z0 + 0.09), (z1 - 0.09, z1)):
        w.slab(s0, s1, a, b, 0.17, "frame")
    n = max(1, round((s1 - s0) / every))
    for k in range(1, n):
        s = s0 + (s1 - s0) * k / n
        w.flat(s - 0.035, s + 0.035, z0, z1, "frame", 0.16)
    z = z0 + 1.45
    while z < z1 - 0.6:
        w.flat(s0, s1, z - 0.03, z + 0.03, "frame", 0.16)
        z += 1.45
    for z in floors:
        w.flat(s0, s1, z, z + 0.55, "strip", 0.13)


def red_board(w, s0, s1, z0, lines):
    """The school's red sheet on the glass; `lines`: (text, height, foot, ink, face)."""
    w.flat(s0, s1, z0, z0 + 2.5, "red", 0.18)
    for text, high, foot, wide, face in lines:
        write(w, text, high, (s0 + s1) / 2, z0 + foot, "white", 0.21, wide, face=face)
    n = max(1, round((s1 - s0) / 1.25))
    for k in range(1, n):
        s = s0 + (s1 - s0) * k / n
        w.flat(s - 0.02, s + 0.02, z0, z0 + 2.5, "frame", 0.195)


def south_wing(m, p, low, high):
    """The curved wall on Broad Street, from its blind south end to the glass at the north corner,
    and the brown wall that runs back from there with two columns of narrow windows."""
    paint = looks.paint
    mats = {"stone": looks.material("concrete", "#cfc8b9"), "joint": paint("#aaa292"),
            "dark": paint("#a59c8c"), "frame": paint("#dfe2e2", "metal"),
            "sky": ("glass", "window_blue", "#51697c"), "strip": paint("#c3ccd0", "metal"),
            "red": paint("#7f2433"), "ink": paint("#9d2b38"), "white": paint("#eceae6"),
            "glass": ("glass", "window", "#2b3640"), "brown": paint("#938978"),
            "steel": paint("#83898b", "metal")}  # fmt: skip
    walls = [Wall(m, a, b, mats) for a, b in zip(SOUTH[3:11], SOUTH[4:12], strict=True)]
    top = low + high
    floors = [low + z for z in (4.35, 8.85, 13.35)]
    for w in walls:
        for k in range(22):  # the courses
            z = low + 0.75 + 0.82 * k
            w.flat(0, w.len, z, z + 0.045, "joint", 0.02)
        for z in (5.0, 9.6, 14.2):
            w.flat(0, w.len, low + z, low + z + 0.3, "dark", 0.03)
        w.slab(0, w.len, top - 0.35, top + 0.05, 0.14, "stone")
    ground = [min(p.z(*w.at(s, 0, 0.6)[:2]) for s in (0, w.len)) for w in walls]
    # the strip of glass before the blind end, under a thin roof
    w, g = walls[2], ground[2]
    pane(w, 0.3, w.len, g + 0.9, top - 1.5, floors=floors)
    red_board(w, 1.4, w.len - 0.2, g + 0.95, [("BLOOMFIELD", 0.52, 1.5, 0.8, "DejaVu Sans"),
              ("HIGH SCHOOL", 0.16, 1.2, 1.0, "DejaVu Sans"),
              ("Bengals", 0.55, 0.35, 0.9, "DejaVu Serif")])  # fmt: skip
    # the entrance: glass doors far back between square piers, a beam of stone over them
    for w, g in zip(walls[3:6], ground[3:6], strict=True):
        w.flat(0, w.len, g, g + 3.35, "glass", 0.1)
        n = 5
        for k in range(n + 1):
            s = w.len * k / n
            w.flat(s - 0.05, s + 0.05, g, g + 3.35, "steel", 0.13)
        w.flat(0, w.len, g + 2.35, g + 2.45, "steel", 0.13)
        w.slab(0, w.len, g + 3.35, g + 4.05, 0.62, "stone")
        for s in (0.45, w.len / 2, w.len - 0.45):
            w.slab(s - 0.45, s + 0.45, g - 0.3, g + 3.35, 0.6, "stone")
            for k in range(4):
                w.flat(s - 0.45, s + 0.45, g + 0.7 + 0.75 * k, g + 0.74 + 0.75 * k, "joint", 0.625)
    mid, z = LineString(SOUTH[6:10]).length / 2, ground[4]
    for text, high, up in (("BLOOMFIELD HIGH SCHOOL", 0.68, 6.75),
                           ("HOME OF THE BENGALS", 0.34, 5.85)):  # fmt: skip
        written(m, SOUTH, 6, 9, mid, text, high, z + up, "ink", face="DejaVu Serif")
    # the tall glass at the corner, which turns into the wall to the north
    for w, g in zip(walls[6:], ground[6:], strict=True):
        pane(w, 0.0, w.len, g + 0.9, top - 0.9, floors=floors)
    red_board(walls[6], 0.4, 5.6, ground[6] + 0.95,
              [("BLOOMFIELD", 0.62, 1.15, 0.85, "DejaVu Sans"),
               ("HIGH SCHOOL", 0.26, 0.65, 1.0, "DejaVu Sans")])  # fmt: skip
    w = Wall(m, SOUTH[11], SOUTH[12], mats)
    g = p.z(*w.at(3, 0, 0.6)[:2])
    w.slab(0, w.len, g - 0.3, top + 0.05, 0.07, "brown")
    pane(w, 0.0, 5.2, g + 0.9, top - 0.9, floors=floors)
    red_board(w, 0.3, 5.0, g + 0.95, [("HOME OF THE", 0.2, 1.85, 1.0, "DejaVu Sans"),
              ("Bengals", 0.85, 0.65, 0.95, "DejaVu Serif")])  # fmt: skip
    for s in (6.4, 10.4):
        for z in (1.6, 5.6, 10.1, 14.6):
            w.slab(s - 0.45, s + 0.45, g + z, g + z + 2.5, 0.1, "frame")
            w.flat(s - 0.37, s + 0.37, g + z + 0.08, g + z + 2.42, "sky", 0.125)
            w.flat(s - 0.37, s + 0.37, g + z + 1.2, g + z + 1.27, "frame", 0.15)


def tiger(m, c, z):
    """The school's tiger of dark striped bronze on a low wall of rough stone, as plain masses."""
    u, v = (0.0, -1.0), (1.0, 0.0)
    fur, dark = ("metal", "trim_8a5a34", "#8a5a34"), ("", "trim_2a2320", "#2a2320")
    rough = looks.material("limestone", "#8d8a84")
    m.box(c, u, (1.9, 0.5), z - 0.2, z + 0.82, rough)
    m.box(c, u, (1.96, 0.56), z + 0.82, z + 0.9, DRESS["stone"], True)
    at = lambda s, t: (c[0] + u[0] * s + v[0] * t, c[1] + u[1] * s + v[1] * t)  # noqa: E731
    for s, t in ((0.55, 0.16), (0.55, -0.16), (-0.5, 0.16), (-0.5, -0.16)):
        rod(m, (*at(s, t), z + 0.9), (*at(s - 0.05, t), z + 1.45), 0.08, fur)
    rows = [(-0.7, 0.12, 1.5), (-0.6, 0.23, 1.5), (0.0, 0.24, 1.52), (0.5, 0.27, 1.58),
            (0.68, 0.16, 1.68), (0.8, 0.2, 1.8), (0.98, 0.19, 1.8), (1.1, 0.08, 1.74)]  # fmt: skip
    for (s0, r0, z0), (s1, r1, z1) in zip(rows, rows[1:], strict=False):
        for k in range(8):
            t0, t1 = math.pi * k / 4, math.pi * (k + 1) / 4
            q = [(*at(s, r * math.cos(t)), z + h + r * math.sin(t))
                 for s, r, h, t in ((s0, r0, z0, t0), (s0, r0, z0, t1), (s1, r1, z1, t1),
                                    (s1, r1, z1, t0))]  # fmt: skip
            mat = dark if k % 2 and rows.index((s0, r0, z0)) in (1, 2, 3) else fur
            m.poly(q, mat)
            m.poly(q[::-1], mat)
    rod(m, (*at(-0.68, 0), z + 1.55), (*at(-1.1, 0.1), z + 1.2), 0.045, fur)


def northcurve(m, low):
    for i in range(4):
        w = wall(m, GLASSNORTH[i], GLASSNORTH[(i + 1) % 4])
        glazed(w, 0.05, w.len - 0.05, low - 0.9, low + 17.4, 3, 12, "alu", 0.04, (2, 5, 8, 11))
    w = wall(m, GLASSNORTH[1], GLASSNORTH[2])
    panel(w, 0.3, w.len - 0.3, low - 0.3, low + 1.9, ("Bengals",), "red")
    w = wall(m, GLASSNORTH[2], GLASSNORTH[3])
    panel(w, 0.3, w.len - 0.3, low - 0.5, low + 1.7, ("Bengals",), "red")


def greathall(m, p, low):
    """The east side of the hall without windows: ribbed courses below, light panels above."""
    ring = BODIES["gym"][0]
    w = wall(m, ring[1], ring[2])
    e = w.len * 0.6
    for k in range(9):
        w.slab(0, e, low + 0.5 + 0.7 * k, low + 0.62 + 0.7 * k, 0.07, "tan")
    w.slab(0, e, low + 6.9, low + 7.4, 0.1, "tan")
    for k in range(4):
        for z in (7.7, 12.0, 16.3):
            s = e * k / 4
            w.slab(s + 0.45, s + e / 4 - 0.45, low + z, low + z + 3.8, 0.06, "light")
    w.slab(0, e, low + 20.1, low + 20.2, 1.3, "alu")


def gym_wall(m, low):
    """The gymnasium's wall on Park Avenue: courses with sunk joints below, a thin raised grid
    above, three large white louvres, the metal eave, and an awning over each steel door."""
    a, c = BODIES["gym"][0][:2]
    w = Wall(m, a, c, {
        "joint": looks.paint("#847b6d"), "grid": looks.paint("#c6bba7"),
        "white": looks.paint("#e9e8e4"),
        "slat": looks.paint("#8d8d8a"), "steel": looks.paint("#b9bcbc", "metal")})  # fmt: skip
    for k in range(7):
        w.flat(0, w.len, low + 0.75 + 0.8 * k, low + 0.81 + 0.8 * k, "joint", 0.015)
    for z in (6.2, 11.2, 16.2):
        w.slab(0, w.len, low + z, low + z + 0.08, 0.025, "grid")
    for k in range(7):
        s = 0.06 + (w.len - 0.18) * k / 6
        w.slab(s, s + 0.08, low + 6.3, low + 19.8, 0.025, "grid")
    for x in (0.323, 0.46, 0.589):  # shares of the wall from its west end
        s = w.len * x
        w.slab(s - 1.25, s + 1.25, low + 7.7, low + 10.9, 0.08, "white")
        for k in range(16):
            z = low + 7.85 + 0.185 * k
            w.flat(s - 1.13, s + 1.13, z, z + 0.075, "slat", 0.09)
    w.slab(-0.3, w.len + 0.3, low + 20.35, low + 20.55, 1.15, "white", under=True)
    for k in range(28):
        s = 0.2 + (w.len - 0.5) * k / 27
        w.slab(s, s + 0.12, low + 20.1, low + 20.36, 1.05, "white")
    for x in (0.33, 0.57):
        s = w.len * x
        w.slab(s - 2.1, s + 2.1, low + 2.95, low + 3.1, 1.5, "steel", under=True)
        for e in (s - 2.05, s + 1.95):
            w.slab(e, e + 0.1, low + 2.8, low + 3.5, 0.12, "steel")


def junipers(m, p):
    """Low evergreens along the foot of the gymnasium's wall, open before the two steel doors.
    UNVERIFIED: their places and sizes."""
    a, c = BODIES["gym"][0][:2]
    n = math.dist(a, c)
    u = ((c[0] - a[0]) / n, (c[1] - a[1]) / n)
    for k in range(int(n * 0.7 / 0.95)):
        s = n * 0.26 + 0.95 * k
        if min(abs(s - n * 0.33), abs(s - n * 0.57)) < 1.9:
            continue
        out, r = 1.0 + 0.12 * (k % 3), 0.62 + 0.07 * (k * 7 % 4)
        q = (a[0] + u[0] * s + u[1] * out, a[1] + u[1] * s - u[0] * out)
        garden.bush(m, q, p.z(*q) - 0.05, r, 0.62 + 0.09 * (k * 5 % 4))


def yellow_wall(m, low):
    """The hall of golden brick beside it: white panels between the windows of each strip, a duct
    of bare metal over a door, a louvre and white boards."""
    ring = BODIES["halls"][0]
    w = Wall(m, ring[1], ring[2], {
        "white": looks.paint("#efeeea"), "duct": looks.paint("#8fa0ab", "metal"),
        "slat": looks.paint("#8d8d8a"), "ink": looks.paint("#b5463c")})  # fmt: skip
    for x, rows in ((0.26, 1), (0.47, 1), (0.76, 2), (0.83, 2)):
        s = w.len * x
        for z0, z1 in ((6.62, 8.28), (3.12, 4.48))[:rows]:
            w.slab(s - 0.72, s + 0.72, low + z0, low + z1, 0.03, "white")
    s = w.len * 0.62
    w.slab(s - 0.9, s + 0.7, low + 2.95, low + 3.95, 0.95, "duct", under=True)
    w.slab(s - 0.9, s + 4.2, low + 3.95, low + 4.3, 0.6, "duct", under=True)
    s = w.len * 0.385
    w.slab(s - 0.65, s + 0.65, low + 2.75, low + 3.5, 0.06, "white")
    for k in range(6):
        w.flat(s - 0.55, s + 0.55, low + 2.83 + 0.11 * k, low + 2.88 + 0.11 * k, "slat", 0.07)
    for x, wide, z0, z1 in ((0.27, 0.8, 2.65, 3.15), (0.5, 0.7, 2.75, 3.25), (0.7, 1.3, 1.2, 2.6)):
        s = w.len * x
        w.slab(s - wide / 2, s + wide / 2, low + z0, low + z1, 0.05, "white")


def yard(m, p):
    """What stands before the low part at the corner of State Street: a red shipping container with
    its doors to the west, and a screened gate of black wire."""
    red, dark = looks.paint("#8f2a37", "metal"), looks.paint("#74212c", "metal")
    u, mid = (0.985, -0.174), (-57.6, 239.9)
    z = p.z(*mid) + 0.12
    m.box(mid, u, (3.03, 1.2), z, z + 2.55, red, bottom=True)
    v = (-u[1], u[0])
    spot = lambda s, t: (mid[0] + u[0] * s + v[0] * t, mid[1] + u[1] * s + v[1] * t)  # noqa: E731
    for k in range(20):  # the ribs of the long side to the street
        m.box(spot(-2.8 + 0.295 * k, -1.21), u, (0.075, 0.03), z + 0.17, z + 2.4, dark)
    for t in (-0.95, -0.35, 0.35, 0.95):  # the rods of the doors
        m.box(spot(-3.05, t), u, (0.03, 0.03), z + 0.1, z + 2.45, looks.paint("#b9a5a3", "metal"))
    for h in (0.45, 1.2, 1.95):
        m.box(spot(-3.05, 0), u, (0.025, 1.1), z + h, z + h + 0.09, dark)
    mesh, post = looks.paint("#2b2d2e"), looks.paint("#8f9496", "metal")
    line = [(-60.9, 239.2), (-63.4, 239.7), (-66.0, 240.2), (-66.2, 243.6)]
    for (a, b), (c, d) in zip(line, line[1:], strict=False):
        n = math.dist((a, b), (c, d))
        way, at = ((c - a) / n, (d - b) / n), ((a + c) / 2, (b + d) / 2)
        g = p.z(*at)
        m.box(at, way, (n / 2 - 0.05, 0.02), g + 0.08, g + 1.95, mesh)
        m.box((a, b), way, (0.04, 0.04), g, g + 2.05, post)


SHUTTERS = (4, 5)  # the bays of the south wing with a roller shutter


def statestreet(m, p, low):
    """The old walls of State Street: the gymnasium wing with its brick piers and high windows, the
    ground floor's grey doors and shutters, the banded hall beside it."""
    ring = BODIES["hallssouth"][0]
    w = wall(m, ring[-1], ring[0])
    n, foot = 9, low - 1.2
    for k in range(n + 1):
        s = 0.45 + (w.len - 0.9) * k / n
        w.slab(s - 0.4, s + 0.4, foot, low + 7.5, 0.28, "brick")
    for k in range(n):
        s = 0.45 + (w.len - 0.9) * (k + 0.5) / n
        glazed(w, s - 1.35, s + 1.35, low + 3.7, low + 6.7, 3, 3)
        w.slab(s - 1.5, s + 1.5, low + 3.5, low + 3.7, 0.12, "stone")
        z = p.z(*w.at(s, 0, 1)[:2])
        if k in (1, 7):
            doors(w, s, max(low, z) if k == 1 else z, 2, 2.2, "door", False)
        if k in SHUTTERS:
            w.slab(s - 1.5, s + 1.5, z, z + 2.7, 0.04, "steel")
            for j in range(8):
                w.slab(s - 1.5, s + 1.5, z + 0.3 + 0.3 * j, z + 0.33 + 0.3 * j, 0.07, "dark")
            for v in (-1.7, 1.7):
                m.box(w.at(s + v, 0, 0.6)[:2], (1, 0), (0.08, 0.08), z - 0.1, z + 1.05,
                      DRESS["yellow"])  # fmt: skip
    ring = BODIES["pylon"][0]
    for a, b in zip(ring, ring[1:], strict=False):
        w = wall(m, a, b)
        w.slab(0, w.len, low + 11.4, low + 12.3, 0.08, "stone")
        for k in range(int(w.len // 0.6)):
            w.slab(0.2 + 0.6 * k, 0.5 + 0.6 * k, low + 11.6, low + 12.1, 0.13, "stone")
    w = wall(m, (-49.5, 272.2), (-52.0, 246.0))  # over the wing's roof
    glazed(w, 9.0, 11.2, low + 8.0, low + 11.2, 2, 3)
    ring = BODIES["hallswest"][0]  # banded brick up to both sides of the arched window
    w = wall(m, ring[1], ring[2])
    for k in range(7):
        for s0, s1 in ((0, w.len / 2 - 2.3), (w.len / 2 + 2.3, w.len)):
            w.slab(s0, s1, low + 0.4 + 0.95 * k, low + 0.55 + 0.95 * k, 0.05, "tan")
    ring = BODIES["corner"][0]  # the lamp over the red door
    w = wall(m, ring[3], ring[0])
    w.slab(w.len / 2 - 0.12, w.len / 2 + 0.12, low + 2.6, low + 2.9, 0.3, "dark")
    for k in range(4):  # red tables and white chairs on the wide paving
        c = (-52.6 - 0.12 * k + 1.0, 328.5 + 6.0 * k)
        if p.props and p.props.clear(*c, 1.0):
            table(m, p, (c[0] - 1.2, c[1]), RED)


def before_walls(m, p, low):
    """What stands before the walls on State Street (a note from the street): the landing with its
    steps and pipe rails at the grey doors, two green containers before the roller shutters, a rail
    before the tall arched window, two brown benches beside the glazed door, the lawn sign between
    two brick piers. UNVERIFIED: their places and sizes."""
    rail, stone = looks.paint("#9a9fa0", "metal"), looks.material("concrete", "#b5afa3")
    green, lid = looks.paint("#2f5a41", "metal"), looks.paint("#22272a", "metal")

    def along(a, c, s, out):
        n = math.dist(a, c)
        u = ((c[0] - a[0]) / n, (c[1] - a[1]) / n)
        return (a[0] + u[0] * s - u[1] * out, a[1] + u[1] * s + u[0] * out), u

    def pipes(a, c, z0, z1):
        n = math.dist(a, c)
        u, mid = ((c[0] - a[0]) / n, (c[1] - a[1]) / n), ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        for h in (z0 + (z1 - z0) * 0.5, z1):
            m.box(mid, u, (n / 2, 0.025), h - 0.05, h, rail, bottom=True)
        for k in range(max(2, round(n / 1.6) + 1)):
            t = k / max(1, round(n / 1.6))
            q = (a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t)
            m.box(q, u, (0.025, 0.025), p.z(*q) - 0.1, z1, rail)

    a, c = (-62.04, 281.01), (-65.89, 244.01)  # the low part in the south, from its north end
    n = math.dist(a, c)
    bay = lambda k: 0.45 + (n - 0.9) * (k + 0.5) / 9  # noqa: E731
    landing = bay(1)
    q, u = along(a, c, landing, -1.0)
    g = p.z(*q)
    if low > g + 0.1:
        m.box(q, u, (1.7, 0.98), g - 0.2, low + 0.02, stone)
        k = max(1, round((low - g) / 0.17))
        for i in range(k):  # steps down to the south
            spot, _ = along(a, c, landing + 1.7 + 0.15 + 0.3 * i, -1.0)
            m.box(spot, u, (0.15, 0.98), g - 0.2, low - (low - g) * (i + 1) / (k + 1), stone)
    ends = [along(a, c, landing + s, -1.93)[0] for s in (-1.66, 1.66)]
    pipes(*ends, low, low + 1.0)
    for s0 in map(bay, SHUTTERS):
        q, u = along(a, c, s0, -2.6)
        g = p.z(*q)
        m.box(q, u, (0.95, 0.75), g + 0.1, g + 1.35, green, bottom=True)
        m.box(q, u, (0.98, 0.78), g + 1.35, g + 1.45, lid)
        for s in (-0.7, 0.7):
            wheel, _ = along(a, c, s0 + s, -2.6)
            m.box(wheel, u, (0.09, 0.6), g - 0.05, g + 0.12, lid)
    a, c = (-58.82, 304.74), (-60.53, 286.9)  # the hall with the arched window
    pipes(*(along(a, c, 8.95 + s, -1.0)[0] for s in (-3.4, 3.4)), low, low + 1.0)
    w = Wall(m, a, c, {"bar": looks.paint("#eceae4", "metal")})
    mid, spring, r = w.len / 2, low + 3.95, 2.05  # the fan of the arched window
    w.flat(mid - r, mid + r, spring - 0.05, spring + 0.05, "bar", -0.09)
    sides.ring(w, mid, spring, 0.75, 0.07, "bar", n=12, out=-0.09)
    for k in range(1, 6):
        x, y = math.cos(math.pi * k / 6), math.sin(math.pi * k / 6)
        spoke = [(q * x - e * y, q * y + e * x) for q, e in
                 ((0.75, -0.03), (r - 0.04, -0.03), (r - 0.04, 0.03), (0.75, 0.03))]  # fmt: skip
        m.poly([w.at(mid + s, spring + z, -0.09) for s, z in spoke], w.mats["bar"])
    for a, c, half in (
        ((-44.2, 360.4), (-49.7, 309.6), 1.9),
        ((-54.46, 319.2), (-55.42, 309.69), 0.9),
    ):
        n = math.dist(a, c)  # steps at the glazed door and at the red one
        g = p.z(*along(a, c, n / 2, 0.8)[0])
        k = max(1, round((low - g) / 0.17))
        for i in range(k):
            q, u = along(a, c, n / 2, (0.9 + 0.3 * (k - 1 - i)) / 2)
            m.box(q, u, (half, (0.9 + 0.3 * (k - 1 - i)) / 2), g - 0.2,
                  g + (low + 0.02 - g) * (i + 1) / k, stone)  # fmt: skip
    a, c = (-44.2, 360.4), (-49.7, 309.6)  # the north block
    n, brown = math.dist(a, c), looks.paint("#6b4a33")
    for s in (-3.4, 3.4):
        q, u = along(a, c, n * 0.5 + s, -1.3)
        g = p.z(*q)
        m.box(q, u, (0.75, 0.24), g + 0.36, g + 0.46, brown, bottom=True)
        for d in (-0.5, 0.5):
            leg, _ = along(a, c, n * 0.5 + s + d, -1.3)
            m.box(leg, u, (0.06, 0.2), g - 0.05, g + 0.36, brown)
    brick, white = looks.material("brick", "#a08f7a"), looks.paint("#e8e6df")
    for s in (-1.2, 1.2):
        q, u = along(a, c, n * 0.72 + s, -3.2)
        m.box(q, u, (0.24, 0.24), p.z(*q) - 0.2, p.z(*q) + 1.5, brick)
    q, u = along(a, c, n * 0.72, -3.2)
    m.box(q, u, (0.97, 0.07), p.z(*q) + 0.4, p.z(*q) + 1.35, white, bottom=True)


def table(m, p, c, mat):
    """A picnic table of metal with its two seats."""
    z = p.z(*c)
    m.box(c, (0, 1), (0.9, 0.36), z + 0.7, z + 0.75, mat, True)
    for v in (-0.68, 0.68):
        m.box((c[0] + v, c[1]), (0, 1), (0.9, 0.14), z + 0.42, z + 0.46, mat, True)
    for v in (-0.6, 0.6):
        q = (c[0], c[1] + v)
        m.box(q, (1, 0), (0.75, 0.03), z + 0.36, z + 0.42, mat, True)
        for e in (-0.3, 0.3):
            rod(m, (q[0] + e, q[1], z), (q[0] + e, q[1], z + 0.7), 0.03, mat)


WALK = box(17.0, 318.2, 38.5, 334.4)  # the forecourt before the stair
LAWNS = [
    [(22.0, 299.6), (31.6, 299.0), (33.6, 317.6), (20.4, 317.8), (20.2, 303.0)],
    [(26.0, 334.8), (36.2, 334.8), (37.6, 351.6), (30.8, 358.4), (26.4, 354.6)],
]
POLE, TIGER = (30.6, 324.0), (29.4, 298.0)


def green():
    """Lawn on both sides of the walk."""
    return unary_union([Polygon(r).buffer(-1.2).buffer(1.2) for r in LAWNS])


def plaza():
    """The paving of the forecourt, the strip from the curve to the curb, and
    the strip on Park Avenue."""
    before = Polygon([(10, 300), (17, 296), (19, 288), (22, 270), (25.6, 248), (27, 247),
                      (30.6, 247), (34.6, 262),
                      (35.6, 280), (34.0, 296), (36, 317), (40.6, 350),
                      (34, 359), (16, 356)])  # fmt: skip
    south = Polygon([(-65.6, 243.6), (-65.6, 234.4), (-41.0, 229.6), (-41.0, 235.4), (-52.6, 236.8),
                     (-52.3, 243.0)])  # fmt: skip
    return (
        unary_union([before, WALK, south]).difference(green()).difference(footprint().buffer(0.1))
    )


def forecourt(m, p):
    """What stands between the old front, the entrance and Broad Street, but for the sign with the
    screen, the bench and the bin at the curb (broadstreet.py)."""
    for ring in LAWNS:  # a low clipped hedge toward the street
        a, b = ring[1], ring[2]
        garden.hedge(m, (a[0] - 0.6, a[1] + 1.0), (b[0] - 0.6, b[1] - 1.0), p.z, 0.7, 0.65)
    x, y = POLE
    z = p.z(x, y)
    ring = [(x + 1.4 * math.cos(math.pi * k / 10), y + 1.4 * math.sin(math.pi * k / 10))
            for k in range(20)]  # fmt: skip
    m.prism(ring, z - 0.1, z + 0.3, DRESS["stone"], True)
    garden.bed(m, [(x + (q[0] - x) * 0.85, y + (q[1] - y) * 0.85) for q in ring],
               lambda *_: z + 0.3, 0.01)  # fmt: skip
    spots = [(x + v * math.cos(2.4 * k), y + v * math.sin(2.4 * k))
             for k, v in enumerate([0.35 + 0.02 * j for j in range(36)])]  # fmt: skip
    garden.flowers(m, spots, lambda *_: z + 0.3, [REDS, garden.BODY, WHITE], 0.16)
    top = z + 13.0
    forms.turned(m, POLE, [(0.12, z), (0.11, z + 5), (0.05, top), (0.0, top)], WHITE, 12)
    forms.turned(m, POLE, [(0.0, top), (0.12, top + 0.13), (0.0, top + 0.26)], DRESS["gold"], 8)
    civic.flag(m, POLE, top - 0.2, 0.9)
    long_board(m, p, (28.6, 309.0), 5.4, ("BLOOMFIELD HIGH SCHOOL",))
    pier_sign(m, p)
    for c in ((22.4, 337.0), (22.6, 341.0), (22.0, 314.4)):
        table(m, p, c, RED)
    for c, u in (((21.0, 331.6), (0.0, 1.0)), ((21.0, 321.0), (0.0, 1.0)),
                 ((34.4, 332.8), (1.0, 0.0))):  # fmt: skip
        seat(m, p, c, u)
    for kind, x, y, turn, r in (("bin_town", 35.2, 319.4, 0, 0.4),
                                ("bin_town", 24.0, 333.4, 0, 0.4),
                                ("lamp_walk", 25.0, 319.0, 0, 0.4),
                                ("lamp_walk", 25.0, 333.6, 0, 0.4),
                                ("planter_town", 30.2, 282.0, 0, 0.7),
                                ("planter_town", 30.8, 262.4, 0, 0.7),
                                ("planter_town", 30.8, 272.0, 0, 0.7),
                                ("bin_town", 32.4, 277.6, 0, 0.4)):  # fmt: skip
        if p.props:
            p.props.put(kind, x, y, turn, r)
    for k in range(5):
        garden.bush(m, (31.0 + 0.9 * k, 351.0 - 0.4 * k), p.z(31, 351), 0.45, 0.7)
    planted(p)


def seat(m, p, c, u):
    """A bench of red metal."""
    z, n = p.z(*c), (-u[1], u[0])
    m.box(c, u, (0.9, 0.22), z + 0.42, z + 0.46, RED, True)
    back = (c[0] + n[0] * 0.24, c[1] + n[1] * 0.24)
    m.box(back, u, (0.9, 0.02), z + 0.55, z + 0.9, RED, True)
    for a, b in ((-1, 1), (1, -1)):  # the words cut in its back
        ends = ((back[0] + u[0] * k * 0.9, back[1] + u[1] * k * 0.9) for k in (a, b))
        w = wall(m, *ends)
        letters.write(w, "CLASS OF 2020", 0.13, w.len / 2, z + 0.64, "shade", 0.025)
    for s in (-0.8, 0.8):
        q = (c[0] + u[0] * s, c[1] + u[1] * s)
        m.box(q, n, (0.24, 0.025), z, z + 0.42, INK)
        q = (back[0] + u[0] * s, back[1] + u[1] * s)
        m.box(q, u, (0.025, 0.025), z, z + 0.9, INK)


def long_board(m, p, c, wide, lines):
    """A long red board with white words on the lawn, along Broad Street."""
    u = (0.11, 0.994)
    a, b = ((c[0] + u[0] * k * wide / 2, c[1] + u[1] * k * wide / 2) for k in (-1, 1))
    z = p.z(*c)
    for q in (a, b):
        rod(m, (*q, z - 0.1), (*q, z + 1.5), 0.05, INK)
    for i, j in ((a, b), (b, a)):
        w = wall(m, i, j)
        w.slab(0, w.len, z + 0.5, z + 1.45, 0.04, "red")
        letters.write(w, lines[0], 0.2, w.len / 2, z + 0.8, "white", 0.05)


def pier_sign(m, p):
    """Before the long board: a low grey-green board with raised letters between two brick piers."""
    c, u = (30.4, 308.8), (0.11, 0.994)
    z, brick = p.z(*c), looks.material("brick", "#8a5546")
    for k in (-1.9, 1.9):
        q = (c[0] + u[0] * k, c[1] + u[1] * k)
        m.box(q, u, (0.28, 0.28), z - 0.2, z + 1.35, brick)
        m.box(q, u, (0.33, 0.33), z + 1.35, z + 1.43, DRESS["stone"], True)
    m.box(c, u, (1.62, 0.06), z + 0.55, z + 1.15, ("metal", "trim_7f8f85", "#7f8f85"), True)
    for k in (-1, 1):
        ends = ((c[0] + u[0] * k * v, c[1] + u[1] * k * v) for v in (-1.6, 1.6))
        w = wall(m, *ends)
        letters.write(w, "BLOOMFIELD HIGH SCHOOL", 0.14, 1.6, z + 0.79, "stone", 0.08, raised=0.02)
    spots = [(c[0] + 0.7 * s + u[0] * 0.3 * k, c[1] + u[1] * 0.3 * k)
             for s in (-1, 1) for k in range(-5, 6)]  # fmt: skip
    garden.flowers(m, spots, p.z, [REDS, WHITE], 0.13)


def planted(p):
    """The trees of the forecourt: no fir; a thin young one, two with dark red leaves."""
    kinds = p.d["kinds"]
    zone = Polygon([(16, 298), (35, 296), (38, 320), (41, 352), (32, 360), (16, 357)])
    p.d["trees"] = [t for t in p.d["trees"] if not zone.contains(Point(t[0], t[1]))]
    k = kinds.index("RedMaple")
    for x, y, h, r in ((24.0, 315.0, 7.0, 2.8), (27.4, 303.6, 7.6, 3.0), (31.5, 343.0, 6.2, 1.8)):
        p.d["trees"].append([x, y, h, r, k])


def plant(m, low):
    """Machines on the roofs, where the aerial of 2020 shows them; the skylight beside the wings."""
    grey, pale = ("metal", "roof_9da1a3", "#9da1a3"), ("metal", "roof_d9dbd8", "#d9dbd8")
    u = (0.994, -0.11)
    for x, y, a, b, z, high, mat in (
        (-24.0, 372.6, 2.8, 1.5, 16.2, 2.5, pale), (-13.8, 371.2, 2.3, 1.4, 16.2, 2.5, pale),
        (-14.0, 364.4, 2.8, 1.5, 16.2, 2.5, pale), (-36.0, 382.0, 0.6, 2.0, 16.2, 1.5, grey),
        (-33.2, 380.4, 0.6, 1.9, 16.2, 1.5, grey), (-23.0, 367.0, 0.7, 2.8, 16.2, 1.6, grey),
        (-27.4, 368.0, 1.3, 1.1, 16.2, 1.4, grey), (-0.9, 287.0, 1.1, 7.4, 16.6, 2.6, pale),
        (-6.4, 278.0, 1.3, 2.6, 16.6, 2.6, pale), (-13.4, 275.6, 4.2, 1.4, 16.6, 2.4, grey),
        (-14.0, 271.0, 4.2, 1.4, 16.6, 2.4, grey), (-4.4, 269.2, 1.2, 2.4, 16.6, 2.6, pale),
        (-1.8, 273.6, 1.3, 1.5, 16.6, 2.6, pale), (-21.6, 246.6, 1.5, 0.8, 16.6, 1.2, grey),
        (-13.4, 240.0, 1.4, 1.0, 21.0, 1.4, grey), (-43.0, 290.0, 1.0, 2.6, 12.1, 2.0, grey),
        (-38.4, 288.6, 1.2, 1.4, 12.1, 1.8, grey), (-36.0, 254.0, 1.6, 1.8, 11.5, 1.8, grey),
        (-23.2, 353.2, 2.3, 1.5, 19.3, 2.0, pale), (-25.0, 310.6, 2.0, 1.5, 20.4, 3.2, pale),
        (-18.4, 309.6, 2.4, 1.4, 20.4, 3.6, pale), (-9.4, 306.2, 1.5, 1.9, 19.6, 3.2, pale),
        (-4.6, 307.0, 1.4, 2.4, 19.6, 4.1, pale), (-43.6, 324.6, 4.6, 2.4, 20.3, 3.4, pale),
    ):  # fmt: skip
        m.box((x, y), u, (a, b), low + z - 1.4, low + z + high, mat)  # the roof lies lower
        if mat is pale:
            for k in (-0.5, 0.5):
                c = (x + u[0] * a * k, y + u[1] * a * k)
                forms.turned(m, c, [(0.45, low + z + high), (0.45, low + z + high + 0.12),
                                    (0.0, low + z + high + 0.12)], DRESS["dark"], 10)  # fmt: skip
    for k in range(20):  # panes of the long skylight
        a, b = ((-37.0 + 1.02 * (k + v), 306.0 - 0.113 * (k + v)) for v in (0.04, 0.96))
        q = [(*a, low + 12.4), (*b, low + 12.4), (b[0] + 0.18, b[1] + 1.9, low + 14.2),
             (a[0] + 0.18, a[1] + 1.9, low + 14.2)]  # fmt: skip
        m.poly(q, DRESS["glass"])
    for y in (322.0, 331.0, 335.6):  # vents on the red roof
        m.box((-8.6, y), u, (0.6, 0.7), low + 22.4, low + 26.2, grey)


def build(m, p):
    b = next((b for b in p.d["buildings"] if b["id"] == ID), None)
    if not b:
        return
    table, road, low = json.loads(FILE.read_text())[ID], p.shape("road"), b["low"]
    detail = 2 if Polygon(FRONT).distance(LineString(p.own.ROUTE)) < 300 else 1
    shapes = {k: (Polygon(r).buffer(0), low + t) for k, (r, t) in BODIES.items()}
    for name, (ring, top) in BODIES.items():
        known = {k: v for k, v in table.items() if k != "bodies"} | table["bodies"].get(name, {})
        if name in CURVES:
            known["windows"] = one_each(
                ring, name, sides.compass(known["front"]), *known["windows_of_the_curve"]
            )
        row = {"id": b["id"], "low": low, "use": b["use"], "body": [[[*ring, ring[0]], low + top]]}
        near = [v for k, v in shapes.items() if k != name]
        with m.inferred(lambda mat, name=name: name in GUESSED):
            town.block(m, p, row, known, looks.of(row, known), near, road, detail)
        if name == "north":  # plain brick down to the pavement of State Street, no foot of stone
            a, c = ring[-3], ring[-2]
            w = Wall(m, a, c, {"brick": looks.material(*known["walls"]["right"])})
            w.flat(0, w.len, min(p.z(*a), p.z(*c)) - 0.3, low, "brick", 0.02)
        if name == "front":
            mats = looks.of(row, known)["mats"] | {
                "ink": ("concrete", "trim_b9ad98", "#b9ad98"), "cream": CREAM,
                "stair": looks.paint("#b8b0a0"),
                "flat": looks.paint("#cfcdc6"),
                "tiles": ("rooftile", "roof_b0603f", "#b0603f")}  # fmt: skip
            joints(m, low, known, mats | {"joint": looks.paint(known["joints"]["color"])})
            dress(m, p, low, mats)
    with m.inferred():
        tiger(m, TIGER, p.z(*TIGER))
        northcurve(m, low)
        greathall(m, p, low)
        statestreet(m, p, low)
        before_walls(m, p, low)
        forecourt(m, p)
        plant(m, low)
        junipers(m, p)
    south_wing(m, p, low, BODIES["south"][1])
    gym_wall(m, low)
    yellow_wall(m, low)
    yard(m, p)
