"""The shop row at the south end of the block on Bloomfield Avenue: the kit's flat building from its
look (looks/-1_-3.json), and at its right end the house of three floors that the plan holds in the
same outline, from the look below. Seen in the street, view of 2025. UNVERIFIED: how wide the higher
house is, its back, its roof."""

import copy
from pathlib import Path

import build as town
import looks
from shapely.geometry import Polygon

ID = "786603416"
RING, TOP = [(-54.79, -400.3), (-43.21, -409.17), (-40.1, -400.5), (-48.35, -391.4)], 9.6
LOW = [(-40.15, -380.07), (-48.35, -391.4), (-40.1, -400.5), (-33.48, -382.19)]  # the salon
CREAM, BLACK, RED = ["stucco", "#e2d6bd"], "#1f2021", ["brick", "#7a4636"]
ROW = [[0.1, "sash"], [0.27, "sash"], [0.5, "triple"], [0.73, "sash"], [0.9, "sash"]]
HIGH = {
    "front": "nw", "floors": 3, "base_high": 3.6, "wall": ["stucco", "#c9ae88"], "trim": "#e9e4d6",
    "frame": "#efeee8", "roof": "#55575a", "door": "#5a3a2a", "panes": [1, 1, 1, 1],
    "heads": "none", "parapet": 0.5, "cornices": [{"kind": "cap", "color": "#6a4a38"}],
    "windows": {"front": {"1": [], "+": ROW}, "left": [], "right": [],
                "back": {"1": [[0.5, "door"]], "+": 3}},
    "pilasters": [{"at": [0, 1], "wide": 0.6, "out": 0.05, "from": 3.7, "wall": CREAM}],
    "shops": [
        {"from": 0.02, "to": 0.84, "doors": [0.16], "sill": 0.5, "pane": 1.6, "frame": BLACK,
         "base": RED, "awning": {"kind": "slope", "color": BLACK, "high": 0.9, "deep": 1.1}},
        {"from": 0.86, "to": 0.99, "doors": [], "stairs": [0.5], "closed": True}],
    "src": ["seen in the street, view of 2025"],
    "unverified": ["roof", "windows.back"],
}  # fmt: skip


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    rows = ((LOW, b["low"] + known["top"], known), (RING, b["low"] + TOP, HIGH))
    for ring, top, says in rows:  # each knows the other as its neighbour: no wall is there twice
        one = copy.deepcopy(b) | {"body": [[ring, top]]}
        near = [(Polygon(q), t) for q, t, _ in rows if q is not ring]
        town.block(m, p, one, says, looks.of(one, says), near, road, 2)
