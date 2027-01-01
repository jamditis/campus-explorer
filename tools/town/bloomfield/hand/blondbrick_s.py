"""The apartments of about 1915 at Belleville Avenue and Broad Street, five floors of tan-brown
brick, and the lower brick building beside them that the plan holds in one outline with them; that
one is the kit's, from its look (looks/0_2.json). The apartments: floors from the Bloomfield Green
nomination; the brick, the pale stone bands, the fire stairs and the curved parapet as seen in the
street in October 2026; the rows of the front and the two fire stairs from the street notes.
UNVERIFIED: the windows of its other sides, the cap of the parapet and how high the curve rises."""

import math
from pathlib import Path

import build as town
import fronts
import houses
import looks

ID = "s93_377"
TOP = 18.9  # over `low`, from the scan
RING = [
    (75.7, 368.21),
    (97.99, 367.08),
    (98.17, 370.58),
    (98.6, 378.9),
    (92.59, 379.23),
    (92.78, 382.86),
    (98.77, 382.56),
    (99.27, 392.41),
    (79.93, 393.38),
    (78.9, 385.5),
    (77.0, 380.0),
]
SIDES = ["front", "left", "right"]
CURVE = [(0.3 + 0.4 * k / 12, 1.1 * math.sin(math.pi * k / 12)) for k in range(13)]
LOOK = {
    "wall": ["brick", "#b5946b"],
    "walls": {"1": ["brick", "#a98a64"]},
    "trim": "#d9d0bc",
    "frame": "#3c3835",
    "heads": "stone",
    "door": "#4a3b32",
    "floors": 5,
    "base_high": 3.7,
    "parapet": 0.8,
    "windows": {
        "front": {
            "1": [
                [0.07, "sash"],
                [0.2, "pair"],
                [0.36, "sash"],
                [0.5, "double", {"light": 0.7, "h": 2.4, "sill": 1.15}],
                [0.64, "sash"],
                [0.8, "pair"],
                [0.93, "sash"],
            ],
            "+": [
                [0.07, "sash"],
                [0.2, "pair"],
                [0.34, "sash"],
                [0.45, "sash"],
                [0.55, "sash"],
                [0.66, "sash"],
                [0.8, "pair"],
                [0.93, "sash"],
            ],
        },
        "left": [
            [0.07, "sash"],
            [0.2, "pair"],
            [0.35, "sash"],
            [0.5, "small"],
            [0.65, "sash"],
            [0.8, "pair"],
            [0.93, "sash"],
        ],
        "right": 4,
        "back": 6,
    },
    "bands": [
        {"floor": 2, "color": "#d9d0bc", "high": 0.35, "sides": SIDES},
        {"floor": 5, "color": "#d9d0bc", "high": 0.2, "sides": SIDES},
    ],
    "cornices": [{"kind": "cap", "color": "#d9d0bc", "sides": SIDES}],
    "parapets": [{"line": CURVE, "sides": ["left", "front"]}],
    "entrances": [
        {
            "at": 0.5,
            "wide": 3.0,
            "color": "#d9d0bc",
            "rail": "#eceae4",
            "portal": {"wide": 3.4, "high": 4.4, "color": "#ddd5c3", "cornice": 0.3},
        }
    ],
    "escapes": [
        {"side": "front", "at": 0.2, "wide": 3.4},
        {"side": "front", "at": 0.8, "wide": 3.4},
    ],
}


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    row, mats = looks.shaped(b, known, 1890), looks.home_mats(b, known)
    home = houses.House(m, row, mats, p.z)
    with m.inferred(looks.guessed(b, known).__contains__):
        home.build(2)
    if home.doorway:
        p.homes.append((ID, *home.doorway))
    p.fronts += home.fronts
    low, top = b["low"], b["low"] + TOP
    mats = looks.mats(*LOOK["wall"], LOOK["trim"], "#3a3a3c", LOOK["frame"], None)
    mats["door"] = looks.paint(LOOK["door"], "metal")
    with m.inferred(lambda mat: mat[1].startswith(("window", "trim", "door"))):
        body = fronts.Block(m, [*RING, RING[0]], low, top, LOOK, mats, (-0.05, -1.0))
        body.key = ID
        body.build(lambda a, c: [(a, c, None)], lambda a, c: min(p.z(*a), p.z(*c)) - 0.3, 2, True)
        town.roof(m, RING, top - 0.8, top, ("concrete", "roof_d7d7d7", "#d7d7d7"), mats["trim"])
