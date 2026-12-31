"""The row houses at the east edge of the town, of which the plan has only the western half: a
block of three floors with its wide front to the street, and behind it a row of two floors with
three steep gables to the drive (seen in the street, October 2026, and from the air). The front
block is the kit's house from its look (looks/3_-1.json). Outline and roofs: the scan of 2023.
UNVERIFIED: the doors of the row behind."""

from pathlib import Path

import build as town
import houses
import looks
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

ID = "s557_-110"
AT, TURN, LOW = [560.47, -126.8], [0.00088, 1.0], 38.34
WALL = ["siding", "#8d979f"]
GABLES = [(27.45, 0.147), (22.3, 0.472), (17.3, 0.786)]  # the middle of each, its share
BEHIND = {
    "front": "w",
    "year": 2009,
    "wall": WALL,
    "trim": "#ecebe6",
    "door": "#ebe9e3",
    "roof": "#7b7166",
    "base_high": 0.2,
    "panes": [3, 2, 3, 2],
    "parts": [[13.9, 29.8, -4.5, 6.9, "ridge_x", 6.1, 0.8]]
    + [[x - 2.4, x + 2.4, 2.9, 7.2, "ridge_y", 6.1, 0.85] for x, _ in GABLES],
    "chimneys": [],
    "dormers": [],
    "porches": [{"kind": "none"}],
    "pents": [{"side": "front", "from": 0.0, "to": 1.0, "z": 3.1, "deep": 0.8, "rise": 0.5}],
    "windows": {
        "front": {
            "1": [q for _, s in GABLES
                  for q in ([s - 0.08, "door", {"light": 0.3}], [s + 0.06, "pair"])],
            "2": [[s, "sash"] for _, s in GABLES],
            "attic": [],
        },
        "left": {"1": [], "2": [[0.5, "sash"]], "attic": []},
        "right": {"1": [], "2": [], "attic": []},
        "back": {"1": "3 pair", "2": "3 pair", "attic": []},
    },
    "unverified": ["door", "windows.left", "windows.right", "windows.back"],
}  # fmt: skip


def rows():
    row = {"id": ID, "low": LOW, "at": AT, "turn": TURN, "use": "house"}
    for said in (looks.table(Path(__file__).parent.parent)[ID], BEHIND):
        yield looks.shaped(row | {"parts": said["parts"]}, said, 2009), said


def footprint():
    return unary_union([town.footprint(b) for b, _ in rows()])


def build(m, p):
    road = p.shape("road")
    for b, said in rows():
        near = lambda x, y: road.distance(Point(x, y))  # noqa: E731
        h = houses.House(m, b, looks.home_mats(b, said), p.z, near)
        q = said["parts"][0]
        ring = [h.xy(*c) for c in ((q[0], q[2]), (q[1], q[2]), (q[1], q[3]), (q[0], q[3]))]
        with m.inferred(looks.guessed(b, said).__contains__):
            h.build(p.own.detail(Polygon(ring)))
        if h.doorway:
            a, c, *doors = h.doorway  # a walk only where the plan has ground
            h.doorway = [a, c, *(q for q in doors if q[0] < p.x1 - 1)]
            p.homes.append((ID, *h.doorway))
        p.fronts += h.fronts
        if said is not BEHIND:  # the tall concrete foot of the wall to the drive
            (a, y), (c, _) = h.main.side("n")
            foot = min(h.ground(*h.xy(x, y)) for x in (a, c)) - 0.3
            m.box(h.xy((a + c) / 2, y), h.u, (abs(a - c) / 2, 0.05), foot, h.low + 0.9,
                  looks.paint("#a9a59b"))  # fmt: skip
