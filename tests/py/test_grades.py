"""Roads at heights of their own (blender/scripted/grades.py), and the interchange's plan heights.

Needs numpy (Blender has it; the tests are skipped where it is missing).
"""

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import geom  # noqa: E402
import layout  # noqa: E402

try:
    import grades
    import numpy as np
    import terrain
except ImportError:  # no numpy on this machine
    np = None

SCRIPTED = ROOT / "blender" / "scripted"


@unittest.skipIf(np is None, "numpy is not installed")
class GradesTest(unittest.TestCase):
    """A road 10 m wide running east, 6 m above flat ground at 0."""

    HIGH = [[0, 0, 6], [100, 0, 6]]
    ROAD = [[0, -5], [100, -5], [100, 5], [0, 5]]

    def works(self, **more):
        return {
            "profiles": {"high": self.HIGH, "low": [[50, -50, 0], [50, 50, 0]]},
            "roads": [{"ring": self.ROAD, "profile": "high"}],
            "unders": [],
            **more,
        }

    def heights(self, works, pts, edge=100.0):
        x, y = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
        return grades.Grades(works).apply(x, y, np.zeros(len(pts)), np.full(len(pts), edge))

    def test_along_is_the_height_at_the_nearest_point_of_the_line(self):
        z = grades.along([[0, 0, 0], [10, 0, 5], [10, 10, 5]], [5, -3, 12, 10], [2, 0, 5, 30])
        np.testing.assert_allclose(z, [2.5, 0, 5, 5])

    def test_the_ground_is_the_road_on_it_and_a_bank_beside_it(self):
        z = self.heights(self.works(), [(50, 0), (50, 5), (50, 9), (50, 17), (50, 40)])
        np.testing.assert_allclose(z, [6, 6, 4, 0, 0], atol=1e-9)

    def test_a_bank_gives_way_to_the_neighbour_at_the_footprint_edge(self):
        z = self.heights(self.works(), [(50, 9)], edge=0.0)
        np.testing.assert_allclose(z, [0], atol=1e-9)

    def test_a_road_meets_the_neighbour_at_the_footprint_edge(self):
        works, pts = self.works(), [(50, 0)]
        z = [self.heights(works, pts, edge=e)[0] for e in (0.0, 2.0, 4.0)]
        np.testing.assert_allclose(z, [0, 3, 6], atol=1e-9)

    def test_under_a_deck_the_ground_is_what_runs_below(self):
        # the plan ends the high road at the deck's joints and draws the deck as a bridge
        west, east = [[0, -5], [40, -5], [40, 5], [0, 5]], [[60, -5], [100, -5], [100, 5], [60, 5]]
        works = self.works(
            roads=[{"ring": r, "profile": "high"} for r in (west, east)],
            unders=[{"ring": [[42, -5], [58, -5], [58, 5], [42, 5]], "profile": "low"}],
        )
        z = self.heights(works, [(30, 0), (42, 0), (50, 0), (58, 0), (70, 0)])
        np.testing.assert_allclose(z, [6, 0, 0, 0, 6], atol=1e-9)

    def test_two_roads_that_join_have_no_step_at_either_edge(self):
        works = self.works(
            profiles={"high": self.HIGH, "ramp": [[0, 8, 5.5], [100, 8, 5.5]]},
            roads=[
                {"ring": self.ROAD, "profile": "high"},
                {"ring": [[0, 3], [100, 3], [100, 13], [0, 13]], "profile": "ramp"},
            ],
        )
        z = self.heights(works, [(50, 2.99), (50, 3.01), (50, 4.99), (50, 5.01)])
        self.assertLess(abs(z[1] - z[0]), 0.01)
        self.assertLess(abs(z[3] - z[2]), 0.01)
        self.assertTrue(5.5 < z[1] <= 6 and 5.5 <= z[2] < 6)


@unittest.skipIf(np is None, "numpy is not installed")
class RoadworksOutput(unittest.TestCase):
    """The interchange's bridges and heights, from the plan (the built ground follows it)."""

    @classmethod
    def setUpClass(cls):
        cls.works = layout.load(SCRIPTED / "interchange")["roadworks"]

    def test_a_road_is_driveable(self):
        for name, line in self.works["profiles"].items():
            for a, b in zip(line, line[1:], strict=False):
                grade = abs(b[2] - a[2]) / math.dist(a[:2], b[:2])
                self.assertLess(grade, 0.10, f"{name} at {a}")

    def test_roads_that_join_agree_on_their_height(self):
        # the ground between two roads that overlap is a mix of both: a difference between them
        # is a bank across the road (the ramp to the roundabout once had one of 1.9 m)
        roads = [
            ([p[:2] for p in geom.expand(r["ring"], True)], r["profile"])
            for r in self.works["roads"]
        ]
        boxes = [geom.bounds(ring) for ring, _name in roads]
        for i, (ring, name) in enumerate(roads):
            for j in range(i):
                a, b = boxes[i], boxes[j]
                x, y = np.meshgrid(
                    np.arange(max(a[0], b[0]), min(a[2], b[2]), 1.0),
                    np.arange(max(a[1], b[1]), min(a[3], b[3]), 1.0),
                )
                x, y = x.ravel(), y.ravel()
                if not len(x):
                    continue
                both = terrain._inside(ring, x, y) & terrain._inside(roads[j][0], x, y)
                x, y = x[both], y[both]
                own, other = (
                    grades.along(self.works["profiles"][n], x, y) for n in (name, roads[j][1])
                )
                worst = np.abs(own - other).max(initial=0.0)
                self.assertLess(worst, 0.25, f"{name} and {roads[j][1]}")

    def test_what_runs_under_a_bridge_has_clearance(self):
        profiles = self.works["profiles"]
        for br in self.works["bridges"]:
            mid = [
                ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                for a, b in zip(
                    geom.resample(br["left"], 4.0), geom.resample(br["right"], 4.0), strict=False
                )
            ]
            for p in mid:
                deck = grades.along(profiles[br["profile"]], [p[0]], [p[1]])[0] - br["thick"]
                low = [
                    grades.along(profiles[r["profile"]], [p[0]], [p[1]])[0]
                    for r in self.works["roads"]
                    if r["profile"] != br["profile"]
                    and geom.inside(geom.expand(r["ring"], True), *p)
                ]
                for z in low:
                    if z < deck:  # a road at the deck's own height joins it
                        self.assertGreater(deck - z, 4.5, f"{br['name']} at {p}")


if __name__ == "__main__":
    unittest.main()
