"""The ground round Blanton Hall (blender/scripted/blanton): flush with the hall's floors where one
walks in, no ground under the hall, and the drops that need a wall."""

import json
import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402

HERE = SCRIPTED / "blanton"
FLOOR = 136.72  # the floor of the passage, the porch and the arcade (blantonhall/ground.json)
OUT, IN = 0.8, 0.35  # metres before the hall's outline, and far enough behind it


def hall(s, u):
    """The hall's frame: s along the plaza front, u into the building."""
    return 105.08 + 0.930034 * s - 0.367472 * u, 413.68 + 0.367472 * s + 0.930034 * u


class Blanton(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())

    def level(self, field, x, y):
        points = self.lay["fields"][field] if isinstance(field, str) else field
        return float(np.ravel(court_steps.Field(points)(x, y))[0])

    def named(self, kind, name):
        return next(q for q in self.lay[kind] if q["name"] == name)

    def on_top(self, x, y):
        """The surface a visitor stands on at (x, y)."""
        order = {"lawn": 0, "mulch": 1, "gravel": 2, "asphalt": 3, "concrete": 5}
        found = [s for s in self.lay["surfaces"] if geom.inside(geom.expand(s["ring"], True), x, y)]
        return max(found, key=lambda s: s.get("layer", order[s["kind"]]))

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["northeast", "webster"])

    def test_its_older_ground_in_the_shared_tiles_goes(self):
        """The claim leaves an area's own name alone, so the older ground needs a volume."""
        old = next(v for v in self.area["supersede"]["volumes"] if v["name"] == "bl_old_ground")
        self.assertTrue(old["scripted"])
        for x, y in ((92.0, 455.0), (104.0, 412.5), (150.0, 445.0), (177.0, 487.0), (195.0, 481.0)):
            self.assertTrue(geom.inside(old["ring"], x, y), (x, y))

    def test_one_walks_into_the_passage_and_the_porch_without_a_step(self):
        for s in (28, 34, 40, 46, 52, 58, 61):
            z = self.level("plaza", *hall(s, -OUT))
            self.assertLessEqual(z, FLOOR)
            self.assertGreater(z, FLOOR - 0.06, s)

    def test_one_walks_into_the_arcade_without_a_step(self):
        """At the open south-west corner and along the west front."""
        for x, y in ((90.9, 418.8), (93.0, 417.9)):
            self.assertAlmostEqual(self.level("plaza west", x, y), FLOOR - 0.02, delta=0.03)
        for a in (24, 30, 36):
            x, y = 88.86 + 0.39808 * a - 0.91735 * 0.4, 420.17 + 0.91735 * a + 0.39808 * 0.4
            self.assertAlmostEqual(self.level("west walk", x, y), FLOOR - 0.02, delta=0.03)

    def test_the_lower_plaza_lies_two_steps_under_the_passage(self):
        """Its steps along the passage are the hall's; two more cross the plaza to the planter."""
        for s in (3, 12, 21):
            self.assertAlmostEqual(self.level("plaza west", *hall(s, -1.6)), 136.42, delta=0.04)
        flight = self.named("buildings", "bl steps of the plaza")
        rows = court_steps.lines(flight)
        up, down = (court_steps.Field(flight[side]) for side in ("upper", "lower"))
        drop = up(*rows[0].T) - down(*rows[-1].T)
        self.assertTrue(((drop > 0.2) & (drop < 0.36)).all(), drop)

    def test_a_way_without_steps_leads_round_the_planter(self):
        way = [(141.0, 408.6), (146.0, 406.6), (150.5, 405.9), (153.5, 410.0), (150.0, 420.0)]
        for x, y in way:
            self.assertIn(self.on_top(x, y)["name"], ("bl plaza", "bl plaza west"))
        for (x, y), (u, v) in zip(way, way[1:], strict=False):
            a = self.level(self.on_top(x, y)["field"], x, y)
            b = self.level(self.on_top(u, v)["field"], u, v)
            self.assertLess(abs(b - a) / np.hypot(u - x, v - y), 1 / 12, (x, y))

    def test_no_ground_under_the_hall(self):
        for s, u in ((10, 6), (40, 10), (60, 20), (80, 30), (90, 20), (0, 12), (30, 30)):
            self.assertTrue(self.on_top(*hall(s, u)).get("opening"), (s, u))

    def test_the_ground_reaches_the_walls(self):
        """The walls stand 0.2 m inside the outline; nothing is left open before them."""
        for s in (66, 72, 77):
            self.assertFalse(self.on_top(*hall(s, -0.7)).get("opening"), s)
        for s in (18, 24, 30, 50, 60, 70, 90):
            self.assertFalse(self.on_top(*hall(s, 40.98 + IN)).get("opening"), s)

    def test_the_yard_lies_under_the_dock(self):
        """The platform's top is 136.77; the walk to it is level with it, the yard 1.2 m lower."""
        for s, u in ((79.3, 50.6), (82.0, 46.2), (85.0, 47.0)):
            self.assertAlmostEqual(self.level("yard", *hall(s, u)), 135.58, delta=0.12)
        self.assertAlmostEqual(self.level("dock walk", *hall(74.4, 43)), 136.76, delta=0.03)
        wall = self.named("fences", "bl wall of the walk to the loading dock")
        self.assertLess(wall["foot"], 135.4)
        self.assertGreater(wall["top"], 136.77)

    def test_stone_street_s_walk_comes_down_in_steps(self):
        """The LiDAR has the walk 0.5 m over the road up to (196, 432), then level with it."""
        flight = self.named("buildings", "bl steps on Stone Street")
        rows = court_steps.lines(flight)
        up, down = (court_steps.Field(flight[side]) for side in ("upper", "lower"))
        drop = up(*rows[0].T) - down(*rows[-1].T)
        self.assertTrue(((drop > 0.3) & (drop < 0.6)).all(), drop)

    def test_the_crossing_of_stone_street_meets_the_low_walk(self):
        """The crossing ends north of the steps, so a wheelchair rolls from it to the terrace."""
        way = [(196.7, 433.4), (195.9, 435.2), (193.0, 439.5), (189.0, 445.6)]
        for x, y in way:
            self.assertEqual(self.on_top(x, y)["kind"], "concrete", (x, y))
            self.assertFalse(self.on_top(x, y).get("opening"), (x, y))
        self.assertLess(self.level("stone walk low", *way[0]), 136.75)

    def test_the_square_planter_has_two_levels(self):
        """Upper half to the north-west, lower half to the south-east, an oblique wall between."""
        self.assertEqual(self.on_top(161.0, 397.4)["name"], "bl soil of the square planter")
        low = self.on_top(161.0, 393.0)
        self.assertEqual(low["name"], "bl soil of the square planter, lower half")
        self.assertLess(self.level(low["field"], 161.0, 393.0), 136.6)

    def test_the_brick_beds_leave_the_east_doors_free(self):
        """The paired doors stand between the two raised beds (a 15.7 to 19.3)."""
        for a in (15.9, 17.5, 19.1):
            for u in (0.2, 1.0):
                x, y = 178.28 + 0.39752 * a + 0.91759 * u, 441.70 + 0.91759 * a - 0.39752 * u
                top = self.on_top(x, y)
                self.assertEqual(top["name"], "bl picnic terrace")
                self.assertAlmostEqual(self.level(top["field"], x, y), 136.79, delta=0.03)

    def test_the_planter_s_wall_shows(self):
        wall = self.named("fences", "bl wall of the planter")
        for x, y in ((139.0, 410.6), (148.6, 407.9), (149.6, 414.5)):
            field = self.on_top(x, y)["field"]
            self.assertGreater(wall["top"] - self.level(field, x, y), 0.15)

    def test_no_tree_stands_on_paving(self):
        for p in self.lay["points"]:
            if p["kind"] == "tree":
                self.assertNotIn(self.on_top(*p["at"])["kind"], ("asphalt", "concrete"), p["name"])


if __name__ == "__main__":
    unittest.main()
