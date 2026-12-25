"""Clove Road east of the small roundabout (blender/scripted/cloveeast): its width, its lines,
the walls that hold it over the lots to the north, the edge of the Overlook's east lot, and trees
that keep clear of the road."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402

AREA = SCRIPTED / "cloveeast"


def load(name):
    return json.loads((AREA / f"{name}.json").read_text(encoding="utf-8"))


def clear(ring, x, y):
    """The distance of a place from a ring's outline."""
    best = math.inf
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1], strict=True):
        ex, ey = bx - ax, by - ay
        n = ex * ex + ey * ey
        t = min(1.0, max(0.0, ((x - ax) * ex + (y - ay) * ey) / n)) if n else 0.0
        best = min(best, math.hypot(ax + t * ex - x, ay + t * ey - y))
    return best


class Cloveeast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.foot = load("road"), load("footprint")
        cls.by_name = {s["name"]: s for s in cls.plan["surfaces"]}
        ring = geom.expand(cls.by_name["ce Clove Road"]["ring"], True)
        cls.road = [(p[0], p[1]) for p in ring]

    def test_the_road_has_the_width_of_the_aerials(self):
        lines = {m["name"]: m for m in self.plan["markings"]}
        centre = [tuple(p[:2]) for p in lines["ce centre line left"]["path"]]
        for x, y in centre:
            if 95 < x < 285:  # two lanes: from 5.5 m in the bend to 9 m at the walk's strip
                self.assertTrue(geom.inside(self.road, x, y), (x, y))
                self.assertGreater(clear(self.road, x, y), 2.3, (x, y))
                self.assertLess(clear(self.road, x, y), 4.6, (x, y))

    def test_every_line_lies_on_the_asphalt(self):
        asphalt = [s["ring"] for s in self.plan["surfaces"] if s["kind"] == "asphalt"]
        paved = [[p[:2] for p in geom.expand(ring, True)] for ring in asphalt]
        for m in self.plan["markings"]:
            for p in m.get("path", m.get("line", [])):
                self.assertTrue(any(geom.inside(r, *p[:2]) for r in paved), (m["name"], p))

    def test_the_walls_are_as_high_as_measured(self):
        # the ground on the wall's upper side in the laser scan of 2017
        tops = {
            "ce hotel wall": [((82.3, 1365.8), 92.3), ((129.0, 1343.3), 93.4)],
            "ce north wall": [((210.3, 1322.2), 96.6), ((244.0, 1322.3), 98.1)],
            "ce lot wall": [((379.2, 1300.1), 101.2), ((399.6, 1287.3), 101.1)],
        }
        walls = {b["name"]: b for b in self.plan["buildings"] if b["style"] == "track_wall"}
        self.assertEqual(set(walls), set(tops))
        for name, spots in tops.items():
            line = walls[name]["line"]
            for (x, y), z in spots:
                near = min(line, key=lambda p: math.dist(p[:2], (x, y)))
                self.assertLess(math.dist(near[:2], (x, y)), 0.2)
                self.assertTrue(z - 0.1 < near[3] < z + 0.6, (name, near, z))
                self.assertGreater(near[3] - near[2], 2.0)

    def test_the_mouth_of_the_lot_lies_where_the_aerials_show_it(self):
        ring = {
            n: [p[:2] for p in geom.expand(self.by_name[f"ce {n}"]["ring"], True)]
            for n in ("island at the east lot", "lawn at the mouth of the east lot", "oval lawn")
        }
        for n, on in (
            ("island at the east lot", ((310, 1294), (322, 1290), (298, 1278), (301, 1268.5))),
            ("lawn at the mouth of the east lot", ((323, 1303), (343.5, 1288.8), (346, 1303))),
            ("oval lawn", ((292.5, 1297),)),
        ):
            for p in on:
                self.assertTrue(geom.inside(ring[n], *p), (n, p))
        # a car goes round the oval, into the lot and along both edges of the island
        for p in ((297, 1290), (301, 1298), (319, 1298), (327, 1294), (322, 1287.8), (313.5, 1284)):
            self.assertFalse(any(geom.inside(q, *p) for q in ring.values()), p)

    def test_a_guard_rail_stands_beside_the_arm(self):
        rail = next(f for f in self.plan["fences"] if f["kind"] == "rail_beam")
        for x, y in rail["path"]:
            self.assertFalse(geom.inside(self.road, x, y), (x, y))
            self.assertLess(clear(self.road, x, y), 0.6, (x, y))
        # the beam is on its path's left side, so the road lies there
        (ax, ay), (bx, by) = rail["path"][:2]
        n = math.dist((ax, ay), (bx, by))
        self.assertTrue(geom.inside(self.road, ax - (by - ay) / n, ay + (bx - ax) / n))

    def test_the_lot_does_not_run_down_the_bank(self):
        for x, y, z in self.plan["fields"]["lothigh"]:
            self.assertGreater(z, 100.4, (x, y))

    def test_no_tree_stands_on_the_road(self):
        ring = [p[:2] for p in self.foot["footprint"]]
        for t in load("planting")["points"]:
            x, y = t["at"][:2]
            self.assertTrue(geom.inside(ring, x, y), t["name"])
            self.assertFalse(geom.inside(self.road, x, y), t["name"])
            self.assertGreater(clear(self.road, x, y), 1.0, t["name"])

    def test_the_volume_takes_trees_only(self):
        for v in self.foot["supersede"]["volumes"]:
            for name in ("SW_ground_overlook", "OV_lot_E", "Fence"):
                self.assertTrue(any(re.search(k, name) for k in v["keep"]), name)
            self.assertFalse(any(re.search(k, "Tree_Red_maple") for k in v["keep"]))


if __name__ == "__main__":
    unittest.main()
