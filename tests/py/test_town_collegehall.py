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
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into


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

    def top_at(self, x, y):
        """The height of the highest level face over a place."""
        tops = []
        for pos, nrm, idx in self.m.parts.values():
            for i in range(0, len(idx), 3):
                a, b, c = (pos[k] for k in idx[i : i + 3])
                if nrm[idx[i]][2] > 0.9 and Polygon([a[:2], b[:2], c[:2]]).covers(Point(x, y)):
                    tops.append(a[2])
        return max(tops)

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
        ):
            self.assertAlmostEqual(self.top_at(x, y), z, delta=0.12, msg=f"{x}, {y}")

    def test_the_ground_makes_room_for_the_court(self):
        self.assertTrue(hall.footprint().contains(Point(354, -126)))
        self.assertFalse(hall.footprint().contains(Point(354, -132)))

    def test_nothing_stands_far_from_it(self):
        near = hall.footprint().buffer(0.5)
        self.assertEqual([p for p in self.points if not near.contains(Point(p[:2]))], [])

    def test_no_wall_is_missing_on_any_side(self):
        self.assertEqual(seen_into(self.m, (41.6, 44.4, 46.5, 48.7)), [])

    def test_what_no_photograph_shows_is_marked(self):
        self.assertIn(True, {key[4] for key in self.m.parts})


if __name__ == "__main__":
    unittest.main()
