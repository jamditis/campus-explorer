"""What stands along a town's streets: the kit's forms (tools/kit) and where the rules put them
(tools/town/props.py)."""

import importlib.util
import math
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
if HAS_LIBS:
    sys.path.insert(0, str(ROOT / "tools" / "town"))
    import props
    from shapely.geometry import LineString, Point, box

    spec = importlib.util.spec_from_file_location("kit_build", ROOT / "tools" / "kit" / "build.py")
    kit = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT / "tools" / "kit"))
    spec.loader.exec_module(kit)


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Kit(unittest.TestCase):
    def test_every_prop_stands_on_the_ground_within_its_triangles(self):
        for name, e in kit.load().items():
            for lod in range(3):
                with self.subTest(prop=name, lod=lod):
                    s = kit.make(e, lod)
                    self.assertLessEqual(s.count(), e["most"][lod])
                    if name.startswith("beacon_head"):  # hangs from its mast or its wire
                        continue
                    low = min(float(p[..., 2].min()) for p, *_ in s.done().values())
                    self.assertLess(abs(low), 0.35, "floats or is sunk")

    def test_the_viewers_table_is_of_this_kit(self):
        self.assertEqual(sorted(kit.load()), sorted(props.kinds()))


class Plan:
    """A street 10 m wide and 100 m long between two walks, with a house's wall at y = 9."""

    def __init__(self):
        self.d = {"trees": [[20.0, 6.0, 9, 3, 0]]}

    def shape(self, kind):
        if kind == "pave":
            return box(0, 5, 100, 9).union(box(0, -9, 100, -5))
        return box(200, 200, 201, 201)

    def z(self, x, _y):
        return 0.1 * x


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Places(unittest.TestCase):
    def setUp(self):
        self.x = props.Props(Plan())
        self.x.ready(box(0, -5, 100, 5), box(0, 9, 100, 20))

    def test_nothing_stands_in_a_trunk_a_wall_or_another_prop(self):
        self.assertFalse(self.x.put("bench", 20.3, 6.0, 0))
        self.assertFalse(self.x.put("bench", 50, 8.9, 0))
        self.assertTrue(self.x.put("bench", 50, 7, 0))
        self.assertFalse(self.x.put("bench", 50.4, 7, 0))
        self.assertEqual(len(self.x.rows), 1)

    def test_a_pole_or_a_tree_in_the_roadway_is_found_and_a_car_is_not(self):
        for kind, x, y in (("signal_mast", 50, 4.5), ("signal_mast", 60, 5.5), ("car_suv", 70, 3)):
            self.x.put(kind, x, y, 0, always=True)
        self.x.p.d["trees"].append([30.0, 0.0, 9, 3, 0])
        self.assertEqual(self.x.in_the_road(), [("signal_mast", 50, 4.5), ("tree", 30.0, 0.0)])

    def test_a_sign_keeps_its_names_when_props_outside_the_window_go(self):
        for kind, x, y in (("bench", 90, 7), ("sign_street_name", 10, 7), ("bench", 30, 7)):
            self.x.put(kind, x, y, 0, always=True)
        self.x.says = {1: {"own": "Broad St", "cross": "Park St"}}
        self.x.keep(lambda row: row[1] < 50)
        self.assertEqual([r[0] for r in self.x.rows], ["sign_street_name", "bench"])
        got = self.x.square(None, None, 160, (0, 0))
        self.assertEqual(got["says"], {0: {"own": "Broad St", "cross": "Park St"}})

    def test_a_prop_that_the_kit_does_not_have_stops_the_build(self):
        with self.assertRaises(KeyError):
            self.x.put("mailbox", 50, 7, 0)

    def test_what_hangs_from_a_mast_has_the_height_of_its_foot(self):
        self.x.put("beacon_head", 40, 0, 0, always=True, on=(47, 6))
        self.assertAlmostEqual(self.x.rows[-1][3], 4.7)

    def test_the_carts_of_a_house_keep_off_its_drive(self):
        """The side of the house with lawn gets them; with drives on both sides there are none."""
        for lawns, west in ((box(0, -4, 30, 20), True), (box(40, -4, 60, 20), False), (None, None)):
            stood = 0
            for key in range(40):
                x = props.Props(Plan())
                x.ready(box(0, -20, 100, -10), box(30, 9, 40, 20))
                x.lawn = lawns or box(200, 200, 201, 201)
                props.yard(x, f"w{key}", (30, 9), (40, 9), (35, 9))
                carts = [r for r in x.rows if r[0].startswith("cart")]
                stood += len(carts)
                self.assertTrue(all((r[1] < 30) == west for r in carts), carts)
            self.assertEqual(stood > 0, lawns is not None)

    def test_a_look_says_what_stands_at_the_walk(self):
        """`edge` of a look goes before the rule, and "" means that nothing stands there."""
        for edge in ("", "fence_iron"):
            for key in range(30):
                x = props.Props(Plan())
                x.ready(box(0, -20, 100, -10), box(30, 9, 40, 20))
                x.lawn, x.walk = box(0, 2, 100, 9), box(0, 0, 100, 2)
                x.edges[f"w{key}"] = edge
                props.yard(x, f"w{key}", (30, 9), (40, 9), (35, 9))
                rows = {r[0] for r in x.rows if r[0] == "hedge" or r[0].startswith("fence")}
                self.assertEqual(rows, {edge} - {""})

    def test_a_prop_on_a_slope_lies_on_it(self):
        self.x.put("hatch_storm", 40, 0, 0, lie=2.0)
        self.x.put("hatch_storm", 60, 0, math.pi / 2, lie=2.0)
        (*_, uphill, _), (*_, flat, side) = self.x.rows
        self.assertAlmostEqual(uphill, -math.atan(0.1), 3)
        self.assertAlmostEqual(flat, 0, 3)
        self.assertLess(side, 0, "its left, to the west, lies lower")

    def test_what_stands_on_the_roadway_stands_on_it(self):
        """The roadway lies a kerb's height under the walks (build.ground)."""
        self.x.p.sunk = box(0, -5, 100, 5), 0.15
        self.x.put("manhole", 40, 0, 0)
        self.x.put("bench", 40, 7, 0)
        (road, walk) = self.x.rows
        self.assertAlmostEqual(road[3], 4 - 0.15)
        self.assertAlmostEqual(walk[3], 4)

    def test_a_squares_list_is_in_the_viewers_axes(self):
        self.x.put("bench", 50, 7, 1.0)
        self.x.put("bench", 90, 7, 1.0)
        one = self.x.square(0, 0, 80, (1000, 2000))
        self.assertEqual(one["kinds"], ["bench"])
        self.assertEqual(one["rows"], [0, 1050, 5, -2007, 1, 1, -1, 0, 0])

    def test_a_curb_has_its_walk_outside_and_the_traffic_beside_it_ahead(self):
        rows = [{"line": [[0, 0], [100, 0]], "name": "Main Street", "kind": "primary"}]
        for c in props.curbs(self.x.road, rows):
            if c.len < 90:
                continue
            q, turn = c.at(50, 1.0)
            self.assertAlmostEqual(self.x.road.distance(Point(q)), 1.0, 2)
            self.assertAlmostEqual(
                math.cos(turn), 1 if q[1] < 0 else -1, 2, "they drive on the right"
            )

    def streets(self, homes=(), white=()):
        """The rules on that street, with a front walk at x = 60 on its north side."""
        p = self.x.p
        p.homes, p.d["white"] = homes, white
        p.laid = {"pave": p.shape("pave").union(box(59, 9, 61, 20))}
        self.x.ready(box(0, -5, 100, 5), box(0, 25, 100, 30))
        rows = [{"line": [[0, 0], [100, 0]], "name": "Main Street", "kind": "primary"}]
        look = types.SimpleNamespace(CENTER=Point(500, 500).buffer(1))
        return props.Streets(self.x, {"streets": rows, "crossing": []}, look)

    def test_the_curb_is_free_before_a_front_walk_and_a_house_door(self):
        s = self.streets(homes=[("a", (12, 20), (20, 20), (16, 20))])
        c = next(c for c in s.curbs if c.len > 90 and c.at(50, 1)[0][1] > 0)
        at = lambda x: c.line.project(Point(x, 5))  # noqa: E731
        self.assertTrue(s.front(c, at(60)))
        self.assertTrue(s.front(c, at(57), 3.2))
        self.assertFalse(s.front(c, at(40), 3.2))
        s.fronts()
        for x, free in ((60, False), (16, False), (40, True)):
            self.assertEqual(self.x.clear(x, 5.6, 0.3), free, x)

    def test_two_lines_of_the_map_that_share_a_street_mouth_bring_one_set_of_signs(self):
        s = self.streets()
        s.map["streets"].append({"line": [[85, -60], [85, 60]], "name": "Oak", "kind": "primary"})
        s.look.CORNERS = [("both", 80, 0, 90), ("both", 86, 0, 90), ("right", 20, 0, 270)]
        s.corner_signs()
        ways = [round(r[4] % math.tau, 1) for r in self.x.rows if r[0] == "sign_stop"]
        self.assertEqual(sorted(ways), [0.0, 3.1, 3.1])
        self.assertEqual([q[0] for q in s.lost if "second" in q[0]], ["a second sign_stop"] * 2)

    def test_a_sign_whose_very_spot_was_seen_stands_there_and_a_name_sign_has_its_streets(self):
        s = self.streets()
        s.look.CORNERS = [("at", 70, 7, 0), ("names", 40, 7, 90, "Main Street", "Oak")]
        s.corner_signs()
        self.assertEqual([r[:3] for r in self.x.rows], [["sign_stop", 70, 7],
                                                        ["sign_street_name", 40, 7]])  # fmt: skip
        self.assertEqual(self.x.says, {1: {"own": "Main Street", "cross": "Oak"}})

    def test_a_curb_sign_says_what_the_cars_do_and_stands_clear_of_a_pole(self):
        for share, kind in ((0.5, "sign_parking"), (0, "sign_no_parking")):
            self.setUp()
            s = self.streets()
            s.p.d["signals"], s.p.x0, s.p.y0, s.p.x1, s.p.y1 = [], 0, -50, 100, 50
            s.map["streets"][0]["oneway"] = False
            s.look.parking = lambda *_, share=share: share
            self.x.rows = [["utility_pole", x, 5.6, 0, 0, 1, -1, 0, 0] for x in (3, 47, 91)]
            s.small_signs()
            signs = [r for r in self.x.rows if r[0] in ("sign_parking", "sign_no_parking")]
            self.assertGreater(len(signs), 2)
            self.assertEqual({r[0] for r in signs}, {kind})
            for r in signs:
                self.assertTrue(all(math.dist(r[1:3], (x, 5.6)) >= 2.5 for x in (3, 47, 91)))

    def test_a_crossing_has_a_plate_at_both_ends_on_the_walks(self):
        bars = [[[[49, y], [51.9, y], [51.9, y + 0.5], [49, y + 0.5]]] for y in range(-4, 4)]
        s, got = self.streets(white=bars), []
        n = s.plates(types.SimpleNamespace(poly=lambda pts, _: got.append(pts)), "red")
        self.assertEqual(n, 2)
        for pts in got:
            for x, y, _ in pts:
                self.assertTrue(5 < abs(y) < 6.5 and 49 < x < 52, (x, y))

    def test_the_kinds_of_trees_fit_their_heights_and_their_shares(self):
        d = {"trees": [[i * 1.7, i * 0.9, 5 if i % 2 else 20, 3, 0] for i in range(4000)]}
        props.species(d, [("Small", 1, 0, 8), ("Oak", 3, 8, 99), ("Pine", 1, 8, 99)])
        kinds = [d["kinds"][t[4]] for t in d["trees"]]
        self.assertEqual({k for k, t in zip(kinds, d["trees"], strict=True) if t[2] < 8}, {"Small"})
        self.assertAlmostEqual(kinds.count("Oak") / 2000, 0.75, 1)

    def test_a_tree_whose_kind_was_seen_keeps_it(self):
        d = {"trees": [[i, 0, 20, 3, "Pine"] for i in range(50)]}
        props.species(d, [("Small", 1, 0, 8), ("Oak", 30, 8, 99), ("Pine", 1, 8, 99)])
        self.assertEqual({d["kinds"][t[4]] for t in d["trees"]}, {"Pine"})


