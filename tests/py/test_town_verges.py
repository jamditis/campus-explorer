"""Sidewalks behind a strip of lawn, from the scan's brightness (tools/town/verges.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
if HAS_LIBS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
    import numpy as np
    import verges
    from shapely.geometry import Point, box

LAWN, WALK, ASPHALT = 9000.0, 5000.0, 2300.0


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Walks(unittest.TestCase):
    """A street 10 m wide and 100 m long. North of it a verge of 1.2 m, a walk of 1.5 m and a drive
    at x = 50 to 54; south of it paving up to the shops."""

    def setUp(self):
        def sample(x, y):
            out = np.where(y > 10, LAWN, WALK)
            out = np.where((y > 11.2) & (y < 12.7), WALK, out)
            out = np.where((y > 10) & (x > 50) & (x < 54), ASPHALT, out)
            return np.where((y > 0) & (y < 10), ASPHALT, out)

        self.soft, self.hard, self.reach = verges.walks(
            box(0, 0, 100, 10), sample, box(-50, -50, 150, 60)
        )

    def test_the_verge_is_lawn_and_the_walk_is_paved(self):
        for x, y, lawn in ((30, 10.5, True), (30, 12.0, False), (30, 13.2, True), (80, 10.5, True)):
            self.assertEqual(self.soft.contains(Point(x, y)), lawn, f"{x}, {y}")
            self.assertEqual(self.hard.contains(Point(x, y)), not lawn, f"{x}, {y}")

    def test_a_drive_crosses_the_verge(self):
        self.assertTrue(self.hard.contains(Point(52, 10.5)))

    def test_a_scrap_of_lawn_between_two_drives_is_paved(self):
        def sample(x, y):
            out = np.where((y > 11.2) & (y < 12.7), WALK, LAWN)
            for a, b in ((44, 50), (52, 58)):
                out = np.where((y > 10) & (x > a) & (x < b), ASPHALT, out)
            return np.where((y > 0) & (y < 10), ASPHALT, out)

        soft, hard, _ = verges.walks(box(0, 0, 100, 10), sample, box(-50, -50, 150, 60))
        self.assertTrue(soft.intersection(box(45, 10, 57, 11.2)).is_empty)
        self.assertTrue(hard.contains(Point(51, 10.5)))
        self.assertTrue(soft.contains(Point(30, 10.5)))

    def test_the_maps_own_sidewalk_goes_only_where_the_walk_was_found(self):
        self.assertTrue(self.reach.contains(Point(30, 15)))
        self.assertFalse(self.reach.contains(Point(52, 15)))  # the drive
        self.assertFalse(self.reach.intersects(box(0, -10, 100, 0).buffer(-0.1)))

    def test_paving_up_to_the_shops_stays(self):
        self.assertTrue(self.soft.intersection(box(5, -10, 95, 0)).is_empty)

    def test_corners_stay_paved(self):
        self.assertFalse(self.soft.contains(Point(2, 10.5)))


if __name__ == "__main__":
    unittest.main()
