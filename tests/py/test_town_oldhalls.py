"""Seibert Hall, Knox Hall and the college's wooden houses in Bloomfield (seibert.py, knox.py,
park1.py, park23.py, austin.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as Part

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"),
                    str(TOWN / "bloomfield" / "hand"), str(Path(__file__).parent)]  # fmt: skip
    import austin
    import knox
    import mesh
    import park1
    import park23
    import seibert
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into, top_at

    # hall: (module, places and heights of the roof, heights of the level rays)
    HALLS = {
        "Seibert Hall": (seibert, [(68.3, -143.0, 55.55), (66.0, -153.0, 55.55)],
                         (40.6, 43.4, 47.0, 49.6, 53.0)),
        "Knox Hall": (knox, [(73.0, -178.0, 53.2), (74.0, -170.8, 46.0), (83.5, -186.0, 45.55)],
                      (40.6, 43.0, 47.0, 49.6, 52.0)),
        "1 Park Place": (park1, [(89.5, -93.3, 51.7), (99.0, -97.0, 44.8)],
                         (43.0, 46.2, 49.3)),
        "23 Park Place": (park23, [
            (*park23.frame().at(e, n), z) for e, n, z in (
                (6.5, 3.0, 52.2), (8.0, 34.0, 51.86), (22.0, 30.0, 47.72), (12.0, 24.6, 51.16),
                (6.0, 14.0, 50.4), (10.0, 18.0, 50.9), (3.0, 38.2, 44.68),
            )], (42.6, 45.5, 47.2)),
        "19 Austin Place": (Part(ID=austin.GREEN, building=austin.house19,
                                 footprint=austin.footprint), [(201.0, -231.8, 50.45)],
                            (42.2, 45.0, 47.0)),
        "23 Austin Place": (Part(ID=austin.BLUE, building=austin.house23,
                                 footprint=austin.footprint), [(192.9, -194.7, 51.2)],
                            (42.0, 45.0, 48.4)),
    }  # fmt: skip


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class OldHalls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = {name: mesh.Mesh() for name in HALLS}
        for name, (module, _, _) in HALLS.items():
            module.building(cls.m[name], lambda x, y: 40.2)

    def test_they_stand_where_the_map_has_them(self):
        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        for name, (module, _, _) in HALLS.items():
            row = next(b for b in plan["buildings"] if b["id"] == module.ID)
            shape = Polygon(row["body"][0][0])
            self.assertGreater(shape.intersection(module.footprint()).area, 0.93 * shape.area, name)

    def test_their_roofs_are_at_the_height_of_the_scan(self):
        for name, (_, places, _) in HALLS.items():
            for x, y, z in places:
                self.assertAlmostEqual(top_at(self.m[name], x, y), z, delta=0.15, msg=name)

    def test_nothing_stands_far_from_them(self):
        for name, (module, _, _) in HALLS.items():
            reach = 2.7 if "19" in name else 1.7  # its iron stair stands on the lawn
            near = module.footprint().buffer(reach, join_style="mitre")
            points = [p for pos, _, _ in self.m[name].parts.values() for p in pos]
            self.assertEqual([p for p in points if not near.contains(Point(p[:2]))], [], name)

    def test_no_wall_is_missing_on_any_side(self):
        for name, (module, _, heights) in HALLS.items():
            # the squared stones lie 2 cm before the wall that is to be closed
            stones = getattr(module, "STONES", [])
            parts = {k: v for k, v in self.m[name].parts.items() if k[0] not in stones}
            self.assertEqual(seen_into(Part(parts=parts), heights), [], name)

    def test_what_no_photograph_shows_is_marked(self):
        for m in self.m.values():
            self.assertEqual({key[4] for key in m.parts}, {True, False})


if __name__ == "__main__":
    unittest.main()
