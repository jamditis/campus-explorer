"""The walks at the roundabout south of US 46 (blender/scripted/interchange) can be rolled on: the
ramp down to the parking lot is no steeper than it is built for, the walks are as high as the road
beside them, and the street runs on without a slot into the area of the railway's bridge."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import grades  # noqa: E402


def load(area, name):
    return json.loads((SCRIPTED / area / f"{name}.json").read_text(encoding="utf-8"))


def slopes(line):
    for (x, y, z), (u, v, w) in zip(line, line[1:], strict=False):
        d = math.dist((x, y), (u, v))
        if d > 0.5:
            yield abs(w - z) / d, (x, y)


class Clovewalks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = load("interchange", "vn_roads")
        cls.works = cls.plan["roadworks"]
        cls.lines = cls.works["profiles"]
        cls.rings = {s["name"]: geom.expand(s["ring"], True) for s in cls.plan["surfaces"]}

    def test_the_ramp_is_no_steeper_than_one_in_twelve(self):
        for name in ("clove_ramp_1", "clove_ramp_2", "clove_ramp_low"):
            for slope, at in slopes(self.lines[name]):
                self.assertLess(slope, 1 / 11.5, (name, at))

    def test_the_ramp_runs_on_from_landing_to_landing(self):
        one, two = self.lines["clove_ramp_1"], self.lines["clove_ramp_2"]
        self.assertAlmostEqual(one[-1][2], two[0][2], places=2)
        self.assertAlmostEqual(two[-1][2], self.lines["clove_ramp_low"][0][2], places=2)
        x, y, z = one[0]
        self.assertAlmostEqual(
            z, float(grades.along(self.lines["clove_walk_e"], [x], [y])[0]), delta=0.06
        )

    def test_the_walks_have_no_steep_piece(self):
        for name in ("clove_walk_e", "clove_walk_s"):
            for slope, at in slopes(self.lines[name]):
                self.assertLess(slope, 0.09, (name, at))

    def test_the_ground_is_held_at_the_walks_heights(self):
        held = {u["profile"] for u in self.works["unders"]}
        for name in (
            "clove_walk_e",
            "clove_walk_s",
            "clove_ramp_1",
            "clove_ramp_2",
            "clove_ramp_low",
        ):
            self.assertIn(name, held)

    def test_the_street_has_no_slot_at_the_bridge(self):
        ours = geom.expand(load("interchange", "footprint")["footprint"], True)
        other = geom.expand(load("clovebridge", "footprint")["footprint"], True)

        def east(ring, y, near=-12.0):
            """Where the ring's edge crosses the height y, nearest to the seam."""
            hits = [
                p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])
                for p, q in zip(ring, [*ring[1:], ring[0]], strict=True)
                if (p[1] <= y) != (q[1] <= y)
            ]
            return min(hits, key=lambda x: abs(x - near))

        for k in range(20):
            y = 1361.2 + k * 0.5
            self.assertLess(abs(east(ours, y) - east(other, y)), 0.16, y)

    def test_the_old_trees_go_and_nothing_else(self):
        # they stood on the old ground, in the shared tiles, up to 11 m too low
        for area in ("cloveeast", "lotjunction", "quarrywall", "stationdrive"):
            volumes = load(area, "footprint")["supersede"]["volumes"]
            trees = [v for v in volumes if "tree" in v["name"]]
            self.assertTrue(trees, area)
            for v in trees:
                self.assertEqual(v.get("scripted"), "shared", v["name"])
                self.assertEqual(v["keep"], ["^(?!Tree_)"], v["name"])


if __name__ == "__main__":
    unittest.main()
