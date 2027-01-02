"""Drives as strips with parallel edges, and the drives that garage doors get."""

import math
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
    from shapely.geometry import Point, Polygon, box
except ImportError:
    np = None

TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
sys.path.insert(0, str(TOWN))
if np:
    import strips

GATE = ((0.0, 0.0, 0.0), (0.0, -1.0), 2.6)


@unittest.skipUnless(np, "needs numpy and shapely")
class Strips(unittest.TestCase):
    def test_an_edge_steps_only_where_it_pays(self):
        want = np.array([0.0] * 20 + [0.5] * 4 + [0.0] * 20 + [5.0] * 20)
        got, _ = strips.fitted(want, np.ones(len(want)))
        self.assertEqual(sorted(set(got)), [0.0, 5.0])

    def test_a_ragged_patch_becomes_a_strip_square_to_the_house(self):
        patch = Polygon([(0, 0), (3.2, 0), (2.7, 5), (3.4, 8), (3, 14), (2.2, 15), (0.3, 14.6),
                         (-0.4, 9), (0.2, 6)])  # fmt: skip
        ground = box(-20, 0, 20, 30)
        self.assertEqual(len(strips.ragged(patch, ground.difference(patch))), 1)
        yard, lawn, made, kept = strips.redraw(
            patch, ground.difference(patch), strips.sides([box(5, 2, 12, 12)])
        )
        self.assertEqual((made, kept), (1, 0))
        self.assertEqual(strips.ragged(yard, lawn), [])
        self.assertAlmostEqual(yard.area, yard.minimum_rotated_rectangle.area, 1)
        self.assertAlmostEqual(yard.union(lawn).area, ground.area, 1)

    def test_a_drive_runs_on_to_the_walk(self):
        drive, walk = box(0, 4, 3, 20), box(-20, -2, 20, 0)
        ground = box(-20, 0, 20, 30).difference(drive)
        yard, lawn, *_ = strips.redraw(drive, ground, [], walk)
        self.assertAlmostEqual(yard.area, 60, 1)
        self.assertLess(yard.distance(walk), 1e-6)
        self.assertLess(yard.intersection(lawn).area, 1e-6)

    def test_what_somebody_drew_stays(self):
        patch = Polygon([(0, 0), (4, 0), (2, 9), (0, 9)])
        yard, *_ = strips.redraw(patch, box(-9, 0, 9, 20).difference(patch), [], drawn=patch)
        self.assertTrue(yard.equals(patch))

    def test_a_pool_on_a_narrow_neck_is_no_drive(self):
        drive, neck, pool = box(0, 0, 3, 20), box(-4, 15, 0, 16), box(-10, 12, -4, 19)
        yard = drive | neck | pool
        gone = strips.spurs(yard, box(-20, -5, 20, 0), [])
        self.assertGreater(sum(g.intersection(pool).area for g in gone), 0.95 * pool.area)
        self.assertLess(sum(g.intersection(drive).area for g in gone), 0.2)
        self.assertEqual(strips.spurs(yard, box(-20, -5, 20, 0), [((-7, 19, 0), (0, -1), 3)]), [])


@unittest.skipUnless(np, "needs numpy and shapely")
class Gates(unittest.TestCase):
    street = box(-40, -34, 40, -30)
    lawn = box(-40, -30, 40, 10)

    def test_a_garage_gets_a_drive_past_the_house(self):
        house = box(-6, -24, 3, -12)
        garage = box(-1.5, 0, 1.5, 5)
        area, fine, made, lost = strips.to_gates(
            [GATE], self.street, self.lawn, [house, garage], []
        )
        self.assertEqual((fine, made, lost), (0, 1, []))
        self.assertLess(area.distance(self.street), 0.01)
        self.assertLess(area.distance(Point(0, 0)), 0.01)
        self.assertLess(area.intersection(house).area, 0.4)

    def test_no_long_drive_meets_the_street_askew(self):
        way = math.radians(-60)
        gate = ((0.0, 0.0, 0.0), (math.cos(way), math.sin(way)), 2.6)
        area, _, made, _ = strips.to_gates([gate], self.street, self.lawn, [], [])
        self.assertEqual(made, 1)
        x0, _, x1, _ = area.intersection(box(-40, -31, 40, -20)).bounds
        self.assertLess(x1 - x0, 3.6)

    def test_two_doors_of_one_garage_share_a_drive(self):
        other = ((3.0, 0.0, 0.0), (0.0, -1.0), 2.6)
        self.assertEqual(len(strips.paired([GATE, other])), 1)

    def test_a_door_on_paving_needs_none(self):
        area, fine, made, _ = strips.to_gates([GATE], box(-3, -30, 3, 0), self.lawn, [], [])
        self.assertEqual((fine, made, area.area), (1, 0, 0))

    def test_no_grass_lies_between_a_door_and_the_walk_before_it(self):
        walk, grass = box(-20, -3, 20, -1), box(-20, -1, 20, 0)
        self.assertAlmostEqual(strips.sills([GATE], walk, grass).area, 2.6, places=2)
        self.assertEqual(strips.sills([GATE], box(-20, -9, 20, -8), grass).area, 0)


if __name__ == "__main__":
    unittest.main()
