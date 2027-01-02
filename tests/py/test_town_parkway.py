"""The streets' bridges over the Garden State Parkway (tools/town/bloomfield/parkway.py)."""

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

        (ax, ay), (bx, by) = parkway.BRIDGES[0][0]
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

    def test_every_bridge_is_level_from_walk_to_walk(self):
        import parkway

        for ends, half, crown in parkway.BRIDGES:
            (ax, ay), (bx, by) = ends
            long = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
            self.assertAlmostEqual(crown[0][-1], long, delta=0.2)
            u = ((bx - ax) / long, (by - ay) / long)
            for s in range(7, int(long) - 6, 3):
                z = [parkway.level(ax + u[0] * s - u[1] * v, ay + u[1] * s + u[0] * v, 34.0)
                     for v in (-half, -half / 2, 0, half / 2, half)]  # fmt: skip
                self.assertLess(max(z) - min(z), 0.01)
                self.assertGreater(min(z), 38.0)


if __name__ == "__main__":
    unittest.main()
