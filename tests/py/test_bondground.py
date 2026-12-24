"""The ground round Bond House and the President's House (scripted/bondground): level with the
doors, the terrace on its two levels, the way down to Valley Road, and the line shared with
avenueground."""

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

HERE = SCRIPTED / "bondground"
# where one stands before a door or a flight: the surface there and the measured level
DOORS = {
    "garage, vehicle door": ((-158.2, -358.3), "asphalt up to the garage", 122.655, 0.02),
    "terrace before the east door": ((-135.4, -375.5), "upper terrace", 122.77, 0.01),
    "step of the west door": ((-147.4, -372.3), "walk to the west door", 122.33, 0.02),
    "Bond House, front steps": ((-179.5, -424.9), "brick path to the front steps", 121.47, 0.05),
    "Bond House, back door": ((-200.3, -419.2), "landing at the back door", 122.07, 0.02),
    "Bond House, terrace": ((-199.3, -428.2), "terrace at the south-west corner", 121.83, 0.03),
}

# where the 2023 scan's brightness changes from asphalt to lawn (measured, not read off the plan)
EDGE_OF_THE_ASPHALT = (
    (-135.5, -426.09), (-145.62, -388.7), (-148.7, -368.58), (-146.25, -357.16),
    (-214.46, -389.64), (-202.7, -396.85), (-143.17, -398.55), (-155.39, -377.93),
    (-153.32, -371.02), (-161.65, -361.21), (-146.56, -414.5), (-159.66, -415.68),
    (-170.98, -421.75), (-188.77, -438.37), (-198.69, -436.82), (-202.9, -419.16),
    (-196.95, -407.41), (-203.92, -403.39), (-185.61, -411.99), (-176.14, -416.52),
    (-179.07, -427.38), (-182.02, -431.18), (-196.09, -434.16),
)  # fmt: skip


class BondGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": "lawn"}

    def level(self, points, x, y):
        points = self.lay["fields"][points] if isinstance(points, str) else points
        return float(np.ravel(court_steps.Field(points)(x, y))[0])

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["normal"])
        self.assertEqual(self.area["supersede"]["closes_gap_to"], self.area["build_after"])

    def test_the_ground_is_level_with_every_door(self):
        for door, ((x, y), name, z, within) in DOORS.items():
            with self.subTest(door):
                top = self.on_top(x, y)
                self.assertEqual(top["name"], name)
                self.assertAlmostEqual(self.level(top["field"], x, y), z, delta=within)

    def test_each_flight_ends_on_its_two_levels(self):
        flights = [b for b in self.lay["buildings"] if b.get("style") == "court_steps"]
        self.assertEqual(len(flights), 5)
        for b in flights:
            with self.subTest(b["name"]):
                a, c = (np.array(p[:2]) for p in b["line"])
                along = (c - a) / math.dist(a, c)
                down = np.array([along[1], -along[0]]) * b["run"] / 2  # the lower level's side
                mid = (a + c) / 2
                drop = b["rise"] * b["risers"]
                fall = self.level(b["upper"], *(mid - down)) - self.level(b["lower"], *(mid + down))
                self.assertAlmostEqual(fall, drop, delta=0.06)
                self.assertTrue(0.14 < b["rise"] < 0.19)

    def test_the_way_to_valley_road_falls_as_the_scan_has_it(self):
        fields = self.lay["fields"]
        levels = [
            self.level(fields[n], x, -410.6)
            for n, x in (
                ("landing at the drive", -130.6),
                ("first landing of the steps", -125.5),
                ("second landing of the steps", -122.8),
                ("walk at the foot of the steps", -118.2),
            )
        ]
        for got, scan in zip(levels, (117.82, 116.0, 115.34, 113.53), strict=True):
            self.assertAlmostEqual(got, scan, delta=0.05)

    def test_the_drives_keep_the_width_the_scan_shows(self):
        # both edges of the drive before the west front and of the loop south of Bond House
        for a, b, wide in (
            ((-157.0, -379.0), (-150.0, -379.0), 3.75),
            ((-192.0, -440.0), (-192.0, -434.0), 3.1),
        ):
            n = 400
            on = 0
            for i in range(n):
                t = (i + 0.5) / n
                p = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                on += self.on_top(*p)["kind"] == "asphalt"
            self.assertAlmostEqual(on / n * math.dist(a, b), wide, delta=0.25)

    def test_the_asphalt_ends_where_the_scan_has_its_edge(self):
        for x, y in EDGE_OF_THE_ASPHALT:
            kinds = {
                self.on_top(x + 0.2 * math.cos(k), y + 0.2 * math.sin(k))["kind"]
                for k in np.linspace(0, 2 * math.pi, 24, endpoint=False)
            }
            self.assertIn("asphalt", kinds, (x, y))
            self.assertGreater(len(kinds), 1, (x, y))

    def test_plants_stand_on_soft_ground(self):
        for p in self.lay["points"]:
            if p["kind"] in ("tree", "clump") and "at" in p:
                self.assertIn(self.on_top(*p["at"])["kind"], ("lawn", "mulch"), p["name"])

    def test_no_curb_stands_across_a_walk(self):
        # the scan shows no step where the two walks from Lot 1 and the landing meet the drives
        # nor where the walk from the north steps meets the forecourt
        for x, y in ((-217.7, -388.5), (-197.5, -408.7), (-135.1, -411.5), (-133.7, -366.6)):
            for c in self.lay["curbs"]:
                line = geom.expand(c["path"], False)
                near = geom.line_distance([p[:2] for p in line], x, y)
                self.assertGreater(near, 0.55, (c["name"], x, y))

    def test_the_shared_line_has_the_same_heights_on_both_sides(self):
        def line(area, y):
            f = SCRIPTED / area / "edge_heights.json"
            got = [p for p in json.loads(f.read_text())["samples"] if abs(p[1] - y) < 0.03]
            return np.array(sorted(p for p in got if -199 < p[0] < -86))

        if not (SCRIPTED / "avenueground/edge_heights.json").exists():
            self.skipTest("avenueground is not here")
        ours, theirs = line("bondground", -345.05), line("avenueground", -344.95)
        self.assertGreater(len(ours), 80)
        off = np.abs(np.interp(ours[:, 0], theirs[:, 0], theirs[:, 2]) - ours[:, 2])
        self.assertLess(off.max(), 0.05)

    def test_nothing_is_said_about_the_home(self):
        text = "".join(f.read_text() for f in HERE.glob("*.json")).lower()
        for word in ("residence", "bedroom", "family"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
