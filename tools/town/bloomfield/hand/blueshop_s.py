"""The blue house behind a one-storey shop on Broad Street: two bodies, each with walls of its own.
The look of the building (looks/0_3.json) is that of the house; the shop's is here. A look has one
`walls` for each side and `shops` for each wall that looks to the front, so one look cannot say
both.

The shop's red brick front, its pale painted side with one small high window near the rear, and the
awning are from the photograph of 25 September 2021 that the look names; the places are from the
scan.
UNVERIFIED: the shop front itself, its door, the walls that the photograph does not show."""

from pathlib import Path

import houses
import looks
from shapely.geometry import Point, Polygon

ID = "s128_548"
SHOP = [[1.0, 9.2, 1.0, 11.5, "flat", 4.0, 0.0]]
RED, PALE = ["brick", "#7b4335"], ["stucco", "#d3d4d1"]
SAYS = {
    "front": "w",
    "chimneys": [],
    "dormers": [],
    "wall": PALE,
    "walls": {"front": RED},
    "base": ["concrete", "#b4b3ae"],
    "trim": "#8b6a5c",
    "frame": "#e6e4dd",
    "roof": "#6f6d6a",
    "door": "#d9d8d2",
    "panes": [1, 1, 1, 1],
    "porches": [{"kind": "none"}],
    "windows": {
        "front": {"1": []},
        "right": {"1": []},
        "back": {"1": []},
        "left": {"1": [[0.2, "small", {"w": 0.8, "h": 0.75, "sill": 2.1}]]},
    },
    "shops": [
        {
            "from": 0.03,
            "to": 0.97,
            "doors": [0.5],
            "wall": RED,
            "base": RED,
            "sill": 0.8,
            "head": 2.6,
            "sign": {"color": "#6a5a4c", "high": 0.6},
            "awning": {"kind": "slope", "color": "#7a6a58", "deep": 1.1, "high": 0.8},
        }
    ],
    "unverified": ["shops", "door", "roof", "base"],
}


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    house, road = looks.table(Path(__file__).parent.parent)[ID], p.shape("road")
    shop = {k: b[k] for k in ("id", "low", "at", "turn", "use")} | {"parts": SHOP}
    detail = p.own.detail(Polygon(b["body"][0][0]))
    for row, known in ((b, house), (looks.shaped(shop, SAYS, 1950), SAYS)):
        h = houses.House(
            m, row, looks.home_mats(row, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        with m.inferred(looks.guessed(row, known).__contains__):
            h.build(detail)
        if known is SAYS and h.doorway:
            p.homes.append((ID, *h.doorway))
        p.fronts += h.fronts


def footprint():
    """The ground under both bodies; the look's `parts` are the house alone."""
    import json

    import build as town
    from shapely.ops import unary_union

    here = Path(__file__).parent.parent
    b = next(q for q in json.loads((here / "plan.json").read_text())["buildings"] if q["id"] == ID)
    parts = looks.table(here)[ID]["parts"]
    return unary_union([town.footprint(b | {"parts": q}) for q in (parts, SHOP)])
