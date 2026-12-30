"""The yellow brick stores and apartments of 1928 at Belleville Avenue and Broad Street: four fronts
with narrow courts
between them, corner piers of buff stone with points over the parapet, a stone ground floor with
round-headed shop
windows at the corner. Seen from the west (photographs of November 2022 and July 2018, Wikimedia
Commons).
The side on Broad Street with its shops: seen in the street, December 2026.
UNVERIFIED: the back, the courts' depth (from the aerial)."""

import math

import build as town
import fronts
import furniture
import garden
import looks
from facade import Wall
from letters import word, write

ID = "1316392826"
P0, P1 = (3.9, 393.26), (41.66, 373.67)
STONE = ["limestone", "#b9aa8c"]
COURTS = [(5.6, 8.2), (15.4, 18.0), (27.6, 30.2)]
DEEP, CUT = 6.0, 28.9
LONG = math.dist(P0, P1)
U = ((P1[0] - P0[0]) / LONG, (P1[1] - P0[1]) / LONG)
at = lambda s, v: (P0[0] + U[0] * s - U[1] * v, P0[1] + U[1] * s + U[0] * v)  # noqa: E731

LOOK = {
    "wall": ["brick", "#a5875c"],
    "trim": "#c3b69c",
    "frame": "#f0efea",
    "sill": "#c3b69c",
    "heads": "brick",
    "parapet": 0.9,
    "door": "#26282a",
    "levels": [0.0, 4.2, 7.9],
    "cornices": [{"kind": "cap", "color": "#c3b69c", "sides": ["front", "right", "left"]}],
    "bands": [
        {"z": 11.2, "color": "#c3b69c", "high": 0.22, "sides": ["front", "right", "left"]},
        {"z": 4.0, "color": "#8d7650", "high": 0.16, "sides": ["front", "right", "left"]},
    ],
}
k = lambda s: s / CUT  # noqa: E731
UP = [
    [k(2.8), "pair"],
    [k(6.9), "sash"],
    [k(10.4), "pair", {"h": 1.7}],
    [k(13.6), "sash", {"h": 1.7}],
    [k(16.7), "sash"],
    [k(20.6), "pair", {"h": 1.7}],
    [k(24.9), "sash", {"h": 1.7, "w": 1.1}],
]
WEST = LOOK | {
    "windows": {
        "front": {
            "1": [[a, q, {"h": 1.6, "sill": 0.9 if a < k(17) else 1.9}] for a, q, *_ in UP],
            "+": UP,
        },
        "left": 5,
        "back": 5,
    }
}
PAIRS = [[(c + way * 0.72) / 27.2, "sash", {"w": 0.9, "h": 1.7}]
         for c in (2.4, 6.3, 10.2, 14.1, 18.0, 21.4, 24.9) for way in (-1, 1)]  # fmt: skip
share = lambda s: (s - CUT) / (LONG - CUT)  # noqa: E731
CORNER = LOOK | {
    "walls": {"front.1": STONE, "right.1": ["concrete", "#a89e8b"]},
    "windows": {
        "front": {
            "1": [
                [share(33.2), "arch", {"w": 3.0, "h": 3.4, "sill": 0.45}],
                [share(37.3), "arch", {"w": 3.0, "h": 3.4, "sill": 0.45}],
                [share(40.6), "arch", {"w": 1.7, "h": 3.0, "sill": 0.45}],
            ],
            "+": [[share(33.4), "pair", {"h": 1.7}], [share(38.6), "sash", {"h": 1.7, "w": 1.1}]],
        },
        "right": {"1": [], "+": PAIRS},
        "back": 4,
    },
    "bands": [
        LOOK["bands"][0],
        {"z": 4.0, "color": "#c3b69c", "high": 0.3, "out": 0.1, "sides": ["front", "right"]},
    ],
}


def vault(s0, s1, z0, z1, n=10):
    """An opening with a flat round head: its corner points, from the lower left one on."""
    c, half, rise = (s0 + s1) / 2, (s1 - s0) / 2, min(1.0, z1 - z0 - 0.4)
    head = [(c + half * math.cos(math.pi * k / n), z1 - rise + rise * math.sin(math.pi * k / n))
            for k in range(n + 1)]  # fmt: skip
    return [(s0, z0), (s1, z0), *head]


