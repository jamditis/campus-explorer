"""What covers the ground of a town (tools/town/cover.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "scipy", "numpy", "PIL"))
if HAS_LIBS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
    import cover
    import numpy as np


@unittest.skipUnless(HAS_LIBS, "needs shapely, scipy, numpy and pillow")
class Brightness(unittest.TestCase):
    def test_a_lawn_under_a_tree_stays_a_lawn_and_a_street_a_street(self):
        """A lawn (9000) west of x = 20 and asphalt (2300) east of it; a tree over both splits two
        pulses of three and takes 20 to 80 percent of their strength."""
        dice = np.random.default_rng(3)
        x, y = dice.uniform(0, 40, 16000), dice.uniform(0, 20, 16000)
        value = np.where(x < 20, 9000.0, 2300.0) * dice.normal(1, 0.05, len(x))
        split = (abs(x - 20) < 12) & (dice.random(len(x)) < 0.67)
        value[split] *= dice.uniform(0.2, 0.8, split.sum())
        got = cover.brightness(x, y, value, (0, 0, 40, 20), np.where(split, 2, 1))
        lawn, street = got[6:-6, 20:36], got[6:-6, 44:60]  # both under the tree
        self.assertGreater(lawn.min(), 7000)
        self.assertLess(street.max(), 5000)
        plain = cover.brightness(x, y, value, (0, 0, 40, 20))
        self.assertLess(plain[6:-6, 20:36].min(), 6500)


@unittest.skipUnless(HAS_LIBS, "needs shapely, scipy, numpy and pillow")
class Thinned(unittest.TestCase):
    def test_a_loose_line_among_the_areas_takes_no_ground_away(self):
        """What a difference leaves behind is sometimes a line; the yards round it must stay."""
        import plan
        from shapely.geometry import GeometryCollection, LineString, box

        yard = GeometryCollection([box(0, 0, 10, 10), LineString([(10, 10), (14, 12), (10, 14)])])
        got = plan.lighter(dict(yard=yard, lawn=box(10, 0, 20, 20)))
        self.assertAlmostEqual(got["yard"].area, 100, delta=0.5)
        self.assertAlmostEqual(got["lawn"].area, 200, delta=0.5)


if __name__ == "__main__":
    unittest.main()
