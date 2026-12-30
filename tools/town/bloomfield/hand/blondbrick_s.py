"""The apartments of about 1915 at Belleville Avenue and Broad Street, five floors of blond brick,
and the pink wooden
house beside them that the plan holds in one outline with them. The house is the kit's, from its
look
(looks/0_2.json; photograph of July 2018, Wikimedia Commons). The apartments: material and floors
from the
Bloomfield Green nomination; UNVERIFIED: their windows, bands and cornice."""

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
LOOK = {
    "wall": ["brick", "#cbb58a"],
    "walls": {"1": ["brick", "#c0a87c"]},
    "trim": "#d9d0bc",
    "frame": "#ecebe5",
    "heads": "stone",
    "door": "#4a3b32",
    "floors": 5,
    "base_high": 3.7,
    "parapet": 0.8,
    "windows": {
        "front": {
            "1": [
                [0.08, "sash"],
                [0.22, "pair"],
                [0.38, "sash"],
                [0.5, "double", {"light": 0.7, "h": 2.6}],
                [0.62, "sash"],
                [0.78, "pair"],
                [0.92, "sash"],
            ],
            "+": [
                [0.08, "sash"],
                [0.22, "pair"],
                [0.38, "sash"],
                [0.5, "small"],
                [0.62, "sash"],
                [0.78, "pair"],
                [0.92, "sash"],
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
    "cornices": [
        {
            "kind": "bracket",
            "color": "#cfc6b2",
            "high": 0.9,
            "deep": 0.55,
            "sides": ["front", "left"],
        }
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
        body.build(lambda a, c: [(a, c, None)], lambda a, c: min(p.z(*a), p.z(*c)) - 0.3, 2, True)
        town.roof(m, RING, top - 0.8, top, ("concrete", "roof_d7d7d7", "#d7d7d7"), mats["trim"])
