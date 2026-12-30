"""Three wooden houses on Spruce Street that the scan's outline joins to one: each is the kit's
house, with its own roofs, walls and doors. The roofs' places and heights are the scan's.
UNVERIFIED: walls, windows, doors, porches and colours."""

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
    {"parts": [[1.5, 11, 1, 12, "ridge_y", 5.86, 0.62]], "chimneys": [[6.2, 5.0, 10.3]],
     "wall": ["siding", "#c9cfcf"], "trim": "#f1efe8", "door": "#6a2d29", "panes": [1, 1, 1, 1],
     "storeys": 2,
     "windows": {"front": {"1": [[0.27, "pair"], [0.6, "door", {"light": 0.5}],
                                 [0.76, "door", {"light": 0.5}]],
                           "2": [[0.27, "pair"], [0.74, "sash"]], "attic": [[0.5, "pair"]]}},
     "porches": [{"kind": "open", "at": 0.5, "wide": 8.4, "deep": 2.4, "height": 3.25,
                  "roof": "hip", "posts": "round"}]},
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
        known = look | {"front": 280, "unverified": True}
        row = looks.shaped({k: v for k, v in b.items() if k != "dormers"}, known, 1890)
        home = houses.House(m, row, looks.home_mats(row, known), p.z,
                            lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        with m.inferred(lambda mat: True):
            home.build(p.own.detail(Point(x, y)))
        p.fronts += home.fronts