def opening(w, s0, s1, z0, z1, mat, bars=(), rail=None):
    """A shop's glass under a flat round head, in a ring of stones."""
    ring = vault(s0, s1, z0, z1)
    w.m.poly([w.at(*q, 0.03) for q in ring], w.mats[mat])
    wide = vault(s0 - 0.28, s1 + 0.28, z0, z1 + 0.28)
    for a, b, c, d in zip(ring[1:], wide[1:], wide[2:] + wide[:1], ring[2:] + ring[:1],
                          strict=False):  # fmt: skip
        w.m.poly([w.at(*q, 0.14) for q in (a, b, c, d)], w.mats["stone"])
        w.m.poly([w.at(*a, 0.03), w.at(*a, 0.14), w.at(*d, 0.14), w.at(*d, 0.03)], w.mats["stone"])
        w.m.poly([w.at(*b, 0.14), w.at(*b), w.at(*c), w.at(*c, 0.14)], w.mats["stone"])
    foot = z1 - min(1.0, z1 - z0 - 0.4)
    for s in bars:
        w.slab(s - 0.04, s + 0.04, z0, foot + 0.1, 0.08, "dark")
    if rail:
        w.slab(s0, s1, rail, rail + 0.12, 0.09, "dark")


def shops(m, p, low, top):
    """The side on Broad Street: from the corner to the north a cafe under a blue sign, an art
    studio under a long white box, a house door, a shop under a black awning with a timber deck
    before it, and a restaurant in a dark arch; a stone cornice with a row of lamps over them."""
    a, b = (44.09, 375.45), (48.72, 402.22)
    names = {"stone": looks.material("concrete", "#b3a995"), "dark": looks.paint("#232527"),
             "glass": ("glass", "window", "#2b3640"), "cream": looks.paint("#ded6c6"),
             "blue": looks.paint("#4570a8"), "white": looks.paint("#efeee9"),
             "red": looks.paint("#b23a2e"), "orange": looks.paint("#cf7a2c"),
             "green": looks.paint("#a9b63c"), "teal": looks.paint("#3f7f94"),
             "timber": looks.paint("#4a3f36", "wood"), "pale": looks.paint("#c9ced0"),
             "trim": looks.paint("#b5ab97"), "plum": looks.paint("#7d4a63")}  # fmt: skip
    w = Wall(m, a, b, names)
    z = [p.z(*w.at(s, 0, 0.5)[:2]) for s in (2, 9, 15, 18.3, 24)]
    line = low + 3.98
    for z0, z1, out in ((0.0, 0.2, 0.2), (0.2, 0.42, 0.34), (0.42, 0.55, 0.42)):  # the cornice
        w.slab(0, w.len, line + z0, line + z1, out, "trim")
    # the cafe
    opening(w, 0.75, 4.85, z[0] + 0.55, line - 0.62, "glass", (2.8,), z[0] + 2.35)
    c = 2.8
    w.slab(c - 1.75, c + 1.75, line - 0.42, line + 0.3, 0.46, "blue", back=0.2)
    write(w, "Sweet Trail", 0.33, c - 0.1, line - 0.08, "white", 0.48, 0.85, face="DejaVu Serif")
    write(w, "VEGAN CAFE", 0.1, c + 1.05, line - 0.3, "white", 0.48)
    # the studio: three panes between piers of stone, paintings on the glass, the long box
    s0, s1 = 5.5, 13.6
    w.flat(s0, s1, z[1] + 0.5, z[1] + 2.75, "glass", 0.03)
    w.slab(s0, s1, z[1] - 0.3, z[1] + 0.5, 0.08, "dark")
    for s in (s0, 7.95, 10.6, s1 - 0.35):
        w.slab(s, s + 0.4, z[1] - 0.3, z[1] + 2.8, 0.16, "stone")
    for s in (6.3, 9.2, 11.6, 12.3):
        w.slab(s - 0.03, s + 0.03, z[1] + 0.5, z[1] + 2.75, 0.07, "dark")
    for n, (s, h, r) in enumerate(((8.75, 1.75, 0.42), (9.8, 1.2, 0.36), (8.6, 0.95, 0.3),
                                   (9.75, 2.2, 0.32), (12.75, 1.8, 0.3))):  # fmt: skip
        for k in range(8):  # flowers in the colours of stained glass
            t = [math.tau * (k + e) / 8 for e in (0.0, 0.5, 1.0)]
            ring = [(s, h)] + [(s + r * e * math.cos(q), h + r * e * math.sin(q))
                               for q, e in zip(t, (0.75, 1.0, 0.75), strict=True)]  # fmt: skip
            w.m.poly([w.at(x, z[1] + y, 0.06) for x, y in ring],
                     w.mats[("orange", "plum", "teal", "green")[(n + k % 2 * 2) % 4]])  # fmt: skip
        w.flat(s - 0.08, s + 0.08, z[1] + h - 0.08, z[1] + h + 0.08, "cream", 0.08)
    foot = z[1] + 2.75
    w.slab(s0 - 0.1, s1 - 1.75, foot, foot + 0.85, 0.5, "white")
    w.slab(s1 - 1.75, s1 + 0.1, foot - 0.02, foot + 1.0, 0.56, "cream")
    where = s0 + 0.35
    for text, mat in (("LOV", "red"), ("LEE", "plum"), ("ART", "orange"), ("STUDIO", "green")):
        wide = word(text, 0.36)[1] * 0.92
        write(w, text, 0.36, where + wide / 2, foot + 0.36, mat, 0.52, 0.92)
        where += wide + 0.05
    write(w, "where creativity is expressed beyond the brush", 0.1, s0 + 3.0, foot + 0.12, "teal",
          0.52, bold=False)  # fmt: skip
    for k, text in enumerate(("PARTIES", "CAMPS", "CLASSES", "EVENT SPACE")):
        write(w, text, 0.125, s1 - 0.83, foot + 0.74 - 0.21 * k, "red", 0.58)
    # the door of the house
    opening(w, 14.3, 15.75, z[2], line - 0.6, "dark")
    w.flat(14.6, 15.45, z[2] + 0.1, z[2] + 2.2, "glass", 0.05)
    # the shop under the black awning and its deck
    opening(w, 16.6, 20.3, z[3] + 0.3, line - 0.7, "glass", (17.7, 19.2), z[3] + 2.3)
    w.flat(17.8, 19.1, z[3] + 0.9, z[3] + 2.2, "pale", 0.05)
    curve = [(0.62 * math.sin(math.pi / 2 * k / 4), line - 0.45 - 1.15 *
              (1 - math.cos(math.pi / 2 * k / 4))) for k in range(5)]  # fmt: skip
    for (o0, za), (o1, zb) in zip(curve, curve[1:], strict=False):
        ring = [w.at(16.3, zb, o1), w.at(20.6, zb, o1), w.at(20.6, za, o0), w.at(16.3, za, o0)]
        m.poly(ring, names["dark"])
        m.poly(ring[::-1], names["dark"])
    for s in (16.3, 20.6):
        ring = [w.at(s, line - 1.6), *(w.at(s, q, o) for o, q in curve)]
        m.poly(ring, names["dark"])
        m.poly(ring[::-1], names["dark"])
    write(w, "STRONG", 0.46, 18.45, line - 1.52, "white", 0.65, 0.72)
    s0, s1, deck = 16.4, 20.5, z[3]
    w.slab(s0, s1, deck - 0.2, deck + 0.14, 1.3, "timber")
    for k in range(4):
        s = s0 + 0.05 + (s1 - s0 - 0.1) * k / 3
        w.slab(s - 0.05, s + 0.05, deck + 0.14, deck + 0.88, 1.3, "timber", back=1.2)
    for h in (0.45, 0.8):
        w.slab(s0, s1, deck + h, deck + h + 0.12, 1.27, "timber", back=1.23)
    # the restaurant
    opening(w, 21.75, 25.9, z[4] + 0.2, line - 0.42, "dark", (), None)
    for s in (22.1, 23.45, 24.8):
        w.flat(s, s + 1.05, z[4] + 0.65, z[4] + 2.2, "glass", 0.05)
    w.slab(22.35, 25.35, line - 1.22, line - 0.74, 0.12, "dark")
    write(w, "MANOUCHE", 0.36, 23.85, line - 1.16, "pale", 0.14, 0.8)
    for k in range(10):  # lamps on bent arms
        s = 14.9 + 1.18 * k
        x, y, q = w.at(s, line + 0.6, 0.05)
        x1, y1, _ = w.at(s, 0, 0.62)
        furniture.beam(m, (x, y, q), (x1, y1, q + 0.08), 0.014, names["dark"])
        for r, z0, z1 in ((0.09, -0.12, -0.04), (0.05, -0.04, 0.08)):
            m.prism(garden.ring_of((x1, y1), r), q + z0, q + z1, names["dark"], bottom=True)
    for k in range(9):  # small points on the parapet
        s = 0.35 + (w.len - 0.7) * k / 8
        ends = ((-0.16, -0.3), (-0.16, 0.02), (0.16, 0.02), (0.16, -0.3))
        q = [w.at(s + i, 0, j)[:2] for i, j in ends]
        c = w.at(s, 0, -0.14)[:2]
        m.box(c, w.u, (0.16, 0.16), top - 0.05, top + 0.3, names["trim"])
        for e, f in zip(q, [*q[1:], q[0]], strict=True):
            m.poly([(*f, top + 0.3), (*e, top + 0.3), (*c, top + 0.85)], names["trim"])


