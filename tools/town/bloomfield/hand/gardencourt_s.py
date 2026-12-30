"""The middle block of the garden apartments of 1946: five wings of two floors under gabled roofs
round two courts, red-brown brick with white boards in the gables and white door surrounds, seen in
the street in 2026, with a front to the car park and the drive in the west too. The plan has only
its outline, and a look with `parts` needs a house that the scan has measured, so the wings stand
here as parts of a houses.House.
UNVERIFIED: the windows, the doors but the one in the west; the wings, their roofs, the gable of the
middle wing and the places of the other doors follow the outline, the aerial of 2020 (paved pads)
and the measured blocks beside it."""

import houses
import looks
from facade import Wall
from shapely import affinity
from shapely.geometry import box
from shapely.ops import unary_union

ID = "1285862683"
AT, TURN = [551.677, 371.193], [0.15749, 0.98752]
BOARDS = ["boards", "#e9e6dd"]
DOOR = {"light": 0.62, "surround": "#efece4"}
# at the west side: single windows, the small ones of the wing beside the car park
WEST = [0.04, 0.09, 0.21, 0.41, 0.46, 0.52, 0.57, 0.69, 0.745, 0.8, 0.91, 0.96]
SMALL = [0.365, 0.615]
WAYS = [0.154, 0.298, 0.854]  # its doors: the second was seen, the others are paved in the aerial
CRAWL = [2.5, 6.0, 9.5, 13.0, 16.5, 19.5]  # openings low in the wall beside the car park, metres
EAST = [
    *([at, "sash"] for at in (0.024, 0.119, 0.214, 0.31, 0.405, 0.595, 0.69, 0.786, 0.881, 0.976)),
    *([at, "pair"] for at in (0.071, 0.166, 0.262, 0.357, 0.452, 0.548, 0.643, 0.738, 0.833)),
    [0.929, "pair"],
]
STOOP = {"kind": "stoop", "hood": False, "wide": 1.9, "deep": 1.2}
LOOK = {
    "base": ["brick", "#855040"],
    "base_high": 0.42,
    "bay": 3.3,
    "chimneys": [],
    "door": "#6d7f7f",
    "dormers": [
        {"side": "front", "at": 0.51, "wide": 6.0, "high": 0.05, "back": 0, "roof": "gable",
         "windows": 0, "colors": {"wall": BOARDS}}
    ],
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
        STOOP | {"at": 0.51},
        *(STOOP | {"side": "back", "at": at, "rail": True} for at in WAYS),
    ],
    "rail": "#26282a",
    "roof": "#74787c",
    "sills": True,
    "trim": "#ece9e0",
    "unverified": ["parts", "windows", "porches", "dormers"],
    "wall": ["brick", "#8d5543"],
    "walls": {"gable": BOARDS},
    "window": "sash",
    "windows": {
        "front": {
            "1": [*EAST, [0.51, "door", DOOR | {"head": "pediment"}]],
            "2": [*EAST, [0.51, "small"]],
        },
        "back": {
            "1": [
                *([at, "sash"] for at in WEST),
                *([at, "small"] for at in SMALL),
                *([at, "door", DOOR] for at in WAYS),
            ],
            "2": [*([at, "sash"] for at in sorted(WEST + WAYS)), *([at, "small"] for at in SMALL)],
        },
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
    h = houses.House(m, row, looks.home_mats(row, LOOK), p.z)
    with m.inferred(looks.guessed(row, LOOK).__contains__):
        h.build(2)
    p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
    w = Wall(m, *(h.xy(*q) for q in h.parts[2].side("n")), h.mats)
    with m.inferred():
        for s in CRAWL:
            w.flat(s - 0.33, s + 0.33, h.low + 0.06, h.low + 0.36, "sill", 0.012)
            w.flat(s - 0.27, s + 0.27, h.low + 0.11, h.low + 0.31, "iron", 0.02)
