"""Where the kerb goes down to the roadway, and plates that lie on the ground as it is drawn
(tools/town/dips.py)."""

import importlib.util
import math
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
if HAS_LIBS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
    import dips
    import props
    from shapely.geometry import Point, box
    from shapely.ops import unary_union

KERB = 0.15


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Dips(unittest.TestCase):
    """A street along x, 10 m wide; on its north side a drive crosses the lawn at x = 20 and a yard
    lies behind the broad walk at x = 60; a crossing at x = 80."""

    @classmethod
    def setUpClass(cls):
        road = box(0, -5, 100, 5)
        cross = box(18.5, 5, 21.5, 7)
        lawn = unary_union([box(0, 5, 40, 7), box(0, 8.5, 58, 30), box(63, 8.5, 100, 30)])
        pave = unary_union([box(0, 7, 100, 8.5), cross, box(40, 5, 100, 7), box(0, -9, 100, -5)])
        yard = box(58, 8.5, 63, 30)
        bars = [[[[78.5, y], [81.4, y], [81.4, y + 0.5], [78.5, y + 0.5]]] for y in range(-4, 4)]
        lawn = lawn.difference(cross)
        cls.d = dips.find(road, pave, lawn, yard, bars, props.thin, KERB)

    def test_it_goes_down_before_a_way_for_cars_at_the_walk(self):
        road = box(0, -5, 100, 5)
        walk, lawn = box(0, 5, 100, 8), box(0, -30, 100, -5)
        gates = [((30, 8), (0, -1), 5.0),  # at the walk
                 ((50, -12), (0, 1), 5.0),  # lawn before it
                 ((70, 20), (0, -1), 5.0)]  # too far from the street  # fmt: skip
        d = dips.find(road, walk, lawn, box(200, 0, 201, 1), [], props.thin, KERB, gates)
        self.assertEqual([(round(c[0]), round(c[1])) for c, *_ in d.spots], [(30, 5)])
        self.assertGreater(d(30, 5.1), 0.1)
        self.assertEqual(d(40, 5.1), 0.0)

    def test_it_goes_down_at_drives_and_at_both_ends_of_a_crossing(self):
        at = sorted((round(c[0]), round(c[1])) for c, *_ in self.d.spots)
        self.assertEqual(at, [(20, 5), (60, 5), (80, -5), (80, 5)])

    def test_the_slope_starts_at_the_roadway_and_ends_in_the_walk(self):
        self.assertAlmostEqual(self.d(20, 5), KERB - dips.LIP["drive"], 6)
        self.assertAlmostEqual(self.d(80, -5), KERB - dips.LIP["crossing"], 6)
        self.assertEqual(self.d(20, 5 + dips.DEEP), 0)
        self.assertEqual(self.d(20 + 1.5 + dips.FLARE + 0.3, 5), 0)
        self.assertEqual(self.d(40, 5), 0)

    def test_the_kerb_is_known_to_be_low_there(self):
        self.assertTrue(self.d.low((21, 5)))
        self.assertTrue(self.d.low((23, 5), 2))
        self.assertFalse(self.d.low((30, 5), 2))

    def test_the_creases_end_where_the_slope_does(self):
        for line in self.d.lines():
            for x, y in line.coords:
                self.assertTrue(self.d(x, y) < 1e-6 or Point(x, abs(y)).distance(Point(x, 5)) < 0.2)


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Plates(unittest.TestCase):
    def test_a_plate_takes_the_slope_of_the_triangles_under_it(self):
        z = lambda x, y: 7 + 0.05 * x - 0.02 * y  # noqa: E731
        a, b, c, d = ((x, y, z(x, y)) for x, y in ((0, 0), (9, 0), (9, 9), (0, 9)))
        net = dips.Net([[a, b, c], [a, c, d]])
        high, pitch, roll = net.plate(4, 4.2, math.pi / 2, (0.3, 0.6), 7.1)
        self.assertAlmostEqual(high, z(4, 4.2) + 0.002, 6)
        self.assertAlmostEqual(math.tan(-pitch), -0.02, 6)
        self.assertAlmostEqual(math.tan(roll), -0.05, 6)
        self.assertIsNone(net.plate(9, 9, 0, (0.3, 0.6), 7.1))


if __name__ == "__main__":
    unittest.main()
