"""The ground of Normal Avenue (scripted/avenueground): the kerbs as the scan of 2023 has them,
paving at every door, no kerb in the way of a wheelchair, the walls in the bank."""

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402

HERE = SCRIPTED / "avenueground"
# the kerbs' faces, straight lines fitted to the laser intensity: y = slope * x + at, between two x
KERBS = {
    "north, before the west lot": (-0.3385, -361.02, -364, -350),
    "south, number 42 to the gate": (-0.2451, -339.75, -385, -290),
}
# one step outside each door or foot of a ramp, and what lies there
DOORS = {
    "10, west door": ((-163.6, -322.6), "concrete"),
    "10, foot of the ramp": ((-162.4, -331.0), "concrete"),
    "14, foot of the ramp": ((-184.4, -316.0), "concrete"),
    "18, front": ((-213.4, -301.6), "concrete"),
    "18, foot of the ramp": ((-212.0, -319.0), "concrete"),
    "20, front": ((-225.6, -296.5), "concrete"),
    "22, front": ((-239.0, -291.5), "concrete"),
    "22, back": ((-243.5, -303.4), "concrete"),
    "30, front": ((-284.7, -280.4), "concrete"),
    "30, back": ((-286.0, -293.3), "concrete"),
    "34, front": ((-325.8, -270.5), "concrete"),
    "34, garage": ((-328.6, -270.9), "asphalt"),
    "36, front": ((-342.7, -265.8), "concrete"),
    "36, garage": ((-345.4, -266.6), "asphalt"),
    "38, front": ((-357.0, -262.3), "concrete"),
    "38, garage": ((-360.7, -262.9), "asphalt"),
    "42, back": ((-390.8, -265.4), "flagstone"),
    "west of 38, front": ((-371.8, -258.7), "concrete"),
    "west of 38, garage": ((-375.3, -258.9), "asphalt"),
    "east of 34, front": ((-309.1, -274.3), "concrete"),
    "east of 34, garage": ((-311.9, -274.7), "asphalt"),
}
# the middle of each place where people roll over a kerb, and how wide the kerb is open there
DROPPED = {
    "Lot 2 crossing, north": (-180.4, -286.0, 2.4),
    "Lot 2 crossing, south": (-182.9, -295.2, 2.0),
    "gate crossing, south": (-266.75, -275.4, 3.4),
    "crossing of the drive, east": (-258.0, -278.7, 2.2),
    "ramp of number 18, on to Lot 2": (-211.15, -321.0, 1.8),
    "parking place of number 30": (-270.1, -288.0, 7.2),
    "parking place of number 22": (-262.3, -291.0, 5.6),
    "drive between 18 and 20": (-213.3, -287.5, 3.6),
}


class AvenueGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]
        cls.curbs = [
            [p[:2] for p in geom.expand(c["path"], c.get("closed", False))]
            for c in cls.lay["curbs"]
        ]

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": "none"}

    def to_curb(self, x, y):
        return min(geom.line_distance(c, x, y) for c in self.curbs)

    def level(self, field, x, y):
        return float(np.ravel(court_steps.Field(self.lay["fields"][field])(x, y))[0])

    def test_the_road_edge_at_the_west_yards_has_no_lip(self):
        # the edge heights once came from slivers of the old far ground, 0.7 m over the road
        heights = json.loads((HERE / "edge_heights.json").read_text(encoding="utf-8"))["samples"]
        beside = [z for x, y, z in heights if -397 < x < -375 and y > -248]
        self.assertGreater(len(beside), 15)
        self.assertLess(max(beside), 114.0)
        # the kerb stops at the drive of the house west of 38, whose mouth begins at x -376.1
        kerb = next(c for c in self.lay["curbs"] if c["name"] == "av S kerb, west yards")["path"]
        self.assertLess(max(p[0] for p in kerb), -376.05)

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["normal", "southwest"])
        self.assertEqual(self.area["supersede"]["closes_gap_to"], self.area["build_after"])

    def test_the_kerbs_lie_on_the_lines_of_the_scan(self):
        for name, (slope, at, x0, x1) in KERBS.items():
            seen = 0
            for x in np.linspace(x0, x1, 40):
                off = self.to_curb(x, slope * x + at)
                seen += off < 0.25  # not at a drive, where the kerb is open
            with self.subTest(name):
                self.assertGreater(seen, 22)

    def test_paving_at_every_door(self):
        for door, ((x, y), kind) in DOORS.items():
            with self.subTest(door):
                self.assertEqual(self.on_top(x, y)["kind"], kind)

    def test_no_kerb_stands_where_people_roll_across(self):
        for name, (x, y, wide) in DROPPED.items():
            with self.subTest(name):
                self.assertGreater(self.to_curb(x, y), wide / 2 - 0.35)
                self.assertLess(self.to_curb(x, y), wide / 2 + 1.0)

    def test_the_wall_behind_the_north_walk_holds_the_bank(self):
        # foot and crest of the scan either side of the wall, up to 1.9 m apart
        for x, y, foot, crest in (
            (-141.0, -290.75, 119.82, 121.2),
            (-129.0, -293.65, 119.27, 121.1),
            (-114.0, -297.28, 118.55, 120.42),
            (-99.0, -300.88, 117.79, 119.75),
        ):
            with self.subTest(x):
                self.assertAlmostEqual(self.level("av wall foot", x, y - 0.5), foot, delta=0.06)
                self.assertAlmostEqual(self.level("av wall crest", x, y + 0.5), crest, delta=0.06)

    def test_the_bay_below_number_10_is_cut_into_the_bank(self):
        self.assertEqual(self.on_top(-148.5, -307.0)["kind"], "mulch")
        floor = self.level("av bay floor", -148.0, -308.0)
        self.assertTrue(119.7 < floor < 120.1)
        self.assertGreater(self.level("av bay crest", -148.0, -309.2) - floor, 2.3)

    def test_the_site_of_the_old_house_is_lawn(self):
        for x, y in ((-119.5, -328.0), (-115.0, -325.0), (-124.0, -331.0)):
            self.assertEqual(self.on_top(x, y)["kind"], "lawn")

    def test_the_white_wall_on_the_south_corner_holds_the_ledge(self):
        # faces of the step in the scan, and the ground 0.5 m either side of it
        path = next(f["path"] for f in self.lay["fences"] if "white wall" in f["name"])
        line = [p[:2] for p in geom.expand(path, False)]
        for x, y, foot, ledge in (
            (-88.1, -326.0, 117.35, 118.9),
            (-87.4, -329.5, 117.35, 118.87),
            (-87.6, -332.5, 117.33, 118.87),
        ):
            with self.subTest(y):
                self.assertLess(geom.line_distance(line, x, y), 0.45)
                self.assertAlmostEqual(
                    self.level("av corner wall foot", x + 0.4, y), foot, delta=0.1
                )
                self.assertAlmostEqual(
                    self.level("av corner wall ledge", x - 0.9, y), ledge, delta=0.1
                )
        for s, ring in self.rings:  # nothing paved runs into the wall
            if s["kind"] in ("asphalt", "concrete"):
                self.assertFalse([p for p in line if geom.inside(ring, *p)], s["name"])

    def test_the_old_drive_lies_where_the_scan_has_it(self):
        for x, y in ((-85.1, -328.0), (-85.8, -332.0), (-86.4, -336.0), (-87.3, -340.0)):
            self.assertEqual(self.on_top(x, y)["kind"], "asphalt")
        self.assertNotEqual(self.on_top(-87.3, -329.0)["kind"], "asphalt")

    def test_what_stands_along_the_avenue_keeps_the_walks_free(self):
        lamps = [p for p in self.lay["points"] if p["kind"] == "post_lamp"]
        self.assertEqual(len(lamps), 4)
        paved = ("asphalt", "concrete", "concrete_worn", "gravel", "pavers")
        for p in self.lay["points"]:
            if p["kind"] in ("clump", "tree") or "at" not in p:
                continue
            with self.subTest(p["name"]):
                self.assertNotIn(self.on_top(*p["at"])["kind"], paved)
                self.assertTrue(p.get("unverified"))
        for f in self.lay["fences"]:
            if f["kind"] == "hedge" and "side street" in f["name"]:
                middle = [p[:2] for p in geom.expand(f["path"], False)]
                self.assertFalse([p for p in middle if self.on_top(*p)["kind"] in paved])

    def test_the_shrubs_beside_the_east_lot_leave_its_walk_and_lane_free(self):
        """They stand on the lawn between the two, and no leaf of theirs is over either."""
        shrubs = [p for p in self.lay["points"] if p["name"].startswith("av shrub beside the east")]
        self.assertEqual(len(shrubs), 6)
        for p in shrubs:
            (x, y), r = p["at"], p["width"] / 2
            for i in range(24):
                a = math.tau * i / 24
                edge = (x + r * math.cos(a), y + r * math.sin(a))
                self.assertEqual(self.on_top(*edge)["kind"], "lawn", p["name"])

    def test_nothing_of_this_ground_reaches_over_its_neighbours(self):
        edge = [p[:2] for p in self.area["footprint"]]
        for other in ("quads", "streets", "bondground"):
            ring = json.loads((SCRIPTED / other / "footprint.json").read_text())["footprint"]
            ring = geom.expand(ring, True)
            with self.subTest(other):
                self.assertFalse([p for p in edge if geom.inside(ring, *p)])

    def test_object_names_fit(self):
        for part in ("surfaces", "curbs", "markings", "fences", "points"):
            for item in self.lay[part]:
                self.assertLessEqual(len("SW_" + item.get("name", "")), 63)

    def test_the_heights_at_the_edge_are_the_grounds(self):
        got = json.loads((HERE / "edge_heights.json").read_text())["samples"]
        self.assertGreater(len(got), 1000)
        self.assertTrue(all(112 < z < 126 and math.isfinite(z) for _, _, z in got))


if __name__ == "__main__":
    unittest.main()
