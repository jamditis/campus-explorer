"""The ground round Machuga Heights, Sam's Place and Dinallo Heights (scripted/heightsground): level
with the sills where one walks in, none inside the halls, and step-free where people roll."""

import json
import math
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

HERE = SCRIPTED / "heightsground"
HARD = ("asphalt", "concrete", "concrete_worn", "brick", "brick_pavers", "pavers")
# a step before each door: where one stands, the surface there and the sill of the hall's model
DOORS = {
    "entrance of Machuga Heights": ((213.4, 735.9), "plaza", 131.38),
    "link to Barton Hall": ((277.7, 732.3), "walk to the east door", 131.39),
    "Gibson Hall, yard": ((241.2, 802.4), "yard at Gibson Hall", 127.27),
    "Gibson Hall, small door": ((246.6, 795.6), "yard at Gibson Hall", 127.02),
    "Barton Hall, yard": ((283.1, 784.4), "yard at Barton Hall", 127.42),
    "Barton Hall, small door": ((289.8, 778.7), "yard at Barton Hall", 127.02),
    "Sam's Place, single door": ((178.6, 718.0), "paving at the service doors", 127.01),
    "Sam's Place, double door": ((178.25, 715.15), "paving at the service doors", 127.01),
    "Sam's Place, louvred door": ((177.7, 710.7), "paving at the service doors", 126.96),
    "Dinallo Heights": ((135.1, 593.4), "court under the pergola", 133.88),
    "Dinallo Heights, west portal": ((86.8, 600.6), "court at the west portal", 125.95),
    "Einstein Hall, north door": ((99.4, 649.5), "walk to the north door", 126.0),
    "Parker Hall, yard": ((135.1, 663.0), "yard at Parker Hall", 125.95),
}


class HeightsGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def level(self, field, x, y):
        points = self.lay["fields"][field] if isinstance(field, str) else field
        return float(np.ravel(court_steps.Field(points)(x, y))[0])

    def on_top(self, x, y):
        """The surface a visitor stands on at (x, y); where the plan draws none, the lawn."""
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": "lawn"}

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["northeast"])

    def test_the_ground_at_every_door_is_level_with_its_sill(self):
        for door, ((x, y), name, sill) in DOORS.items():
            with self.subTest(door):
                top = self.on_top(x, y)
                self.assertEqual(top["name"], name)
                self.assertAlmostEqual(self.level(top["field"], x, y), sill, delta=0.05)

    def test_no_ground_lies_inside_the_halls(self):
        for x, y in ((225, 778), (283, 748), (258, 700), (213, 700), (190, 700), (120, 570)):
            self.assertTrue(self.on_top(x, y).get("opening"), (x, y))
        for x, y in ((135, 634), (98, 626), (86, 575)):
            self.assertTrue(self.on_top(x, y).get("opening"), (x, y))

    def test_the_terrace_ramp_can_be_rolled_up(self):
        """From the south end to the arch without a rail, where the arcade floor lies at 131.2 m."""
        way = [(168.5, 674.5), (171.5, 684.0), (175.0, 697.5)]
        z = [self.level("ramp terrace", *p) for p in way]
        self.assertAlmostEqual(z[-1], 131.25, delta=0.1)
        for a, b, za, zb in zip(way, way[1:], z, z[1:], strict=False):
            self.assertLess(abs(zb - za) / math.dist(a, b), 1 / 12)

    def test_the_stair_stands_on_its_landing_and_the_plaza(self):
        self.assertAlmostEqual(self.level("foot of the stair", 182.5, 739.6), 127.35, delta=0.05)
        self.assertAlmostEqual(self.level("plaza", 205.0, 735.0), 131.38, delta=0.04)

    def test_the_truck_yard_lies_under_the_dock(self):
        """The dock is at 131.3 m; the court wall keeps the lawn behind it at 131.4 m."""
        self.assertAlmostEqual(self.level("truck yard", 192.9, 671.5), 130.1, delta=0.03)
        for x, y in ((218.0, 683.0), (227.0, 680.0), (236.0, 678.6)):
            self.assertLess(self.level("truck yard", x, y), 130.5)

    def test_the_bins_stand_on_the_platform_at_the_court_wall(self):
        """LiDAR: level at 131.38 m, 2.2 m wide, before the wall; the yard below is at 130.15 m."""
        name = "platform in the truck yard"
        bins = [p for p in self.lay["points"] if p["name"].startswith("bin at the court wall")]
        self.assertEqual(len(bins), 3)
        for p in bins:
            self.assertEqual(self.on_top(*p["at"])["name"], name)
            self.assertAlmostEqual(self.level(name, *p["at"]), 131.38, delta=0.02)
        front = next(f for f in self.lay["fences"] if f["name"] == "front of the platform")
        self.assertLess(front["foot"], self.level("truck yard", 222.6, 682.6))
        for x, y in geom.fence_lines([front])[0]:
            self.assertTrue(self.on_top(x, y).get("opening"), (x, y))

    def test_the_guard_rail_keeps_to_the_edge_of_the_drive(self):
        """Its posts stand in the bed, its board is 0.8 m over the drive and the kerb is gone."""
        posts = [f for f in self.lay["fences"] if f["name"].startswith("guard post")]
        self.assertGreater(len(posts), 12)
        for f in posts:
            x, y = f["path"][0]
            self.assertNotIn(self.on_top(x, y)["kind"], HARD, f["name"])
            z = min(self.level("drive", x + d, y) for d in (0.6, 0.9))
            self.assertAlmostEqual(f["top"] - z, 0.84, delta=0.12)

    def test_every_flight_climbs_between_its_landings(self):
        flights = [b for b in self.lay["buildings"] if b["style"] == "court_steps"]
        self.assertEqual(len(flights), 5)
        for b in flights:
            rows = court_steps.lines(b)
            up, down = (court_steps.Field(b[side]) for side in ("upper", "lower"))
            rise = (up(*rows[0].T) - down(*rows[-1].T)) / b["risers"]
            self.assertTrue(((rise > 0.12) & (rise < 0.18)).all(), b["name"])

    def test_no_tree_stands_on_paving(self):
        for p in self.lay["points"]:
            if p["kind"] == "tree" and not p.get("base"):
                self.assertNotIn(self.on_top(*p["at"])["kind"], HARD, p["name"])


if __name__ == "__main__":
    unittest.main()
