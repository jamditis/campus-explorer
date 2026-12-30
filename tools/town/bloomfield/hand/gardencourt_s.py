"""The middle block of the garden apartments of 1946: five wings of two floors under gabled roofs
round two courts. The plan has only its outline, and a look with `parts` needs a house that the scan
has measured, so the wings stand here as parts of a houses.House. UNVERIFIED: wall, windows, doors;
the wings and their roofs follow the outline, the aerial of 2020 and the measured blocks beside
it."""

import houses
import looks
from shapely import affinity
from shapely.geometry import box
from shapely.ops import unary_union

ID = "1285862683"
AT, TURN = [551.677, 371.193], [0.15749, 0.98752]
LOOK = {
    "bay": 3.3,
    "chimneys": [],
    "door": "#2f4236",
    "front": "e",
    "panes": [1, 1, 1, 1],
    "parts": [
        [47.64, 68.79, 0.0, 8.49, "ridge_x", 5.7, 0.62],
        [42.36, 50.96, 8.26, 25.35, "ridge_y", 5.7, 0.62],
        [24.52, 45.58, 24.85, 33.74, "ridge_x", 5.7, 0.62],
        [18.53, 27.59, 10.2, 26.36, "ridge_y", 5.7, 0.62],
        [0.0, 21.0, 1.56, 10.27, "ridge_x", 5.7, 0.62],
    ],
    "porches": [
        {"at": 0.85, "deep": 1.2, "hood": True, "kind": "stoop", "roof": "gable", "wide": 1.9},
        {"at": 0.51, "deep": 1.2, "hood": True, "kind": "stoop", "roof": "gable", "wide": 1.9},
        {"at": 0.149, "deep": 1.2, "hood": True, "kind": "stoop", "roof": "gable", "wide": 1.9},
    ],
    "roof": "#63676a",
    "sills": True,
    "trim": "#ebe8df",
    "unverified": True,
    "wall": ["brick", "#94543f"],
    "window": "sash",
    "windows": {
        "front": {
            "1": [
                [0.024, "sash"],
                [0.071, "pair"],
                [0.119, "sash"],
                [0.214, "sash"],
                [0.262, "pair"],
                [0.31, "sash"],
                [0.357, "pair"],
                [0.405, "sash"],
                [0.452, "pair"],
                [0.548, "pair"],
                [0.595, "sash"],
                [0.643, "pair"],
                [0.69, "sash"],
                [0.738, "pair"],
                [0.786, "sash"],
                [0.881, "sash"],
                [0.929, "pair"],
                [0.976, "sash"],
                [0.85, "door", {"light": 0.5}],
                [0.51, "door", {"light": 0.5}],
                [0.149, "door", {"light": 0.5}],
            ],
            "2": [
                [0.024, "sash"],
                [0.071, "pair"],
                [0.119, "sash"],
                [0.214, "sash"],
                [0.262, "pair"],
                [0.31, "sash"],
                [0.357, "pair"],
                [0.405, "sash"],
                [0.452, "pair"],
                [0.548, "pair"],
                [0.595, "sash"],
                [0.643, "pair"],
                [0.69, "sash"],
                [0.738, "pair"],
                [0.786, "sash"],
                [0.881, "sash"],
                [0.929, "pair"],
                [0.976, "sash"],
                [0.85, "small"],
                [0.51, "small"],
                [0.149, "small"],
            ],
        }
    },
    "year": 1946,
}


def footprint():
    (x, y), (ux, uy) = AT, TURN
    wings = [box(r[0], r[2], r[1], r[3]).buffer(-0.45, join_style="mitre") for r in LOOK["parts"]]
    return affinity.affine_transform(unary_union(wings), [ux, -uy, uy, ux, x, y])


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    row = looks.shaped(b | {"at": AT, "turn": TURN, "parts": LOOK["parts"]}, LOOK, 1946)
    with m.inferred(looks.guessed(row, LOOK).__contains__):
        houses.House(m, row, looks.home_mats(row, LOOK), p.z).build(2)
