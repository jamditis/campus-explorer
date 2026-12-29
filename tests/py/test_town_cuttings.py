"""Tracks run under a street's bridge, not over it."""

import importlib.util
import unittest
from pathlib import Path

try:
    from shapely.geometry import box
except ImportError:
    box = None
KIT = Path(__file__).resolve().parents[2] / "tools" / "town" / "cuttings.py"


@unittest.skipIf(box is None, "needs shapely")
class Cuttings(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("cuttings", KIT)
        self.kit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.kit)
        # a track that climbs 1 m in 100 m, under a street 16 m wide
        self.line = [
            [8.0 * i, 0.0, 50 + 0.08 * i + (6.4 if 9 <= i <= 10 else 0)] for i in range(20)
        ]

    def test_the_track_goes_on_under_a_bridge(self):
        flat, high = self.kit.lowered(self.line)
        self.assertEqual([s[0] for s in high], [72.0, 80.0])
        for x, _, z in flat:
            self.assertAlmostEqual(z, 50 + 0.01 * x, delta=0.3)

    def test_the_bridge_is_the_street_over_the_track_at_those_points_only(self):
        _, high = self.kit.lowered(self.line)
        ways = box(68, -30, 84, 30).union(box(130, -30, 140, 30))
        over = self.kit.crossing(high, ways, box(0, -5, 160, 5))
        self.assertAlmostEqual(over.area, 160, delta=1)
        self.assertTrue(self.kit.crossing([], ways, box(0, -5, 160, 5)).is_empty)


if __name__ == "__main__":
    unittest.main()
