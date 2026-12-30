"""Bloomfield High School (looks/-1_1.json): the house of granite of 1911 on Broad Street with its
nine
bays between ten engaged Ionic columns, the wings round its court behind it, the low halls to State
Street, the gymnasium, and the two additions of 2002-2007 whose long walls are curved, one at each
end.

The front of 1911: National Register nomination of Bloomfield Green, photograph of 1977 (three
arched
doors at the head of a wide stair, blank ends, a modillion cornice, the name over the columns). The
north wall: a photograph from Belleville Avenue, 2018 (three rows of windows and a low one, courses
under each, a foot of rough stone). The State Street side: photographs of August 2018
(the corner pavilions as high as the wing, blank brick under the windows of the north addition, a
low strip south of the pavilion). Outlines and heights: the 2023 scan and the 2020 aerial.
The walls on Park Avenue, the red container and the gate: seen in the street, December 2026.
The doors, the arched window and what stands before the walls on State Street: a note from the
street, December 2026. The south addition on Broad Street: seen in the street, December 2026:
limestone in courses, a tall wall of glass at its north corner, the entrance between square piers
under the red name, a second strip of glass, and a blind end.
UNVERIFIED: its places along the curve (within 3 m); the other sides of the gymnasium and the halls;
the backs."""

import json
import math
from pathlib import Path

import build as town
import forms
import letters
import looks
import sides
from facade import Wall
from letters import word, write
from shapely.geometry import LineString, Polygon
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
CURVES = {
    "north": (1, 9, (0, 1, 2)),
}  # its pieces, and which have a low row


# name -> (outline, height)
BODIES = {
    "front": (FRONT, 19.7),
    "wings": ([(-49.7, 309.6), (-16.04, 304.79), COURT[1], COURT[0], COURT[3], COURT[2],
    (-10.12, 356.45), (-44.2, 360.4)], 19.4),
    "court": (COURT, 16.4),
    "north": (NORTH, 19.6),
    "south": (SOUTH, 19.4),
    "gym": ([(-24.46, 231.27), (17.92, 226.42), (22.0, 262.6), (-20.6, 267.5)], 20.6),
    "gymwest": ([(-20.6, 267.5), (1.3, 265.0), (3.0, 280.9), (-18.4, 283.9)], 17.0),
    "halls": ([(-52.36, 243.3), (-52.75, 237.03), (-24.79, 234.1), (-18.43,
    283.93), (3.0, 281.0),
               (5.0, 296.7), (-2.17, 296.36), (-1.43, 303.17), (-16.04, 304.79),
               (-46.04, 308.76), (-46.55, 303.56), (-46.9, 285.6), (-46.8, 279.62),
               (-56.4, 280.5), (-57.3, 273.0), (-49.5, 272.2)], 11.7),
    # the low strip along State Street, north and south of a small court
    "hallswest": ([(-46.55, 303.56), (-58.82, 304.74), (-60.53, 286.9), (-46.9, 285.6)], 7.5),
    "hallssouth": ([(-65.89, 244.01), (-52.36, 243.3), (-49.5, 272.2), (-57.3, 273.0),
               (-56.4, 280.5), (-62.04, 281.01)], 7.5),
    "cornernorth": ([(-47.63, 353.59), (-44.95, 353.3), (-44.25, 359.85), (-46.81, 360.13)], 19.4),
    "corner": ([(-55.42, 309.69), (-49.6, 309.1), (-48.7, 318.6), (-54.46, 319.2)], 19.4),
}  # fmt: skip

