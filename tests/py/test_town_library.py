"""The library of Bloomfield's campus (tools/town/bloomfield/library.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"), str(Path(__file__).parent)]
    import library
    import mesh
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into, top_at


class Ground:
    def z(self, _x, _y):
        return 39.7


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Library(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = mesh.Mesh()
        library.build(cls.m, Ground())

    def test_it_stands_where_the_map_has_it(self):
        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        row = next(b for b in plan["buildings"] if b["id"] == library.ID)
        shape = Polygon(row["body"][0][0])
        own = Polygon([library.at(*p) for p in library.RING])
        self.assertGreater(shape.intersection(own).area, 0.95 * shape.area)

    def test_its_heights_are_those_of_the_scan(self):
        for e, n, z in (
            (10, 10, 49.12),  # the flat roof
            (2.25, 15, 51.2),  # half way up the west slope
            (20.2, 15, 51.2),  # and the east one
            (18.6, 1.0, 53.2),  # the ridge of the south gable
            (16.2, 0.0, 50.5),
            (11.2, 37.5, 53.2),  # and of the north gable
            (21.0, 26.4, 52.1),  # the round dormer
            (21.0, 36.4, 60.75),  # the tower's cap
            (24.0, 26.5, 40.65),  # the landing
            (24.3, 15.0, 40.2),  # the raised bed
            (10.0, 40.0, 37.55),  # the sunken area
            (6.4, 18.0, 51.8),  # a machine
        ):
            self.assertAlmostEqual(
                top_at(self.m, *library.at(e, n)), z, delta=0.15, msg=f"{e}, {n}"
            )

    def test_its_street_door_opens(self):
        doors = [(json.loads(k[3][1])["door"], k[0][0], v[0])
                 for k, v in self.m.parts.items() if k[3]]  # fmt: skip
        self.assertEqual({d["id"] for d, _, _ in doors}, {library.KEY})
        self.assertEqual({d["open"] for d, _, _ in doors}, {100, -100})
        self.assertIn("glass", {cat for _, cat, _ in doors})
        points = [q for _, _, pos in doors for q in pos]
        middle = [(min(q[i] for q in points) + max(q[i] for q in points)) / 2 for i in (0, 1)]
        front = library.at(library.RING[library.STREET][0], library.DORMER[1])
        self.assertLess(Point(middle).distance(Point(front)), 0.5)
        self.assertAlmostEqual(min(q[2] for q in points), library.DOOR, delta=0.05)
        e, n = library.RING[library.STREET][0], library.DORMER[1]
        way = Polygon([library.at(*q) for q in library.flat(e - 0.6, e + 0.3, n - 0.7, n + 0.7)])
        still = [
            k[0][1]
            for k, (pos, _, idx) in self.m.parts.items()
            if not k[3]
            for i in range(0, len(idx), 3)
            if all(41.0 < pos[j][2] < 42.5 for j in idx[i : i + 3])
            and Polygon([pos[j][:2] for j in idx[i : i + 3]]).buffer(0.01).intersects(way)
        ]
        self.assertEqual(still, [], "something stands in the way")

    def test_nothing_stands_far_from_it(self):
        near = library.footprint().buffer(0.5)
        points = [p for pos, _, _ in self.m.parts.values() for p in pos]
        self.assertEqual([p for p in points if not near.contains(Point(p[:2]))], [])

    def test_no_wall_is_missing_on_any_side(self):
        self.assertEqual(seen_into(self.m, (41.0, 44.5, 46.5, 48.9)), [])

    def test_what_no_photograph_shows_is_marked(self):
        self.assertIn(True, {key[4] for key in self.m.parts})


if __name__ == "__main__":
    unittest.main()
