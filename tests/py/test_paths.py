"""The pure parts of tools/places/build_paths.py: which ways are walkable, slope, shapes."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_paths as bpaths  # noqa: E402
import crosswalks  # noqa: E402
import town_walks  # noqa: E402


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


class KnownDoor(unittest.TestCase):
    def test_a_door_that_says_which_way_it_faces_goes_to_the_viewer(self):
        door = {"x": 1.0, "z": 2.0, "out": [0.0, -1.0]}
        entrance = bpaths.door_entrance("way/1", 7, door)
        self.assertEqual(entrance["door"], [1.0, 2.0])
        self.assertEqual(entrance["out"], [0.0, -1.0])
        # the campus's list gives no facing: a plain mapped entrance
        plain = bpaths.door_entrance("way/1", 7, {"x": 1.0, "z": 2.0})
        self.assertEqual(plain, {"osm": "way/1", "node": 7, "mapped": True})
        # a spot set by hand goes with its door
        hand = bpaths.door_entrance("way/1", 7, door | {"from": [1.0, 8.0]})
        self.assertEqual(hand["from"], [1.0, 8.0])

    def test_a_door_for_the_visitor_alone_changes_no_route(self):
        nodes = [(0.0, 0.0), (50.0, 0.0)]
        entrances = [{"osm": "way/1", "node": n, "mapped": False} for n in (0, 1)]
        door = {"osm": "way/1", "x": 48.0, "z": 1.0, "out": [0.0, 1.0], "front_only": True}
        bpaths.mark_front(entrances, nodes, door)
        self.assertEqual(entrances[0], {"osm": "way/1", "node": 0, "mapped": False})
        self.assertEqual(entrances[1]["door"], [48.0, 1.0])
        self.assertEqual((entrances[1]["node"], entrances[1]["mapped"]), (1, False))

    def test_the_viewer_has_every_front_door_of_both_lists(self):
        for doors, paths in (
            ("known_doors.json", "paths.json"),
            ("known_doors_bloomfield.json", "paths-bloomfield.json"),
        ):
            listed = json.loads((ROOT / "tools" / "places" / doors).read_text())["doors"]
            ends = json.loads((ROOT / "viewer" / paths).read_text())["entrances"]
            fronts = [d for d in listed if "out" in d]
            self.assertEqual(len(fronts), len({d["osm"] for d in fronts}), "one front a building")
            for d in fronts:
                got = [e for e in ends if e["osm"] == d["osm"] and "out" in e]
                self.assertEqual(
                    [(e["door"], e["out"], e.get("from")) for e in got],
                    [([d["x"], d["z"]], d["out"], d.get("from"))],
                    d["name"],
                )

    def test_a_town_walk_to_a_door_ends_the_routes_there(self):
        walks = json.loads((ROOT / "tools" / "places" / "known_walks_bloomfield.json").read_text())
        data = json.loads((ROOT / "viewer" / "paths-bloomfield.json").read_text())
        flat = data["nodes"]
        nodes = list(zip(flat[::2], flat[1::2], strict=True))
        for w in walks["walks"]:
            end = w["points"][-1]
            ends = [e for e in data["entrances"] if math.dist(nodes[e["node"]], end) < 0.2]
            self.assertEqual([("door" in e, e["mapped"]) for e in ends], [(True, True)], w["name"])

    def test_the_town_list_has_one_door_a_building(self):
        doors = json.loads((ROOT / "tools" / "places" / "known_doors_bloomfield.json").read_text())
        places = json.loads((ROOT / "viewer" / "bloomfield.json").read_text())["places"]
        chosen = {p.get("osm") for p in places if p.get("kind") == "building"}
        seen = [d["osm"] for d in doors["doors"]]
        self.assertEqual(len(seen), len(set(seen)))
        self.assertLessEqual(set(seen), chosen)
        for d in doors["doors"]:
            self.assertAlmostEqual(math.hypot(*d["out"]), 1.0, places=2, msg=d["name"])
            if "from" in d:  # before the door, on the side it faces
                dx, dz = d["from"][0] - d["x"], d["from"][1] - d["z"]
                ahead = dx * d["out"][0] + dz * d["out"][1]
                self.assertGreater(ahead, 4.0, msg=d["name"])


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

    def test_a_town_keeps_its_largest_piece_alone(self):
        local = {1: (0, 0), 2: (90, 0), 3: (0, 50), 4: (70, 50), 5: (0, 90), 6: (20, 90)}
        edges = {(a, a + 1, a): (0, [a, a + 1]) for a in (1, 3, 5)}
        self.assertEqual(list(bpaths.drop_small_pieces(edges, local)), [(1, 2, 1), (3, 4, 3)])
        self.assertEqual(list(bpaths.drop_small_pieces(edges, local, largest=True)), [(1, 2, 1)])

    def test_inside(self):
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertTrue(bpaths.inside((5, 5), square))
        self.assertFalse(bpaths.inside((15, 5), square))


def crossroads():
    """Two streets 8 m wide that meet at (0, 0); a strip of lawn, then a walk from 5.5 to 7.5 m."""
    town = town_walks.Town.__new__(town_walks.Town)
    town.limit = {"x0": -100, "x1": 100, "z0": -100, "z1": 100}

    def four(ring):
        return [[[(x * i, z * j) for x, z in ring]] for i in (1, -1) for j in (1, -1)]

    walk = [(5.5, 5.5), (120, 5.5), (120, 7.5), (7.5, 7.5), (7.5, 120), (5.5, 120)]
    verge = [(4, 4), (120, 4), (120, 5.5), (5.5, 5.5), (5.5, 120), (4, 120)]
    block = [(7.5, 7.5), (120, 7.5), (120, 120), (7.5, 120)]
    town.walk, town.lawn = (
        town_walks.Ground(four(walk)),
        town_walks.Ground(four(verge) + four(block)),
    )
    town.road = town_walks.Ground([[[(-120, -4), (120, -4), (120, 4), (-120, 4)]]])
    across = town_walks.Ground([[[(-4, -120), (4, -120), (4, 120), (-4, 120)]]])
    along, town.road = town.road, type("Both", (), {})()
    town.road.has = lambda x, z: along.has(x, z) or across.has(x, z)
    # the four arms from the middle (0), and a walk of the map on lawn beside one of them
    local = {0: (0, 0), 1: (150, 0), 2: (-90, 0), 3: (0, 90), 4: (0, -90), 5: (20, 9), 6: (90, 9)}
    edges = {(0, n, n): (4, [0, n]) for n in (1, 2, 3, 4)} | {(5, 6, 5): (0, [5, 6])}
    kinds = dict.fromkeys((1, 2, 3, 4), "residential") | {5: "footway"}
    return town, edges, local, kinds


class Town(unittest.TestCase):
    def setUp(self):
        self.town, edges, self.local, kinds = crossroads()
        self.edges, self.metres = self.town.lay(edges, self.local, kinds)
        self.walks = {k: v for k, v in self.edges.items() if not v[0] & 4}

    def test_walks_lie_on_the_drawn_ones_and_streets_are_cut_at_the_limit(self):
        for flags, run in self.walks.values():
            for n in run if not flags & 8 else ():
                self.assertTrue(self.town.walk.has(*self.local[n]), self.local[n])
        self.assertTrue(
            all(
                abs(v) <= 100 for _f, run in self.edges.values() for n in run for v in self.local[n]
            )
        )
        self.assertAlmostEqual(self.metres["moved"], 72, delta=4)
        self.assertEqual(self.metres["lawn"], 0)
        # eight walks, and one of them is the map's already
        self.assertAlmostEqual(self.metres["added"], 7 * 85, delta=60)

    def test_a_walker_gets_everywhere_without_walking_along_a_street(self):
        adj = {}
        for a, b, _k in self.walks:
            adj.setdefault(a, set()).add(b)
            adj.setdefault(b, set()).add(a)
        seen, todo = set(), [next(iter(adj))]
        while todo:
            n = todo.pop()
            if n not in seen:
                seen.add(n)
                todo += adj[n]
        self.assertEqual(seen, set(adj))

    def test_each_street_is_crossed_once_at_the_corner(self):
        over = [run for flags, run in self.walks.values() if flags & 8]
        for run in over:
            self.assertLess(max(math.hypot(*self.local[n]) for n in run), 24)
        # a crossing meets the street in its middle: two parts for each of the four streets
        street = {n for key, (flags, _run) in self.edges.items() if flags & 4 for n in key[:2]}
        middles = [n for run in over for n in (run[0], run[-1]) if n in street]
        self.assertEqual((len(over), len(middles), len(set(middles))), (8, 8, 4))

    def test_a_drive_meets_the_walk_that_it_crosses(self):
        town, edges, local, kinds = crossroads()
        local |= {7: (-40, 0), 8: (-40, 30), 9: (-30, 3), 10: (-30, 12)}
        edges |= {(7, 8, 7): (4, [7, 8]), (9, 10, 9): (0, [9, 10])}
        out, _metres = town.lay(edges, local, kinds | {7: "service", 9: "footway"})
        ends = {n for a, b, (k, _part) in out for n in (a, b) if k == 7}
        walks = {n for key, (flags, _run) in out.items() if not flags & 5 for n in key[:2]}
        joints = [local[n] for n in ends & walks]
        self.assertEqual(len(joints), 1)
        self.assertAlmostEqual(joints[0][0], -40)
        self.assertAlmostEqual(joints[0][1], 6.5, delta=0.3)

    def test_a_sliver_of_paving_at_the_curb_is_no_walk(self):
        town, *_rest = crossroads()
        walk, sliver = town.walk, town_walks.Ground([[[(4, 4), (120, 4), (120, 4.5), (4, 4.5)]]])
        town.walk = type("Both", (), {})()
        town.walk.has = lambda x, z: walk.has(x, z) or sliver.has(x, z)
        far, _at = town._off((38, 0), (40, 0), (42, 0), 1)
        self.assertAlmostEqual(far, 6.5, delta=0.3)

    def test_a_street_without_a_walk_gets_none(self):
        town, edges, local, _kinds = crossroads()
        out, metres = town.lay(edges, local, dict.fromkeys((1, 2, 3, 4), "service"))
        self.assertEqual(metres["added"], 0)
        self.assertEqual(sum(1 for flags, _run in out.values() if not flags & 4), 1)

    def test_a_jog_gets_a_straight_way_only_over_paving(self):
        town, *_rest = crossroads()
        # the walk along the street, 2 m wide, with a side step of 1 m in it
        nodes = [(20.0, 6.0), (40.0, 6.0), (41.0, 7.0), (60.0, 7.0)]
        edges = [[0, 1, 0, 2], [1, 2, 2, 9], [2, 3, 0, 4]]
        self.assertEqual(town.shorten(nodes, edges), 1)
        a, b, flags, grade = edges[-1]
        self.assertEqual((flags, grade), (2, 9))  # as steep as the step that it passes
        self.assertGreater(abs(nodes[a][0] - nodes[b][0]), 10)
        self.assertEqual([nodes[a][1], nodes[b][1]], [6.0, 7.0])
        self.assertEqual(len(edges), 6)  # the two walks are cut where it joins them
        # the same step over the lawn beside the walk
        lawn = [(20.0, 9.0), (40.0, 9.0), (41.0, 10.0), (60.0, 10.0)]
        self.assertEqual(town.shorten(lawn, [[0, 1, 0, 0], [1, 2, 0, 0], [2, 3, 0, 0]]), 0)
        # and a corner is no jog
        corner = [(20.0, 6.5), (6.5, 6.5), (6.5, 20.0)]
        self.assertEqual(town.shorten(corner, [[0, 1, 0, 0], [1, 2, 0, 0]]), 0)

    def test_a_crossing_of_the_map_goes_to_the_middle_of_the_marked_one(self):
        town, *_rest = crossroads()
        town.marked = [((30.0, -3.5), (30.0, 3.5))]
        town.lawn = town_walks.Ground([])  # the way from the curb to the walk is paved there
        # the walks on both sides, the crossing of the map 2 m beside the marked one, the street
        nodes = [
            (10, -6.5),
            (60, -6.5),
            (10, 6.5),
            (60, 6.5),
            (32, -6.5),
            (32, 6.5),
            (0, 0),
            (99, 0),
        ]
        edges = [[0, 4, 0, 0], [4, 1, 0, 0], [2, 5, 0, 0], [5, 3, 0, 0], [4, 5, 8, 3], [6, 7, 4, 0]]
        self.assertEqual(town.mark(nodes, edges), 1)
        over = [(nodes[a], nodes[b]) for a, b, flags, _grade in edges if flags & 8]
        self.assertEqual({p[0] for line in over for p in line}, {30.0})
        self.assertAlmostEqual(sum(abs(b[1] - a[1]) for a, b in over), 7.0)
        self.assertEqual(bpaths.largest(nodes, edges), 0)  # the walks and the street stay joined
        # without a walk on one side the map's crossing stays
        lone = [[0, 4, 0, 0], [4, 5, 8, 3]]
        self.assertEqual(town.mark(nodes[:6], lone), 0)
        self.assertEqual(len(lone), 2)

    def test_the_marked_crossings_come_from_what_the_model_paints(self):
        folder = ROOT / "tools" / "town" / "bloomfield"
        white = json.loads((folder / "plan.json").read_text())["white"]
        lines = crosswalks.crosswalks(folder, white)
        self.assertGreater(len(lines), 100)
        # the one from the island to the Six Points shops, drawn by hand in CROSSINGS
        self.assertIn(((-26.5, -325.5), (-39.9, -337.9)), lines)
        self.assertEqual(sum(crosswalks.same(line, lines[-1]) for line in lines), 1)

    def test_the_room_of_a_walk_ends_at_its_edge(self):
        town, *_rest = crossroads()
        nodes = [(20.0, 6.0), (60.0, 6.0), (10.0, 4.0), (10.0, -4.0)]
        edges = [[0, 1, 0, 0], [1, 0, 0, 0], [2, 3, 8, 0], [0, 1, 4, 0], [0, 1, 1, 0]]
        town.rooms(nodes, edges)
        right, left = divmod(edges[0][4], 16)  # to the east: the block is on the right
        self.assertAlmostEqual(right, 14, delta=1)
        self.assertAlmostEqual(left, 4, delta=1)
        self.assertEqual(divmod(edges[1][4], 16), (left, right))
        self.assertEqual([len(e) for e in edges[2:]], [5, 5, 4])  # no room on stairs


class Published(unittest.TestCase):
    def test_the_town_graph_is_consistent_and_keeps_to_its_limit(self):
        d = json.loads((ROOT / "viewer" / "paths-bloomfield.json").read_text())
        town = json.loads((ROOT / "viewer" / "bloomfield.json").read_text())
        points = list(zip(d["nodes"][::2], d["nodes"][1::2], strict=True))
        at = town["limit"]
        for x, z in points:
            self.assertTrue(at["x0"] - 1 <= x <= at["x1"] + 1 and at["z0"] - 1 <= z <= at["z1"] + 1)
        for a, b, flags, grade, *room in d["edges"]:
            self.assertTrue(0 <= a < len(points) and 0 <= b < len(points) and a != b)
            self.assertTrue(flags & ~15 == 0 and grade >= -1)
            self.assertEqual(len(room), 0 if flags & 1 else 1)
            self.assertTrue(all(0 <= v < 256 for v in room))
        osm = {p.get("osm") for p in town["places"]}
        for e in d["entrances"]:
            self.assertIn(e["osm"], osm)
            self.assertTrue(0 <= e["node"] < len(points))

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
        for door in (door for door in known if not door.get("front_only")):
            ends = {e["node"] for e in d["entrances"] if e["mapped"] and e["osm"] == door["osm"]}
            self.assertTrue(ends, door["name"])
            free = [e for e in d["edges"] if ends & set(e[:2]) and not e[2] & 3]
            self.assertTrue(free, door["name"])


if __name__ == "__main__":
    unittest.main()
