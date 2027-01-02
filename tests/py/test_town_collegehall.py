"""College Hall of Bloomfield (tools/town/bloomfield/collegehall.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"), str(Path(__file__).parent)]
    import collegehall as hall
    import mesh
    import signs
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into, top_at


class Ground:
    def z(self, _x, _y):
        return 38.8


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class CollegeHall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = mesh.Mesh()
        hall.build(cls.m, Ground())
        cls.points = [p for pos, _, _ in cls.m.parts.values() for p in pos]

    def test_it_stands_where_the_map_has_it(self):
        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        row = next(b for b in plan["buildings"] if b["id"] == hall.ID)
        shape, own = Polygon(row["body"][0][0]), Polygon(hall.RING)
        self.assertGreater(shape.intersection(own).area, 0.98 * shape.area)

    def test_its_heights_are_those_of_the_scan(self):
        for x, y, z in (
            (365, -81, 48.87),  # the roof
            (364, -127.8, 39.9),  # half way up the steps
            (364, -123.8, 43.75),  # the canopy
            (354, -126, 38.36),  # the court
            (348.6, -126, 39.65),  # the highest seat
            (349.6, -126, 39.2),
            (372.4, -104, 52.13),  # a machine on the roof
            (384, -77, 51.33),  # over the stair
        ):
            self.assertAlmostEqual(top_at(self.m, x, y), z, delta=0.12, msg=f"{x}, {y}")

    def test_its_name_stands_over_the_middle_of_its_steps(self):
        board = [p for key, part in self.m.parts.items() if key[0] == signs.CREAM for p in part[0]]
        middle = hall.at(sum(hall.STEPS) / 2, -2.6)
        for k in (0, 1):
            self.assertAlmostEqual(sum(p[k] for p in board) / len(board), middle[k], delta=0.05)

    def test_the_ground_makes_room_for_the_court(self):
        self.assertTrue(hall.footprint().contains(Point(354, -126)))
        self.assertFalse(hall.footprint().contains(Point(354, -132)))

    def test_nothing_stands_far_from_it(self):
        near = hall.footprint().buffer(1.3)
        self.assertEqual([p for p in self.points if not near.contains(Point(p[:2]))], [])

    def test_no_wall_is_missing_on_any_side(self):
        self.assertEqual(seen_into(self.m, (41.6, 44.4, 46.5, 48.7, 50.6)), [])

    def test_what_no_photograph_shows_is_marked(self):
        self.assertIn(True, {key[4] for key in self.m.parts})


if __name__ == "__main__":
    unittest.main()
