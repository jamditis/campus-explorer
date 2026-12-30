"""Houses whose eaves almost touch are one cluster of the scan (tools/town/houseplan.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/town"))
LIBS = all(importlib.util.find_spec(n) for n in ("numpy", "scipy", "shapely"))
if LIBS:
    import houseplan
    import numpy as np


def roof(x0, x1, y0, y1, eaves, ridge):
    """Points of a gabled roof, its ridge along y, a point every 25 cm."""
    x, y = (a.ravel() for a in np.meshgrid(np.arange(x0, x1, 0.25), np.arange(y0, y1, 0.25)))
    half = (x1 - x0) / 2
    return np.c_[x, y], ridge - (ridge - eaves) * np.abs(x - x0 - half) / half


def flat(x, y):
    return 0.0 * x


@unittest.skipUnless(LIBS, "needs numpy, scipy and shapely")
class Neighbours(unittest.TestCase):
    def setUp(self):
        a, b = roof(0, 8, 0, 12, 6, 9), roof(9, 17, 0, 12, 6, 9)
        self.points, self.z = np.r_[a[0], b[0]], np.r_[a[1], b[1]]
        x, y = (k.ravel() for k in np.meshgrid(np.arange(8.1, 9, 0.2), np.arange(0, 12, 0.2)))
        self.gap = np.c_[x, y]

    def test_ground_seen_between_two_roofs_makes_two_houses(self):
        sizes = sorted(len(i) for i in houseplan.apart(self.points, self.gap))
        self.assertEqual(len(sizes), 2)
        self.assertEqual(sum(sizes), len(self.points))
        rows = [r for _, r in houseplan.houses(self.points, self.z, flat, self.gap)]
        self.assertEqual(len(rows), 2)
        for r in rows:
            wide = max(p[1] for p in r["parts"]) - min(p[0] for p in r["parts"])
            deep = max(p[3] for p in r["parts"]) - min(p[2] for p in r["parts"])
            self.assertAlmostEqual(min(wide, deep), 8, delta=1)

    def test_one_roof_stays_one_house(self):
        points, z = roof(0, 8, 0, 12, 6, 9)
        rows = houseplan.houses(points, z, flat, self.gap + (20, 0))
        self.assertEqual(len(rows), 1)

    def test_parts_that_stand_apart_are_pieces(self):
        part = lambda x0, x1: [x0, x1, 0, 9, "flat", 6, 0]  # noqa: E731
        row = {"at": [0, 0], "turn": [1, 0], "parts": [part(0, 7), part(7, 12), part(14, 20)]}
        self.assertEqual(len(houseplan.pieces(row)), 2)


if __name__ == "__main__":
    unittest.main()
