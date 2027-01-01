"""The railroad bridge outside Bloomfield's plan (tools/town/bloomfield/broadbridge.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import broadbridge as bridge
    import mesh
    from shapely.geometry import LineString, Point


def land(x, y):
    return bridge.ground(x, y, 43.0)


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class BroadBridge(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = mesh.Mesh(1500.0)
        (x, y), (u, v) = bridge.CENTRE, bridge.STREET
        cls.road = LineString([(x - 80 * u, y - 80 * v), (x + 80 * u, y + 80 * v)]).buffer(7.5)
        bridge.build(cls.m, land, cls.road)
        cls.points = {}
        for key, part in cls.m.parts.items():
            cls.points.setdefault(key[0][1], []).extend(part[0])

    def across(self, x, y):
        dx, dy = x - bridge.CENTRE[0], y - bridge.CENTRE[1]
        return dx * bridge.STREET[1] - dy * bridge.STREET[0]

    def test_the_land_keeps_its_height_at_the_edge_and_far_out(self):
        for x, y in ((105, 560), (222, 560), (-400, 640), (141, 800), (400, 640)):
            self.assertEqual(43.0, land(x, y), (x, y))
        self.assertAlmostEqual(bridge.FLOOR, land(*bridge.CENTRE))

    def test_the_street_meets_the_towns_own_without_a_step(self):
        (x, y), (u, v) = bridge.ENDS, bridge.STREET
        at = [land(x + u * s, y + v * s) for s in range(0, 25)]
        self.assertAlmostEqual(bridge.TOWN, at[0])
        self.assertLess(max(abs(a - b) for a, b in zip(at, at[1:], strict=False)), 0.03)
        self.assertLess(land(x - u, y - v), bridge.TOWN - 0.03)  # under the town's roadway

    def test_nothing_but_curbs_stands_in_the_opening(self):
        for name, points in self.points.items():
            for x, y, z in points:
                if name != "kerb" and abs(self.across(x, y)) < bridge.HALF - 0.1:
                    self.assertGreaterEqual(z, bridge.SEAT - 0.25, name)
        self.assertLess(max(z for *_, z in self.points["kerb"]), bridge.FLOOR + 3.2)

    def test_the_bank_ends_on_the_ground_at_the_plans_edge(self):
        ends = [p for p in self.points["far_lawn"] if abs(p[1] - bridge.EDGE) < 1e-6]
        self.assertGreater(len(ends), 6)
        for x, y, z in ends:
            self.assertAlmostEqual(land(x, y), z, places=3)
        self.assertGreaterEqual(min(y for p in self.points.values() for _, y, _ in p), 560)

    def test_a_tree_on_the_bank_stands_on_it(self):
        x, y = bridge.xy(-40, -1)
        self.assertAlmostEqual(bridge.bed(-40) - 0.28, bridge.lie(x, y, land), delta=0.1)
        self.assertEqual(bridge.FLOOR, bridge.lie(*bridge.CENTRE, land))
        for x, y, *_ in bridge.trees(land):
            self.assertFalse(self.road.contains(Point(x, y)), (x, y))

    def test_the_growth_stays_on_the_banks(self):
        rows = bridge.shrubs(land)
        self.assertGreater(len(rows), 200)
        for _, x, y, z, *_ in rows:
            self.assertGreater(abs(self.across(x, y)), bridge.HALF + 1, (x, y))
            self.assertAlmostEqual(bridge.lie(x, y, land) - 0.25, z)


if __name__ == "__main__":
    unittest.main()