def footprint():
    from shapely.geometry import Polygon

    return Polygon(
        [
            P0,
            P1,
            (44.09, 375.45),
            (48.72, 402.22),
            (35.33, 404.55),
            (33.71, 400.53),
            (21.35, 406.03),
            (19.18, 402.54),
            (10.98, 407.08),
        ]
    )


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    low, top = b["low"], b["body"][0][1]
    (a0, a1), (b0, b1), (c0, _) = COURTS
    west = [
        at(0, 0),
        at(a0, 0),
        at(a0, DEEP),
        at(a1, DEEP),
        at(a1, 0),
        at(b0, 0),
        at(b0, DEEP),
        at(b1, DEEP),
        at(b1, 0),
        at(c0, 0),
        at(c0, DEEP),
        at(CUT, DEEP),
        at(CUT, 26.45),
        (35.33, 404.55),
        (33.71, 400.53),
        (21.35, 406.03),
        (19.18, 402.54),
        (10.98, 407.08),
    ]
    east = [
        at(CUT, DEEP),
        at(COURTS[2][1], DEEP),
        at(COURTS[2][1], 0),
        P1,
        (44.09, 375.45),
        (48.72, 402.22),
        at(CUT, 26.45),
    ]
    front = (U[1], -U[0])
    mats = looks.mats(*LOOK["wall"], LOOK["trim"], "#3a3a3c", LOOK["frame"], None)
    mats |= {
        "sill": looks.paint(LOOK["sill"]),
        "door": looks.paint(LOOK["door"], "metal"),
        "head": looks.material("brick", "#927750"),
    }
    cut = {at(CUT, DEEP), at(CUT, 26.45)}
    for ring, look in ((west, WEST), (east, CORNER)):
        body = fronts.Block(m, [*ring, ring[0]], low, top, look, mats, front)
        body.build(
            lambda a, c: [] if {a, c} == cut else [(a, c, None)],
            lambda a, c: min(p.z(*a), p.z(*c)) - 0.3,
            2,
            True,
        )
        town.roof(
            m,
            ring,
            top - LOOK["parapet"],
            top,
            ("concrete", "roof_3d4046", "#3d4046"),
            mats["trim"],
        )
    stone, trim = looks.material(*STONE), mats["trim"]
    # piers at both ends of each front, a point on each
    ends = [0.0, *(s for c in COURTS for s in c), LONG]
    for n, s in enumerate(ends):
        s += 0.32 if n % 2 == 0 else -0.32
        c = at(s, 0.05)
        foot = p.z(*c) - 0.3
        m.box(c, U, (0.36, 0.25), foot, foot + 0.8, trim)
        m.box(c, U, (0.3, 0.2), foot + 0.8, top + 0.35, stone)
        m.box(c, U, (0.38, 0.28), top + 0.35, top + 0.5, trim, bottom=True)
        q = [
            at(s + i, 0.05 + j) for i, j in ((-0.28, -0.2), (0.28, -0.2), (0.28, 0.2), (-0.28, 0.2))
        ]
        for e, f in zip(q, [*q[1:], q[0]], strict=True):
            m.poly([(*e, top + 0.5), (*f, top + 0.5), (*c, top + 1.35)], trim)
    shops(m, p, low, top)
    # the way in between the third front and the corner: one floor of stone with a round-headed door
    s0, s1 = COURTS[2]
    shape = [at(s0, 0.35), at(s1, 0.35), at(s1, DEEP), at(s0, DEEP)]
    look = LOOK | {
        "walls": {"1": STONE},
        "wall": STONE,
        "levels": [0.0],
        "parapet": 0.4,
        "bands": [],
        "windows": {"front": {"1": [[0.5, "arch", {"w": 1.7, "h": 3.3, "sill": 0.02}]]}},
    }
    mid = fronts.Block(m, [*shape, shape[0]], low, low + 4.7, look, mats | {"wall": stone}, front)
    mid.build(
        lambda a, c: [(a, c, None)] if a == shape[0] else [], lambda a, c: p.z(*a) - 0.3, 2, True
    )
    town.roof(m, shape, low + 4.3, low + 4.7, ("concrete", "roof_3d4046", "#3d4046"), trim)
