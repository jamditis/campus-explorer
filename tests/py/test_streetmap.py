"""The street map past campus: widths from tags, distances to the edge, streets the model has."""

import math
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:
    np = None
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/web-export"))


@unittest.skipIf(np is None, "numpy is not installed")
class StreetMap(unittest.TestCase):
    def setUp(self):
        import streetmap

        self.m = streetmap

    def test_width_comes_from_the_tag_then_the_lanes_then_the_class(self):
        w = self.m.width
        self.assertEqual(w({"highway": "residential", "width": "7.3"}), 7.3)
        plain = w({"highway": "residential"})
        self.assertEqual(w({"highway": "residential", "width": "24'"}), plain)
        self.assertAlmostEqual(w({"highway": "motorway", "lanes": "3"}), 3 * 3.65 + 3)
        self.assertGreater(w({"highway": "tertiary"}), w({"highway": "residential"}))
        self.assertGreater(w({"highway": "residential"}), w({"highway": "service"}))
        self.assertIsNone(w({"highway": "footway"}))
        self.assertIsNone(w({"highway": "service", "tunnel": "yes"}))
        self.assertIsNone(w({"building": "yes"}))

    def test_a_box_of_the_map_is_made_anew_and_the_rest_stays(self):
        old, new = np.zeros((8, 8), np.uint8), np.full((8, 8), 9, np.uint8)
        out = self.m.patched(old, new, (0, 0, 8, 4), half=8)  # cells of 2 m, row 0 in the north
        self.assertEqual(np.argwhere(out).tolist(), [[r, c] for r in (2, 3) for c in range(4, 8)])

    def test_distance_is_positive_on_the_street_and_metres_to_its_edge(self):
        d = self.m.field([([(-30, 5), (30, 5)], 8.0)], [], half=64, res=64)  # cells of 2 m
        at = lambda x, y: d[int((64 - y) / 2), int((x + 64) / 2)]  # noqa: E731
        self.assertAlmostEqual(at(1, 5), 4.0, delta=0.01)
        self.assertAlmostEqual(at(1, 11), -2.0, delta=0.01)
        self.assertAlmostEqual(at(37, 5), 4 - 7, delta=0.01)  # the end is round
        self.assertEqual(at(1, -40), -self.m.REACH)

    def test_a_bend_and_a_crossing_have_no_gap(self):
        d = self.m.field(
            [([(-40, 0), (0, 0), (0, 40)], 8.0), ([(-40, 20), (40, 20)], 6.0)], [], half=64, res=128
        )
        for x, y in ((0.5, 0.5), (0.5, 20.5), (-20, 0.5), (0.5, 30)):
            self.assertGreater(d[int(64 - y), int(x + 64)], 2, (x, y))

    def test_a_car_park_is_filled_with_a_straight_edge(self):
        d = self.m.field([], [[(-20, -20), (20, -20), (20, 20), (-20, 20)]], half=64, res=64)
        at = lambda x, y: d[int((64 - y) / 2), int((x + 64) / 2)]  # noqa: E731
        self.assertEqual(at(1, 1), self.m.REACH)
        self.assertAlmostEqual(at(1, 21), -1.0, delta=0.3)
        self.assertAlmostEqual(at(1, 19), 1.0, delta=0.3)

    def test_only_the_part_the_model_does_not_have_stays(self):
        have = lambda x, y: x > 0  # noqa: E731
        parts = self.m.missing([(-50, 0), (50, 0)], have)
        self.assertEqual(len(parts), 1)
        self.assertAlmostEqual(min(p[0] for p in parts[0]), -50)
        self.assertLess(abs(max(p[0] for p in parts[0])), 4)
        # a piece of a few metres between two modelled ones is a gap in the test, not a street
        self.assertEqual(self.m.missing([(-50, 0), (50, 0)], lambda x, y: abs(x) > 5), [])
        self.assertEqual(self.m.missing([(-50, 0), (50, 0)], lambda x, y: True), [])

    def test_a_car_park_that_touches_a_road_of_the_model_stays(self):
        lot = [(0, 0), (60, 0), (60, 40), (0, 40)]
        self.assertTrue(self.m.open_lot(lot, lambda x, y: False))
        self.assertTrue(self.m.open_lot(lot, lambda x, y: x + y > 92), "one corner at the road")
        self.assertFalse(self.m.open_lot(lot, lambda x, y: x > 25), "its middle is the model's")
        self.assertFalse(self.m.open_lot(lot, lambda x, y: y < 12), "a long side is the model's")

    def test_the_picture_keeps_the_distance(self):
        d = np.array([[-9.0, -1.0, 0.0, 1.0, 3.0]])
        back = self.m.metres(self.m.encode(d))
        self.assertTrue(np.allclose(back, np.clip(d, -self.m.REACH, self.m.REACH), atol=0.02))
        self.assertEqual(back[0, 2], 0)
        self.assertTrue(math.isclose(self.m.REACH, 4))


if __name__ == "__main__":
    unittest.main()
