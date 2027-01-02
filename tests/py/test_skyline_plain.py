"""The plain between the campus and New York: roofs from the LiDAR, buildings, rows of houses and
trees, masts, and the order they are drawn in."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/skyline"))

try:
    import cloud
    import glb
    import kinds
    import numpy as np
    import order
    import roofs
except ImportError:  # no numpy on this machine
    np = None
try:
    from PIL import Image
except ImportError:
    Image = None

try:
    import build
    import check
    import heights
    import plain
    import prisms
    import wide
except ImportError:  # no shapely, duckdb or pyproj: CI has only numpy and Pillow
    build = None

HALL = [(0.0, 0.0), (120.0, 0.0), (120.0, 60.0), (0.0, 60.0)]


def over_roof(ring_box, height, step=4.6, ground=10.0):
    """Points as the LiDAR gives them: a grid on a flat roof."""
    x0, y0, x1, y1 = ring_box
    x, y = np.meshgrid(np.arange(x0 + 1, x1, step), np.arange(y0 + 1, y1, step))
    return np.column_stack([x.ravel(), y.ravel(), np.full(x.size, ground + height)])


@unittest.skipIf(np is None, "numpy is not installed")
class Clouds(unittest.TestCase):
    def test_a_node_covers_its_share_of_the_cloud(self):
        bounds = [0, 1000, -50, 800, 1800, 750]
        self.assertEqual(cloud.corner(bounds, "0-0-0-0"), (0, 1000, 800, 1800))
        self.assertEqual(cloud.corner(bounds, "3-1-7-2"), (100, 1700, 200, 1800))

    def test_boxes_meet_when_they_share_ground(self):
        self.assertTrue(cloud.meet((0, 0, 10, 10), (9, 9, 20, 20)))
        self.assertFalse(cloud.meet((0, 0, 10, 10), (10, 0, 20, 10)))


@unittest.skipIf(np is None, "numpy is not installed")
class Roofs(unittest.TestCase):
    def test_a_warehouse_is_one_level_at_its_roof(self):
        p = over_roof((0, 0, 120, 60), 9.0)
        p[::11, 2] += 3  # fans on the roof
        levels = roofs.measure(HALL, p, 10.0)
        self.assertEqual(len(levels), 1)
        self.assertAlmostEqual(levels[0][0], 9.0, delta=0.2)
        self.assertEqual(levels[0][1], [list(c) for c in HALL])

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_a_tower_on_its_block_has_two(self):
        block, shaft = over_roof((0, 0, 120, 60), 12.0), over_roof((60, 10, 100, 50), 70.0)
        on = (block[:, 0] > 60) & (block[:, 0] < 100) & (block[:, 1] > 10) & (block[:, 1] < 50)
        levels = roofs.measure(HALL, np.vstack([block[~on], shaft]), 10.0)
        self.assertEqual([round(h) for h, _ in levels], [12, 70])
        x = [p[0] for p in levels[1][1]]
        self.assertAlmostEqual(min(x), 60, delta=5)
        self.assertAlmostEqual(max(x), 100, delta=5)

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_a_roof_with_few_points_is_cut_on_a_coarser_grid(self):
        block, slab = over_roof((0, 0, 120, 60), 8.0, 7.0), over_roof((0, 0, 30, 60), 42.0, 7.0)
        p = np.vstack([block[block[:, 0] > 30], slab])  # a hotel at the end of its own hall
        levels = roofs.measure(HALL, p, 10.0)
        self.assertEqual([round(h) for h, _ in levels], [8, 42])
        self.assertAlmostEqual(max(p[0] for p in levels[1][1]), 30, delta=6)

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_a_slab_with_gaps_between_its_points_keeps_its_whole_plan(self):
        slab = [(0.0, 0.0), (60.0, 0.0), (60.0, 18.0), (0.0, 18.0)]
        p = over_roof((0, 0, 60, 18), 55.0, 4.6)
        p = np.delete(p, slice(2, None, 4), axis=0)
        p[p[:, 1] < 2, 2] = 10.0  # the map has it a little beside its place: a strip of ground
        ((height, ring),) = roofs.measure(slab, p, 10.0)
        self.assertEqual((height, ring), (55.0, [list(c) for c in slab]))

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_a_low_hall_beside_a_high_slab_stays_under_it(self):
        block, slab = over_roof((0, 0, 120, 60), 5.0), over_roof((0, 0, 30, 60), 27.0)
        p = np.vstack([block[block[:, 0] > 30], slab])
        self.assertEqual([round(h) for h, _ in roofs.measure(HALL, p, 10.0)], [5, 27])

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_a_crane_over_a_building_site_is_no_tower(self):
        p = over_roof((0, 0, 120, 60), 3.8)
        crane = (p[:, 0] > 60) & (p[:, 0] < 75) & (p[:, 1] > 20) & (p[:, 1] < 36)
        p[crane, 2] = 10 + 66.0
        self.assertEqual([round(h) for h, _ in roofs.measure(HALL, p, 10.0)], [4])

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_a_neighbours_wall_over_the_edge_of_a_car_park_is_not_its_height(self):
        p = over_roof((0, 0, 120, 60), 2.7)
        p[(p[:, 0] > 108) & (p[:, 1] > 6), 2] = 10 + 66.0
        self.assertEqual([round(h) for h, _ in roofs.measure(HALL, p, 10.0)], [3])

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_a_church_has_its_tower_and_the_spire_on_it(self):
        nave = [(0.0, 0.0), (44.0, 0.0), (44.0, 18.0), (0.0, 18.0)]
        roof = over_roof((0, 0, 44, 18), 13.0, 2.0)
        shaft = np.hypot(roof[:, 0] - 40, roof[:, 1] - 9) < 4  # one point for each 4 m2
        p = roof[~shaft], over_roof((37, 6, 43, 12), 32.0, 2.0)
        square = np.vstack(p)
        self.assertEqual(roofs.measure(nave, square, 10.0), [[13.0, [list(c) for c in nave]]])
        (_, tower) = roofs.measure(nave, square, 10.0, church=True)
        top, ring, rise = tower
        self.assertAlmostEqual(top, 32.0)
        self.assertLess(rise, 3)  # it ends flat
        x, y = np.mean(ring, axis=0)
        self.assertAlmostEqual(x, 40, delta=1)
        self.assertAlmostEqual(y, 9, delta=1)
        self.assertAlmostEqual(np.ptp([c[0] for c in ring]), 6, delta=1.5)
        self.assertEqual(roofs.measure(nave[::-1], square, 10.0, church=True)[1], tower)
        q = square.copy()  # the same with a needle on it
        on = q[:, 2] > 40
        q[on, 2] = 10 + 41 - 5 * np.abs(q[on, :2] - (40, 9)).max(axis=1)
        (_, (top, _, rise)) = roofs.measure(nave, q, 10.0, church=True)
        self.assertGreater(top, 30)
        self.assertGreater(rise, 8)
        t = {
            "height": top,
            "parts": [{"ring": nave, "low": 0, "top": 9, "shape": "flat", "rise": 0}],
        }
        heights.step(t, roofs.measure(nave, q, 10.0, church=True))
        self.assertEqual([p["shape"] for p in t["parts"]], ["flat", "pyramidal"])
        self.assertEqual(t["parts"][1]["rise"], rise)

    def test_a_tree_or_an_aircraft_over_a_church_is_no_tower(self):
        nave = [(0.0, 0.0), (44.0, 0.0), (44.0, 18.0), (0.0, 18.0)]
        p = over_roof((0, 0, 44, 18), 13.0, 2.0)
        low, one = p.copy(), p.copy()
        low[p[:, 0] < 6, 2] = 10 + 18.0  # a tree that leans over the roof
        one[70, 2] = 10 + 40.0  # a bird
        far = p.copy()
        far[(np.hypot(p[:, 0] - 20, p[:, 1] - 9) < 4), 2] = 10 + 210.0
        for q in (low, one, far):
            self.assertEqual(len(roofs.measure(nave, q, 10.0, church=True)), 1)

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_an_aircraft_over_a_warehouse_does_not_raise_it(self):
        p = over_roof((0, 0, 120, 60), 9.0)
        p[::6, 2] = 420.0
        levels = roofs.measure(HALL, p, 10.0)
        self.assertEqual([round(h) for h, _ in levels], [9])

    @unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
    def test_a_slab_that_fills_its_outline_keeps_its_height_with_few_points(self):
        slab = [(0.0, 0.0), (24.0, 0.0), (24.0, 14.0), (0.0, 14.0)]
        levels = roofs.measure(slab, over_roof((0, 0, 24, 14), 60.0, 6.0), 10.0)
        self.assertEqual([round(h) for h, _ in levels], [60])

    def test_an_empty_site_and_a_handful_of_points_measure_nothing(self):
        self.assertIsNone(roofs.measure(HALL, over_roof((0, 0, 120, 60), 0.3), 10.0))
        self.assertIsNone(roofs.measure(HALL, over_roof((0, 0, 120, 60), 9.0)[:5], 10.0))

    def test_only_new_jerseys_side_of_the_river_is_measured(self):
        self.assertTrue(roofs.in_jersey(14600, -12800))  # the waterfront at Hoboken
        self.assertFalse(roofs.in_jersey(15980, -12360))  # Chelsea
        self.assertTrue(roofs.in_jersey(20000, -850))  # Fort Lee
        self.assertFalse(roofs.in_jersey(21140, -1000))  # Fort Washington Park

    def test_the_crowns_grid_holds_the_height_of_houses_and_trees(self):
        got = roofs.Crowns((0.0, 0.0, 100.0, 50.0), lambda x, y: 0 * x + 10.0)
        lawn, trees = over_roof((0, 0, 25, 25), 0.0, 2.0), over_roof((25, 0, 50, 25), 17.0, 2.0)
        points = np.vstack([lawn, trees])
        inside = np.full(len(points), -1)
        inside[0] = 4  # a point on a large building is no tree
        got.add(points, None, inside)
        high, share = got.grids()
        self.assertEqual(high.shape, (2, 4))
        self.assertEqual(high[0].round().tolist(), [0, 17, 0, 0])
        self.assertEqual(share[0].round(2).tolist(), [0, 1, 0, 0])

    def test_the_newer_cloud_lies_over_the_older(self):
        def flat(box, height):
            c, p = roofs.Crowns(box, lambda x, y: 0 * x), over_roof(box, height, 5.0, 0.0)
            c.add(p, None, np.full(len(p), -1))
            return c

        newer = roofs.merge(None, flat((50.0, 0.0, 100.0, 25.0), 20.0))
        high, _, x0, y0 = roofs.merge(newer, flat((0.0, 0.0, 100.0, 50.0), 6.0))
        self.assertEqual((x0, y0), (0.0, 0.0))
        self.assertEqual(high.round().tolist(), [[6, 6, 20, 20], [6, 6, 6, 6]])


@unittest.skipIf(np is None, "numpy is not installed")
class Codes(unittest.TestCase):
    look = dict(colour=(0.5, 0.6, 0.7), glass=0.2, use=0, lit=0.5, floor=4.0, seed=0.2)
    dark = (0.0, 0.0, 0.0, 0.0)

    def codes(self, face, look):
        points = np.array(face)
        return glb.corners([(face, look, 0)], *glb.grid(points))[1]

    def test_a_row_knows_where_on_it_each_corner_lies(self):
        r = {"kind": 2, "tint": (1.0, 0.5, 0.0), "tall": 16.0, "long": 128.0, "seed": 1.0}
        sheet = [(3000, 50, 0), (3000, -50, 0), (3000, -50, 16), (3000, 50, 16)]
        got = self.codes(sheet, {"row": r}).tolist()
        self.assertEqual([c[8:10] for c in got], [[0, 0], [0, 255], [255, 255], [255, 0]])
        self.assertEqual({tuple(c[4:8]) for c in got}, {(glb.ROW_USE, 64, 64, 255)})
        self.assertEqual({c[3] for c in got}, {2 * glb.KIND})

    def test_a_crossbar_is_a_strip_wider_than_a_mast(self):
        line = [(1200.0, -1100.0, 160.0), (1200.0, -1100.0, 162.0)]
        got = self.codes(line, {**self.look, "glow": self.dark, "mast": (7.0, 7.0)})
        half = (got[:, 7].astype(float) - 128) / glb.MAST * (1 + got[:, 5] / glb.BAR)
        self.assertEqual([round(float(v), 1) for v in half], [-7, 7, 7, -7])

    def test_a_dark_wall_knows_how_high_its_ground_is(self):
        wall = [(3000, 50, 0), (3000, -50, 0), (3000, -50, 16), (3000, 50, 16)]
        got = self.codes(wall, {**self.look, "glow": self.dark, "ground": 64.0})
        self.assertEqual({tuple(c[8:]) for c in got.tolist()}, {(128, 0, 0, 0)})


def house(**more):
    """A building of New Jersey as the map has it: an outline and a height from pictures."""
    blank = dict.fromkeys(("name", "floors", "year", "lot", "use", "colour", "material"))
    part = {"ring": HALL, "low": 0.0, "top": 28.0, "shape": "flat", "rise": 0.0}
    part |= dict.fromkeys(("toward", "colour", "material", "roof"))
    t = {"id": "a1", **blank, "x": 60.0, "y": 30.0, "ground": 5.0, "height": 28.0}
    return {**t, "mapped": False, "parts": [part], **more}


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class MeasuredHeights(unittest.TestCase):
    SHAFT = [[60, 10], [100, 10], [100, 50], [60, 50]]
    ROOF = {"a1": [[12.0, [list(p) for p in HALL]], [97.0, SHAFT]]}

    def test_a_roof_the_lidar_measured_goes_before_the_maps_guess(self):
        t = house()
        heights.measured_roofs([t], self.ROOF)
        self.assertEqual(t["height"], 97.0)
        self.assertEqual([(p["low"], p["top"]) for p in t["parts"]], [(0.0, 12.0), (12.0, 97.0)])

    def test_a_building_put_up_since_the_flight_keeps_its_height(self):
        new = house(height=120.0)
        planned = house(height=1.0, floors=40)  # no height in the map, but 40 floors
        heights.measured_roofs([new, planned], {"a1": [[9.0, HALL]]})
        self.assertEqual((new["height"], planned["height"]), (120.0, 1.0))

    def test_what_the_city_measured_and_what_was_set_by_hand_stays(self):
        city, own, drawn = house(bin="1"), house(made=True), house(mapped=True)
        heights.measured_roofs([city, own, drawn], self.ROOF)
        self.assertEqual([t["height"] for t in (city, own, drawn)], [28.0] * 3)

    def test_a_large_building_nobody_measured_is_as_high_as_its_kind(self):
        shed, small = house(height=1.0, use="warehouse"), house(height=1.0)
        shed["parts"][0].update(top=1.0, ring=[(x * 2, y * 2) for x, y in HALL])
        heights.fill_blanks([shed, small])
        self.assertEqual((shed["height"], shed["parts"][0]["top"]), (12.0, 12.0))
        self.assertIn("guess", shed)

    def test_a_higher_mark_on_a_measured_roof_is_its_mast(self):
        t = house()
        heights.measured_roofs([t], self.ROOF)
        mast = {"x": 80.0, "y": 30.0, "agl": 128.0, "type": "BLDG"}
        heights.raise_blanks([t], [], [mast])
        self.assertEqual(t["height"], 97.0)

    def test_a_mark_raises_the_building_it_stands_on_and_not_the_one_next_door(self):
        mark = {"x": 130.0, "y": 30.0, "agl": 175.0, "type": "BLDG"}  # 10 m past the wall
        t = house()
        heights.raise_blanks([t], [], [mark])
        self.assertEqual(t["height"], 28.0)
        heights.raise_blanks([t], [], [{**mark, "x": 118.0}])
        self.assertEqual(t["height"], 175.0)

    def test_a_planned_tower_does_not_raise_what_stands_on_its_site(self):
        # the Imperial Theatre stood 325 m high for a tower that is not built
        plan = {"x": 80.0, "y": 30.0, "agl": 175.0, "type": "BLDG", "planned": True}
        theatre, new = house(), house(floors=40, use="office")
        heights.raise_blanks([theatre, new], [], [plan])
        self.assertEqual(theatre["height"], 28.0)
        self.assertEqual(new["height"], 175.0)  # the map has its 40 floors: it is built

    def test_no_building_is_higher_than_its_floors_can_be(self):
        mark = {"x": 80.0, "y": 30.0, "agl": 175.0, "type": "BLDG"}
        low, beside = house(floors=4), house(floors=7, height=20.0)
        heights.raise_blanks([low], [], [mark])
        self.assertEqual(low["height"], 28.0)
        heights.measured_roofs([beside], self.ROOF)  # the tower next door leans over its outline
        self.assertEqual(beside["height"], 20.0)

    def test_a_tower_measured_while_it_was_being_built_goes_up_on_its_own_plan(self):
        t = house()
        heights.measured_roofs([t], self.ROOF)
        heights.raise_blanks([t], [{"x": 80, "y": 30, "height": 150}], [])
        self.assertEqual([(p["low"], p["top"]) for p in t["parts"]], [(0.0, 12.0), (12.0, 150)])
        plan = [tuple(p) for p in self.SHAFT]
        self.assertEqual((t["height"], t["parts"][1]["ring"]), (150, plan))

    def test_a_tower_that_has_taken_a_lower_houses_place_stands_on_its_block(self):
        t = house()
        heights.measured_roofs([t], {"a1": [[30.0, HALL]]})
        heights.raise_blanks([t], [{"x": 80, "y": 30, "height": 150}], [])
        self.assertEqual((t["height"], t["guess"]), (150, "a tower on its block"))


def fence(a, b, tall=10.0):
    """An upright sheet from a to b."""
    return [(*a, 0.0), (*b, 0.0), (*b, tall), (*a, tall)]


@unittest.skipIf(np is None, "numpy is not installed")
class NearOrder(unittest.TestCase):
    """2 km away the place on the campus one looks from matters."""

    def test_a_fence_that_hides_a_house_from_one_side_of_the_campus_is_drawn_after_it(self):
        long, short = fence((-1000, 2400), (0, 2400)), fence((10, 2420), (60, 2420))
        # from the middle of the campus they stand side by side, and the long one's end is farther
        self.assertEqual(order.painter([long, short]), [0, 1])
        self.assertEqual(order.painter([long, short], eyes=[(0, 0), (-1500, 0)]), [1, 0])

    def test_due_south_is_a_bearing_like_any_other(self):
        far, near = fence((-100, -3000), (100, -3000)), fence((-50, -2800), (50, -2800))
        self.assertEqual(order.painter([near, far]), [1, 0])
        face, bins, _ = order.spans([far])
        self.assertLess(np.ptp(bins) * np.degrees(order.BIN), 4)
        self.assertEqual(len(face), len(set(bins.tolist())))

    @unittest.skipIf(Image is None, "Pillow is not installed")
    def test_a_wall_due_south_is_no_wider_than_it_is(self):
        south, east = fence((-50, -3000), (50, -3000)), fence((3000, 50), (3000, -50))
        ridge = []

        def low(_, bearings, distances):
            ridge.append(np.degrees(np.mod(bearings, 2 * np.pi)))
            return np.full(len(bearings), -1.0)

        shown = order.seen([south, east], [0, 1], (0, 0, 10), low)
        self.assertAlmostEqual(shown[0], shown[1], delta=0.05 * shown[1])
        found = np.concatenate(ridge)  # the ground is asked for at true bearings
        self.assertTrue(((abs(found - 90) < 2) | (abs(found - 180) < 2)).all())


class Looks(unittest.TestCase):
    def test_a_wide_low_building_without_a_use_is_a_pale_shed_with_dark_windows(self):
        t = {"id": "a", "height": 9.0, "plain": 7000.0}
        look = kinds.look(t)
        self.assertEqual(look["use"], kinds.NONE)
        self.assertGreater(min(look["colour"]), 0.55)
        self.assertEqual(kinds.look({**t, "height": 45.0})["use"], kinds.HOME)
        self.assertEqual(kinds.look({**t, "plain": 700.0})["use"], kinds.HOME)
        self.assertEqual(kinds.look({**t, "use": "warehouse", "height": 25.0})["use"], kinds.NONE)

    def test_a_school_has_windows_and_few_of_them_are_lit(self):
        t = {"id": "a", "height": 9.0, "plain": 7000.0, "use": "school"}
        look = kinds.look(t)
        self.assertEqual(look["use"], kinds.OFFICE)
        self.assertGreater(look["glass"], 0.2)
        self.assertLess(look["lit"], 0.17)


class Fields:
    """Land for plain.row: `high` metres everywhere, a `trees` share, or none west of `edge`."""

    def __init__(self, high, trees, edge=-1e9):
        self.high, self.trees, self.edge = high, trees, edge

    def at(self, x, y):
        on = np.asarray(x) > self.edge
        return np.where(on, self.high, 0.0), np.where(on, self.trees, 0.0)


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Rows(unittest.TestCase):
    def test_a_row_looks_to_the_campus_whichever_way_its_street_was_drawn(self):
        for a, b in (((3000, 60), (3000, -40)), ((3000, -40), (3000, 60))):
            r = plain.row(a, b, Fields(14, 0.2), "x")
            face = plain.sheet(r, lambda x, y: 9.0, lambda x, y: 1.0)
            self.assertLess(prisms.normal(face)[0], 0)
            self.assertEqual(r["a"], (3000, 60))  # the left end, seen from the west
            self.assertAlmostEqual(face[0][2], 7)
            self.assertAlmostEqual(face[2][2], 8 + r["tall"])

    def test_what_a_row_shows_follows_the_trees_there(self):
        a, b = (3000, 60), (3000, -40)
        kinds_ = [plain.row(a, b, Fields(14, t), "x")["kind"] for t in (0.7, 0.2, 0.02)]
        self.assertEqual(kinds_, [plain.WOODS, plain.HOUSES, plain.TOWN])
        self.assertIsNone(plain.row(a, b, Fields(1.0, 0.0), "x"))  # a marsh
        half = plain.row((0, 3000), (100, 3000), Fields(14, 0.2, edge=50), "x")
        self.assertAlmostEqual(half["tall"], 14 * 1.1, places=3)  # only what stands there counts

    def test_a_street_along_the_view_has_no_row(self):
        across, along = [(3000, -40), (3000, 40)], [(3000, 0), (3080, 0)]
        streets = [np.array(across, float), np.array(along, float)]
        got = plain.along_streets(streets, Fields(14, 0.2))
        self.assertEqual(len(got), 1)
        self.assertAlmostEqual(got[0]["a"][0], 3000 + plain.SETBACK)  # its far side

    def test_a_long_street_is_cut_and_the_campus_square_left_alone(self):
        street = np.array([(-300, -3000), (300, -3000)], float)
        got = plain.along_streets([street], Fields(14, 0.2))
        self.assertGreaterEqual(len(got), 6)
        self.assertLessEqual(max(r["long"] for r in got), plain.LONGEST * plain.scale(0, 3000))
        self.assertEqual(plain.along_streets([street * 0.5], Fields(14, 0.2)), [])

    def test_the_town_round_the_campus_has_the_trees_of_its_back_gardens(self):
        street = np.array([(1700, -40), (1700, 40)], float)
        (r,) = plain.gardens([street], Fields(18, 0.4))
        self.assertEqual(r["kind"], plain.WOODS)  # its houses are modelled one by one
        self.assertAlmostEqual(r["a"][0], 1700 + plain.GARDEN)  # behind them, seen from the campus
        self.assertEqual(plain.gardens([street], Fields(18, 0.05)), [])  # no trees there
        for x in (500, 3000):  # beside the campus, where one walks, and out on the plain
            self.assertEqual(plain.gardens([street - (1700 - x, 0)], Fields(18, 0.4)), [])

    def test_a_wood_is_filled_row_behind_row(self):
        class Wood(Fields):
            x0, y0, cell = 3000.0, 0.0, 25.0

        wood = Wood(18, 0.8)
        wood.trees = np.full((16, 16), 0.8)  # 400 m square
        wood.at = lambda x, y: (np.full(len(x), 18.0), np.full(len(x), 0.8))
        none = plain.shapely.STRtree([])
        got = plain.woods(wood, [], none)
        self.assertGreater(len(got), 12)
        self.assertLess(len(got), 50)
        self.assertEqual({r["kind"] for r in got}, {plain.WOODS})
        wood.x0 = 200.0  # beside the campus the trees are modelled
        self.assertEqual(plain.woods(wood, [], none), [])

    def test_only_what_is_high_or_large_is_drawn_on_its_own(self):
        shed = house(x=5000.0, y=0.0, height=9.0)
        self.assertTrue(plain.shows(shed))
        self.assertFalse(plain.shows({**shed, "x": 48_000.0}))
        slab = house(x=5000.0, y=0.0, height=30.0)
        slab["parts"][0]["ring"] = [(0, 0), (15, 0), (15, 15), (0, 15)]
        self.assertTrue(plain.shows(slab))
        self.assertFalse(plain.shows({**slab, "height": 9.0}))
        mast = {**slab, "x": 1180.0, "y": -1100.0, "height": 108.0}  # in the campus square
        kept = plain.pick([mast, {**mast, "height": 20.0}])
        self.assertEqual([t["height"] for t in kept], [108.0])

    def test_a_building_the_map_has_twice_is_drawn_once(self):
        both = house(id="a", height=66.0), house(id="b", height=64.0)
        both[0]["parts"] = [{**both[0]["parts"][0], "ring": [(x / 2, y / 2) for x, y in HALL]}]
        self.assertEqual([t["id"] for t in plain.single(list(both))], ["b"])
        low = {**both[1], "height": 12.0}  # a tower on its own low block is another thing
        self.assertEqual(len(plain.single([both[0], low])), 2)

    @unittest.skipIf(Image is None, "Pillow is not installed")
    def test_a_roof_takes_its_colour_from_the_aerial_photograph(self):
        photo = np.full((50, 60, 3), 90, np.uint8)
        photo[20:36, 15:46] = (232, 228, 220)  # a white roof 120 m by 60 m, at 4 m a dot
        shed, mast = house(), {"parts": [{"ring": HALL, "strip": (1, 1)}]}
        plain.roof_tones([shed, mast], photo, west=-60.0, north=140.0, pixel=4.0)
        self.assertEqual(shed["parts"][0]["roof"], "#F8D6D1")  # the picture's green cast is gone
        self.assertNotIn("roof", mast["parts"][0])
        away = house()
        away["parts"][0]["ring"] = [(x + 500, y) for x, y in HALL]
        plain.roof_tones([away], photo, -60.0, 140.0, 4.0)
        self.assertIsNone(away["parts"][0].get("roof"))

    def test_the_rows_that_show_most_are_kept(self):
        drawn = [(None, None, {}, 0), (None, None, {}, 1), (None, None, {}, 2), (None, None, {}, 3)]
        shown = np.array([[50, 100, 300, 0]] + [[0, 0, 0, 0]] * 7)
        got = plain.choose(drawn, shown, solids_=1, most=1)
        self.assertEqual([g for *_, g in got], [0, 2])

    def test_the_light_file_keeps_whole_buildings_and_the_brightest_lamps(self):
        number = np.array([0, 0, 1, 1, 2])
        self.assertEqual(plain.whole(number, np.array([9, 1, 3, 3, 8.0]), most=3), {0, 1, 4})
        lamps = [(0, 0, 0, (1, 1, 1), code) for code in (20, 90, 60, 130)]
        got = [p[4] % 2 for p in plain.bright(lamps, most=2)]
        self.assertEqual(got, [0, 1, 1, 1])
        look = {**kinds.look(house()), "glow": (0, 0, 0, 0)}
        kept, left = ({**look, "lite": k} for k in (True, False))
        self.assertEqual([glb._codes(d)[7] % 2 for d in (kept, left)], [1, 0])


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Structures(unittest.TestCase):
    """What the obstacle file has on the plain: masts, stacks, pylons."""

    mast = {"id": "m", "x": 1200.0, "y": -1100.0, "agl": 105.0, "amsl": 165.0, "type": "TOWER"}
    mast |= {"light": "R", "paint": "P"}

    def strips(self, found):
        t = {**found, "foot": found["ground"]}
        faces, looks, _ = build.faces_of([t])
        both = zip(faces, looks, strict=True)
        return [(f[0][2], f[1][2], d["mast"], d["colour"]) for f, d in both]

    def test_a_painted_mast_has_seven_bands_orange_at_both_ends(self):
        (t,) = build.sources.masts([self.mast], [])
        got = self.strips(t)
        self.assertEqual([round(top - low, 3) for low, top, *_ in got], [15.0] * 7)
        self.assertEqual([c[0] > 2 * c[2] for *_, c in got], [True, False] * 3 + [True])
        plain_ = build.sources.masts([{**self.mast, "paint": "N"}], [])[0]
        self.assertEqual(len(self.strips(plain_)), 1)

    def test_a_crossbar_seen_in_a_photograph_is_put_just_under_the_top(self):
        bars = [{"ids": ["m"], "wide": 14.0, "under": 3.0}]
        (t,) = build.sources.masts([self.mast], [], bars)
        low, top, half, _ = self.strips(t)[-1]
        self.assertEqual((round(top, 2), half), (162.0, (7.0, 7.0)))
        self.assertLess(top - low, 1.0)
        self.assertEqual(t["height"], 105.0)

    def test_a_mast_beside_a_low_shed_stands_and_one_on_a_tall_house_does_not(self):
        beside = house(x=1210.0, y=-1100.0, height=9.0)
        self.assertEqual(len(build.sources.masts([self.mast], [beside])), 1)
        self.assertEqual(build.sources.masts([self.mast], [{**beside, "height": 70.0}]), [])

    def test_a_stack_is_stout_and_a_pylon_lets_the_light_through(self):
        stack = {**self.mast, "type": "STACK", "paint": "N"}
        pylon = {**self.mast, "type": "T-L TWR"}
        (a,), (b,) = build.sources.masts([stack], []), build.sources.masts([pylon], [])
        self.assertGreater(self.strips(a)[0][2][1], 1.5)
        self.assertGreater(b["parts"][0]["air"], 0.3)
        self.assertEqual(build.sources.masts([{**stack, "agl": 20.0}], []), [])

    def test_a_lit_mast_has_a_steady_light_at_half_its_height(self):
        (dark,), (lit,) = (build.sources.masts([{**self.mast, "light": c}], []) for c in "NR")
        marks = [{**self.mast, "light": c} for c in "NR"]
        self.assertEqual(build.lights.halfway(marks[:1], [{**dark, "foot": 60.0}]), [])
        (light,) = build.lights.halfway(marks[1:], [{**lit, "foot": 60.0}])
        self.assertEqual((light[2], light[3], light[4]), (112.5, build.lights.RED, 127))

    def test_the_town_round_the_campus_has_lamps_the_campus_its_own(self):
        self.assertTrue(plain.in_town(1500, 0) and plain.in_town(-1200, 900))
        self.assertFalse(plain.in_town(0, 0) or plain.in_town(2500, 0) or plain.in_town(0, -2100))
        # the highway past the campus, the houses on Valley Road and the streets at the stone church
        # have no lamps of their own: the town's stay on their squares
        bare = ("sw_interchange", "sw_valleyhouses", "sw_valleyroad", "sw_stonechurch")
        tiles = (p.name for p in ROOT.glob("models/main/*") if not p.name.startswith(bare))
        names = (re.search(r"t_(-?\d+)_(-?\d+)\.glb$", n) for n in tiles)
        squares = {(160 * int(m[1]) + 80, 160 * int(m[2]) + 80) for m in names if m}
        self.assertGreater(len(squares), 50)
        self.assertEqual([c for c in squares if plain.in_town(*c)], [])
        around = {(x, y) for x in range(-1200, 1500, 160) for y in range(-1200, 1800, 160)}
        self.assertGreater(sum(plain.in_town(*c) for c in around - squares), 150)

    def test_the_lamps_of_one_street_near_by_are_alike(self):
        flat = lambda x, y: 0 * x  # noqa: E731
        road = [np.array([(900.0, -900.0), (900.0, 1500.0)])]
        house_ = [house(x=9000.0, foot=0.0)]
        ridge = lambda _, turns, away: 0 * turns - 1.0  # noqa: E731
        near = {"reach": (0.0, 3000.0), "sector": (-180, 180), "pieces": [(1e9, 0.1, 0.01)]}
        some = build.lights.streets(road, flat, flat, house_, ridge, **near)
        even = build.lights.streets(road, flat, flat, house_, ridge, **near, bright=(0.4, 2))
        self.assertGreater(len(even), 45)
        self.assertLess(max(p[4] for p in even) / min(p[4] for p in even), 2.6)
        self.assertGreater(max(p[4] for p in some) / min(p[4] for p in some), 4)

    def test_the_lamps_of_a_town_shine_more_than_those_of_a_country_road(self):
        town = [np.array([(5000.0 + d, -300.0), (5000.0 + d, 300.0)]) for d in range(0, 100, 4)]
        alone = [np.array([(5000.0, 2000.0 + k), (5000.0, 2060.0 + k)]) for k in range(0, 900, 90)]
        got = build.lights.streets(
            town + alone,
            lambda x, y: 0 * x,
            lambda x, y: 0 * x,
            [house(x=9000.0, foot=0.0)],
            lambda _, bearings, distances: 0 * bearings - 1.0,
            reach=(2000.0, 17_000.0),
            pieces=build.lights.LAND,
        )
        inner = [b for *_, y, _, _, b in got if y < 1000]
        outer = [b for *_, y, _, _, b in got if y > 1000]
        self.assertGreater(np.mean(inner), 1.5 * np.mean(outer))
        self.assertLess(len(inner), 200)  # of 325


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Check(unittest.TestCase):
    """The plain's heights against the marks the FAA surveyed."""

    def test_a_measured_building_is_compared_with_the_highest_good_mark_on_it(self):
        t = {"id": "hall", "ground": 4.0, "height": 40.0, "parts": [{"ring": HALL}]}
        mark = {"x": 20.0, "y": 20.0, "amsl": 46.0, "type": "BLDG", "accuracy": "1A"}
        lower = {**mark, "amsl": 31.0}
        vague = {**mark, "amsl": 70.0, "accuracy": "4D"}
        crane = {**mark, "amsl": 80.0, "type": "CRANE"}
        beside = {**mark, "amsl": 60.0, "x": -40.0}
        marks = [mark, lower, vague, crane, beside]
        self.assertEqual(check.against([t], marks, {"hall": []}), [("hall", -2.0)])
        self.assertEqual(check.against([t], marks, {}), [])  # its height is no measured one


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Wide(unittest.TestCase):
    """The thin lights round the plain."""

    def test_lamps_thin_out_with_the_distance_and_end(self):
        away = np.array([1000.0, 3000.0, 6000.0, 12_000.0, 20_000.0, 24_000.0])
        many = wide.wanted(away)
        self.assertEqual(many[0], many[1])
        self.assertAlmostEqual(many[2], many[1] / 4)
        self.assertTrue((np.diff(many[1:]) < 0).all())
        self.assertEqual(many[-1], 0)

    def test_none_is_added_where_the_plain_has_its_own_or_round_the_campus(self):
        chance = np.random.default_rng(3)
        row = np.column_stack([np.linspace(-6000, -2100, 4000), np.zeros(4000)])
        own = np.column_stack([np.linspace(-3600, -2100, 300), np.zeros(300)])
        at, away = wide.choose(row, own, chance)
        self.assertTrue(len(at) > 50 and (row[at, 0] < -3600).all())
        self.assertTrue(np.allclose(away, -row[at, 0]))
        self.assertEqual(len(wide.choose(row / 10, own, chance)[0]), 0)


if __name__ == "__main__":
    unittest.main()
