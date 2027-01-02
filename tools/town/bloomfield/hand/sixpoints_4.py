"""Flat-roofed buildings by the Six Points that the plan holds as houses with sloping roofs, or with
strips of a neighbour's wall on them, or as one body where the aerial and a photograph show two.
Each is drawn by the kit (build.block) from its look in looks/-1_-2.json; here are only its bodies,
[(outline, height over its foot)], and the ornament on some fronts (DRESS) that a look has no word
for. A second look is for a part that fronts another street."""

import itertools
import json
import math
from pathlib import Path

import build as kit
import fronts
import letters
import looks
import sides
from facade import Wall
from shapely.affinity import translate as shift
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient as shapely_orient
from shapely.ops import unary_union

IDS = {"786595792", "1238417685", "1238417686", "1238417688", "1238417690",  # noqa: E501
       "1238417691", "1238417694", "1238417695", "1238417696", "1238417723", "786595793", "1238417692",  # noqa: E501
       "1238417693", "1206976363", "1238417699", "1238417700"}  # fmt: skip
TABLE = Path(__file__).parents[1] / "looks" / "-1_-2.json"
CORNER, ALONG, IN = (
    (-53.92, -266.81),
    (-0.462, 0.887),
    (0.887, 0.462),
)  # of 1238417688, on the avenue
LOGGIA = 1.3  # from the ends of the front of 1238417692 to its balcony
GABLE = (-65.85, -245.73), (-61.7, -253.25)  # the ends of the front of 1238417696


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
    "tile": ("rooftile", "roof_3c68aa", "#3c68aa"),  # bright blue, glazed
    "cream": looks.material("stucco", "#d8d2be"),
    "ashlar": looks.material("stucco", "#d6cdb6"),
    "black": looks.paint("#2e2f31"),
    "blade": looks.paint("#3a3d42", "metal"),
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
    "sidebrick": looks.material("brick", "#5b3d36"),
    "wellbrick": looks.material("brick", "#cdbd92"),
    "yellow": looks.paint("#dcbf35", "metal"),
    "rust": looks.paint("#4b2d2b", "metal"),
    "wood": looks.paint("#5f5048"),
    "leaf": looks.paint("#4f7040"),
    "maroon": looks.paint("#5e2831", "plaster"),
    "bar": looks.paint("#2a2c2e", "metal"),
    "rail": looks.paint("#c9ccca", "metal"),
    "bright": looks.material("stucco", "#eceee8"),
    "hollow": looks.material("stucco", "#d3d6d1"),
    "quoin": looks.paint("#b9b5a6"),
    "frame": looks.paint("#2b2b2b", "metal"),
    "panel": looks.paint("#e9eae6", "metal"),
    "ad": looks.paint("#234f43", "metal"),
    "paper": looks.paint("#f1ecdc"),
    "pin": looks.paint("#d8452e"),
    "worn": looks.paint("#dadbd6", "metal"),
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


