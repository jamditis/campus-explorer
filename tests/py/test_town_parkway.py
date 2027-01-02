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
    def test_the_street_runs_straight_over_the_freeway_s_dip(self):
        import parkway

        (ax, ay, za), (bx, by, zb) = parkway.BRIDGE
        at = lambda t: parkway.level(ax + (bx - ax) * t, ay + (by - ay) * t, 34.0)  # noqa: E731
        self.assertAlmostEqual(at(0.5), (za + zb) / 2, places=6)
        self.assertEqual((at(0.0), at(1.0)), (34.0, 34.0))  # there the ground takes over
        self.assertEqual(parkway.level(415, -440, 34.0), 34.0)  # beside it
        north = parkway.level(415, -466.5, 34.0)  # at the walk's edge
        self.assertAlmostEqual(north, at((415 - ax) / (bx - ax)), delta=0.02)
        deck = min(at(t / 20) for t in range(4, 17))
        self.assertGreater(deck - 1.2, 34.1 + 3.5)  # its underside, over the lanes


if __name__ == "__main__":
    unittest.main()
