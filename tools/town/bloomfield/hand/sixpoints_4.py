"""Flat-roofed buildings by the Six Points that the plan holds as houses with sloping roofs, or with
strips of a neighbour's wall on them, or as one body where the aerial and a photograph show two.
Each is drawn by the kit (build.block) from its look in looks/-1_-2.json; here are only its bodies,
[(outline, height over its foot)], and the ornament on some fronts (DRESS) that a look has no word
for. A second look is for a part that fronts another street."""

import json
import math
from pathlib import Path

import build as kit
import letters
import looks
from facade import Wall
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient as shapely_orient
from shapely.ops import unary_union

IDS = {"786595792", "1238417685", "1238417686", "1238417688", "1238417690",  # noqa: E501
       "1238417691", "1238417694", "1238417695", "1238417696", "1238417723", "786595793", "1238417692",  # noqa: E501
       "1238417693", "1206976363"}  # fmt: skip
TABLE = Path(__file__).parents[1] / "looks" / "-1_-2.json"
CORNER, ALONG, IN = (
    (-53.92, -266.81),
    (-0.462, 0.887),
    (0.887, 0.462),
)  # of 1238417688, on the avenue


def cut(b, x0, x1, y0, y1):
    """The part of a building's outline between these places in its own frame."""
    (x, y), (u, v) = b["at"], b["turn"]
    box = [
        (x + u * s - v * t, y + v * s + u * t) for s, t in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    ]
    return outline(b).intersection(Polygon(box))


def largest(shape):
    return max(getattr(shape, "geoms", [shape]), key=lambda g: g.area)


def outline(b):
    return Polygon(b["body"][0][0]).buffer(0)


def spot(along, deep):
    return tuple(CORNER[k] + ALONG[k] * along + IN[k] * deep for k in (0, 1))


# the ornament of the fronts: what the survey of the town or a walk in the street tells of them; the
# sizes and places are UNVERIFIED
TERRA = ("rooftile", "roof_a4573c", "#a4573c")
MATS = {
    "wall": looks.material("limestone", "#d3cdbd"),
    "stone": looks.paint("#d3cdbd"),
    "shade": looks.paint("#a8a292"),
    "buff": looks.material("brick", "#c9b48c"),
    "tile": ("rooftile", "roof_3f5f9e", "#3f5f9e"),  # blue on the photographs of 2018
    "cream": looks.material("stucco", "#d8d2be"),
    "black": looks.paint("#2e2f31"),
    "blade": looks.paint("#2c3f7d", "metal"),
    "dark": looks.paint("#93704f"),
    "white": looks.material("brick", "#e6e3da"),
    "line": looks.paint("#cfccc2"),
    "pale": looks.paint("#efede6"),
    "tan": looks.paint("#b79b72"),
    "red": looks.material("brick", "#b9685c"),
    "terra": looks.paint("#a5583f"),
    "iron": looks.paint("#26282a", "metal"),
    "ink": looks.paint("#5a5348"),
    # fmt: skip
    "cloth": looks.paint("#e9e7e0", "plaster"),
    "glass": ("glass", "window", "#2b3640"),
}
WAY = {"avenue": (-0.887, -0.462), "ne": (0.885, 0.466), "e": (0.997, -0.07), "s": (-0.316, -0.949)}


def face(m, shape, way, mats):
    """The outermost long wall of an outline that looks to `way`."""
    ring, (x, y) = list(shapely_orient(shape).exterior.coords), WAY[way]
    found = []
    for a, b in zip(ring, ring[1:], strict=False):
        d = math.dist(a, b)
        if d > 4 and ((b[1] - a[1]) * x - (b[0] - a[0]) * y) / d > 0.95:
            found.append((a[0] * x + a[1] * y, a, b))
    return Wall(m, *max(found)[1:], mats)


def disc(w, s, z, rx, rz, out, mat, n=10, turn=0.0, back=0.0):
    """A flat round (or with n=4 a lozenge) on the wall."""
    p = [
        (s + rx * math.cos(turn + math.tau * k / n), z + rz * math.sin(turn + math.tau * k / n))
        for k in range(n)
    ]
    w.m.poly([w.at(*q, out) for q in p], w.mats[mat])
    if out - back > 0.03:
        for q, r in zip(p, [*p[1:], p[0]], strict=True):
            w.m.poly([w.at(*r, out), w.at(*q, out), w.at(*q, back), w.at(*r, back)], w.mats[mat])


