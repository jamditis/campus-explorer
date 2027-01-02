"""The railway's bed stands on walls wherever no street runs under it (tools/town/hanging.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN)]
    import hanging
    import mesh
    from shapely.geometry import Polygon, box

BED = ("gravel", "track_ballast", "#77716a")
WALL = ("concrete", "wall", "#888888")
BOUNDS, HIGH = (0, 0, 100, 60), 4.0


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Hanging(unittest.TestCase):
    def town(self, left=((0, 100, HIGH),), right=((0, 100, HIGH),), bridge=None, house=None):
        """A bed 8 m wide along x; `left`, `right`: its walls, each (from, to, its top); `house`:
        from where to where one stands on the left."""
        m = mesh.Mesh()
        m.poly([(0, 26, HIGH), (100, 26, HIGH), (100, 34, HIGH), (0, 34, HIGH)], BED)
        m.poly([(0, 0, 0), (100, 0, 0), (100, 60, 0), (0, 60, 0)], BED)  # the ground
        for y, walls in ((26, right), (34, left)):
            for a, b, top in walls:
                q = [(a, y, -0.3), (b, y, -0.3), (b, y, top), (a, y, top)]
                m.poly(q if y == 26 else q[::-1], WALL)
        if house:  # on the left side, against the bank
            (a, b), c = house, 50
            for z in (0.01, 6):
                m.poly([(a, 34, z), (b, 34, z), (b, c, z), (a, c, z)], WALL)
            m.poly([(b, c, 0), (a, c, 0), (a, c, 6), (b, c, 6)], WALL)
        return hanging.town(m, [[(0, 30), (100, 30)]], lambda x, y: HIGH,
                            bridge or Polygon(), BOUNDS)  # fmt: skip

    def test_a_bed_between_its_walls_is_closed(self):
        self.assertEqual(self.town(), [])

    def test_a_wall_that_ends_early_and_one_that_is_too_low_are_found(self):
        rows = self.town(left=((0, 50, HIGH), (55, 100, HIGH)))
        self.assertEqual({r[2] for r in rows}, {1.0})
        self.assertTrue(all(49 <= r[0] <= 56 for r in rows) and 4 <= len(rows) <= 6, rows)
        rows = self.town(right=((0, 100, 2.8),))
        self.assertEqual(len(rows), 75)  # the town's edge is not asked
        self.assertAlmostEqual(rows[0][3], 1.2, delta=0.06)

    def test_from_within_a_house_beside_the_bank_nobody_looks(self):
        gap = ((0, 50, HIGH), (55, 100, HIGH))
        self.assertEqual(self.town(left=gap, house=(40, 65)), [])
        self.assertTrue(self.town(left=gap, house=(60, 65)))

    def test_over_a_street_the_railway_is_a_bridge(self):
        parts = ((0, 40, HIGH), (52, 100, HIGH))
        self.assertTrue(self.town(left=parts, right=parts))
        self.assertEqual(self.town(left=parts, right=parts, bridge=box(42, 0, 50, 60)), [])


if __name__ == "__main__":
    unittest.main()
