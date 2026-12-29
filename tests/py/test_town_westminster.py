"""Westminster Arts Center of Bloomfield (tools/town/bloomfield/westminster.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"), str(Path(__file__).parent)]
    import landmarks
    import mesh
    import westminster
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Westminster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        cls.row = next(b for b in plan["buildings"] if b["id"] == westminster.ID)
        cls.m, cls.all = mesh.Mesh(), mesh.Mesh()
        westminster.build(cls.m, None)
        westminster.build(cls.all, None)
        landmarks.arts(cls.all, cls.row)  # the round tower
        cls.points = [p for pos, _, _ in cls.m.parts.values() for p in pos]

    def test_it_stands_where_the_map_has_it(self):
        shape = Polygon(self.row["body"][0][0]).buffer(0)
        shared = westminster.footprint().intersection(shape).area
        self.assertGreater(shared, 0.85 * shape.area)
        self.assertGreater(shared, 0.85 * westminster.footprint().area)

    def test_its_ridge_is_that_of_the_scan(self):
        self.assertAlmostEqual(max(p[2] for p in self.points), westminster.LOW + 18.4, delta=0.01)
        self.assertGreater(min(p[2] for p in self.points), westminster.LOW - 1)

    def test_nothing_stands_far_from_it(self):
        near = westminster.footprint().buffer(5)
        self.assertEqual([p for p in self.points if not near.contains(Point(p[:2]))], [])

    def test_no_tiles_look_down(self):
        down = [n for key, (_, nrm, _) in self.m.parts.items() if key[0] == westminster.TILE
                for n in nrm if n[2] < -0.01]  # fmt: skip
        self.assertEqual(down, [])

    def test_no_slit_to_the_sky(self):
        z = westminster.LOW
        self.assertEqual(seen_into(self.all, (z + 0.4, z + 3.1, z + 6.5)), [])

    def test_what_no_photograph_shows_is_marked(self):
        self.assertIn(True, {key[4] for key in self.m.parts})


if __name__ == "__main__":
    unittest.main()