def cartouche(w, s, z, size=1.0):
    disc(w, s, z, 0.42 * size, 0.5 * size, 0.1, "stone", 10)
    disc(w, s, z, 0.27 * size, 0.35 * size, 0.15, "shade", 10, back=0.12)
    disc(w, s, z, 0.2 * size, 0.27 * size, 0.18, "stone", 10, back=0.14)
    for d in (-0.5, 0.5):
        disc(w, s + d * size, z - 0.28 * size, 0.2 * size, 0.16 * size, 0.08, "stone", 8)


def urn(w, s, z):
    for wide, z0, z1 in (
        (0.2, 0, 0.14),
        (0.09, 0.14, 0.26),
        (0.24, 0.26, 0.6),
        (0.17, 0.6, 0.72),
        (0.07, 0.72, 0.86),
    ):
        w.slab(s - wide, s + wide, z + z0, z + z1, wide - 0.12, "stone", back=-0.12 - wide)


def stepped(w, top, steps, mat):
    """A parapet in steps over the wall: (from, to, height), a stone on each."""
    for a, b, h in steps:
        w.slab(a, b, top - 0.06, top + h, 0.0, mat, back=-0.3, under=False)
        w.m.poly(
            [
                w.at(b, top - 0.06, -0.3),
                w.at(a, top - 0.06, -0.3),
                w.at(a, top + h, -0.3),
                w.at(b, top + h, -0.3),
            ],
            w.mats[mat],
        )
        w.slab(a - 0.05, b + 0.05, top + h, top + h + 0.13, 0.08, "stone", back=-0.36)
        w.m.poly(
            [
                w.at(b, top + h, -0.36),
                w.at(a, top + h, -0.36),
                w.at(a, top + h + 0.13, -0.36),
                w.at(b, top + h + 0.13, -0.36),
            ],
            w.mats["stone"],
        )


def pent(w, a, b, z0, z1, deep):
    """A short roof of clay tiles on brackets."""
    put, at = w.m.poly, w.at
    put([at(a, z0, deep), at(b, z0, deep), at(b, z1, 0), at(a, z1, 0)], w.mats["tile"])
    put([at(a, z0, 0), at(a, z0, deep), at(a, z1, 0)], w.mats["tile"])
    put([at(b, z0, deep), at(b, z0, 0), at(b, z1, 0)], w.mats["tile"])
    w.slab(a, b, z0 - 0.09, z0, deep + 0.02, "stone")
    n = 4
    for k in range(n):
        s = a + 0.18 + (b - a - 0.36) * k / (n - 1)
        w.slab(s - 0.07, s + 0.07, z0 - 0.27, z0 - 0.09, deep * 0.8, "stone")
        w.slab(s - 0.07, s + 0.07, z0 - 0.5, z0 - 0.27, deep * 0.4, "stone")


def column(w, s, z0, z1, wide, order):
    """A fluted pilaster with its foot and its capital, 'ionic' or 'corinthian'."""
    h, cap = wide / 2, 0.3 if order == "ionic" else 0.55
    w.slab(s - h - 0.08, s + h + 0.08, z0, z0 + 0.22, 0.26, "stone")
    w.slab(s - h, s + h, z0 + 0.22, z1 - cap, 0.18, "stone")
    for k in range(4):
        q = s - h + wide * (k + 0.5) / 4
        w.flat(q - wide * 0.05, q + wide * 0.05, z0 + 0.36, z1 - cap - 0.12, "shade", 0.186)
    if order == "ionic":
        w.slab(s - h, s + h, z1 - cap, z1 - 0.1, 0.2, "stone")
        for d in (-h, h):
            disc(w, s + d, z1 - 0.21, 0.15, 0.15, 0.25, "stone", 8)
            disc(w, s + d, z1 - 0.21, 0.06, 0.06, 0.262, "shade", 6)
    else:
        for k in range(2):  # two rows of leaves, each wider than the one under it
            z, g = z1 - cap + 0.22 * k, h + 0.03 + 0.05 * k
            w.slab(s - g, s + g, z, z + 0.2, 0.22 + 0.04 * k, "stone")
            for i in range(1, 4):
                q = s - g + 2 * g * i / 4
                w.flat(q - 0.02, q + 0.02, z, z + 0.15, "shade", 0.226 + 0.04 * k)
    w.slab(s - h - 0.12, s + h + 0.12, z1 - 0.1, z1, 0.3, "stone")


