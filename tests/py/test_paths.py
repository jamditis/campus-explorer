"""The pure parts of tools/places/build_paths.py: which ways are walkable, slope, shapes."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_paths as bpaths  # noqa: E402


class Walkable(unittest.TestCase):
    def test_footways_steps_and_streets(self):
        self.assertEqual(bpaths.walkable({"highway": "footway"}), 0)
        self.assertEqual(bpaths.walkable({"highway": "steps"}), 1)
        self.assertEqual(bpaths.walkable({"highway": "service"}), 4)
        self.assertEqual(bpaths.walkable({"highway": "footway", "footway": "crossing"}), 8)
        self.assertEqual(bpaths.walkable({"highway": "footway", "incline": "12%"}), 2)

    def test_no_indoor_private_or_motorway(self):
        # AGENTS.md rule 16: nothing indoor is routed
        self.assertIsNone(bpaths.walkable({"highway": "corridor"}))
        self.assertIsNone(bpaths.walkable({"highway": "footway", "indoor": "yes"}))
        self.assertIsNone(bpaths.walkable({"highway": "footway", "level": "2"}))
        self.assertIsNone(bpaths.walkable({"highway": "service", "access": "private"}))
        self.assertIsNone(bpaths.walkable({"highway": "trunk"}))
        self.assertIsNone(bpaths.walkable({"highway": "cycleway"}))


class Slope(unittest.TestCase):
    def test_window_ignores_one_bad_cell(self):
        pts = [(i * 10.0, 0.0) for i in range(5)]
        # a level path with one 3 m spike (a wall in the DEM): over 20 m that reads 15 %, not 30 %
        self.assertAlmostEqual(bpaths.steepest(pts, [100, 100, 103, 100, 100]), 15.0)
        # a steady 10 % ramp
        self.assertAlmostEqual(bpaths.steepest(pts, [100, 101, 102, 103, 104]), 10.0)

    def test_short_edge_measured_end_to_end(self):
        # 4 m with a 1.15 m rise is 28.75 %; under 2 m counts as level; a missing height is unknown
        self.assertAlmostEqual(bpaths.steepest([(0.0, 0.0), (4.0, 0.0)], [100, 101.15]), 28.75)
        self.assertEqual(bpaths.steepest([(0.0, 0.0), (1.5, 0.0)], [100, 101]), 0.0)
        self.assertIsNone(bpaths.steepest([(0.0, 0.0), (4.0, 0.0)], [100, None]))

    def test_end_window_reaches_the_last_sample(self):
        # samples at 0, 10, 20, 25 m: the 3 m rise at the end is 12 % over the last 25 m
        pts = [(0.0, 0.0), (10.0, 0.0), (20.0, 0.0), (25.0, 0.0)]
        self.assertAlmostEqual(bpaths.steepest(pts, [100, 100, 100, 103]), 12.0)

    def test_split_edge_part_way(self):
        nodes = [(0.0, 0.0), (100.0, 0.0)]
        edges = [[0, 1, 0, 3]]
        self.assertEqual(bpaths.split_edge(nodes, edges, 0, 0.4), 2)
        self.assertEqual(nodes[2], (40.0, 0.0))
        self.assertEqual(edges, [[0, 2, 0, 3], [2, 1, 0, 3]])
        self.assertEqual(bpaths.split_edge(nodes, edges, 0, 0.001), 0)

    def test_regrade_keeps_a_tagged_incline_and_drops_a_dem_one(self):
        class Level:
            def sample(self, points):
                return [100.0] * len(points)

        nodes = [(0.0, 0.0), (5.0, 0.0), (10.0, 0.0)]
        edges = [[0, 1, 2, 8], [1, 2, 2 | bpaths.TAGGED_STEEP, 10]]
        bpaths.regrade(nodes, edges, 1, Level())
        self.assertEqual([e[2] & 2 for e in edges], [0, 2])

    def test_a_walk_joins_a_path_point_or_the_path_between_two(self):
        nodes, edges = [(0.0, 0.0), (20.0, 0.0)], [[0, 1, 0, 3]]
        self.assertEqual(bpaths.join(nodes, edges, (0.5, 1.0)), 0)
        n = bpaths.join(nodes, edges, (8.0, 1.5))
        self.assertEqual((n, nodes[n]), (2, (8.0, 0.0)))
        self.assertEqual(sorted(e[:2] for e in edges), [[0, 2], [2, 1]])
        self.assertIsNone(bpaths.join(nodes, edges, (8.0, 2.5)))

    def test_a_closed_line_takes_its_own_edges_and_no_others(self):
        nodes = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 9.0), (10.4, 5.0)]
        along, bend, cross, stub = [0, 1, 2, 9], [1, 2, 0, 0], [0, 2, 0, 0], [4, 3, 0, 0]
        edges = [along, bend, cross, stub]
        # (both ends of `cross` lie on the line, its middle does not: a way of its own)
        bpaths.drop_closed(nodes, edges, [(0.0, 0.2), (10.0, 0.2), (10.0, 10.0)])
        self.assertEqual(edges, [cross, stub])

    def test_no_path_follows_a_closed_line(self):
        root = Path(bpaths.__file__).resolve().parents[2]
        known = json.loads((root / "tools/places/known_walks.json").read_text())
        data = json.loads((root / "viewer/paths.json").read_text())
        flat = data["nodes"]
        nodes = list(zip(flat[::2], flat[1::2], strict=True))
        self.assertTrue(known["closed"])
        for c in known["closed"]:
            with self.subTest(c["name"]):
                line = c["points"]
                for a, b, *_ in data["edges"]:
                    ends = nodes[a], nodes[b]
                    for piece in zip(line, line[1:], strict=False):
                        for p, q in (piece, piece[::-1]):
                            same = math.dist(ends[0], p) < 0.2 and math.dist(ends[1], q) < 0.2
                            self.assertFalse(same, f"{ends} is still a path")

    def test_regrade_leaves_a_slope_measured_on_the_walk(self):
        class Hill:
            def sample(self, points):
                return [float(k) for k in range(len(points))]

        edges = [[0, 1, bpaths.MEASURED, 0]]
        bpaths.regrade([(0.0, 0.0), (50.0, 0.0)], edges, 1, Hill())
        self.assertEqual(edges, [[0, 1, bpaths.MEASURED, 0]])

    def test_resample_keeps_ends(self):
        s = bpaths.resample([(0.0, 0.0), (25.0, 0.0)], 10.0)
        self.assertEqual(s, [(0.0, 0.0), (10.0, 0.0), (20.0, 0.0), (25.0, 0.0)])


class Shapes(unittest.TestCase):
    def test_simplify_drops_straight_points(self):
        pts = [(0, 0), (5, 0.1), (10, 0), (10, 10)]
        self.assertEqual(bpaths.simplify(pts, 0.6), [0, 2, 3])

    def test_a_path_through_a_corner_enters(self):
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        hall = ((0, 10, 0, 10), [square], [])
        # cuts the corner: middle outside the square, but it crosses two walls
        self.assertTrue(bpaths.enters((-2, 4), (4, -2), hall))
        # ends at the wall (a door): not inside
        self.assertFalse(bpaths.enters((-5, 5), (0, 5), hall))
        # a path inside a courtyard (inner ring) is outdoors
        yard = [(4, 4), (6, 4), (6, 6), (4, 6)]
        self.assertFalse(bpaths.enters((4.5, 5), (5.5, 5), ((0, 10, 0, 10), [square], [yard])))

    def test_inside(self):
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertTrue(bpaths.inside((5, 5), square))
        self.assertFalse(bpaths.inside((15, 5), square))


class Published(unittest.TestCase):
    def test_paths_json_is_consistent(self):
        d = json.loads((ROOT / "viewer" / "paths.json").read_text())
        n = len(d["nodes"]) // 2
        self.assertEqual(len(d["nodes"]) % 2, 0)
        for a, b, flags, grade in d["edges"]:
            self.assertTrue(0 <= a < n and 0 <= b < n and a != b)
            self.assertEqual(flags & ~15, 0)
            self.assertGreaterEqual(grade, -1)  # -1: no DEM height there
        places = json.loads((ROOT / "viewer" / "places.json").read_text())["places"]
        osm = {p["osm"] for p in places}
        for e in d["entrances"]:
            self.assertIn(e["osm"], osm)
            self.assertTrue(0 <= e["node"] < n)

    def test_a_step_free_way_reaches_every_known_door(self):
        # the DEM under a building is filled in, so a level plaza before a door can read as steep
        d = json.loads((ROOT / "viewer" / "paths.json").read_text())
        known = json.loads((ROOT / "tools" / "places" / "known_doors.json").read_text())["doors"]
        for door in known:
            ends = {e["node"] for e in d["entrances"] if e["mapped"] and e["osm"] == door["osm"]}
            self.assertTrue(ends, door["name"])
            free = [e for e in d["edges"] if ends & set(e[:2]) and not e[2] & 3]
            self.assertTrue(free, door["name"])


if __name__ == "__main__":
    unittest.main()
