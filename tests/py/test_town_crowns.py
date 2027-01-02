"""No branch in a house (tools/town/crowns.py, issue #782)."""

import math
import pathlib
import sys
import unittest
from types import SimpleNamespace

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "town"))

try:
    import crowns
    from mesh import Mesh
    from shapely.geometry import Polygon
except ImportError as e:
    raise unittest.SkipTest(f"needs {e.name}") from e


def plan(trees):
    d = {"trees": trees, "kinds": ["RedMaple", "PinOak"]}
    return SimpleNamespace(d=d, z=lambda x, y: 0.0, shape=lambda k: Polygon(), props=None)


def house():
    m = Mesh()
    m.prism([(0, 0), (10, 0), (10, 10), (0, 10)], 0, 9, ("siding", "wall_x", "#eeeeee"))
    return m


class Crowns(unittest.TestCase):
    def test_every_species_of_the_viewer_has_an_outline(self):
        rows = crowns.outlines()
        self.assertIn("RedMaple", rows)
        self.assertGreater(len(rows), 8)
        for name, row in rows.items():
            self.assertEqual(len(row), 20, name)
            self.assertTrue(0.5 < row.max() <= 1.3, name)

    def test_a_crown_in_a_wall_moves_and_a_free_one_stays(self):
        p = plan([[-1.5, 5, 10, 4, 0], [-30, 5, 10, 4, 0]])
        bad, moved, gone = crowns.clear(house(), p, say=lambda s: None)
        self.assertEqual((bad, moved + gone), (1, 1))
        self.assertEqual(p.d["trees"][-1], [-30, 5, 10, 4, 0])
        self.assertEqual(crowns.clear(house(), p, say=lambda s: None)[0], 0)

    def test_a_tree_in_the_middle_of_a_house_goes(self):
        p = plan([[5, 5, 12, 5, 0]])
        self.assertEqual(crowns.clear(house(), p, say=lambda s: None), (1, 0, 1))

    def test_a_length_of_hedge_with_a_trunk_in_it_goes(self):
        p = plan([[20, 0, 9, 3, 0]])
        rows = [("hedge_x", 20, 0.5, 0, 0), ("hedge_x", 20, 5, 0, 0), ("bench", 20, 0, 0, math.pi)]
        rows += [("car_suv", 21.1, 2, 0, math.pi / 2), ("car_suv", 21.3, 2, 0, math.pi / 2)]
        p.props = SimpleNamespace(rows=list(rows), says={2: "a"})
        crowns.open_hedges(p)
        self.assertEqual((p.props.rows, p.props.says), (rows[1:3] + rows[4:], {1: "a"}))

    def test_a_cart_in_a_house_goes_and_one_beside_it_stays(self):
        p = plan([[-20, 0, 9, 3, 0]])
        rows = [("cart_bin", 5, 5, 0, 0), ("cart_bin", -0.5, 5, 0, 0), ("lamp", 5, 5, 0, 0)]
        p.props = SimpleNamespace(rows=list(rows), says={})
        crowns.open_hedges(p, crowns.Roofs(house(), p.z))
        self.assertEqual(p.props.rows, rows[1:])

    def test_a_cart_under_the_low_roof_of_a_kiosk_goes_and_one_under_a_balcony_stays(self):
        for z, left in ((2.7, 0), (5.3, 1)):
            m, p = Mesh(), plan([[-20, 0, 9, 3, 0]])
            m.prism([(0, 0), (4, 0), (4, 4), (0, 4)], z, z + 0.1, ("x", "trim_x", "#eeeeee"))
            p.props = SimpleNamespace(rows=[("cart_bin", 2, 2, 0, 0)], says={})
            crowns.clear(m, p, say=lambda s: None)
            self.assertEqual(len(p.props.rows), left, z)


if __name__ == "__main__":
    unittest.main()