def pediment(w, s, half, z, rise, out=0.2):
    put, at = w.m.poly, w.at
    w.slab(s - half, s + half, z, z + 0.12, out, "stone")
    a, b, c = (s - half, z + 0.12), (s + half, z + 0.12), (s, z + 0.12 + rise)
    put([at(*a, out - 0.05), at(*b, out - 0.05), at(*c, out - 0.05)], w.mats["stone"])
    for p, q in ((c, a), (b, c)):
        put([at(*p, 0), at(*q, 0), at(*q, out), at(*p, out)], w.mats["stone"])
        put(
            [at(*p, out), at(*q, out), at(q[0], q[1] - 0.1, out), at(p[0], p[1] - 0.1, out)][::-1],
            w.mats["stone"],
        )


def segment(w, a, b, foot, top, out=0.03):
    """The wall over a flat arch from a to b, in front of a square shop window, and its ring."""
    c, r, rise = (a + b) / 2, (b - a) / 2, top - foot
    big = (r * r + rise * rise) / (2 * rise)
    line = [(a + (b - a) * k / 10) for k in range(11)]
    head = [top - big + math.sqrt(max(big * big - (s - c) ** 2, 0)) for s in line]
    for (s, z), (t, y) in zip(
        zip(line, head, strict=True), zip(line[1:], head[1:], strict=True), strict=False
    ):
        w.m.poly(
            [w.at(s, z, out), w.at(t, y, out), w.at(t, top + 0.02, out), w.at(s, top + 0.02, out)],
            w.mats["wall"],
        )
        w.m.poly(
            [w.at(s, z, -0.1), w.at(t, y, -0.1), w.at(t, y, out), w.at(s, z, out)], w.mats["wall"]
        )
        w.m.poly(
            [
                w.at(s, z, out + 0.01),
                w.at(t, y, out + 0.01),
                w.at(t, y + 0.13, out + 0.01),
                w.at(s, z + 0.13, out + 0.01),
            ],
            w.mats["shade"],
        )


def blocks(w, s, way, z0, z1, mat, high=0.36, long=0.62, short=0.38):
    """Stones up a corner or beside a window, long and short by turns, from s to the side `way`."""
    n = max(2, round((z1 - z0) / high))
    for k in range(n):
        a, b = sorted((s, s + way * (short if k % 2 else long)))
        z = z0 + (z1 - z0) * k / n
        w.slab(a, b, z + 0.012, z + (z1 - z0) / n - 0.012, 0.045, mat)


def pent_front(w, z):  # 786595793, after photographs of July 2018
    n = w.len
    bays = [n * k for k in (0.19, 0.5, 0.81)]
    for s in (bays[0], bays[2]):
        pent(w, s - 1.65, s + 1.65, z + 6.5, z + 7.1, 0.75)
        cartouche(w, s, z + 8.0, 0.5)
        cartouche(w, s, z + 3.75, 0.7)
    pent(w, bays[1] - 1.5, bays[1] + 1.5, z + 8.1, z + 8.7, 0.6)
    cartouche(w, bays[1], z + 9.35, 0.7)
    for k in (0.012, 0.345, 0.655, 0.988):  # brick piers with stone feet and heads
        s = min(max(n * k, 0.24), n - 0.24)
        w.slab(s - 0.24, s + 0.24, z + 3.95, z + 7.95, 0.12, "buff")
        w.slab(s - 0.3, s + 0.3, z + 3.8, z + 4.1, 0.17, "stone")
        disc(w, s, z + 5.4, 0.16, 0.34, 0.17, "stone", 8, back=0.1)
    for a, b in ((0, bays[0] - 0.9), (bays[0] + 0.9, bays[2] - 0.9), (bays[2] + 0.9, n)):
        w.slab(a, b, z + 3.7, z + 3.86, 0.1, "stone")
    for k, up in ((0.03, 8.2), (0.335, 8.95), (0.665, 8.95), (0.97, 8.2)):
        urn(w, n * k, z + up)
    # the upright sign on its steel frame, without its words
    s = n * 0.4
    for up in (4.9, 7.2, 9.5, 11.2):
        w.slab(s - 0.04, s + 0.04, z + up, z + up + 0.08, 1.5, "iron")
    w.slab(s - 0.13, s + 0.13, z + 4.7, z + 10.7, 1.75, "blade", back=0.75)
    w.slab(s - 0.16, s + 0.16, z + 10.8, z + 11.5, 2.2, "blade", back=0.45)


