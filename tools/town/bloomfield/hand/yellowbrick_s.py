"""The yellow brick stores and apartments of 1928 at Belleville Avenue and Broad Street: four fronts
with narrow courts
between them, corner piers of buff stone with points over the parapet, a stone ground floor with
round-headed shop
windows at the corner. Seen from the west (photographs of November 2022 and July 2018, Wikimedia
Commons).
UNVERIFIED: the side at Broad Street but for the material, the back, the courts' depth (from the
aerial)."""

import math

import build as town
import fronts
import looks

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
R = [[0.04, "double", {"light": 0.75, "h": 2.6}]]
for a in (0.0, 0.27, 0.54):
    R += [
        [a + 0.145, "arch", {"w": 2.3, "h": 3.2, "sill": 0.45}],
        [a + 0.225, "door", {"light": 0.8, "h": 2.5}],
        [a + 0.305, "arch", {"w": 2.3, "h": 3.2, "sill": 0.45}],
    ]
R += [[0.94, "arch", {"w": 2.3, "h": 3.2, "sill": 0.45}]]
share = lambda s: (s - CUT) / (LONG - CUT)  # noqa: E731
CORNER = LOOK | {
    "walls": {"front.1": STONE, "right.1": STONE},
    "windows": {
        "front": {
            "1": [
                [share(33.2), "arch", {"w": 3.0, "h": 3.4, "sill": 0.45}],
                [share(37.3), "arch", {"w": 3.0, "h": 3.4, "sill": 0.45}],
                [share(40.6), "arch", {"w": 1.7, "h": 3.0, "sill": 0.45}],
            ],
            "+": [[share(33.4), "pair", {"h": 1.7}], [share(38.6), "sash", {"h": 1.7, "w": 1.1}]],
        },
        "right": {"1": R, "+": "9 pair"},
        "back": 4,
    },
    "bands": [
        LOOK["bands"][0],
        {"z": 4.0, "color": "#c3b69c", "high": 0.3, "out": 0.1, "sides": ["front", "right"]},
    ],
}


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
    # the blue sign over the corner shop, without its name
    m.box(
        at(39.6, -0.12),
        U,
        (2.0, 0.1),
        low + 4.2,
        low + 4.78,
        ("metal", "trim_2f4f8f", "#2f4f8f"),
        bottom=True,
    )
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
