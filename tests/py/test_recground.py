"""The ground round the Student Recreation Center (scripted/recground): level with the doors, a way
there without steps from Lot 19, the kerbs open at the aisles of the accessible stalls, and the
walls and flights at their measured heights."""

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

HERE = SCRIPTED / "recground"
DOORS = (190.95, 590.98)  # just before the glass doors of the entrance tower
SILL = 138.95


class RecreationGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.fields = {}
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def level(self, field, x, y):
        if id(field) not in self.fields:  # solved once: the plaza's has some hundred points
            self.fields[id(field)] = court_steps.Field(field)
        return float(np.ravel(self.fields[id(field)](x, y))[0])

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": ""}

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["northeast"])
        self.assertEqual(self.area["build_after"], ["heightsground"])

    def test_the_ground_at_the_doors_is_level_with_the_sill(self):
        top = self.on_top(*DOORS)
        self.assertEqual(top["kind"], "concrete")
        self.assertAlmostEqual(self.level(top["field"], *DOORS), SILL, delta=0.04)

    def test_no_ground_lies_inside_the_halls(self):
        for at in ((195, 600), (215, 620), (190, 630), (240, 640), (230, 600)):
            self.assertTrue(self.on_top(*at).get("opening"), at)

    def test_a_way_without_steps_from_the_lot_to_the_doors(self):
        """Lot-side walk, small walk, plaza, doors: paving all along, never an opening."""
        way = [(190.0, 568.6), (179.9, 567.2), (173.9, 581.4), (173.1, 583.4), DOORS]
        for a, b in zip(way, way[1:], strict=False):
            n = int(math.dist(a, b) / 0.5)
            for i in range(n + 1):
                x, y = (a[k] + (b[k] - a[k]) * i / n for k in (0, 1))
                top = self.on_top(x, y)
                self.assertIn(top["kind"], ("concrete", "pavers"), (round(x, 1), round(y, 1)))
                self.assertFalse(top.get("opening"), (x, y))
        field = self.on_top(173.9, 581.4)["field"]
        points = [
            (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            for a, b in zip(way[1:], way[2:], strict=False)
            for t in (0, 0.25, 0.5, 0.75)
        ] + [DOORS]
        for p, q in zip(points, points[1:], strict=False):
            if math.dist(p, q) > 1:
                slope = abs(self.level(field, *q) - self.level(field, *p)) / math.dist(p, q)
                self.assertLess(slope, 1 / 12, (p, q))

    def test_the_kerb_is_open_at_every_hatched_aisle(self):
        kerbs = [geom.expand(c["path"], False) for c in self.lay["curbs"]]
        for at in ((193.6, 567.9), (199.9, 570.6), (205.9, 573.15), (211.75, 575.65)):
            near = min(geom.line_distance(k, *at, False) for k in kerbs)
            self.assertGreater(near, 0.6, at)

    def test_the_flights_climb_what_the_scan_shows(self):
        flights = {b["name"]: b for b in self.lay["buildings"] if b["style"] == "court_steps"}
        rises = {}
        for name, b in flights.items():
            mid = np.mean([p[:2] for p in b["line"]], axis=0)
            ends = [
                np.mean([p[2] for p in b[k] if math.dist(p[:2], mid) < 5])
                for k in ("lower", "upper")
            ]
            rises[name.removeprefix("rc_front ")] = ends[1] - ends[0]
        self.assertAlmostEqual(rises["lower flight"], 2.86, delta=0.1)
        self.assertEqual(len(rises), 4)
        for name, b in flights.items():
            self.assertLess(rises[name.removeprefix("rc_front ")] / b["risers"], 0.205, name)

    def test_the_step_of_the_ground_is_hidden_in_the_block_wall(self):
        """Lawn behind and bank below meet under the wall: outside its faces lies one or the other,
        so no strip of lawn stands on edge beside the stone."""
        walls = {f["name"]: f for f in self.lay["fences"]}
        for name in ("block wall 1", "block wall 2"):
            wall = walls[name]
            (ax, ay), (bx, by) = wall["path"][0][:2], wall["path"][-1][:2]
            n = math.dist((ax, ay), (bx, by))
            ux, uy, half = (bx - ax) / n, (by - ay) / n, wall["thickness"] / 2 + 0.03
            for t in np.arange(1.0, n - 1.0, 1.0):
                x, y = ax + ux * t, ay + uy * t
                out = (x - uy * half, y + ux * half)
                back = (x + uy * half, y - ux * half)
                self.assertTrue(self.on_top(x, y).get("opening"), (name, t))
                self.assertLess(self.level(self.on_top(*out)["field"], *out), 138.05, (name, t))
                self.assertGreater(self.level(self.on_top(*back)["field"], *back), 138.2, (name, t))

    def test_the_flights_of_the_broad_walk_are_closed_at_both_sides(self):
        for flight, z in (("lower flight", (134.51, 137.35)), ("upper flight", (137.43, 138.26))):
            sides = [
                f for f in self.lay["fences"] if "side wall" in f["name"] and flight in f["name"]
            ]
            self.assertEqual(len(sides), 2, flight)
            for f in sides:
                self.assertGreater(f["top"][1], z[1], f["name"])
                self.assertLess(f["foot"][0], z[0], f["name"])

    def test_no_chain_post_stands_in_a_walk(self):
        posts = [p for p in self.lay["points"] if "post at the walk" in p["name"]]
        self.assertGreater(len(posts), 10)
        for p in posts:
            self.assertEqual(self.on_top(*p["at"])["kind"], "lawn", p["name"])

    def test_the_walls_of_the_equipment_yard(self):
        tops = sorted(
            f["top"] + 0.06 for f in self.lay["fences"] if "wall of the equipment yard" in f["name"]
        )
        np.testing.assert_allclose(tops, [135.16, 137.62], atol=0.01)


if __name__ == "__main__":
    unittest.main()
