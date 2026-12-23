"""The gap between two areas with tiles of their own (blender/scripted/gaps.py)."""

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import gaps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
import supersede  # noqa: E402

HERE = [(0, 0), (10, 0), (10, 5), (4, 5), (4, 9), (0, 9)]
# lies 0.1 m east of HERE's long side and in its inner corner
THERE = [(10.1, -3), (20, -3), (20, 20), (4.1, 20), (4.1, 5.1), (10.1, 5.1)]


def area(ring):
    return abs(geom.area(ring))


class Gaps(unittest.TestCase):
    def test_a_point_beside_a_gap_goes_across_it(self):
        x, y = gaps.across((10, 2), [THERE], 0.03)
        self.assertAlmostEqual(x, 10.13)
        self.assertAlmostEqual(y, 2)
        self.assertAlmostEqual(gaps.across((10, 2), [THERE], -0.01)[0], 10.09)

    def test_a_point_away_from_every_neighbour_stays(self):
        self.assertIsNone(gaps.across((0, 0), [THERE], 0.03))
        self.assertIsNone(gaps.across((10, 2), [], 0.03))

    def test_corners_point_at_corners(self):
        # the outer and the inner corner: both ends of the gap's bend, half a right angle each
        for p, q in (((10, 5), (10.1, 5.1)), ((4, 5), (4.1, 5.1))):
            x, y = gaps.across(p, [THERE], 0.0)
            self.assertLess(math.hypot(x - q[0], y - q[1]), 1e-9)

    def test_the_cut_takes_the_strip_and_not_the_neighbour(self):
        ring = gaps.closed(HERE, [THERE])
        self.assertGreater(area(ring), area(HERE) + 0.8)
        for x, y, *_ in geom.resample(ring, 0.1, True):
            self.assertFalse(geom.inside(THERE, x, y), (x, y))

    def test_the_outline_steps_across_where_a_gap_ends(self):
        # the neighbour lies beside the upper half only: the long run below it stays where it was
        ring = gaps.closed(
            [(0, 0), (5, 0), (5, 4), (5, 9), (0, 9)], [[(5.1, 4), (9, 4), (9, 9), (5.1, 9)]]
        )
        self.assertIn((5, 4), ring)
        self.assertIn((5, 9), ring)
        self.assertAlmostEqual(area(ring), 45 + 5 * 0.09, places=6)

    def test_the_published_gaps_are_closed(self):
        found = 0
        for d in layout.areas():
            lay = layout.load(d)
            if not lay["beside"]:
                continue
            found += 1
            foot = [(p[0], p[1]) for p in lay["footprint"]]
            ring = [(p[0], p[1]) for p in supersede.area_rules(d, True)["footprint"]]
            self.assertGreater(area(ring), area(foot))
            for x, y, *_ in geom.resample(ring, 0.5, True):
                for other in lay["beside"]:
                    self.assertFalse(geom.inside(other, x, y), f"{d.name} cuts into it at {x, y}")
            n = len(ring)
            for i in range(n):
                for j in range(i + 2, n - (i == 0)):
                    self.assertFalse(
                        supersede._crosses(ring[i], ring[i + 1], ring[j], ring[(j + 1) % n]),
                        f"{d.name}: the cut crosses itself at {ring[i]}",
                    )
        self.assertGreater(found, 0)


if __name__ == "__main__":
    unittest.main()
