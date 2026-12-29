"""The Center for Technology and Creativity of Bloomfield (tools/town/bloomfield/techcenter.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"), str(Path(__file__).parent)]
    import mesh
    import techcenter
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class TechCenter(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = mesh.Mesh()
        techcenter.build(cls.m, None)
        cls.points = [p for pos, _, _ in cls.m.parts.values() for p in pos]

    def test_it_stands_where_the_map_has_it(self):
        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        rows = [b for b in plan["buildings"] if b["id"] == techcenter.ID]
        self.assertEqual(len(rows), 1)
        shape = Polygon(rows[0]["ring"] if "ring" in rows[0] else rows[0]["body"][0][0])
        self.assertTrue(techcenter.footprint().buffer(1).intersects(shape))

    def test_its_heights_are_those_of_the_scan(self):
        top = max(p[2] for p in self.points)
        self.assertAlmostEqual(top, 54.25, delta=0.1)
        self.assertGreater(min(p[2] for p in self.points), 38.5)

    def test_nothing_stands_far_from_it(self):
        near = techcenter.footprint().buffer(9)
        self.assertEqual([p for p in self.points if not near.contains(Point(p[:2]))], [])

    def test_no_slates_look_down(self):
        down = [n for key, (_, nrm, _) in self.m.parts.items() if key[0] == techcenter.SLATE
                for n in nrm if n[2] < -0.01]  # fmt: skip
        self.assertEqual(down, [])

    def test_no_wall_is_missing_on_any_side(self):
        # above the letters of the name and the steel screen, which stand free
        self.assertEqual(seen_into(self.m, (42.0, 44.0, 47.0)), [])

    def test_what_no_photograph_shows_is_marked(self):
        self.assertIn(True, {key[4] for key in self.m.parts})


if __name__ == "__main__":
    unittest.main()
