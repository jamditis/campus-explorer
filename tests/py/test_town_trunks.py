"""Trees of a town on its ground as drawn (tools/town/trunks.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
if HAS_LIBS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
    import mesh
    import trunks
    from shapely.geometry import box

LAWN = ("grass", "city_lawn", "#7fae5a")
DRIVE = ("asphalt", "drive_worn", "#66656a")


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Trunks(unittest.TestCase):
    def town(self, *trees):
        """A lawn that rises from 1 m at x = 0 to 2 m at x = 10, a drive beside it at 0.5 m, a
        street far off; the plan has all of it at 1 m."""
        m = mesh.Mesh()
        m.poly([(0, 0, 1), (10, 0, 2), (10, 20, 2), (0, 20, 1)], LAWN)
        m.poly([(-20, 0, 0.5), (0, 0, 0.5), (0, 20, 0.5), (-20, 20, 0.5)], DRIVE)
        laid = {"lawn": box(0, 0, 10, 20), "road": box(-40, 0, -30, 20)}
        plan = {"trees": [list(t) for t in trees]}
        return m, SimpleNamespace(d=plan, laid=laid, z=lambda x, y: 1)

    def test_a_tree_on_a_drive_goes_to_the_lawn_beside_it_or_away(self):
        m, p = self.town((-1, 5, 9, 3, 0), (-15, 5, 9, 3, 0), (6, 5, 9, 3, 0))
        self.assertEqual(trunks.off(m, p), (1, 1))
        self.assertEqual([t[:2] for t in p.d["trees"]], [[0.5, 5], [6, 5]])

    def test_a_tree_does_not_move_beside_another_trunk(self):
        m, p = self.town((-1, 5, 9, 3, 0), (1, 6, 9, 3, 0))
        self.assertEqual(trunks.off(m, p), (0, 1))
        self.assertEqual([t[:2] for t in p.d["trees"]], [[1, 6]])

    def test_a_town_can_lose_its_last_tree(self):
        m, p = self.town((-15, 5, 9, 3, 0))
        self.assertEqual(trunks.off(m, p), (0, 1))
        self.assertEqual((trunks.stand(m, p), p.d["trees"]), (0, []))

    def test_a_trunk_stands_on_the_ground_as_drawn(self):
        far = (60, 5, 9, 3, 0)  # no ground is drawn there
        m, p = self.town((6, 5, 9, 3, 0), far)
        self.assertEqual(trunks.stand(m, p), 1)
        self.assertEqual(p.d["trees"], [[6, 5, 9, 3, 0, 1.575], [60, 5, 9, 3, 0]])


if __name__ == "__main__":
    unittest.main()
