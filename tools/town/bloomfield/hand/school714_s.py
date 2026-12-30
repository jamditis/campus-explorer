"""The corner of the school on Ridgewood Avenue that lies inside the plan. The plan has it as steps
along
the survey's grid; its walls run at 45 degrees to them. The outline here: the edges of the roof on
the aerial
of 2020; heights: the plan's. Walls, storeys and flat roof: the look (looks/-5_2.json) and its
sources.
The rest of the school lies west of the plan's edge."""

from pathlib import Path

import build as town
import looks
from shapely.geometry import LineString, Polygon

ID = "s-714_338"
# from the plan's edge along the front (southeast) to the corner, then along the parking lot
RING = [
    (-720.0, 325.2),
    (-705.8, 339.2),
    (-709.6, 343.4),
    (-708.4, 344.5),
    (-712.0, 348.5),
    (-713.2, 347.4),
    (-720.0, 354.9),
]


def footprint():
    return Polygon(RING)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    b = {k: v for k, v in b.items() if k not in ("parts", "dormers", "chimneys")}
    b["body"] = [[[list(q) for q in RING], b["body"][0][1]]]
    known = looks.table(Path(__file__).parent.parent)[ID]
    far = Polygon(RING).distance(LineString(p.own.ROUTE))
    town.block(
        m, p, b, known, looks.of(b, known), [], p.shape("road"), 2 if far < p.own.NEAR else 1
    )
