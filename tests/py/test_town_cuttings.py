"""Tracks run under a street's bridge, not over it."""

import importlib.util
import unittest
from pathlib import Path

try:
    from shapely.geometry import box
except ImportError:
    box = None
KIT = Path(__file__).resolve().parents[2] / "tools" / "town" / "cuttings.py"


@unittest.skipIf(box is None, "needs shapely")
class Cuttings(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("cuttings", KIT)
        self.kit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.kit)
        # a track that climbs 1 m in 100 m, under a street 16 m wide
        self.line = [
            [8.0 * i, 0.0, 50 + 0.08 * i + (6.4 if 9 <= i <= 10 else 0)] for i in range(20)
        ]

    def test_the_track_goes_on_under_a_bridge(self):
        flat, high = self.kit.lowered(self.line)
        self.assertEqual([s[0] for s in high], [72.0, 80.0])
        for x, _, z in flat:
            self.assertAlmostEqual(z, 50 + 0.01 * x, delta=0.3)

    def test_the_bridge_is_the_street_over_the_track_at_those_points_only(self):
        _, high = self.kit.lowered(self.line)
        ways = box(68, -30, 84, 30).union(box(130, -30, 140, 30))
        over = self.kit.crossing(high, ways, box(0, -5, 160, 5))
        self.assertAlmostEqual(over.area, 160, delta=1)
        self.assertTrue(self.kit.crossing([], ways, box(0, -5, 160, 5)).is_empty)

    def test_a_bridge_that_the_scan_leaves_out_is_taken_from_the_place(self):
        ways, track = box(68, -30, 84, 30).union(box(130, -30, 140, 30)), box(0, -5, 160, 5)
        over = self.kit.crossing([], ways, track, box(128, -40, 142, 40))
        self.assertAlmostEqual(over.area, 100, delta=1)
        self.assertEqual(over.bounds[0], 130)

    def test_a_ramp_meets_the_street_at_the_street_s_height(self):
        ways, track = box(60, 2, 90, 30), box(0, -40, 160, 5)
        z, ramps = self.kit.joined(
            lambda _x, _y: 34.0, ways, box(0, 0, 0, 0), track, lambda _x, _y: 35.0
        )
        self.assertAlmostEqual(ramps.area, 90, delta=1)
        self.assertEqual((z(75, 5), z(75, 2), z(75, -20)), (35.0, 35.0, 34.0))
        steps = [z(75, 2 - k) for k in range(12)]
        self.assertEqual(steps, sorted(steps, reverse=True))
        self.assertLess(max(a - b for a, b in zip(steps, steps[1:], strict=False)), 0.2)

    def test_both_sides_of_a_joint_get_the_same_points(self):
        track, zone, road = box(0, 0, 40, 10), box(10, 9, 20, 11), box(12, 5, 30, 20)
        both = [self.kit.dense(g, zone, road) for g in (track, box(-5, 10, 45, 30))]
        rows = [sorted(round(x, 2) for x, y in g.exterior.coords if y == 10 and 10 < x < 20)
                for g in both]  # fmt: skip
        self.assertEqual(rows[0], rows[1])
        self.assertGreaterEqual(len(rows[0]), 11)
        self.assertTrue({11.97, 12.03} <= set(rows[0]))  # at the kerb
        self.assertAlmostEqual(both[0].area, 400)

    def test_an_edge_is_cut_where_a_ramp_begins(self):
        rows = [((0, 0), (10, 0), "bank", None, 30.0, 31.0), ((0, 5), (10, 5), "bank", None, 1, 1)]
        cut = list(self.kit.at_ramps(rows, box(4, -2, 20, 2)))
        self.assertEqual([(a[0], b[0]) for a, b, *_ in cut], [(0, 4), (4, 10), (0, 10)])
        self.assertEqual([round(q, 3) for q in cut[1][-2:]], [30.4, 31.0])
        self.assertEqual(list(self.kit.at_ramps(rows, box(0, 0, 0, 0).buffer(0).buffer(-1))), rows)

    def test_the_edge_of_a_mapped_building_is_no_house(self):
        path = KIT.with_name("shapes.py")
        spec = importlib.util.spec_from_file_location("town_shapes", path)
        kit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kit)
        rows = [
            ("hall", box(0, 0, 60, 30), True),
            ("strip", box(0, -2.4, 60, -0.6), False),
            ("wing", box(61, 0, 69, 12), False),  # a real annexe
            ("shed", box(100, 0, 102.4, 5), False),  # stands alone
        ]
        self.assertEqual(kit.edge_strips(rows), {"strip"})

    def test_a_dark_spot_in_a_lawn_is_no_drive(self):
        lawn = box(0, 0, 40, 40).difference(box(10, 10, 13, 13)).difference(box(20, 36, 23, 40))
        spot, drive = box(10, 10, 13, 13), box(20, 36, 23, 40)
        spec = importlib.util.spec_from_file_location("town_shapes", KIT.with_name("shapes.py"))
        shapes = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(shapes)
        green, yard = shapes.scraps(lawn, spot.union(drive), box(0, 40, 40, 48))
        self.assertAlmostEqual(yard.area, drive.area)
        self.assertAlmostEqual(green.area, lawn.area + spot.area, delta=0.1)


if __name__ == "__main__":
    unittest.main()
