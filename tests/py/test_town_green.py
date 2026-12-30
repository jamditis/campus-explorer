"""The churches and libraries round Bloomfield's green (tools/town/bloomfield): closed walls, and
the heights of their sources."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import churchgreen
    import mesh
    import openings
    import own
    from shapely.geometry import Polygon
    from town_rays import seen_into, top_at


def built(module):
    d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
    m = mesh.Mesh()
    module.build(m, build.Plan(d, own))
    return m


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Green(unittest.TestCase):
    def test_openings_are_as_wide_and_high_as_asked(self):
        for hole in (openings.arch(5, 0.8, 1, 4), openings.pointed(5, 0.8, 1, 2.5, 4),
                     openings.pointed(5, 0.8, 1, 3.6, 4), openings.pane(5, 0.8, 1, 4)):  # fmt: skip
            shape = Polygon(hole)
            self.assertTrue(shape.is_valid and shape.exterior.is_ccw)
            for a, b in zip(shape.bounds, (4.2, 1, 5.8, 4), strict=True):
                self.assertAlmostEqual(a, b, places=6)

    def test_the_church_on_the_green_is_as_high_as_its_drawings(self):
        m, c = built(churchgreen), churchgreen
        self.assertEqual(seen_into(m, (44.5, 48.0, 52.5, 57.0, 62.0, 69.0)), [])
        ridge = c.FLOOR + 49.0 * c.FT  # sheet 5: 29'-8" to the eaves, 19'-4" to the ridge
        self.assertAlmostEqual(top_at(m, *c.at(0.02, 15)), ridge, delta=0.4)
        self.assertAlmostEqual(top_at(m, *c.at(0.2, c.MIDDLE + 0.1)), c.z(121), delta=0.6)


if __name__ == "__main__":
    unittest.main()
