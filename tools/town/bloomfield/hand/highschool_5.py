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
UNVERIFIED:
every colour of the south addition, the gymnasium and the low halls, and their windows; that the
south
curve is like the north one; the backs."""

import json
import math
from pathlib import Path

import build as town
import forms
import letters
import looks
import sides
from facade import Wall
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
    "south": (3, 11, range(8)),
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

SEEN = ("front", "north")  # what a photograph shows; the others' colours and windows are guesses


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