def black_front(w, z):  # 1238417685: a stepped parapet under pieces of black cornice, July 2018
    n, top = w.len, z + 5.0
    half = [(0, 0.07, 0.3), (0.07, 0.12, 0.8), (0.12, 0.26, 1.7), (0.26, 0.32, 1.1)]
    steps = [*half, (0.32, 0.68, 0.65), *((1 - b, 1 - a, h) for a, b, h in half[::-1])]
    for a, b, h in steps:
        a, b, up = n * a, n * b, top + h
        w.slab(a, b, top - 0.05, up, 0.0, "cream", back=-0.3, under=False)
        w.m.poly([w.at(b, top, -0.3), w.at(a, top, -0.3), w.at(a, up, -0.3), w.at(b, up, -0.3)],
                 w.mats["cream"])  # fmt: skip
        e = 0.12
        w.slab(a - e, b + e, up - 0.42, up - 0.22, 0.22, "black")
        w.slab(a - e, b + e, up - 0.22, up - 0.06, 0.4, "black")
        w.slab(a - e, b + e, up - 0.06, up + 0.1, 0.6, "black", back=-0.36)


def stone_front(w, z):  # 786595792: fluted Corinthian pilasters over segmental shop openings
    for a, b in ((0.15, 5.0), (5.0, 9.6), (11.3, 15.9), (15.9, 20.75)):
        segment(w, a + 0.45, b - 0.45, z + 2.85, z + 3.45)
        cartouche(w, (a + b) / 2, z + 7.62, 0.55)
    for s in (0.35, 5.0, 9.6, 11.3, 15.9, 20.55):
        column(w, s, z + 4.6, z + 8.1, 0.5, "corinthian")
    w.slab(0, w.len, z + 8.1, z + 8.26, 0.3, "stone")


def diaper_front(w, z):  # 1238417723
    n = w.len
    for k in (0.035, 0.26, 0.74, 0.965):
        column(w, n * k, z + 4.3, z + 10.45, 0.46, "ionic")
    w.slab(0, n, z + 10.45, z + 10.6, 0.3, "stone")
    w.slab(0, n, z + 10.6, z + 11.15, 0.06, "stone")
    for k in range(9):  # the panels under the cornice
        s = n * (k + 0.5) / 9
        w.flat(s - 0.45, s + 0.45, z + 10.71, z + 11.02, "shade", 0.07)
        w.flat(s - 0.4, s + 0.4, z + 10.76, z + 10.97, "stone", 0.075)
    for k in (0.15, 0.37, 0.63, 0.85):
        pediment(w, n * k, 0.78, z + 6.95, 0.34)
        for d in (-0.62, 0.62):
            w.slab(n * k + d - 0.07, n * k + d + 0.07, z + 6.65, z + 6.95, 0.14, "stone")
        for i in range(5):  # lozenges of darker brick
            for j in range(2):
                s = n * k + (i - 2) * 0.36
                disc(w, s, z + 7.72 + j * 0.44, 0.17, 0.2, 0.012, "dark", 4)
                disc(w, s, z + 7.72 + j * 0.44, 0.09, 0.11, 0.018, "buff", 4)
    for i in range(4):  # and a strip of them up the middle
        for j in range(12):
            s = n / 2 + (i - 1.5) * 0.3
            disc(w, s, z + 4.85 + j * 0.44, 0.14, 0.2, 0.012, "dark", 4)
            disc(w, s, z + 4.85 + j * 0.44, 0.07, 0.11, 0.018, "buff", 4)
    s = n * 0.88  # over the door to the flats
    pediment(w, s, 0.95, z + 2.85, 0.42, 0.35)
    for d in (-0.75, 0.75):
        w.slab(s + d - 0.09, s + d + 0.09, z + 2.4, z + 2.85, 0.26, "stone")


