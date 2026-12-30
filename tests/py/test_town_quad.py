"""Bloomfield's campus: halls round the lawn and gymnasium (quad.py, halls.py, gymnasium.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"), str(Path(__file__).parent)]
    import gymnasium
    import halls
    import mesh
    import quad
    import talbott
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into, top_at

    # hall: (build, places and heights in the 2023 scan, heights of the level rays)
    HALLS = {
        quad.CLEE: (halls.build_clee, [
            (132.2, -143.2, 50.88), (138.0, -141.2, 51.88), (146.0, -154.0, 52.07),
            (152.5, -150.0, 50.32), (149.8, -149.1, 51.76), (148.0, -158.6, 39.27),
        ], (41.5, 45.5, 48.0, 49.7)),
        quad.TALBOTT: (talbott.build_talbott, [
            (135.0, -178.0, 47.82), (149.5, -175.0, 48.76), (145.3, -179.0, 50.65),
            (128.5, -178.0, 41.98), (129.0, -188.0, 41.72), (127.2, -188.0, 41.35),
            (128.2, -170.9, 41.15), (131.5, -170.9, 41.93), (127.2, -170.0, 40.66),
            (146.0, -190.4, 38.95),
        ], (42.5, 45.5, 47.5)),
        quad.SCHWEITZER: (halls.build_schweitzer, [
            (135.0, -217.9, 52.3), (149.0, -206.0, 52.19), (153.8, -210.0, 50.74),
            (113.0, -223.0, 49.12), (120.0, -238.0, 49.12), (121.0, -215.0, 50.72),
            (123.6, -222.8, 52.33), (108.5, -224.0, 45.35),
        ], (41.5, 45.5, 48.5)),
        gymnasium.ID: (lambda m, z: gymnasium.build(m, SimpleNamespace(z=z)), [
            (315.0, -170.0, 47.26), (329.0, -170.0, 47.52), (336.5, -184.0, 44.45),
            (336.8, -163.5, 47.95), (339.0, -151.0, 40.3), (321.5, -186.0, 49.0),
        ], (41.5, 43.5, 45.0, 46.5)),
    }  # fmt: skip
    AREA = quad.footprint() | gymnasium.footprint()


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Quad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.halls = {}
        for key, (build, _, _) in HALLS.items():
            cls.halls[key] = mesh.Mesh()
            build(cls.halls[key], lambda x, y: 40.2)

    def test_they_stand_where_the_map_has_them(self):
        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        rows = [b for b in plan["buildings"] if b["id"] in HALLS]
        self.assertEqual(len(rows), 4)
        for row in rows:
            shape = Polygon(row["body"][0][0])
            self.assertGreater(shape.intersection(AREA).area, 0.9 * shape.area, row["name"])

    def test_their_heights_are_those_of_the_scan(self):
        for key, (_, places, _) in HALLS.items():
            for x, y, z in places:
                self.assertAlmostEqual(
                    top_at(self.halls[key], x, y), z, delta=0.25, msg=f"{x}, {y}"
                )

    def test_nothing_stands_far_from_them(self):
        near = AREA.buffer(2.6)
        for m in self.halls.values():
            points = [p for pos, _, _ in m.parts.values() for p in pos]
            self.assertEqual([p for p in points if not near.contains(Point(p[:2]))], [])

    def test_no_wall_is_missing_on_any_side(self):
        for key, (_, _, heights) in HALLS.items():
            self.assertEqual(seen_into(self.halls[key], heights), [], key)

    def test_what_no_photograph_shows_is_marked(self):
        for m in self.halls.values():
            self.assertIn(True, {key[4] for key in m.parts})


if __name__ == "__main__":
    unittest.main()
