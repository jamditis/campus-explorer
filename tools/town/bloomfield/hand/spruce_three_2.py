"""Three wooden houses on Spruce Street that the scan's outline joins to one: each is the kit's
house, with its own roofs, walls and doors. The roofs' places and heights are the scan's.
The southern one was seen in the street in 2025: dark blue-grey, a small gable in the middle of
its long roof, two chimneys, a porch under a pent roof. UNVERIFIED: its windows, door and posts, and
of the other two the walls, windows, doors, porches and colours."""

import json
from pathlib import Path

import houses
import looks
from shapely.affinity import affine_transform
from shapely.geometry import Point, box
from shapely.ops import unary_union

ID = "s437_215"
HOOD = {"kind": "stoop", "hood": True, "roof": "gable", "deep": 1.3}
THREE = [
    {"parts": [[1.5, 11, 1, 12, "ridge_x", 5.86, 0.56],
               [4.9, 7.7, 6.5, 12.2, "ridge_y", 5.86, 1.1]],
     "chimneys": [[2.6, 6.5, 10.2], [9.9, 6.5, 10.2]],
     "wall": ["siding", "#4f5d6b"], "trim": "#f1efe8", "door": "#6a2d29", "roof": "#7c7e80",
     "panes": [1, 1, 1, 1], "storeys": 2, "dormers": [],
     "windows": {"front": {"1": [[0.2, "sash"], [0.5, "door", {"light": 0.5}], [0.8, "sash"]],
                           "2": [[0.2, "sash"], [0.5, "sash"], [0.8, "sash"]],
                           "attic": [[0.5, "sash", {"w": 0.7, "h": 0.9, "sill": 0.1}]]}},
     "porches": [{"kind": "open", "at": 0.5, "wide": 9.2, "deep": 2.2, "height": 3.15,
                  "roof": "shed", "posts": "square"}],
     "src": "seen in the street, view of 2025",
     "unverified": ["trim", "door", "panes", "windows", "storeys"]},
    {"parts": [[20, 26.5, 4.5, 15, "ridge_y", 7.2, 0.74], [14, 20, 4.5, 15, "ridge_x", 7.0, 0.54],
               [13.8, 23.5, 1, 4.5, "flat", 4.73, 0]], "chimneys": [[17.75, 10.2, 10.6]],
     "wall": ["siding", "#e4d9bd"], "walls": {"gable": ["shingles", "#cfc09a"]},
     "trim": "#f2eee2", "door": "#3d4a42", "panes": [2, 1, 2, 1], "window": "tall", "storeys": 2,
     "windows": {"front": {"1": [[0.62, "door", {"light": 0.5}], [0.75, "door", {"light": 0.5}],
                                 [0.91, "tall"]],
                           "2": [[0.64, "tall"], [0.88, "tall"]],
                           "attic": [[0.26, "pair", {"w": 1.3, "h": 0.95, "sill": 0.75}]]}},
     "bays": [{"side": "front", "at": 0.26, "wide": 3.2, "deep": 0.8, "floors": [1, 2],
               "shape": "canted"}],
     "porches": [HOOD | {"at": 0.685, "wide": 3.2}]},
    {"parts": [[26.5, 37.5, 4, 11.5, "ridge_y", 4.03, 0.5], [26.5, 36, 1.5, 4, "flat", 3.6, 0]],
     "chimneys": [[35.7, 8.0, 6.7]], "wall": ["siding", "#efece0"], "trim": "#f3f1ea",
     "door": "#34465a", "roof": "#86705c", "panes": [3, 2, 1, 1], "shutters": "#43525c",
     "windows": {"front": {"1": [[0.2, "pair"], [0.5, "door"], [0.8, "pair"]],
                           "attic": [[0.5, "sash"]]}},
     "porches": [HOOD | {"at": 0.5, "wide": 2.2}]},
]  # fmt: skip


def footprint():
    """The ground under the walls, which stand in from the eaves."""
    plan = json.loads((Path(__file__).parents[1] / "plan.json").read_text())
    b = next(q for q in plan["buildings"] if q["id"] == ID)
    (x, y), (ux, uy) = b["at"], b["turn"]
    rows = [box(r[0], r[2], r[1], r[3]).buffer(-0.45, join_style="mitre")
            for look in THREE for r in look["parts"]]  # fmt: skip
    return affine_transform(unary_union(rows), [ux, -uy, uy, ux, x, y])


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    road, (x, y) = p.shape("road"), b["at"]
    for look in THREE:
        known = {"unverified": True} | look | {"front": 280}
        row = looks.shaped({k: v for k, v in b.items() if k != "dormers"}, known, 1890)
        home = houses.House(m, row, looks.home_mats(row, known), p.z,
                            lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        usual = looks.guessed(row, known)
        with m.inferred(lambda mat, look=look, usual=usual: "src" not in look or mat in usual):
            home.build(p.own.detail(Point(x, y)))
        p.fronts += home.fronts