def stepped_front(w, z):  # 1238417695
    n = w.len
    spots = [
        (n * 0.13, 0.45, z + 5.25, z + 8.25),
        (n * 0.5, 1.5, z + 5.25, z + 9.1),
        (n * 0.87, 0.45, z + 5.25, z + 8.25),
    ]
    for k in range(10):  # the bands of the brick, between the windows
        h, s = z + 4.95 + k * 0.54, 0.0
        for c, r, z0, z1 in [*spots, (n, 0, 0, 1e9)]:
            if z0 - 0.2 < h < z1 + 0.3:
                e = c - (r + 0.17 if r else 0)
                w.flat(s, e, h, h + 0.1, "line", 0.025) if e > s else None
                s = c + r + 0.17
    for c, r, _, z1 in spots:  # keystones
        w.slab(c - 0.13 - r * 0.05, c + 0.13 + r * 0.05, z1 - 0.06, z1 + 0.38, 0.12, "pale")
    w.slab(0, n, z + 4.4, z + 4.6, 0.1, "pale")
    stepped(
        w,
        z + 10.3,
        [
            (0, n * 0.15, 0.1),
            (n * 0.15, n * 0.32, 0.65),
            (n * 0.32, n * 0.68, 1.3),
            (n * 0.68, n * 0.85, 0.65),
            (n * 0.85, n, 0.1),
        ],
        "white",
    )


def block_front(w, z):  # 1238417690: tan blocks at the corners and round the windows
    n = w.len
    blocks(w, 0.02, 1, z + 3.9, z + 9.0, "tan")
    blocks(w, n - 0.02, -1, z + 3.9, z + 9.0, "tan")
    levels = (3.8, 3.8 + (9.4 - 3.8) / 2)
    for f in levels:
        for k in range(3):
            c, z0, z1 = n * (k + 0.5) / 3, z + f + 0.8, z + f + 2.3
            for way in (-1, 1):
                blocks(w, c + way * 0.48, way, z0, z1, "tan", 0.3, 0.34, 0.2)


def balcony_front(w, z):  # 1238417692
    n = w.len
    for s, way in ((0.0, 1), (n, -1)):
        blocks(w, s, way, z + 0.2, z + 8.05, "pale", 0.42, 0.62, 0.4)
    a, b, o = 0.7, n - 0.7, -1.32
    put, at = w.m.poly, w.at
    put(
        [at(a, z + 4.42, 0), at(b, z + 4.42, 0), at(b, z + 4.42, o), at(a, z + 4.42, o)],
        w.mats["shade"],
    )
    w.slab(a, b, z + 7.15, z + 8.2, 0.0, "red", back=o, ends=False)
    w.slab(-0.03, n + 0.03, z + 8.15, z + 8.3, 0.06, "pale", back=-0.34)
    w.slab(a, b, z + 4.28, z + 4.46, 0.06, "pale")
    for h in (4.55, 5.42):
        w.slab(a, b, z + h, z + h + 0.05, -0.05, "iron", back=-0.1)
    k = round((b - a) / 0.16)
    for i in range(1, k):
        s = a + (b - a) * i / k
        w.flat(s - 0.012, s + 0.012, z + 4.6, z + 5.42, "iron", -0.07)
    for s0, s1 in (
        (0.5, n / 2 - 0.55),
        (n / 2 + 0.55, n - 0.5),
    ):  # white curtains in the shop glass
        w.flat(s0, s1, z + 0.2, z + 2.9, "cloth", -0.112)
        for i in range(1, 12):
            s = s0 + (s1 - s0) * i / 12
            w.flat(s - 0.015, s + 0.015, z + 0.2, z + 2.9, "line", -0.108)


def disc_front(w, z):  # 1238417693: discs of terracotta in the cornice
    n = w.len
    for i in range(9):
        s = n * (i + 0.5) / 9
        disc(w, s, z + 10.05, 0.22, 0.22, 0.21, "terra", 12, back=0.1)
        disc(w, s, z + 10.05, 0.1, 0.1, 0.24, "tan", 8, back=0.2)


