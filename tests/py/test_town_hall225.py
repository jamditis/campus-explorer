"""225 Liberty Hall in Bloomfield (hall225.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"), str(Path(__file__).parent)]
    import hall225
    import mesh
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into, top_at


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class LibertyHall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = mesh.Mesh()
        hall225.building(cls.m)

    def test_it_stands_where_the_map_has_it(self):
        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        row = next(b for b in plan["buildings"] if b["id"] == hall225.ID)
        shape, mine = Polygon(row["body"][0][0]), hall225.footprint()
        self.assertGreater(shape.intersection(mine).area, 0.95 * shape.area)
        self.assertLess(mine.difference(shape.buffer(1.0)).area, 0.05 * shape.area)

    def test_the_roof_is_flat_behind_its_edge(self):
        f = hall225.frame()
        for s, d in ((4, 6), (20.5, 6), (32, 8)):
            self.assertAlmostEqual(top_at(self.m, *f.at(s, d)), hall225.DECK, delta=0.1)

    def test_nothing_stands_far_from_it(self):
        near = hall225.footprint().buffer(2.6)
        points = [p for pos, _, _ in self.m.parts.values() for p in pos]
        self.assertEqual([p for p in points if not near.contains(Point(p[:2]))], [])

    def test_no_wall_is_missing_on_any_side(self):
        self.assertEqual(seen_into(self.m, (41.5, 43.3, 47.4, 50.4, 54.0)), [])

    def test_no_window_crosses_the_door_to_the_street(self):
        side = [s for s in hall225.STREET if s != hall225.STREET[2]]
        for s in side:
            clear = abs(s - hall225.STREET[2]) - 1.85 / 2 - hall225.ENTRY - 0.3  # with its canopy
            self.assertGreater(clear, 0.2)

    def test_what_no_photograph_shows_is_marked(self):
        self.assertEqual({key[4] for key in self.m.parts}, {True, False})


if __name__ == "__main__":
    unittest.main()
