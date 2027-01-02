"""The land round a town meets the town's own ground along its edge (tools/town/seam.py)."""

import importlib.util
import json
import math
import sys
import types
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import mesh
    import outskirts
    import seam
    import shapely

LAWN = ("grass", "city_lawn", "#7fae5a")
ROOF = ("", "roof_far", "#6d6b68")
BOX = (0, 0, 240, 200)


def hill(x, y):
    """Ground with a ridge that the coarse net of the land outside does not know."""
    return 40 + 3 * math.sin(x / 17) + 2 * math.cos(y / 11)


def town():
    """A lawn on the hill, with a road 0.3 m lower that leaves over the north edge and a house
    across the east edge, which has a roof and no ground under it."""
    m = mesh.Mesh()
    for i in range(0, 240, 4):
        for j in range(0, 200, 4):
            if i == 236 and 100 <= j < 112:
                continue
            low = 0.3 if 80 <= i < 92 else 0.0
            ring = [(i, j), (i + 4, j), (i + 4, j + 4), (i, j + 4)]
            m.poly([(x, y, hill(x, y) - low) for x, y in ring], LAWN)
    m.poly([(230, 100, 52), (240, 100, 52), (240, 112, 52), (230, 112, 52)], ROOF)
    return m


def land(rim=None):
    """The plain land round that town, as the build makes it."""
    far = {"reach": 360, "step": 120, "nx": 9, "ny": 9, "buildings": [], "river": [], "road": []}
    far["green"], at = [], [(120 * (i - 3), 120 * (j - 3)) for j in range(9) for i in range(9)]
    far["z"] = [hill(*q) for q in at]
    p = types.SimpleNamespace(own=None, d={"rails": [[[0, 900], [9, 900]]]}, z=hill)
    p.x0, p.y0, p.x1, p.y1 = BOX
    p.shape = lambda key, src: shapely.union_all([])
    m = mesh.Mesh(1500.0)
    outskirts.build(m, p, far, build.lay, None, rim)
    return m


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Seam(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rim = seam.Rim(town(), BOX, hill)

    def test_land_that_starts_over_the_ground_is_named_with_its_place(self):
        found = seam.cracks(self.rim, land())
        self.assertGreater(len(found), 3)
        long, high, a, b = found[0]
        self.assertGreater(long, 5)
        self.assertGreater(high, 0.1)
        self.assertTrue(all(0 <= v <= 240 for v in (*a, *b)))

    def test_land_that_follows_the_edge_leaves_no_crack(self):
        m = land(self.rim)
        self.assertEqual([], seam.cracks(self.rim, m))
        out = seam.lowest(m, [self.rim.at(s, -0.05) for s in self.rim.s])
        # nor a step that one sees from outside, but at the kerbs of the road
        self.assertLess(float(sorted(self.rim.low - out)[int(0.95 * len(out))]), 0.2)

    def test_a_house_across_the_edge_does_not_lift_the_land(self):
        s = self.rim.along(240, 106)
        self.assertAlmostEqual(hill(240, 106), self.rim.z(240, 106), delta=0.3)
        self.assertEqual((240, 106), self.rim.at(s))

    def test_missing_land_is_a_crack(self):
        self.assertEqual(1, len(seam.cracks(self.rim, mesh.Mesh())))

    def test_the_build_stops_at_a_crack(self):
        with self.assertRaisesRegex(SystemExit, "1 cracks"):
            build.finish([], [], (), [(5.0, 0.3, (0, 0), (5, 0))])


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Streets(unittest.TestCase):
    core = build.box(0, 0, 200, 200) if HAS_LIBS else None

    def test_a_street_goes_on_as_wide_as_the_town_ends_it_with_its_line_and_walks(self):
        rows = [[100, 200], [100, 420]], [[100, 300], [200, 300]]
        lanes = [["residential", row] for row in rows]
        road, yellow = build.box(94, 0, 106, 200), build.box(99.9, 0, 100.1, 200)
        got = outskirts.streets(lanes, self.core, road, yellow)
        at = build.Point
        for inside, outside in ((at(105.9, 210), at(106.2, 210)), (at(150, 304.4), at(150, 304.7))):
            self.assertTrue(got["road"].covers(inside))
            self.assertFalse(got["road"].covers(outside))
        self.assertLess(got["line"].distance(at(100, 250)), 0.2)
        self.assertGreater(got["line"].distance(at(150, 300)), 30, "the town shows no line there")
        self.assertTrue(got["walk"].covers(at(108, 250)))
        self.assertEqual(0, got["walk"].intersection(got["road"]).area)
        self.assertFalse(got["line"].intersects(at(100, 300).buffer(5)), "none over a crossing")

    def test_a_street_at_a_slant_keeps_its_width_and_leaves_no_corner_open(self):
        """Its middle leaves the town at 45 degrees: along the edge it is 1.41 times as wide."""
        for dx, dy in ((1, 1), (37.3, 7)):  # the second: the flattest exit of Bloomfield
            way = math.hypot(dx, dy)
            x, y = dx / way, dy / way
            road = build.LineString([(100 - 90 * x, 200 - 90 * y), (100 + 90 * x, 200 + 90 * y)])
            lanes = [["residential", [[100, 200], [100 + 150 * x, 200 + 150 * y]]]]
            town = road.buffer(5, cap_style="flat").intersection(self.core)
            got = outskirts.streets(lanes, self.core, town)["road"]
            mid = 100 + 100 * x, 200 + 100 * y
            across = build.LineString(
                [(mid[0] + 20 * y, mid[1] - 20 * x), (mid[0] - 20 * y, mid[1] + 20 * x)]
            )
            self.assertAlmostEqual(10, across.intersection(got).length, places=2)
            seam = build.LineString([(-200, 200.001), (400, 200.001)]).intersection(got)
            self.assertAlmostEqual(10 * way / dy, seam.length, places=1)
            self.assertEqual(0, got.intersection(self.core).area)

    def test_a_street_starts_on_the_middle_of_the_towns_roadway(self):
        """The map's line lies 2 m beside it: no side of the street may run into the town's walk."""
        road = build.box(97, 0, 107, 200)
        for row in ([[100, 200], [100, 420]], [[100, 420], [100, 200]]):
            got = outskirts.streets([["residential", row]], self.core, road)["road"]
            for y, low, high in ((200.1, 97, 107), (241, 95, 105), (400, 95, 105)):
                span = got.intersection(build.LineString([(0, y), (200, y)])).bounds
                self.assertAlmostEqual(low, span[0], delta=0.05)
                self.assertAlmostEqual(high, span[2], delta=0.05)

    def test_a_painted_line_does_not_divide_the_roadway(self):
        """The real width of a narrow street counts, not that of the strip beside its line."""
        road = build.box(97, 0, 99.9, 200) | build.box(99.9, 0, 100.1, 200)
        road = [road, build.box(100.1, 0, 102.5, 200)]
        got = outskirts.streets(
            [["residential", [[100, 200], [100, 420]]]], self.core, build.unary_union(road)
        )
        span = got["road"].intersection(build.LineString([(0, 200.1), (200, 200.1)])).bounds
        self.assertAlmostEqual(97, span[0], delta=0.01)
        self.assertAlmostEqual(102.5, span[2], delta=0.01)

    def test_two_streets_that_share_an_opening_stay_in_it(self):
        road = build.box(80, 0, 115, 200)
        rows = [[[82, 200], [82, 420]], [[112, 200], [112, 420]]]
        got = outskirts.streets([["residential", r] for r in rows], self.core, road)["road"]
        span = got.intersection(build.LineString([(0, 200.1), (200, 200.1)])).bounds
        self.assertAlmostEqual(80, span[0], delta=0.05)
        self.assertAlmostEqual(115, span[2], delta=0.05)

    def test_a_curb_along_the_edge_does_not_widen_a_street(self):
        """The town's roadway spreads in its last 10 cm, where its curb turns along the edge."""
        road = build.unary_union([build.box(97, 0, 103, 200), build.box(97, 199.9, 108, 200)])
        got = outskirts.streets([["residential", [[100, 200], [100, 420]]]], self.core, road)
        span = got["road"].intersection(build.LineString([(0, 200.1), (200, 200.1)])).bounds
        self.assertAlmostEqual(97, span[0], delta=0.01)
        self.assertAlmostEqual(103, span[2], delta=0.01)

    def test_a_street_from_the_corner_of_a_crossing_leaves_through_it(self):
        road = build.box(80, 0, 100, 200)
        got = outskirts.streets([["residential", [[104, 200], [104, 420]]]], self.core, road)
        span = got["road"].intersection(build.LineString([(0, 200.1), (200, 200.1)])).bounds
        self.assertAlmostEqual(100, span[2], delta=0.05)

    def test_a_short_row_still_meets_the_next_one(self):
        road = build.box(98, 0, 106, 200)
        row = [[100, 200], [100, 205]]
        self.assertEqual((100, 205), outskirts.eased(row, build.Point(102, 200))[-1])
        rows = [["residential", row], ["residential", [[100, 205], [100, 420]]]]
        got = outskirts.streets(rows, self.core, road)["road"]
        self.assertEqual("Polygon", got.geom_type)

    def test_the_yellow_line_goes_on_from_the_towns_own(self):
        road, yellow = build.box(93, 0, 107, 200), build.box(100.6, 0, 100.9, 200)
        rows = [[100, 200], [100, 420]]
        for row in (rows, rows[::-1]):
            got = outskirts.streets([["primary", row]], self.core, road, yellow)["line"]
            at = lambda y, g=got: build.LineString([(0, y), (200, y)]).intersection(g).centroid.x  # noqa: E731
            self.assertAlmostEqual(100.75, at(200.1), places=2)
            self.assertAlmostEqual(100, at(300), places=2)

    def test_the_line_goes_on_where_the_map_only_starts_a_new_row(self):
        lanes = [["primary", [[100, 200], [100, 300]]], ["primary", [[100, 300], [100, 420]]]]
        at = build.Point(100, 300)
        self.assertLess(outskirts.streets(lanes, self.core)["line"].distance(at), 0.2)
        lanes.append(["residential", [[100, 300], [200, 300]]])
        self.assertGreater(outskirts.streets(lanes, self.core)["line"].distance(at), 8)
        lanes[:2] = [["primary", [[100, 200], [100, 420]]]]
        lanes[1][1][0] = [50, 300]
        self.assertGreater(outskirts.streets(lanes, self.core)["line"].distance(at), 8)

    def test_snow_rain_and_night_treat_the_land_outside_as_the_town(self):
        """The viewer keeps snow thin on asphalt and lights glass: by a material's kind and name."""
        kinds = {k: m[:2] for k, m in outskirts.MATS.items()}
        self.assertEqual(("asphalt", "concrete"), (kinds["road"][0], kinds["walk"][0]))
        self.assertRegex(kinds["line"][1], "line_yellow")
        ring, drawn = [(0, 0), (8, 0), (8, 8), (0, 8)], build.mesh_math.Mesh()
        outskirts.panes(drawn, ring, 0, 6)
        self.assertEqual({("glass", "window")}, {part[0][:2] for part in drawn.parts})

    def test_the_rough_road_of_the_map_ends_where_the_streets_have_lines(self):
        road = build.box(97, 200, 103, 620)
        rough = build.box(90, 200, 110, 1500)
        got = outskirts.roadway(rough, road, self.core)
        for y, a, b in ((200.1, 97, 103), (580, 97, 103), (700, 90, 110)):
            span = got.intersection(build.LineString([(0, y), (200, y)])).bounds
            self.assertEqual((a, b), (span[0], span[2]), y)

    def test_no_wedge_stays_open_where_two_rows_meet_at_a_bend(self):
        lanes = [["primary", [[100, 200], [100, 300]]], ["primary", [[100, 300], [130, 420]]]]
        got = outskirts.streets(lanes, self.core)["road"]
        self.assertTrue(got.contains(build.Point(95.2, 300.4)))
        self.assertEqual(0, len(got.interiors))

    def test_no_window_reaches_over_its_wall(self):
        ring = [(0, 0), (8, 0), (8, 8), (0, 8)]
        for high, rows in ((2.5, 1), (4.5, 1), (5.0, 2), (7.5, 3), (11.0, 4)):
            m = build.mesh_math.Mesh()
            outskirts.panes(m, ring, 0, high)
            points = [p for part in m.parts.values() for p in part[0]]
            self.assertLess(max(z for *_, z in points), high, high)
            self.assertEqual(rows, len({round(z, 3) for *_, z in points}) // 2, high)

    def test_a_motorway_has_no_walk(self):
        got = outskirts.streets([["motorway", [[100, 200], [100, 420]]]], self.core)
        self.assertTrue(got["walk"].is_empty and got["line"].is_empty)
        self.assertAlmostEqual(15 * 220, got["road"].area, delta=1)

    def test_every_street_that_leaves_bloomfield_goes_on(self):
        far = json.loads((TOWN / "bloomfield" / "far.json").read_text())
        x0, y0, x1, y1 = json.loads((TOWN / "bloomfield" / "place.json").read_text())["box"]
        edge = build.box(x0, y0, x1, y1).exterior
        ends = [q for _, row in far["lanes"] for q in (row[0], row[-1])]
        self.assertEqual(40, sum(edge.distance(build.Point(q)) < 0.5 for q in ends))


if __name__ == "__main__":
    unittest.main()
