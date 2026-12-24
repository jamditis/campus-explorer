"""The small grounds round four buildings in the north of the campus: the Energy Plant
(scripted/plantground), the Red Hawk Diner (dinerground), the greenhouse (greenhouseground) and the
Field House (fieldhouseground). Each lies level with the real doors, can be rolled there, and leaves
the building's own floor free."""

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

CLAIMS = {
    "plantground": ["northeast", "webster"],
    "dinerground": ["webster"],
    "greenhouseground": None,
    "fieldhouseground": ["northeast"],
}
PAVED = ("asphalt", "concrete", "brick")


class Ground:
    def __init__(self, area):
        self.area = json.loads((SCRIPTED / area / "footprint.json").read_text())
        self.lay = layout.load(SCRIPTED / area)
        self.rings = [(s, geom.expand(s["ring"], True)) for s in self.lay["surfaces"]]
        self.fields = {}

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": ""}

    def level(self, x, y):
        field = self.on_top(x, y)["field"]
        if id(field) not in self.fields:
            self.fields[id(field)] = court_steps.Field(field)
        return float(np.ravel(self.fields[id(field)](x, y))[0])


def frame(plan):
    """The building's frame from its plan: (s, u) to the campus."""
    (x, y), (c, n) = plan["frame"]["origin"], plan["frame"]["toward"]
    return lambda s, u: (x + s * c - u * n, y + s * n + u * c)


def building(path):
    found = json.loads((SCRIPTED / path).read_text())["buildings"]
    return next(b for b in found if "frame" in b)


class NorthGrounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = {area: Ground(area) for area in CLAIMS}

    def rolls(self, g, path, steepest):
        """Paved all the way, and no steeper than asked over any half metre."""
        for a, b in zip(path, path[1:], strict=False):
            n = max(1, round(math.dist(a, b) / 0.5))
            at = [tuple(a[k] + (b[k] - a[k]) * t / n for k in (0, 1)) for t in range(n + 1)]
            for p in at:
                self.assertIn(g.on_top(*p)["kind"], PAVED, p)
            z = [g.level(*p) for p in at]
            for p, q, where in zip(z, z[1:], at, strict=False):
                self.assertLess(abs(q - p) / (math.dist(a, b) / n), steepest, where)

    def test_tiles_of_their_own_and_what_they_claim(self):
        for area, claim in CLAIMS.items():
            with self.subTest(area):
                plan = self.g[area].area
                self.assertTrue(plan["own_tiles"] and plan["own_tiles_why"])
                self.assertEqual(plan["supersede"].get("claim"), claim)

    def test_the_drive_is_level_with_the_doors_of_the_plant_and_the_annex(self):
        g = self.g["plantground"]
        hall, annex = building("energyplant/hall.json"), building("energyplant/annex.json")
        for at, sill in (
            (frame(hall)(42.9, 9.96), 126.55),
            (frame(hall)(42.9, 13.3), 126.5),
            (frame(annex)(2.85, -0.6), 126.35),
        ):
            self.assertIn(g.on_top(*at)["kind"], PAVED)
            self.assertLess(abs(g.level(*at) - sill), 0.1, at)
        drive = [(-10.5, 503.0), (-13.6, 497.0), (-13.2, 489.5), (-10.0, 487.8)]
        self.rolls(g, [*drive, frame(annex)(2.85, -0.6)], 1 / 10)

    def test_the_sunken_yard_is_six_metres_deep_and_guarded(self):
        g = self.g["plantground"]
        by = {s["name"]: s for s in g.lay["surfaces"]}
        floor = [p[2] for p in by["floor of the sunken yard"]["field"]]
        land = [p[2] for p in by["landing in the sunken yard"]["field"]]
        self.assertAlmostEqual(float(np.mean(floor)), 119.67, delta=0.05)
        self.assertAlmostEqual(float(np.mean(land)), 122.08, delta=0.05)
        guards = [f for f in g.lay["fences"] if f["name"].startswith("guard")]
        self.assertEqual(len(guards), 3)
        self.assertTrue(all(f["height"] >= 1.07 for f in guards))

    def test_the_red_kerb_north_of_the_annex_stands_in_the_neighbours_plan(self):
        fences = layout.load(SCRIPTED / "deckground")["fences"]
        kerb = next(f for f in fences if f["name"] == "red kerb at the plant's annex")
        self.assertFalse(kerb["closed"])
        self.assertLess(kerb["height"], 0.2)

    def test_the_diner_is_reached_without_a_step(self):
        """From the crossing's gap in the kerb to the foot of the ramp and to the front."""
        g = self.g["dinerground"]
        self.assertAlmostEqual(g.level(-39.0, 370.0), 140.62, delta=0.03)
        self.rolls(g, [(-39.4, 359.0), (-39.9, 366.5), (-39.0, 368.5), (-39.0, 370.0)], 1 / 10)
        self.rolls(g, [(-39.0, 367.0), (-27.6, 367.0), (-22.6, 367.0)], 1 / 12)
        kerbs = [geom.expand(c["path"], False) for c in g.lay["curbs"]]
        for x in (-39.9, -8.1):
            near = min(geom.line_distance(k, x, 365.25, False) for k in kerbs)
            self.assertGreater(near, 1.3, x)

    def test_the_greenhouse_stands_free_and_its_yard_is_paved(self):
        g = self.g["greenhouseground"]
        at = frame(building("servicebuildings/greenhouse.json"))
        for s in (1, 8, 14, 20):
            self.assertEqual(g.on_top(*at(s, -1))["kind"], "asphalt", s)
        self.assertTrue(g.on_top(*at(12, 3)).get("opening"))

    def test_the_ground_meets_both_doors_of_the_field_house(self):
        g = self.g["fieldhouseground"]
        self.assertAlmostEqual(g.level(89.4, 761.5), 118.44, delta=0.05)
        self.assertAlmostEqual(g.level(99.1, 783.82), 118.18, delta=0.06)
        for at in ((89.4, 761.5), (99.1, 783.82)):
            self.assertEqual(g.on_top(*at)["kind"], "concrete")

    def test_the_road_goes_on_to_the_yogi_berra_lot(self):
        g = self.g["fieldhouseground"]
        self.rolls(
            g, [(75.0, 780.0), (84.0, 797.0), (98.0, 810.0), (107.0, 822.0), (110, 825.8)], 1 / 5
        )
        self.assertEqual(g.area["supersede"]["closes_gap_to"], ["stadium"])

    def test_both_crossings_of_quad_road_go_through_the_kerb_on_the_other_side(self):
        plan = self.g["dinerground"].area["supersede"]
        rings = [v["ring"] for v in plan["volumes"] if v["name"].startswith("rd_kerb")]
        for x, y, ring in ((-39.4, 358.82, rings[0]), (-7.1, 358.65, rings[1])):
            self.assertTrue(geom.inside(ring, x, y), x)

    def test_the_first_field_house_is_out_of_the_north_easts_plan(self):
        plan = json.loads((SCRIPTED / "northeast/ne_buildings.json").read_text())
        self.assertFalse([b["name"] for b in plan["buildings"] if "Field_House" in b["name"]])


if __name__ == "__main__":
    unittest.main()
