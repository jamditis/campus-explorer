"""The pancake house on Bloomfield Avenue: the kit's house as its look says it (looks/0_-4.json),
with the white box in its front slope (photographs of July 2018; its place, width and height from
the 2023 scan, which has a flat top there, and the 2020 aerial). No other
dormer stands on that slope.
UNVERIFIED: the low pale unit left of the box, which only the scan and the aerial show."""

from pathlib import Path

import facade
import houses
import looks
from shapely.geometry import Point

ID = "1238387562"
BOX = (10.5, 14.9, 0.0, 2.1)  # along the front and back from it, from the scan
UNIT = (7.6, 9.3, 1.0, 2.4)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    x, y = b["at"]
    with m.inferred(lambda mat: True):
        home = houses.House(m, b, looks.home_mats(b, known), p.z,
                            lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        home.build(p.own.detail(Point(x, y)))
        white, dark = looks.material("stucco", "#e9e8e2"), looks.paint("#3a3d40", "metal")
        edge = looks.paint("#c9c8c2")
        for (x0, x1, y0, y1), z0, z1, mat in ((BOX, 4.0, 9.5, white), (UNIT, 5.0, 7.5, edge)):
            ring = [home.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            m.prism(ring, b["low"] + z0, b["low"] + z1, mat)
        x0, x1, y0, y1 = BOX
        w = facade.Wall(m, home.xy(x0, y0), home.xy(x1, y0), {"dark": dark, "edge": edge})
        w.slab(-0.05, w.len + 0.05, b["low"] + 9.5, b["low"] + 9.75, 0.06, "dark", back=y0 - y1)
        w.slab(-0.05, w.len + 0.05, b["low"] + 4.0, b["low"] + 4.7, 0.12, "edge")
        w.flat(0.55, 1.05, b["low"] + 4.95, b["low"] + 5.5, "edge", 0.03)
        w.flat(1.7, 2.4, b["low"] + 4.9, b["low"] + 5.7, "dark", 0.03)