def dated_front(w, z):  # 1206976363: the stone with the year, the scallops of the awning
    n = w.len
    s = n * 0.4  # over the bay window
    w.slab(s - 0.62, s + 0.62, z + 8.5, z + 9.02, 0.05, "stone")
    letters.write(w, "1889", 0.3, s, z + 8.61, "ink", 0.06)
    a, b = 0.13, n * 0.8 - 0.13
    k = round((b - a) / 0.32)
    for i in range(k):
        s, r = a + (b - a) * (i + 0.5) / k, (b - a) / k / 2
        half = [
            (s + r * math.cos(t), z + 1.92 - r * math.sin(t))
            for t in (math.pi * j / 6 for j in range(7))
        ]
        w.m.poly([w.at(*q, 1.0) for q in half[::-1]], w.mats["cloth"])
        w.m.poly([w.at(*q, 0.995) for q in half], w.mats["cloth"])


def attic_front(w, z):  # 1238417696: the one small window in its stepped gable
    s = w.len / 2
    w.flat(s - 0.5, s + 0.5, z + 8.15, z + 9.45, "stone", 0.05)
    w.flat(s - 0.4, s + 0.4, z + 8.25, z + 9.35, "glass", 0.07)
    w.flat(s - 0.4, s + 0.4, z + 8.77, z + 8.83, "stone", 0.09)


DRESS = {"1238417685": ("ne", black_front), "1238417696": ("avenue", attic_front), "786595793": ("ne", pent_front), "786595792": ("ne", stone_front), "1238417723": ("s",  # noqa: E501
diaper_front),
         "1238417695": ("e", stepped_front), "1238417690": ("e", block_front),
         "1238417692": ("e", balcony_front), "1238417693": ("e", disc_front),
         "1206976363": ("e", dated_front)}  # fmt: skip


def bodies(b):
    """{key of the look: [(outline, height)]}"""
    k, whole = b["id"], outline(b)
    if k == "786595792":
        front = cut(b, 31, 70, -5, 40)
        return {k: [(front, 9.6)], k + "/rear": [(largest(whole - front), 5.9)]}
    if k == "1238417690":
        house, alley = cut(b, 10.5, 40, 2.4, 20), largest(cut(b, 21, 40, -5, 2.4))
        rest = largest(whole - house - alley)
        return {k: [(house, 9.9)], k + "/alley": [(alley, 3.8)], k + "/rear": [(rest, 4.1)]}
    if k == "1238417696":
        front = Polygon([(-70, -243), (-58, -262), (-44, -252), (-56, -233)]).intersection(whole)
        return {k: [(front, 8.2)], k + "/rear": [(largest(whole - front), 4.15)]}
    if k == "1238417695":
        return {k: [(whole, 3.9), (cut(b, 15.5, 60, -5, 20), 10.3)]}
    if k == "1238417723":
        up = unary_union([Polygon(r).buffer(0.05, join_style="mitre") for r, _ in b["body"][1:]])
        return {k: [(whole, 4.9), (up.buffer(-0.05, join_style="mitre").intersection(whole), 11.9)]}
    if k == "1238417688":
        house = Polygon([spot(0, 0), spot(6.3, 0), spot(6.3, 11.5), spot(0, 11.5)]).intersection(
            whole
        )
        return {k: [(whole, 3.76), (house, 4.8)]}
    if k == "1238417686":
        west = Polygon([(-70, -300), (-36, -300), (-36, -250), (-70, -250)])
        front = (
            Polygon([(-51.5, -272.4), (-42.7, -288.9), (-38.7, -286.8), (-47.5, -270.3)]) & whole
        )
        low = largest((whole & west) - front)  # the low white roof on the aerial
        return {k: [(front, 9.5)], k + "/low": [(low, 5.2)], k + "/broad": [(whole - west, 9.6)]}
    if k == "786595793":  # the front part, to the wall across the roof on the aerial
        a, (x, y) = (-70.0, -293.1), (-14.6 * 0.885, -14.6 * 0.466)
        box = Polygon([(4, -3), (-6, 16), (-6 + x, 16 + y), (4 + x, -3 + y)])
        box = Polygon([(a[0] + p, a[1] + q) for p, q in box.exterior.coords])
        front = largest(whole & box)
        return {k: [(front, 8.0)], k + "/rear": [(largest(whole - front), 7.0)]}
    if k == "1238417692":  # the second floor stands back between its ends: the balcony
        w = face(None, whole, "e", {})
        hole = Polygon(
            [
                w.at(s, 0, o)[:2]
                for s, o in ((0.7, -1.3), (w.len - 0.7, -1.3), (w.len - 0.7, 1), (0.7, 1))
            ]
        )
        return {k: [(whole, 4.4), (largest(whole - hole), 8.2)]}
    if k in ("1238417693", "1206976363"):
        return {k: [(Polygon(r), t - b["low"]) for r, t in b["body"]]}
    if k == "1238417685":
        return {k: [(whole, 5.0)]}
    return {k: [(whole, b["body"][0][1] - b["low"])]}


