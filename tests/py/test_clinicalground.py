"""The ground round the Center for Clinical Services (scripted/clinicalground): the way on wheels
to its doors, the ramp in three runs at the head building, and no thing twice."""

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402

HERE = SCRIPTED / "clinicalground"
TURN = math.radians(-43.85)


def world(s, u):
    """s runs along the front to the south-east, u into the building."""
    c, n = math.cos(TURN), math.sin(TURN)
    return -144.58 + s * c - u * n, 1446.60 + s * n + u * c


class ClinicalGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def level(self, name, s, u):
        """The height a surface has at a place of the building's frame."""
        x, y = world(s, u)
        found, ring = next(t for t in self.rings if t[0]["name"] == name)
        self.assertTrue(geom.inside(ring, x, y), f"{name} at {s}, {u}")
        return float(np.ravel(court_steps.Field(found["field"])(x, y))[0])

    def slopes(self, name, way):
        z = [self.level(name, *p) for p in way]
        return z, [
            abs(b - a) / math.dist(p, q) for a, b, p, q in zip(z, z[1:], way, way[1:], strict=False)
        ]

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["lot60", "village"])

    def test_the_foot_of_stair_and_ramp_meets_the_pad(self):
        """The stair of the main entrance ends at 99.23 m, its ramp at 99.26 m in the scan."""
        self.assertAlmostEqual(self.level("cs pad at the entrance", 41.2, -4.6), 99.23, delta=0.06)
        self.assertAlmostEqual(self.level("cs drive and bays", 36.9, -4.4), 99.26, delta=0.06)

    def test_the_ramp_at_the_head_building_in_three_runs_to_the_door(self):
        """From the walk (99.3 m) over two turns to the sill at 100.43 m, never over 1:10."""
        runs = {
            "cs ramp lower run": ([(s, -8.9) for s in (-18.4, -16, -14, -12)], 99.29, 99.65),
            "cs ramp middle run": ([(s, -7.7) for s in (-13, -15, -17, -18.3)], 99.68, 100.0),
            "cs ramp upper run and landing": (
                [(s, -6.5) for s in (-17, -15, -13.5, -11.8)],
                100.04,
                100.43,
            ),
        }
        for name, (way, low, high) in runs.items():
            with self.subTest(name):
                z, steep = self.slopes(name, way)
                self.assertAlmostEqual(z[0], low, delta=0.05)
                self.assertAlmostEqual(z[-1], high, delta=0.05)
                self.assertLess(max(steep), 1 / 9.9)

    def test_the_sloped_walk_reaches_the_landing_of_university_facilities(self):
        way = [(-20.5, u) for u in (0.5, 3, 6, 9, 12)]
        z, steep = self.slopes("cs sloped walk to University Facilities", way)
        self.assertAlmostEqual(z[-1], 100.41, delta=0.06)
        self.assertLess(max(steep), 1 / 10)

    def test_no_tree_of_the_older_plan_stays_in_the_beds(self):
        volume = self.area["supersede"]["volumes"][0]
        self.assertTrue(volume["scripted"])
        self.assertEqual(volume["keep"], ["^(?!Tree_)"])

    def test_the_small_trees_stand_in_the_beds_along_the_wall(self):
        """Round crowns show there from above in 2025; none before a door or the ramp."""
        trees = [p for p in self.lay["points"] if p["kind"] == "tree"]
        beds = [r for s, r in self.rings if s["name"].startswith("cs bed along the wall")]
        self.assertEqual(len(trees), 9)
        for p in trees:
            with self.subTest(p["name"]):
                self.assertTrue(any(geom.inside(r, *p["at"][:2]) for r in beds))


if __name__ == "__main__":
    unittest.main()
