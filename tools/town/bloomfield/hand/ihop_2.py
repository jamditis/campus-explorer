"""The pancake house on Bloomfield Avenue: the kit's house as its look says it (looks/0_-4.json),
with a sign on the gable over its door and the white box in the roof near its left end (photographs
of July 2018). UNVERIFIED: the sign; its word is the plan's name; how far back the box goes."""

from pathlib import Path

import facade
import houses
import letters
import looks
from shapely.geometry import Point

ID = "1238387562"
GABLE = (10.5, 15.0)  # along the front, from the scan
BOX = (0.9, 7.6, 0.9, 4.6)


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    (x, y), (ux, uy), z = b["at"], b["turn"], b["low"] + 4.75
    with m.inferred(lambda mat: True):
        home = houses.House(m, b, looks.home_mats(b, known), p.z,
                            lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        home.build(p.own.detail(Point(x, y)))
        # the gable stands higher than the ridge behind it: its small wall over the back slope
        (x0, x1), at = GABLE, 3.95
        home.face([(x1, at, 8.0), (x0, at, 8.0), (x0, at, 8.39), ((x0 + x1) / 2, at, 9.74),
                   (x1, at, 8.39)], "wall")  # fmt: skip
        mats = {"sign": looks.paint("#3a55a8", "metal"), "ink": looks.paint("#eceae4", "metal")}
        a, c = ((x + ux * t, y + uy * t) for t in GABLE)
        w = facade.Wall(m, a, c, mats)
        w.slab(0.6, w.len - 0.6, z, z + 1.5, 0.05, "sign", back=-0.6)
        letters.write(w, "RESTAURANT", 0.5, w.len / 2, z + 0.32, "ink", 0.07)
        x0, x1, y0, y1, z0, z1 = *BOX, 4.0, 9.15
        ring = [home.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        white, dark = looks.material("stucco", "#e9e8e2"), looks.paint("#3a3d40", "metal")
        m.prism(ring, b["low"] + z0, b["low"] + z1, white)
        w = facade.Wall(m, ring[0], ring[1], {"dark": dark, "edge": looks.paint("#c9c8c2")})
        w.slab(-0.05, w.len + 0.05, b["low"] + z1, b["low"] + z1 + 0.12, 0.06, "edge", back=-3.0)
        w.flat(1.0, 1.6, b["low"] + 5.6, b["low"] + 6.1, "dark", 0.03)
        w.flat(2.6, 3.5, b["low"] + 5.0, b["low"] + 6.1, "dark", 0.03)
