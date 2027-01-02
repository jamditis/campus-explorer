"""The levels of a town's streets (tools/town/grades.py)."""

import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

LIBS = all(importlib.util.find_spec(n) for n in ("numpy", "shapely"))
TOWN = Path(__file__).parents[2] / "tools" / "town"
PLACE = TOWN / "bloomfield"
sys.path[:0] = [str(TOWN), str(PLACE)]
NAN = float("nan")


@unittest.skipUnless(LIBS, "needs numpy and shapely")
class Grades(unittest.TestCase):
    def test_a_car_goes_and_a_dip_of_the_street_stays(self):
        import grades

        dip = [math.cos(math.pi * k / 10) / 2 for k in range(21)]  # 1 m deep, 80 m long
        seen = [*dip[:8], NAN, NAN, *dip[10:14], dip[14] + 1.5, *dip[15:]]
        line = grades.smooth(seen)
        self.assertLess(max(abs(a - b) for a, b in zip(line, dip, strict=True)), 0.12)
        self.assertIsNone(grades.smooth([NAN, 1.0, NAN, 2.0]))

    def test_a_bank_beside_the_street_does_not_lean_it(self):
        import grades
        from shapely.geometry import LineString

        bank = lambda x, y: 10 + 0.02 * x + max(0.0, y - 6)  # noqa: E731
        for x, _, *levels in grades.measure(LineString([(0, 0), (60, 0)]), bank):
            self.assertLess(max(abs(z - 10 - 0.02 * x) for z in levels), 0.02)

    def test_a_street_has_its_own_level_and_the_land_keeps_the_net_s(self):
        import grades
        from shapely.geometry import box

        rows = [[[x, 50.0, *[3.0] * 5] for x in range(0, 101, 4)]]
        hill = lambda x, y: 3 + 2 * math.exp(-(((x - 50) / 20) ** 2))  # noqa: E731
        g = grades.Grades(rows, box(0, 44, 100, 56), hill, (0, 0, 100, 100))
        at = lambda x, y: g(x, y, hill(x, y))  # noqa: E731
        for x in range(5, 96, 3):
            self.assertAlmostEqual(at(x, 50), 3.0, delta=0.03)
            self.assertAlmostEqual(at(x, 80), hill(x, 80), places=6)

    def test_no_street_of_bloomfield_climbs_a_hill_that_is_not_there(self):
        """The land of a bank beside a street lifted Lackawanna Place by 0.8 m before it."""
        import build
        import own
        from shapely.geometry import LineString

        p = build.Plan(json.loads((PLACE / "plan.json").read_text()), own)
        streets = json.loads((PLACE / "streets.json").read_text())["streets"]
        line = LineString(next(s["line"] for s in streets if s["name"] == "Lackawanna Place"))
        z = [p.z(*line.interpolate(m).coords[0]) for m in range(0, int(line.length), 2)]
        top = z.index(max(z))
        self.assertTrue(all(b - a > -0.02 for a, b in zip(z[:top], z[1:], strict=False)))
        self.assertTrue(all(b - a < 0.02 for a, b in zip(z[top:], z[top + 1 :], strict=False)))
        self.assertLess(max(abs(b - a) for a, b in zip(z, z[1:], strict=False)) / 2, 0.03)


if __name__ == "__main__":
    unittest.main()