def rows(p):
    out = []
    for b in p.d["buildings"]:
        if b["id"] in IDS:
            for key, parts in bodies(b).items():
                body = [
                    [[tuple(q) for q in s.simplify(0.02).exterior.coords[:-1]], b["low"] + h]
                    for s, h in parts
                ]
                out.append(
                    (key, {"id": key, "low": b["low"], "use": b.get("use", "yes"), "body": body})
                )
    return out


def ridge(m, low):
    """The brown roof of the house over the shops of 1238417688, its slope to the avenue."""
    z0, z1, o = low + 4.8, low + 7.75, 0.35
    a, b, c, d = spot(-o, -o), spot(6.3 + o, -o), spot(6.3 + o, 11.5 + o), spot(-o, 11.5 + o)
    r0, r1 = spot(-o, 5.75), spot(6.3 + o, 5.75)
    brown, wall = ("shingle", "roof_7a5a48", "#7a5a48"), looks.material("siding", "#e6dfc9")
    for face, mat in (((b, a, r0, r1), brown), ((d, c, r1, r0), brown)):
        m.poly([(*q, z0 if q not in (r0, r1) else z1) for q in face], mat)
        m.poly([(*q, (z0 if q not in (r0, r1) else z1) - 0.05) for q in face[::-1]], mat)
    for t in (0, 6.3):  # the gables, seen from both sides over the low roofs
        gable = [(*spot(t, 0), z0 - 0.05), (*spot(t, 11.5), z0 - 0.05), (*spot(t, 5.75), z1 - 0.12)]
        m.poly(gable, wall)
        m.poly(gable[::-1], wall)
    e0, e1 = spot(-o, -o), spot(6.3 + o, -o)
    m.poly(
        [(*e1, z0 - 0.2), (*e0, z0 - 0.2), (*e0, z0 + 0.02), (*e1, z0 + 0.02)],
        looks.paint("#e8e5da"),
    )


def grey_roof(m, low):
    """The sloping grey roof behind the stepped gable of 1238417696 (photographs of 2018)."""
    a, b = (-65.85, -245.73), (-61.7, -253.25)  # the front's ends
    back = lambda q, t: (q[0] + IN[0] * t, q[1] + IN[1] * t)  # noqa: E731
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    z0, z1, grey = low + 8.15, low + 9.9, ("shingle", "roof_8f9594", "#8f9594")
    out = lambda q, k: (q[0] + (q[0] - mid[0]) * k, q[1] + (q[1] - mid[1]) * k)  # noqa: E731
    for q in (a, b):
        face = [(*back(out(q, 0.06), t), z0) for t in (0.3, 13.9)]
        face += [(*back(mid, t), z1) for t in (13.9, 0.3)]
        m.poly(face, grey)
        m.poly(face[::-1], grey)
    end = [(*back(a, 13.8), z0), (*back(b, 13.8), z0), (*back(mid, 13.8), z1)]
    m.poly(end, looks.material("siding", "#d9dad2"))
    m.poly(end[::-1], looks.material("siding", "#d9dad2"))


def build(m, p):
    table, road, route = json.loads(TABLE.read_text()), p.shape("road"), LineString(p.own.ROUTE)
    mine = rows(p)
    near = [
        (None, outline(b), b["body"][0][1] or b["low"] + 7)
        for b in p.d["buildings"]
        if b["id"] not in IDS
    ]
    near += [(key, Polygon(r), t) for key, b in mine for r, t in b["body"]]
    for key, b in mine:
        known = table.get(key) or MORE[key]
        first = Polygon(b["body"][0][0])
        by = [(s, t) for k, s, t in near if k != key and s.distance(first) < 2]
        far = first.distance(route)
        done = kit.block(m, p, b, known, looks.of(b, known), by, road, 2 if far < p.own.NEAR else 1)
        kit.units(m, first, kit.first_roof(b, known), key, [s for s, _ in done[1:]])
        if key in DRESS:
            way, dress = DRESS[key]
            with m.inferred():
                dress(
                    face(
                        m,
                        Polygon(b["body"][-1 if key in ("1238417695", "1238417690") else 0][0]),
                        way,
                        MATS,
                    ),
                    b["low"],
                )
        if key == "1238417696":
            with m.inferred():
                grey_roof(m, b["low"])
        if key == "1238417688":
            with m.inferred():
                ridge(m, b["low"])


