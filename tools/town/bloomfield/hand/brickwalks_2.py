"""A white house with gambrel ends on Oak Street: the kit's house from its look (looks/2_1.json) and
the red brick walk to its door, which the kit lays in concrete. Seen in the street, view of 2025.
UNVERIFIED: the width of the walk and its course."""

import math
from pathlib import Path

import build as town
import houses
import looks
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ID = "s367_244"
RED = looks.material("brick", "#8b4a3b")
REACH = 24.0


def walk(m, p, h, wide):
    """Brick over the walk from the steps of a kit's house straight out to the pavement."""
    a, b, door = h.doorway[:3]
    d = math.dist(a, b)
    out = (b[1] - a[1]) / d, (a[0] - b[0]) / d
    ray = LineString([door, (door[0] + out[0] * REACH, door[1] + out[1] * REACH)])
    pave = p.laid.get("pave") or p.shape("pave")
    hit = ray.intersection(pave)
    if hit.is_empty:
        return
    end = ray.project(hit.interpolate(0) if hit.geom_type == "LineString" else hit.representative_point())
    print(ID, h.row["id"], "len", end, hit.geom_type)
    strip = LineString([door, ray.interpolate(end + 0.6)]).buffer(wide / 2, cap_style="flat")
    strip = strip.difference(unary_union([pave, *(Polygon(q).buffer(0) for q in h.fronts)]))
    for g in getattr(strip.segmentize(0.8), "geoms", [strip.segmentize(0.8)]):
        if g.area > 0.1:
            town.lay(m, g, RED, lambda x, y: p.z(x, y) + 0.025, p.up)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parent.parent)[ID]
    h = houses.House(m, b, looks.home_mats(b, known), p.z)
    h.build(2)
    p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
    with m.inferred():
        walk(m, p, h, 1.3)