@unittest.skipUnless(HAS_LIBS and importlib.util.find_spec("matplotlib"), "needs matplotlib too")
class Crossings(unittest.TestCase):
    def test_the_avenues_crossings_are_two_lines_with_a_stop_line_and_others_bars(self):
        sys.path.insert(0, str(ROOT / "tools" / "town" / "bloomfield"))
        import streetscape

        line = LineString(streetscape.AVENUE[2])  # between Ward Street and Six Points
        mid, on = line.interpolate(0.35, normalized=True), line.interpolate(0.36, normalized=True)
        d = math.dist(mid.coords[0], on.coords[0])
        way = ((on.x - mid.x) / d, (on.y - mid.y) / d)
        across = (-way[1], way[0])

        def bar(c, k):
            at = (c[0] + across[0] * k, c[1] + across[1] * k)
            return [
                [
                    [
                        at[0] + across[0] * a + way[0] * b,
                        at[1] + across[1] * a + way[1] * b,
                    ]
                    for a, b in ((-0.25, -1.45), (0.25, -1.45), (0.25, 1.45), (-0.25, 1.45))
                ]
            ]

        far = (300.0, 200.0)
        here = [bar((mid.x, mid.y), k * 1.1) for k in range(-6, 7)]
        there = [bar(far, k * 1.1) for k in range(-6, 7)]
        plan = types.SimpleNamespace(d={"white": here + there, "signals": [
            [mid.x + way[0] * 8, mid.y + way[1] * 8]]})  # fmt: skip
        white = props.unary_union([props.Polygon(r[0]) for r in here + there])
        road = line.buffer(9).union(Point(far).buffer(12)).difference(white)
        got = streetscape.crossings(
            plan, {"white": white, "road": road, "yellow": props.Polygon()}
        )["white"]  # fmt: skip
        near = got.intersection(mid.buffer(10))
        parts = sorted(g.area for g in near.geoms if g.length > 8)
        self.assertEqual(len(parts), 3)
        self.assertAlmostEqual(parts[1], parts[2], 0)  # both lines go from curb to curb
        self.assertEqual(len(got.intersection(Point(far).buffer(12)).geoms), 13)


if __name__ == "__main__":
    unittest.main()
