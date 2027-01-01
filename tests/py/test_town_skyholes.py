"""A town has a surface everywhere under the sky (tools/town/skyholes.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import mesh
    import skyholes
    from shapely.geometry import box
    from shapely.ops import unary_union

LAWN = ("grass", "city_lawn", "#7fae5a")
STONE = ("stone", "trim_888888", "#888888")


def slab(m, x0, y0, x1, y1, mat=LAWN):
    m.poly([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], mat)


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Skyholes(unittest.TestCase):
    def ground(self, gap=3.0):
        """A lawn of 20 by 20 metres with a hole of `gap` by 4 metres from (8, 8)."""
        m = mesh.Mesh()
        slab(m, 0, 0, 20, 8)
        slab(m, 0, 12, 20, 20)
        slab(m, 0, 8, 8, 12)
        slab(m, 8 + gap, 8, 20, 12)
        return m

    def test_a_hole_in_the_ground_is_named_with_its_size(self):
        ((x, y), area) = skyholes.town(self.ground(), (0, 0, 20, 20))[0]
        self.assertTrue(8 < x < 11 and 8 < y < 12)
        self.assertAlmostEqual(12.0, area, delta=0.1)

    def test_a_roof_covers_a_hole_and_its_underside_alone_does_not(self):
        m = self.ground()
        m.prism([(7, 7), (12, 7), (12, 13), (7, 13)], 0, 3, STONE)
        self.assertEqual([], skyholes.town(m, (0, 0, 20, 20)))
        m = self.ground()
        m.poly([(7, 13, 3), (12, 13, 3), (12, 7, 3), (7, 7, 3)], STONE)
        self.assertEqual(1, len(skyholes.town(m, (0, 0, 20, 20))))

    def test_a_slit_is_no_hole(self):
        self.assertEqual([], skyholes.town(self.ground(0.3), (0, 0, 20, 20)))

    def test_ground_cut_under_a_part_that_nobody_draws_is_left_open(self):
        m = mesh.Mesh()
        m.prism([(2, 2), (8, 2), (8, 8), (2, 8)], 0, 3, STONE)
        cut = unary_union([box(2.4, 2.4, 7.6, 7.6), box(7, 4, 11, 6)])
        left = skyholes.left_open(m, cut, (0, 0, 20, 20))
        self.assertAlmostEqual(6.0, left.area, delta=0.2)
        self.assertGreater(left.bounds[0], 7.9)
        self.assertTrue(skyholes.left_open(m, box(2.4, 2.4, 7.6, 7.6), (0, 0, 20, 20)).is_empty)

    def test_the_ground_goes_on_under_an_undrawn_part_but_never_over_water(self):
        m, brook = mesh.Mesh(), box(11, 0, 13, 20)
        m.prism([(2, 2), (8, 2), (8, 8), (2, 8)], 0, 3, STONE)
        cut = unary_union([box(2.4, 2.4, 7.6, 7.6), box(7, 4, 11, 6), brook])
        left = build.mended(cut, brook, m, (0, 0, 20, 20))
        self.assertAlmostEqual(brook.area, left.intersection(brook).area, delta=0.01)
        self.assertLess(left.intersection(box(8.1, 4, 10.9, 6)).area, 0.1)


if __name__ == "__main__":
    unittest.main()
