"""The drives that a look names (tools/town/driveways.py): where they lie, what they take away."""

import importlib.util
import sys
import unittest
from pathlib import Path

TOWN = Path(__file__).resolve().parents[2] / "tools/town"
sys.path.insert(0, str(TOWN))

import driveways  # noqa: E402

HOUSE, SOUTH = [(0, 0), (10, 0), (10, 8), (0, 8), (0, 0)], (0.0, -1.0)
GARAGE = [(12, 14), (16, 14), (16, 20), (12, 20), (12, 14)]


class Words(unittest.TestCase):
    def test_a_word_that_it_does_not_know_stops_the_build(self):
        driveways.check("a", "")
        driveways.check("a", {"side": "left", "mat": "gravel"})
        for row in (True, {"depth": 3}, {"side": "back"}, {"mat": "sand"}):
            with self.assertRaises(ValueError):
                driveways.check("a", row)


@unittest.skipUnless(importlib.util.find_spec("shapely"), "needs shapely")
class Drives(unittest.TestCase):
    def setUp(self):
        from shapely.geometry import Polygon, box

        self.road, self.house = box(-50, -20, 60, -10), Polygon(HOUSE)
        pave = box(-50, -9, 60, -7.5)
        yard = box(4, -10, 7, 0)  # asphalt before the door
        lawn = box(-50, -10, 60, 30) - pave - yard
        self.d = dict(road=self.road, pave=pave, yard=yard, lawn=lawn, lot=Polygon())

    def plan(self, row, garage=None):
        return driveways.plan(HOUSE, SOUTH, row, self.road, garage)

    def test_it_runs_beside_the_house_from_the_street(self):
        for side, x0, x1 in (("left", -3.4, -0.4), ("right", 10.4, 13.4)):
            drive, _ = self.plan({"side": side, "wide": 3, "out": 0.4, "to": 0.5})
            a, b, c, e = drive.bounds
            self.assertAlmostEqual(a, x0)
            self.assertAlmostEqual(c, x1)
            self.assertLess(b, -10, "it meets the road")
            self.assertAlmostEqual(e, 4, 1)

    def test_it_ends_at_its_garage_with_a_court_when_that_stands_beside_the_line(self):
        from shapely.geometry import box

        drive, _ = self.plan({"side": "right", "to": "g"}, GARAGE)
        self.assertAlmostEqual(drive.bounds[3], 14, delta=0.1)
        self.assertGreater(drive.intersection(box(12, 10, 16, 14)).area, 15)

    def test_the_asphalt_before_the_door_becomes_lawn(self):
        from shapely.geometry import Point

        for row, there in (("", False), ({"side": "left"}, True)):
            self.setUp()
            driveways.lay(self.d, [(*self.plan(row), "asphalt")], [self.house])
            self.assertTrue(self.d["lawn"].contains(Point(5.5, -4)))
            self.assertEqual(self.d["yard"].contains(Point(-2, -4)), there)
            self.assertAlmostEqual(self.d["yard"].intersection(self.d["pave"]).area, 0)
            self.assertAlmostEqual(self.d["yard"].intersection(self.d["lawn"]).area, 0)

    def test_laying_twice_changes_nothing_more(self):
        rows = [(*self.plan({"side": "left"}), "asphalt")]
        driveways.lay(self.d, rows, [self.house])
        area = self.d["yard"].area
        driveways.lay(self.d, rows, [self.house])
        self.assertAlmostEqual(self.d["yard"].area, area)

    def test_a_house_without_a_drive_lies_beside_a_lawn_with_a_stray_line(self):
        from shapely.geometry import GeometryCollection, LineString

        lawn = self.d["lawn"]
        self.d["lawn"] = GeometryCollection([lawn, LineString([(40, 40), (41, 44)])])
        driveways.lay(self.d, [(*self.plan(""), "")], [self.house])
        self.assertGreaterEqual(self.d["lawn"].area, lawn.area)

    def test_only_what_is_not_of_asphalt_gets_a_material_of_its_own(self):
        drive, _ = self.plan({"side": "left"})
        rows = [(drive, None, "gravel"), (drive, None, "asphalt"), (None, None, "")]
        self.assertEqual(list(driveways.kinds(rows)), ["gravel"])


if __name__ == "__main__":
    unittest.main()
