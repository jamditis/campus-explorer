"""Montgomery Street's bridge over the Garden State Parkway (tools/town/bloomfield/parkway.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

LIBS = all(importlib.util.find_spec(n) for n in ("numpy", "shapely"))
TOWN = Path(__file__).parents[2] / "tools" / "town"
sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]


@unittest.skipUnless(LIBS, "needs numpy and shapely")
class Parkway(unittest.TestCase):
    def test_the_street_runs_over_the_freeway_s_dip(self):
        import parkway

        (ax, ay), (bx, by) = parkway.BRIDGE
        at = lambda t: parkway.level(ax + (bx - ax) * t, ay + (by - ay) * t, 34.0)  # noqa: E731
        self.assertAlmostEqual(at(0.5), 39.93, delta=0.03)
        self.assertEqual((at(0.0), at(1.0)), (34.0, 34.0))  # there the ground takes over
        self.assertEqual(parkway.level(415, -440, 34.0), 34.0)  # beside it
        line = [at(t / 66) for t in range(6, 61)]
        rise = [b - a for a, b in zip(line, line[1:], strict=False)]
        self.assertLess(max(map(abs, rise)), 0.06)  # no street is steeper here
        self.assertLess(max(abs(b - a) for a, b in zip(rise, rise[1:], strict=False)), 0.025)
        north = parkway.level(415, -466.5, 34.0)  # at the walk's edge
        self.assertAlmostEqual(north, at((415 - ax) / (bx - ax)), delta=0.02)
        deck = min(at(t / 20) for t in range(4, 17))
        self.assertGreater(deck - 1.2, 34.1 + 3.5)  # its underside, over the lanes


if __name__ == "__main__":
    unittest.main()