def round_head(w, s, half, z, rise, out):
    """A low arched field over a door, `half` metres to each side of `s`, with its top."""
    line = [
        (s + half * math.cos(t), z + rise * math.sin(t))
        for t in (math.pi * k / 10 for k in range(11))
    ]
    w.m.poly([w.at(*p, out - 0.05) for p in line], w.mats["stone"])
    for p, q in itertools.pairwise(line):
        w.m.poly([w.at(*p, 0), w.at(*q, 0), w.at(*q, out), w.at(*p, out)], w.mats["stone"])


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
            w.mats["ashlar"],
        )
        w.m.poly(
            [w.at(s, z, -0.1), w.at(t, y, -0.1), w.at(t, y, out), w.at(s, z, out)], w.mats["ashlar"]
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


def spandrel(w, c, half, foot, top, mat, out):
    """The two corners of wall over a round arch as wide as 2 `half` whose crown is at `top`."""
    for k in range(12):
        t, u = (math.pi * q / 12 for q in (k, k + 1))
        s0, s1 = c - half * math.cos(t), c - half * math.cos(u)
        z0, z1 = (max(foot, top - half + half * math.sin(q)) for q in (t, u))
        w.m.poly([w.at(s0, z0, out), w.at(s1, z1, out), w.at(s1, top, out), w.at(s0, top, out)],
                 w.mats[mat])  # fmt: skip


def arch_ring(w, c, half, wide, foot, top, mat, out, back=0.0):
    """A moulding round an arch, `wide` metres broad outside the opening of 2 `half`; its crown
    (of the opening) at `top`, its two legs down to `foot`."""
    n, spring = 12, top - half
    at = lambda r, k: (  # noqa: E731
        c - r * math.cos(math.pi * k / n),
        spring + r * math.sin(math.pi * k / n),
    )
    for k in range(n):
        a, b, d, e = at(half, k), at(half, k + 1), at(half + wide, k + 1), at(half + wide, k)
        w.m.poly([w.at(*q, out) for q in (a, b, d, e)], w.mats[mat])
        w.m.poly([w.at(*e, out), w.at(*d, out), w.at(*d, back), w.at(*e, back)], w.mats[mat])
        w.m.poly([w.at(*b, out), w.at(*a, out), w.at(*a, back), w.at(*b, back)], w.mats[mat])
    for s in (c - half - wide, c + half):
        w.slab(s, s + wide, foot, spring, out, mat, back=back)


def blocks(w, s, way, z0, z1, mat, high=0.36, long=0.62, short=0.38):
    """Stones up a corner or beside a window, long and short by turns, from s to the side `way`."""
    n = max(2, round((z1 - z0) / high))
    for k in range(n):
        a, b = sorted((s, s + way * (short if k % 2 else long)))
        z = z0 + (z1 - z0) * k / n
        w.slab(a, b, z + 0.012, z + (z1 - z0) / n - 0.012, 0.045, mat)


def pent_front(w, z):  # 786595793, after photographs of July 2018
    n = w.len
    a, b, c = n * 0.345, n * 0.655, n * 0.5  # the middle bay is of carved stone, down to the walk
    for half, z0, z1, foot, top in (
        (0.95, 0.0, 3.9, 0.05, 3.15),
        (0.85, 3.9, 7.95, 4.55, 7.5),
    ):
        w.flat(a, c - half, z + z0, z + z1, "stone", 0.03)
        w.flat(c + half, b, z + z0, z + z1, "stone", 0.03)
        w.flat(c - half, c + half, z + z0, z + foot, "stone", 0.03)
        w.flat(c - half, c + half, z + top, z + z1, "stone", 0.03)
        spandrel(w, c, half, z + foot, z + top, "stone", 0.03)
        arch_ring(w, c, half, 0.16, z + foot, z + top, "stone", 0.1)
    spring = z + 6.65  # the glass of the tall window over the door, laid on the wall
    w.flat(c - 0.85, c + 0.85, z + 4.55, spring, "glass", 0.02)
    arc = [math.pi * k / 12 for k in range(13)]
    w.m.poly([w.at(c + 0.85 * math.cos(t), spring + 0.85 * math.sin(t), 0.02) for t in arc],
             w.mats["glass"])  # fmt: skip
    w.flat(c - 0.035, c + 0.035, z + 4.55, z + 7.5, "bar", 0.027)
    w.flat(c - 0.85, c + 0.85, spring - 0.035, spring + 0.035, "bar", 0.027)
    bays = [n * k for k in (0.19, 0.5, 0.81)]
    for s, half, up in zip(bays, (1.5, 0.95, 1.5), (1.9, 2.2, 1.9), strict=True):
        w.flat(s - half, s + half, z + up - 0.04, z + up + 0.04, "bar", -0.13)
        for q in (-half / 3, half / 3) if half > 1 else (0,):  # the upper row of panes
            high = up + math.sqrt(half * half - q * q) - 0.02
            w.flat(s + q - 0.02, s + q + 0.02, z + up, z + high, "bar", -0.13)
    for s in (bays[0], bays[2]):
        pent(w, s - 1.65, s + 1.65, z + 6.5, z + 7.1, 0.75)
        cartouche(w, s, z + 8.0, 0.5)
        cartouche(w, s, z + 3.75, 1.0)
        urn(w, s, z + 8.95)
    pent(w, bays[1] - 1.5, bays[1] + 1.5, z + 8.6, z + 9.2, 0.6)
    cartouche(w, bays[1], z + 9.9, 0.7)
    for k in (0.012, 0.345, 0.655, 0.988):  # brick piers with stone feet and heads
        s = min(max(n * k, 0.24), n - 0.24)
        middle = 0.3 < k < 0.7
        w.slab(s - 0.24, s + 0.24, z + (0 if middle else 3.95), z + 7.95, 0.12,
               "stone" if middle else "buff")  # fmt: skip
        w.slab(s - 0.3, s + 0.3, z + 3.8, z + 4.1, 0.17, "stone")
        disc(w, s, z + 5.4, 0.16, 0.34, 0.17, "stone", 8, back=0.1)
    for a, b in ((0, bays[0] - 0.9), (bays[0] + 0.9, bays[2] - 0.9), (bays[2] + 0.9, n)):
        w.slab(a, b, z + 3.7, z + 3.86, 0.1, "stone")
    a, b = n * 0.37, n * 0.63  # the balustrade under the tall arched window in the middle
    for z0, z1 in ((3.9, 4.02), (4.42, 4.54)):
        w.slab(a, b, z + z0, z + z1, 0.13, "stone")
    for k in range(13):
        s = a + (b - a) * (k + 0.5) / 13
        w.slab(s - 0.05, s + 0.05, z + 4.02, z + 4.42, 0.1, "stone")
    for k, up in ((0.03, 8.2), (0.335, 8.95), (0.665, 8.95), (0.97, 8.2)):
        urn(w, n * k, z + up)
    # the upright sign on its steel frame
    s = n * 0.4
    for up in (4.9, 7.2, 9.5, 11.2):
        w.slab(s - 0.04, s + 0.04, z + up, z + up + 0.08, 1.5, "iron")
    w.slab(s - 0.13, s + 0.13, z + 4.7, z + 10.7, 1.75, "blade", back=0.75)
    w.slab(s - 0.16, s + 0.16, z + 10.8, z + 11.5, 2.2, "blade", back=0.45)
    for way in (1, -1):  # its words to both sides, seen in December 2026
        far, near = w.at(s + 0.16 * way, 0, 2.2)[:2], w.at(s + 0.16 * way, 0, 0.45)[:2]
        v = Wall(w.m, *((far, near) if way > 0 else (near, far)), w.mats)
        letters.write(v, "AARON'S", 0.26, v.len / 2, z + 11.0, "pale", 0.03)
        c = 0.95 if way > 0 else v.len - 0.95  # the middle of the upright board
        for k, sign in enumerate("AARON'S"):
            letters.write(v, sign, 0.5, c, z + 9.95 - 0.82 * k, "pale", 0.0)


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
        w.slab(a - e, b + e, up - 0.8, up - 0.55, 0.14, "black")
        w.slab(a - e, b + e, up - 0.55, up - 0.3, 0.27, "black")
        w.slab(a - e, b + e, up - 0.3, up - 0.06, 0.43, "black")
        w.slab(a - e, b + e, up - 0.06, up + 0.1, 0.6, "black", back=-0.36)


def stone_front(w, z):  # 786595792: fluted Corinthian pilasters over segmental shop openings
    for a, b in ((0.15, 5.3), (5.3, 10.45), (10.45, 15.6), (15.6, 20.75)):
        segment(w, a + 0.45, b - 0.45, z + 2.85, z + 3.45)
        c = (a + b) / 2  # over the window: its lintel, a blind arch with carved work, two discs
        w.slab(c - 1.6, c + 1.6, z + 6.78, z + 6.95, 0.14, "stone")
        arch_ring(w, c, 0.85, 0.15, z + 6.95, z + 7.92, "stone", 0.1)
        cartouche(w, c, z + 7.4, 0.55)
        for s in (c - 1.5, c + 1.5):
            disc(w, s, z + 7.6, 0.2, 0.2, 0.08, "stone", 12)
            disc(w, s, z + 7.6, 0.11, 0.11, 0.09, "shade", 10, back=0.08)
    for s in (0.35, 5.3, 10.45, 15.6, 20.55, w.len - 0.3):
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
    pediment(w, n * 0.24, 0.95, z + 3.2, 0.36, 0.3)  # pointed over the shop's door
    s = n * 0.88  # a round one over the door to the flats
    w.slab(s - 0.95, s + 0.95, z + 2.85, z + 2.97, 0.35, "stone")
    round_head(w, s, 0.95, z + 2.97, 0.5, 0.3)
    for d in (-0.75, 0.75):
        w.slab(s + d - 0.09, s + d + 0.09, z + 2.4, z + 2.85, 0.26, "stone")


def stepped_front(w, z):  # 1238417695
    n = w.len
    v = Wall(w.m, w.at(0, 0)[:2], w.at(n, 0)[:2], w.mats | {
        "orange": looks.paint("#d9793a", "metal"), "hedge": looks.paint("#4c6a3a"),
        "box": looks.paint("#2a2b2d"), "black": looks.paint("#252527")})  # fmt: skip
    v.slab(n * 0.05, n * 0.76, z + 2.82, z + 2.97, 0.24, "orange", back=0.2)  # of its sign
    v.slab(n * 0.05, n * 0.76, z + 3.38, z + 3.6, 0.24, "orange", back=0.2)
    v.slab(0, n, z + 3.36, z + 4.4, 0.012, "black")  # black up to the ledge
    v.slab(n * 0.04, n * 0.46, z - 0.1, z + 0.4, 0.62, "box", back=0.12)  # a hedge along the glass
    v.slab(n * 0.045, n * 0.455, z + 0.4, z + 0.95, 0.57, "hedge", back=0.17)
    arch_ring(v, n * 0.9, 0.5, 0.2, z + 0.1, z + 2.35, "cloth", 0.14)  # the arch of white flowers
    for k in range(14):
        t = math.pi * k / 13
        x, y = n * 0.9 - 0.6 * math.cos(t), z + 1.85 + 0.6 * math.sin(t)
        disc(v, x, y, 0.15, 0.13, 0.18 + 0.02 * (k % 2), "cloth", 7)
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
    glazed = Wall(w.m, w.at(0, 0)[:2], w.at(n, 0)[:2],
                  w.mats | {"bar": looks.paint("#2b2d30", "metal")})  # fmt: skip
    for (c, r, _, z1), count, levels in zip(spots, (2, 12, 2), (1, 2, 1), strict=True):
        spring, o = z1 - r, -0.13  # the panes of the round heads, before their glass
        for k in range(1, count):
            s = c - r + 2 * r * k / count
            head = spring + math.sqrt(r * r - (s - c) ** 2) - 0.02
            glazed.flat(s - 0.014, s + 0.014, spring, head, "bar", o)
        for k in range(levels + 1):
            h = r * k / (levels + 1)
            half, thick = math.sqrt(r * r - h * h) - 0.02, 0.014 if k else 0.03
            glazed.flat(c - half, c + half, spring + h - thick, spring + h + thick, "bar", o)
        sides.ring(glazed, c, spring, r - 0.06, 0.06, "bar", n=16, out=o)
    for c, r, _, z1 in spots:  # keystones
        w.slab(c - 0.13 - r * 0.05, c + 0.13 + r * 0.05, z1 - 0.06, z1 + 0.38, 0.12, "pale")
    w.slab(0, n, z + 4.4, z + 4.6, 0.1, "pale")
    stepped(
        w,
        z + 10.3,
        [
            *((n * 0.08 * k, n * 0.08 * (k + 1), 0.1 + 0.34 * k) for k in range(4)),
            (n * 0.32, n * 0.68, 1.46),
            *((n * (0.92 - 0.08 * k), n * (1 - 0.08 * k), 0.1 + 0.34 * k) for k in range(4)),
        ],
        "white",
    )


def blind_front(w, z):  # 1238417690: white upright blinds behind the wide shop window
    a, b = w.len * 0.27 + 0.2, w.len * 0.84 - 0.2
    w.flat(a, b, z + 0.45, z + 2.5, "cloth", -0.112)
    n = round((b - a) / 0.16)
    for i in range(1, n):
        s = a + (b - a) * i / n
        w.flat(s - 0.012, s + 0.012, z + 0.45, z + 2.5, "shade", -0.108)


def balcony_front(w, z):  # 1238417692: October 2026
    n = w.len
    for s, way in ((0.0, 1), (n, -1)):
        blocks(w, s, way, z + 0.2, z + 7.75, "pale", 0.42, 0.62, 0.4)
    a, b, o = LOGGIA, n - LOGGIA, -1.32
    put, at = w.m.poly, w.at
    put(
        [at(a, z + 4.42, 0), at(b, z + 4.42, 0), at(b, z + 4.42, o), at(a, z + 4.42, o)],
        w.mats["shade"],
    )
    w.slab(a, b, z + 7.15, z + 8.2, 0.0, "red", back=o, ends=False)
    w.slab(0, n, z + 7.75, z + 8.15, 0.04, "pale")  # the flat stone band at the upper edge
    w.slab(-0.03, n + 0.03, z + 8.15, z + 8.3, 0.06, "pale", back=-0.34)
    w.slab(a - 0.2, b + 0.2, z + 4.28, z + 4.46, 0.06, "pale")  # the stone frame
    w.slab(a - 0.2, b + 0.2, z + 7.1, z + 7.32, 0.06, "pale")
    for s in (a - 0.2, b):
        w.slab(s, s + 0.2, z + 4.46, z + 7.1, 0.06, "pale")
    for s in (a - 0.42, b + 0.42):  # a round lamp on each side
        disc(w, s, z + 6.2, 0.13, 0.13, 0.16, "iron", 12)
        disc(w, s, z + 6.2, 0.09, 0.09, 0.18, "pale", 12, back=0.16)
    for h in (4.55, 5.3):
        w.slab(a, b, z + h, z + h + 0.05, -0.05, "rail", back=-0.1)
    k = round((b - a) / 0.16)
    for i in range(1, k):
        s = a + (b - a) * i / k
        w.flat(s - 0.012, s + 0.012, z + 4.6, z + 5.3, "rail", -0.07)
    for s0, s1 in (
        (0.45, n / 2 - 1.05),
        (n / 2 + 1.05, n - 0.45),
    ):  # white curtains in the shop glass
        w.flat(s0, s1, z + 0.2, z + 2.85, "cloth", -0.112)
        for i in range(1, 9):
            s = s0 + (s1 - s0) * i / 9
            w.flat(s - 0.015, s + 0.015, z + 0.2, z + 2.85, "line", -0.108)


def dated_front(w, z):  # 1206976363: the year in light iron numbers between the upper windows
    letters.write(w, "1889", 0.42, w.len * 0.4, z + 8.35, "pale", 0.06)


def pane(w, s, z0, z1, wide=0.95):
    """A sash window laid on a wall: pale frame, glass, the bar in the middle, a dark sill."""
    h, mid = wide / 2, (z0 + z1) / 2
    w.flat(s - h, s + h, z0, z1, "pale", 0.03)
    w.flat(s - h + 0.08, s + h - 0.08, z0 + 0.08, z1 - 0.08, "glass", 0.04)
    w.flat(s - h, s + h, mid - 0.03, mid + 0.03, "pale", 0.05)
    w.slab(s - h - 0.06, s + h + 0.06, z0 - 0.12, z0, 0.08, "shade")


def disc_front(w, z):  # 1238417693: a row of round terracotta discs in the dark band, October 2026
    for k in range(6):
        s = w.len * (0.08 + 0.168 * k)
        disc(w, s, z + 9.97, 0.25, 0.25, 0.09, "terra", 14, back=0.04)
        disc(w, s, z + 9.97, 0.13, 0.13, 0.115, "rust", 10, back=0.09)


def tax_front(w, z):  # 1238417686: the door in a round arch, a closed white panel over it, 2018
    c, half, top = w.len * 0.82, 0.72, z + 3.3
    w.flat(c - half, c + half, z + 2.35, top - half, "hollow", 0.015)
    arc = [math.pi * k / 12 for k in range(13)]
    w.m.poly([w.at(c + half * math.cos(t), top - half + half * math.sin(t), 0.015) for t in arc],
             w.mats["hollow"])  # fmt: skip
    w.slab(c - half, c + half, z + 2.35, z + 2.45, 0.06, "bright")
    arch_ring(w, c, half, 0.24, z, top, "bright", 0.14)


def quoins(m, z):
    """The pale toothed stones at the street edge of the brick side of 1238417686, over the low
    red shop (photographs of August 2018)."""
    w = Wall(m, (-44.24, -276.41), (-48.21, -278.56), MATS)
    blocks(w, w.len, -1, z + 0.9, z + 9.4, "quoin", 0.45, 0.6, 0.3)


def attic_front(w, z):  # 1238417696: the one window in its stepped gable, as large as those below
    pane(w, w.len / 2, z + 7.75, z + 9.3, 0.85)


def brick_ends(m, z):
    """The brick front of 1238417696 goes round both corners; then come a white corner board and
    the siding (photographs of July and August 2018)."""
    (a, b), far, up = GABLE, 2.3, 7.0
    back = lambda q: (q[0] + IN[0] * far, q[1] + IN[1] * far)  # noqa: E731
    for w, end in ((Wall(m, b, back(b), MATS), far), (Wall(m, back(a), a, MATS), 0.0)):
        w.flat(0, far, z, z + up, "sidebrick", 0.02)
        s = 0.0 if end else far - 0.35  # the gable itself stands higher than the eaves
        w.flat(s, s + 0.35, z + up, z + 8.2, "sidebrick", 0.02)
        w.slab(end - 0.08, end + 0.08, z, z + up, 0.05, "pale")


def west_side(m, z):
    """The west side and the back of 1238417723 after a photograph of July 2018: windows of the
    stairs between the floors, a light well of cream brick, an awning over the side door, wooden
    porches at the back. UNVERIFIED: how wide the porches are."""
    a, b = (-148.27, -305.99), (-155.75, -325.64)
    w = Wall(m, (-152.21, -314.87), b, MATS)
    for z0 in (3.6, 6.5):
        pane(w, 5.3, z + z0, z + z0 + 1.45)
    w = Wall(m, (-149.56, -310.89), (-150.99, -315.26), MATS)
    w.flat(0, w.len, z + 4.9, z + 11.6, "wellbrick", 0.02)
    for z0 in (5.25, 8.3):
        pane(w, 0.75, z + z0 + 0.5, z + z0 + 1.55, 0.6)
        pane(w, 1.95, z + z0, z + z0 + 1.6)
        pane(w, 3.9, z + z0, z + z0 + 1.6)
    for s0, way in (((-150.46, -310.6), 1), ((-152.21, -314.87), -1)):  # its toothed edges
        q = Wall(m, *((a, s0) if way > 0 else (s0, b)), MATS)
        s = q.len if way > 0 else 0.0
        blocks(q, s, -way, z + 5.0, z + 11.5, "wellbrick", 0.45, 0.3, 0.16)
    w = Wall(m, a, (-149.84, -310.8), MATS)
    w.flat(2.7, 3.2, z + 10.7, z + 11.5, "pale", 0.03)
    for k in range(6):
        w.flat(2.74, 3.16, z + 10.76 + 0.12 * k, z + 10.8 + 0.12 * k, "shade", 0.04)
    w = Wall(m, (-150.46, -310.6), (-152.21, -314.87), MATS)  # the side door and its awning
    s0, s1, z0, z1, o = 0.4, 4.2, z + 2.45, z + 3.55, 1.0
    w.flat(1.6, 2.7, z, z + 2.2, "iron", 0.03)
    w.m.poly([w.at(s0, z0, o), w.at(s1, z0, o), w.at(s1, z1, 0), w.at(s0, z1, 0)], w.mats["maroon"])
    for s, turn in ((s0, 1), (s1, -1)):
        side = [w.at(s, z0, 0), w.at(s, z0, o), w.at(s, z1, 0)]
        w.m.poly(side[::turn], w.mats["maroon"])
        w.m.poly(side[::-turn], w.mats["maroon"])
    w = Wall(m, (-139.71, -308.8), a, MATS)
    s0, s1, o = w.len - 4.6, w.len, 1.6
    for z0, z1 in ((5.0, 5.2), (7.75, 7.95), (10.7, 11.6)):
        w.slab(s0, s1, z + z0, z + z1, o, "wood")
    for s in (s0, (s0 + s1) / 2, s1 - 0.12):
        w.slab(s, s + 0.12, z + 5.2, z + 10.7, o, "wood", back=o - 0.12)
    for up in (5.2, 7.95):
        w.slab(s0, s1, z + up + 0.95, z + up + 1.03, o, "wood", back=o - 0.08)
        for k in range(24):
            s = s0 + (s1 - s0) * (k + 0.5) / 24
            w.flat(s - 0.03, s + 0.03, z + up, z + up + 0.95, "wood", o - 0.04)


def tile_roof(m, z):
    """The red tiled roof over the front of 1238417687, hipped at both corners, and the vent pipes
    on the flat roof behind it (seen in the street, October 2026). UNVERIFIED: their places."""
    red = ("rooftile", "roof_85423b", "#85423b")
    w = Wall(m, (-53.18, -267.79), (-48.6, -277.09), MATS | {"red": red})
    n, z0, z1, o, e, back = w.len, z + 2.65, z + 3.64, 1.0, 0.5, -1.6
    a, b, c, d = w.at(-e, z0, o), w.at(n + e, z0, o), w.at(n + 0.02, z1), w.at(-0.02, z1)
    left, right = w.at(-e, z0, back), w.at(n + e, z0, back)
    high, low = w.at(-0.02, z1, back), w.at(n + 0.02, z1, back)
    for ring in ([a, b, c, d], [left, a, d, high], [b, right, low, c], [left, right, b, a],
                 [left, high, w.at(0, z0, back)], [low, right, w.at(n, z0, back)]):  # fmt: skip
        m.poly(ring, w.mats["red"])
        m.poly(ring[::-1], w.mats["red"])
    w.slab(-e, n + e, z0 - 0.12, z0, o, "maroon")
    for s, t, h in ((2.6, 4.2, 0.9), (4.4, 7.1, 1.2), (6.9, 5.0, 0.8), (7.8, 8.4, 1.0)):
        m.box(w.at(s, 0, -t)[:2], ALONG, (0.09, 0.09), z + 3.0, z + 3.6 + h, MATS["iron"])


def chimney(m, z):
    """The brick chimney in the middle of the right wall of 786595791."""
    m.box((-100.17, -255.99), (0.883, 0.469), (0.45, 0.38), z + 8.3, z + 10.9,
          looks.material("brick", "#7c5a4b"))  # fmt: skip


def swan_lamps(w, z):
    """Five black lamps on bent arms over the shop of 786595791 (July 2018)."""
    for k in range(5):
        s = w.len * (0.2 + 0.145 * k)
        for z0, z1, near, far in ((3.95, 4.1, 0.0, 0.03), (4.02, 4.06, 0.03, 0.75),
                                  (3.86, 4.06, 0.71, 0.75), (3.74, 3.86, 0.62, 0.84)):  # fmt: skip
            half = 0.11 if z0 == 3.74 else 0.07 if near == 0 else 0.02
            w.slab(s - half, s + half, z + z0, z + z1, far, "iron", back=near)


def upright_sign(m, z):
    """The yellow sign on its post at the left end of 1238417687 (2018; a yellow sign stood there
    in October 2026 too), without its words."""
    w = Wall(m, (-53.18, -267.79), (-48.6, -277.09), MATS)
    s = 0.7
    w.slab(s - 0.07, s + 0.07, z + 0.1, z + 7.2, 1.05, "rust", back=0.91)
    w.slab(s - 0.05, s + 0.05, z + 7.05, z + 7.15, 2.1, "rust", back=0.0)
    w.slab(s - 0.12, s + 0.12, z + 4.45, z + 6.95, 2.05, "rust", back=1.15)
    w.slab(s - 0.14, s + 0.14, z + 4.53, z + 6.87, 1.98, "yellow", back=1.22)


def buffet(m, z, top):
    """The two sides of 1238417700 at its front corners: the parapet of the front and its steps on
    the northwest side (the kit would draw both again on the pieces of wall farther back) and the
    sign panels (photographs of 2018). UNVERIFIED: the panels' measures."""
    a, b = (-105.2, -175.67), (-99.34, -186.36)
    mats = MATS | {"wall": looks.material("stucco", "#d2a94a"), "trim": looks.paint("#c19a42")}
    w, v = Wall(m, (-91.47, -168.41), a, mats), Wall(m, b, (-59.96, -165.66), MATS)
    for back, front, high in ((4.6, 2.3, 0.3), (2.3, 0.0, 0.6)):
        line = [(1 - back / w.len, high), (1 - front / w.len, high)]
        fronts.gable(w, {"line": line}, 0, w.len, top)
    fronts.gable(front := Wall(m, a, b, mats), {"line": [(0, 0.6), (1, 0.6)]}, 0, front.len, top)
    for q, s0 in ((w, w.len - 1.35), (v, -0.45)):  # they reach over the end of the yellow band
        q.slab(s0, s0 + 1.8, z + 2.5, z + 4.42, 0.12, "frame")
        q.slab(s0 + 0.09, s0 + 1.71, z + 2.59, z + 4.33, 0.16, "panel", back=0.12)
        letters.fill(q, s0 + 0.09, s0 + 1.71, z + 3.1, z + 3.8, "ink", 0.175, "RESTAURANT")
    n, s0, s1, z0, z1 = 6, -0.36, 1.26, z + 2.59, z + 4.33  # blue lattice on the southeast one
    blue = looks.paint("#4a78a8", "metal")
    v.slab(-0.45, 1.35, z + 2.5, z + 4.42, 0.15, "pale", back=0.12)
    for k in range(1 - n, n):
        lo, hi = max(0, k) / n, min(n, n + k) / n
        for flip in (False, True):
            bar = []
            for t, d in ((lo, -0.03), (hi, -0.03), (hi, 0.03), (lo, 0.03)):
                u = min(max(t + d / 1.62, 0), 1)
                h = min(max(t - k / n, 0), 1)
                bar.append(v.at(s0 + (s1 - s0) * (1 - u if flip else u), z0 + (z1 - z0) * h, 0.17))
            m.poly(bar if flip else bar[::-1], blue)
    for s, t, h in ((3.5, 6.0, 1.3), (7.2, 11.0, 1.0), (10.4, 8.0, 1.5)):  # pipes on the roof
        m.box(front.at(s, 0, -t)[:2], ALONG, (0.08, 0.08), top - 1.5, top + h, MATS["iron"])


def billboard(m, z):
    """The double billboard across the roof of 1238417699, seen in July and August 2018: one face to
    the northwest, one to the southeast; it still stood in December 2026. Nobody read what was on
    it: both faces have an advertisement of this model for itself, an invention.
    UNVERIFIED: its place on the roof and all its measures."""
    front = Wall(m, (-90.57, -199.86), (-83.91, -212.01), MATS)
    spot = lambda s, deep: front.at(s, 0, -deep)[:2]  # noqa: E731
    roof, z0, z1 = z + 6.8, z + 9.4, z + 13.1
    for near, far, flip in ((6.3, 4.9, False), (7.6, 9.0, True)):
        ends = spot(far, 8.9), spot(near, 1.7)
        w = Wall(m, *(ends[::-1] if flip else ends), MATS)
        n = w.len
        w.slab(0, n, z0, z1, 0.0, "frame", back=-0.15)
        m.poly([w.at(n, z0, -0.15), w.at(0, z0, -0.15), w.at(0, z1, -0.15), w.at(n, z1, -0.15)],
               MATS["frame"])  # fmt: skip
        with m.inferred():
            advertisement(w, n, z0, z1)
        w.slab(0, n, z0 - 0.3, z0 - 0.22, 0.6, "iron", back=-0.3)  # the walk before the board
        for k in range(4):
            s = 0.5 + (n - 1.0) * k / 3
            w.slab(s - 0.07, s + 0.07, roof, z1 - 0.2, -0.17, "iron", back=-0.31)
            m.poly([w.at(s + 0.07, roof, -0.31), w.at(s - 0.07, roof, -0.31),
                    w.at(s - 0.07, z1 - 0.2, -0.31), w.at(s + 0.07, z1 - 0.2, -0.31)],
                   MATS["iron"])  # fmt: skip
            t = s + (n - 1.0) / 3
            if k < 3:  # the crossed struts under the board
                for p, q in ((s, t), (t, s)):
                    bar = [w.at(p, roof, -0.2), w.at(p, roof + 0.12, -0.2),
                           w.at(q, z0 - 0.3, -0.2), w.at(q, z0 - 0.42, -0.2)]  # fmt: skip
                    m.poly(bar, MATS["iron"])
                    m.poly(bar[::-1], MATS["iron"])


def advertisement(w, n, z0, z1):
    """Campus Explorer's own: the pin of a map and where the reader stands."""
    w.flat(0.12, n - 0.12, z0 + 0.12, z1 - 0.12, "ad", 0.01)
    c, h, r = 1.25, z0 + 2.3, 0.62
    turn = [math.radians(a) for a in range(-30, 211, 20)]
    pin = [(c + r * math.cos(a), h + r * math.sin(a)) for a in turn] + [(c, h - 1.5)]
    w.m.poly([w.at(s, z, 0.02) for s, z in pin], w.mats["pin"])
    eye = [math.radians(a) for a in range(0, 360, 30)]
    w.m.poly([w.at(c + 0.25 * math.cos(a), h + 0.25 * math.sin(a), 0.03) for a in eye],
             w.mats["paper"])  # fmt: skip
    long = n - 2.6
    for text, foot in (("YOU ARE HERE", 2.35), ("CAMPUS EXPLORER", 1.5),
                       ("MONTCLAIR AND BLOOMFIELD", 0.9)):  # fmt: skip
        high = long / letters.word(text, 1.0)[1]
        letters.write(w, text, high, 2.2 + long / 2, z0 + foot, "paper", 0.03)


DRESS = {"1238417685": ("ne", black_front), "1238417696": ("avenue", attic_front), "1238417686": ("avenue", tax_front), "786595793": ("ne", pent_front), "786595792": ("ne", stone_front), "1238417723": ("s",  # noqa: E501
diaper_front),
         "1238417695": ("e", stepped_front), "1238417690": ("e", blind_front),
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
        a, b = ((q[0] + IN[0], q[1] + IN[1]) for q in GABLE)
        u = [(a[k] - b[k]) * 2 for k in (0, 1)]  # the stepped gable, a slab before the house
        slab = Polygon([(a[0] + u[0], a[1] + u[1]), (b[0] - u[0], b[1] - u[1]),
                        (b[0] - u[0] - IN[0] * 3, b[1] - u[1] - IN[1] * 3),
                        (a[0] + u[0] - IN[0] * 3, a[1] + u[1] - IN[1] * 3)]) & front  # fmt: skip
        slim = tuple(-0.65 * v for v in IN)  # the gap behind it has room for the shop's deep door
        house, slab = largest(front - slab), largest(slab & shift(slab, *slim))
        return {k: [(slab, 8.2)], k + "/house": [(house, 7.0)],
                k + "/rear": [(largest(whole - front), 4.15)]}  # fmt: skip
    if k == "1238417695":
        return {k: [(whole, 3.9), (cut(b, 15.5, 60, -5, 20), 10.3)]}
    if k == "1238417723":
        up = unary_union([Polygon(r).buffer(0.05, join_style="mitre") for r, _ in b["body"][1:]])
        well = Polygon(
            [(-150.46, -310.6), (-152.21, -314.87), (-150.99, -315.26), (-149.56, -310.89)]
        )
        low = largest(unary_union([whole, well.buffer(0.01, join_style="mitre")]))
        return {k: [(low, 4.9), (up.buffer(-0.05, join_style="mitre").intersection(whole), 11.9)]}
    if k == "1238417688":
        house = Polygon([spot(1, 0.3), spot(7, 0.3), spot(7, 12.2), spot(1, 12.2)]) & whole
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
        a, e = LOGGIA, w.len - LOGGIA
        hole = Polygon([w.at(s, 0, o)[:2] for s, o in ((a, -1.3), (e, -1.3), (e, 1), (a, 1))])
        return {k: [(whole, 4.4), (largest(whole - hole), 8.2)]}
    if k in ("1238417693", "1206976363", "1238417699"):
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
    """The brown roof of the house over the shops of 1238417688: its ridge runs back from the
    avenue, a gable of pale siding with white boards looks to the street (photographs of 2018)."""
    z0, z1, o = low + 4.8, low + 7.75, 0.35
    s0, s1, mid, t0, t1 = 1.0, 7.0, 4.0, 0.3, 12.2
    slope = (z1 - z0) / (mid - s0 + o)
    brown, wall = ("shingle", "roof_7a5a48", "#7a5a48"), looks.material("siding", "#e6dfc9")
    white = looks.paint("#e8e5da")

    def both(ring, mat):
        m.poly(ring, mat)
        m.poly(ring[::-1], mat)

    for e in (s0 - o, s1 + o):  # the slopes and the boards along their eaves
        a, b, c, d = spot(e, t0 - o), spot(e, t1 + o), spot(mid, t1 + o), spot(mid, t0 - o)
        both([(*a, z0), (*b, z0), (*c, z1), (*d, z1)], brown)
        both([(*a, z0 - 0.04), (*b, z0 - 0.04), (*c, z1 - 0.04), (*d, z1 - 0.04)], white)
        both([(*a, z0 - 0.2), (*b, z0 - 0.2), (*b, z0 + 0.01), (*a, z0 + 0.01)], white)
        for t in (t0 - o - 0.02, t1 + o + 0.02):  # the boards up the gables
            a, d = spot(e, t), spot(mid, t)
            both([(*a, z0 - 0.25), (*d, z1 - 0.25), (*d, z1 + 0.03), (*a, z0 + 0.03)], white)
    front = Wall(m, spot(s1, t0 - 0.05), spot(s0, t0 - 0.05), MATS)
    for s, wide in ((1.0, 0.8), (2.55, 0.9), (3.45, 0.9), (5.0, 0.8)):  # single, pair, single
        pane(front, s, low + 4.25, low + 5.6, wide)
    shop = Wall(m, spot(6.9, 0), spot(0, 0), MATS)
    for s in (1.75, 5.15):  # the flower boxes under the two shop windows
        shop.slab(s - 1.0, s + 1.0, low + 0.42, low + 0.68, 0.3, "wood")
        for k in range(9):
            flower = "cloth" if k % 3 else "red"
            disc(shop, s - 0.88 + 0.22 * k, low + 0.76, 0.13, 0.12, 0.2, "leaf", 6)
            disc(shop, s - 0.88 + 0.22 * k, low + 0.82, 0.05, 0.05, 0.22, flower, 6, back=0.2)
    f0, f1, foot = s0 - 0.03, s1 + 0.03, low + 3.72
    edge = z0 + slope * o - 0.07  # where the roof meets the wall
    for t in (t0 - 0.03, t1 + 0.03):
        p, q, r = spot(f0, t), spot(f1, t), spot(mid, t)
        both([(*p, foot), (*q, foot), (*q, edge), (*r, z1 - 0.07), (*p, edge)], wall)
    for f in (f0, f1):
        p, q = spot(f, t0 - 0.03), spot(f, t1 + 0.03)
        both([(*p, foot), (*q, foot), (*q, edge), (*p, edge)], wall)


def grey_roof(m, low):
    """The steep grey roof behind the stepped gable of 1238417696, its white eaves about a metre
    under the lowest step (photographs of 2018)."""
    a, b = GABLE
    back = lambda q, t: (q[0] + IN[0] * t, q[1] + IN[1] * t)  # noqa: E731
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    z0, z1, grey = low + 7.0, low + 9.4, ("shingle", "roof_8f9594", "#8f9594")
    out = lambda q, k: (q[0] + (q[0] - mid[0]) * k, q[1] + (q[1] - mid[1]) * k)  # noqa: E731
    for q in (a, b):
        e = out(q, 0.04)
        face = [(*back(e, t), z0) for t in (0.35, 13.9)]
        face += [(*back(mid, t), z1) for t in (13.9, 0.35)]
        board = [(*back(e, t), z) for t, z in
                 ((0.35, z0 - 0.18), (13.9, z0 - 0.18), (13.9, z0 + 0.01),
                  (0.35, z0 + 0.01))]  # fmt: skip
        for ring, mat in ((face, grey), (board, looks.paint("#e8e8e4"))):
            m.poly(ring, mat)
            m.poly(ring[::-1], mat)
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
                brick_ends(m, b["low"])
        if key == "1238417686":
            with m.inferred():
                quoins(m, b["low"])
        if key == "1238417700":
            with m.inferred():
                buffet(m, b["low"], b["body"][0][1])
        if key == "1238417699":
            with m.inferred():
                billboard(m, b["low"])
        if key == "1238417723":
            with m.inferred():
                west_side(m, b["low"])
        if key == "786595792":  # its cream front goes round the corner beside the shop
            low = b["low"]
            step = (-85.17, -263.19), (-85.61, -263.43)
            side = (-86.78, -261.22), (-88.9, -262.35)
            for q, r in (step, side):
                w = Wall(m, q, r, MATS)
                w.slab(-0.005, w.len + 0.6, low, low + 9.6, 0.012, "ashlar")
        if key == "1238417688":
            with m.inferred():
                ridge(m, b["low"])
    for b in p.d["buildings"]:
        if b["id"] == "1238417687":
            with m.inferred():
                upright_sign(m, b["low"])
                tile_roof(m, b["low"])
        if b["id"] == "786595791":
            with m.inferred():
                chimney(m, b["low"])
                swan_lamps(face(m, outline(b), "ne", MATS), b["low"])


# looks of the second parts
MORE = {
    "1238417696/house": {
        "unverified": ["back"],
        "src": [
            "seen in the street, October 2026",
            "https://www.mapillary.com/app/?pKey=772466053411140",
        ],
        "wall": ["siding", "#dcdccf"],
        "roof": "#8f9594",
        "trim": "#e8e8e4",
        "floors": 2,
        "parapet": 0.05,
        "cornices": [{"kind": "none"}],
        "windows": {"front": [], "left": [], "right": [], "back": 2},
    },
    "786595793/rear": {
        "front": 62,
        "unverified": ["windows"],
        "src": ["NJDEP survey", "seen in the street, October 2026"],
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
        "wall": ["stucco", "#dcd7c4"],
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