SEEN = ("front", "north", "south")  # seen; the others' colours and windows are guesses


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
    # the hip roof of red tiles that looks over the parapet
    o = [(-14.2, 317.3), (3.4, 315.4), (6.6, 343.6), (-11.0, 345.5)]
    u = ((o[2][0] - o[1][0]) / 28.4, (o[2][1] - o[1][1]) / 28.4)
    c0, c1 = (((o[i][0] + o[j][0]) / 2, (o[i][1] + o[j][1]) / 2) for i, j in ((0, 1), (2, 3)))
    z0, z1 = low + 17.0, low + 23.2
    e, g = (
        (c0[0] + u[0] * 8.5, c0[1] + u[1] * 8.5, z1),
        (c1[0] - u[0] * 8.5, c1[1] - u[1] * 8.5, z1),
    )
    q = [(*k, z0) for k in o]
    for face in ([q[0], q[1], e], [q[1], q[2], g, e], [q[2], q[3], g], [q[3], q[0], e, g]):
        m.poly(face, mats["tiles"])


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
    for w, text, small, way in ((walls[4], "BLOOMFIELD", "HOME OF THE", 1),
                                (walls[5], "HIGH SCHOOL", "BENGALS", -1)):  # fmt: skip
        g = ground[4]
        wide = word(text, 0.68, face="DejaVu Serif")[1] * 0.98
        s = w.len - 0.25 - wide / 2 if way > 0 else 0.25 + wide / 2
        write(w, text, 0.68, s, g + 6.75, "ink", 0.12, 0.98, face="DejaVu Serif")
        wide = word(small, 0.34, face="DejaVu Serif")[1]
        s = w.len - 0.12 - wide / 2 if way > 0 else 0.12 + wide / 2
        write(w, small, 0.34, s, g + 5.85, "ink", 0.12, face="DejaVu Serif")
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


def state_street(m, p, low):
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
    q, u = along(a, c, n * 0.2, -1.0)
    g = p.z(*q)
    if low > g + 0.1:
        m.box(q, u, (1.7, 0.98), g - 0.2, low + 0.02, stone)
        k = max(1, round((low - g) / 0.17))
        for i in range(k):  # steps down to the south
            spot, _ = along(a, c, n * 0.2 + 1.7 + 0.15 + 0.3 * i, -1.0)
            m.box(spot, u, (0.15, 0.98), g - 0.2, low - (low - g) * (i + 1) / (k + 1), stone)
    ends = [along(a, c, n * 0.2 + s, -1.93)[0] for s in (-1.66, 1.66)]
    pipes(*ends, low, low + 1.0)
    for share in (0.5, 0.63):
        q, u = along(a, c, n * share, -2.6)
        g = p.z(*q)
        m.box(q, u, (0.95, 0.75), g + 0.1, g + 1.35, green, bottom=True)
        m.box(q, u, (0.98, 0.78), g + 1.35, g + 1.45, lid)
        for s in (-0.7, 0.7):
            wheel, _ = along(a, c, n * share + s, -2.6)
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


def plaza():
    """The paved strip before the golden hall and the low part beside it."""
    return Polygon([(-65.6, 243.6), (-65.6, 234.4), (-41.0, 229.6), (-41.0, 235.4), (-52.6, 236.8),
                    (-52.3, 243.0)])  # fmt: skip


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
        with m.inferred(lambda mat, name=name: name not in SEEN):
            town.block(m, p, row, known, looks.of(row, known), near, road, detail)
        if name == "north":  # plain brick down to the pavement of State Street, no foot of stone
            a, c = ring[-3], ring[-2]
            w = Wall(m, a, c, {"brick": looks.material(*known["walls"]["right"])})
            w.flat(0, w.len, min(p.z(*a), p.z(*c)) - 0.3, low, "brick", 0.02)
        if name == "front":
            mats = looks.of(row, known)["mats"] | {
                "ink": ("concrete", "trim_6f6a60", "#6f6a60"), "stair": looks.paint("#a8a296"),
                "tiles": ("rooftile", "roof_9a5b48", "#9a5b48")}  # fmt: skip
            joints(m, low, known, mats | {"joint": looks.paint(known["joints"]["color"])})
            dress(m, p, low, mats)
    south_wing(m, p, low, BODIES["south"][1])
    gym_wall(m, low)
    yellow_wall(m, low)
    yard(m, p)
    with m.inferred():
        state_street(m, p, low)