# looks of the second parts
MORE = {
    "786595793/rear": {
        "front": 62,
        "unverified": ["roof", "windows"],
        "src": ["NJDEP survey"],
        "wall": ["brick", "#94614c"],
        "roof": "#bbb4b7",
        "trim": "#b9b4a8",
        "floors": 2,
        "parapet": 0.35,
        "cornices": [{"kind": "none"}],
        "windows": {"front": [], "left": [], "right": [], "back": 2},
    },
    "1238417686/low": {
        "unverified": True,
        "wall": ["brick", "#7f7364"],
        "roof": "#c9c8c4",
        "floors": 1,
        "parapet": 0.4,
        "cornices": [{"kind": "none"}],
        "windows": {"front": [], "left": [], "right": [], "back": []},
    },
    "786595792/rear": {
        "unverified": True,
        "wall": ["brick", "#94523f"],
        "roof": "#c9c8c4",
        "trim": "#b9b4a8",
        "floors": 1,
        "parapet": 0.4,
        "cornices": [{"kind": "none"}],
        "windows": {"front": [], "left": [], "right": [], "back": [[0.3, "door"], [0.7, "small"]]},
    },
    "1238417690/rear": {
        "unverified": True,
        "wall": ["brick", "#8a6a58"],
        "roof": "#a9a7a1",
        "trim": "#b9b4a8",
        "floors": 1,
        "parapet": 0.4,
        "cornices": [{"kind": "none"}],
        "windows": {"front": [], "left": [], "right": [], "back": [[0.3, "door"], [0.7, "small"]]},
    },
    "1238417696/rear": {
        "unverified": True,
        "wall": ["brick", "#a08a70"],
        "roof": "#6f6d6a",
        "trim": "#b9b4a8",
        "floors": 1,
        "parapet": 0.4,
        "cornices": [{"kind": "none"}],
        "windows": {"front": [], "left": [], "right": [], "back": [[0.3, "door"], [0.7, "small"]]},
    },
    "1238417690/alley": {
        "unverified": ["trim", "roof", "windows"],
        "src": ["seen in the street, October 2026"],
        "front": "e",
        "wall": ["fieldstone", "#b3a992"],
        "trim": "#e5e0d2",
        "roof": "#8d8a84",
        "floors": 1,
        "parapet": 0.4,
        "windows": {
            "front": {"1": [[0.5, "door", {"light": 0.6}]]},
            "left": [],
            "right": [],
            "back": [],
        },
        "cornices": [{"kind": "cap"}],
    },
    "1238417686/broad": {
        "unverified": True,
        "front": "e",
        "wall": ["limestone", "#dcd7c4"],
        "walls": {k: ["brick", "#7f7364"] for k in ("left", "right", "back")},
        "trim": "#c6c0b1",
        "roof": "#5b5a58",
        "floors": 2,
        "base_high": 4.6,
        "parapet": 0.8,
        "shops": [
            {
                "from": 0.05,
                "to": 0.95,
                "doors": [0.5],
                "recess": 0.8,
                "head": 3.1,
                "transom": 0.6,
                "base": ["concrete", "#94928d"],
                "sign": {"color": "#4b4f52", "high": 0.6},
                "awning": {"color": "#2f5a41", "high": 0.9, "deep": 1.2},
            }
        ],
        "windows": {
            "front": {"2": [[0.2, "tall"], [0.4, "tall"], [0.6, "tall"], [0.8, "tall"]]},
            "left": [],
            "right": [],
            "back": {"1": [[0.3, "door"]], "+": 2},
        },
        "bands": [{"z": 4.5, "color": "#c0baab", "high": 0.25}],
        "cornices": [{"kind": "cap", "color": "#c0baab"}],
    },
}
