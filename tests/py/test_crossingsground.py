"""The ground round Hawk Crossings and Sinatra Hall (blender/scripted/crossingsground): its levels
at the doors, the step-free ways, the flights and walls, and the things that stand on it."""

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

from crossingsground import model  # isort: skip  # noqa: E402

HERE = SCRIPTED / "crossingsground"
ORDER = {"lawn": 0, "mulch": 1, "river_stone": 2, "asphalt": 3, "concrete_worn": 4.9, "concrete": 5}
# a point at the sill of each entrance of Hawk Crossings and the level of its landing
DOORS = {
    (-314.69, 627.03): 127.66,
    (-312.07, 635.19): 127.66,
    (-308.44, 650.85): 127.66,
    (-304.98, 665.26): 126.77,
    (-300.77, 673.9): 126.77,
    (-295.87, 689.33): 126.77,
    (-293.83, 704.25): 126.77,
    (-284.28, 714.26): 126.40,
    (-281.77, 721.97): 126.40,
    (-278.2, 737.72): 126.40,
    (-273.77, 760.03): 124.90,
    (-269.59, 768.56): 124.90,
    (-267.65, 783.46): 124.90,
    (-257.31, 801.82): 123.35,
    (-256.31, 808.99): 123.35,
    (-250.27, 831.72): 123.35,
    (-245.15, 847.14): 122.75,
    (-239.54, 854.9): 122.75,
    (-238.43, 862.84): 122.75,
}


def level(lay, field, x, y):
    return float(np.ravel(court_steps.Field(lay["fields"][field])(x, y))[0])


class CrossingsGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.fields = {}
        cls.area = json.loads((HERE / "footprint.json").read_text())

    def on_top(self, x, y):
        """The surface a visitor stands on at (x, y)."""
        found = [s for s in self.lay["surfaces"] if geom.inside(geom.expand(s["ring"], True), x, y)]
        return max(found, key=lambda s: s.get("layer", ORDER.get(s["kind"], 6)))

    def height(self, x, y):
        """The level there, where a field gives it."""
        points = self.on_top(x, y)["field"]
        if id(points) not in self.fields:
            self.fields[id(points)] = court_steps.Field(points)
        return float(np.ravel(self.fields[id(points)](x, y))[0])

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["village"])

    def test_the_landings_lie_at_the_doors(self):
        for (x, y), z in DOORS.items():
            top = self.on_top(x + 0.2, y)
            self.assertTrue(top["kind"].startswith("concrete"), (x, y))
            self.assertAlmostEqual(self.height(x + 0.2, y), z, delta=0.08, msg=(x, y))

    def test_sinatra_is_step_free_from_the_walk_to_the_portal(self):
        """The apron climbs 0.2 m over 3 m: nowhere steeper than a ramp of 1 in 8."""
        a, b = np.array([-186.0, 951.5]), np.array([-189.35, 952.3])
        z = [self.height(*(a + (b - a) * t)) for t in np.linspace(0, 1, 9)]
        self.assertAlmostEqual(z[-1], 113.69, delta=0.04)
        step = math.dist(a, b) / 8
        self.assertLess(max(q - p for p, q in zip(z, z[1:], strict=False)) / step, 0.13)

    def test_the_flights_have_even_steps(self):
        flights = [b for b in self.lay["buildings"] if b.get("style") == "court_steps"]
        self.assertEqual(len(flights), 11)
        for b in flights:
            upper, lower = court_steps.Field(b["upper"]), court_steps.Field(b["lower"])
            rows = court_steps.lines(b)
            top, foot = upper(*rows[0].T), lower(*rows[-1].T)
            for rise in (top - foot) / b["risers"]:
                self.assertGreater(rise, 0.09, b["name"])
                self.assertLess(rise, 0.19, b["name"])
            self.assertGreater(b["run"] / (b["risers"] - 1), 0.27, b["name"])

    def test_every_flight_has_its_edges(self):
        names = {b["name"] for b in self.lay["buildings"]}
        for b in self.lay["buildings"]:
            if b.get("style") == "court_steps":
                self.assertIn(b["name"] + " edges", names)

    def test_the_walls_hold_back_higher_ground(self):
        """Behind Buteo and round the yard of Sinatra Hall the ground stands higher behind."""
        for wall, high, low in (
            ("retaining wall behind Buteo", "ground behind the wall", "bank under the wall"),
            ("retaining wall of the yard", "bank over the yard", "sinatra yard"),
        ):
            f = next(q for q in self.lay["fences"] if q["name"].endswith(wall))
            line = [p[:2] for p in f["line"]] if "line" in f else [p[:2] for p in f["path"]]
            a, b = line[1], line[2]
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            drop = level(self.lay, high, *mid) - level(self.lay, low, *mid)
            self.assertGreater(drop, 1.2, wall)

    def test_the_north_walk_starts_at_the_double_door(self):
        """Paving over the whole width of the double door in the north end of Sinatra Hall, level
        with its sill, out to the walk by the lot."""
        for x, y in ((-191.2, 990.55), (-192.05, 990.8), (-193.1, 991.05)):
            self.assertEqual(self.on_top(x, y)["name"], "north walk")
            self.assertAlmostEqual(self.height(x, y), 113.65, delta=0.05)
        self.assertEqual(self.on_top(-190.6, 996.2)["name"], "north walk")
        self.assertTrue(self.on_top(-190.3, 997.9)["kind"].startswith("concrete"))

    def test_the_lawn_meets_the_steps_on_the_bank(self):
        """Beside each flight the lawn lies as high as the steps' edge: no gap under it."""
        flights = [b for b in self.lay["buildings"] if "steps on the bank" in b["name"]]
        edges = [b for b in flights if b["style"] == "step_cheeks"]
        self.assertEqual(len(edges), 4)
        for b in edges:
            for line in b["sides"]:
                for x, y, z in line:
                    self.assertLess(abs(z - level(self.lay, "falco bank", x, y)), 0.2, b["name"])
        for x, y in ((-293.9, 669.3), (-291.9, 670.4), (-290.6, 675.0)):
            self.assertEqual(self.on_top(x, y)["name"], "lawn on the bank")

    def test_trees_stand_beside_the_walks(self):
        walks = [s for s in self.lay["surfaces"] if s["kind"].startswith("concrete")]
        walks = [(s["name"], geom.expand(s["ring"], True)) for s in walks]
        for p in self.lay["points"]:
            if p["kind"] == "tree":
                hit = [n for n, ring in walks if geom.inside(ring, *p["at"])]
                self.assertEqual(hit, [], p["name"])

    def test_nothing_stands_twice_or_in_the_way(self):
        """Things on posts keep 0.4 m of each other, and none stands on a flight of steps."""
        spots = [p for p in self.lay["points"] if p["kind"] != "clump"]
        for i, p in enumerate(spots):
            for q in spots[:i]:
                self.assertGreater(math.dist(p["at"], q["at"]), 0.4, (p["name"], q["name"]))
        openings = [s for s in self.lay["surfaces"] if s.get("opening")]
        for p in self.lay["points"]:
            for s in openings:
                self.assertFalse(geom.inside(geom.expand(s["ring"], True), *p["at"]), p["name"])

    def test_four_bays_for_wheelchairs_beside_the_walk(self):
        plan = json.loads((HERE / "drive.json").read_text())
        signs = [m["at"] for m in plan["markings"] if m["type"] == "wheelchair"]
        near = [p for p in signs if math.dist(p, (-253, 779.5)) < 8]
        self.assertEqual(len(near), 4)


class Things(unittest.TestCase):
    def things(self):
        lay = layout.load(HERE)
        return [b for b in lay["buildings"] if b.get("style") == "ground_box"]

    def test_the_letter_boxes(self):
        """Four units that step down the slope, 1.6 m high, the doors toward the walk."""
        units = [b for b in self.things() if b["kind"] == "letters"]
        self.assertEqual(len(units), 4)
        levels = [b["at"][2] for b in units]
        self.assertEqual(levels, sorted(levels, reverse=True))
        for b in units:
            self.assertAlmostEqual(math.cos(math.radians(b["angle"])), 1, delta=0.1)
            top = max(q[5] for q, _ in model.boxes(b))
            self.assertAlmostEqual(b["at"][2] + top, 127.45, delta=0.25)

    def test_boxes_keep_their_size_and_have_no_flat_ones(self):
        for b in self.things():
            if b["kind"] in model.ROUND:
                continue
            made = model.boxes(b)
            self.assertTrue(made, b["name"])
            for (u0, u1, v0, v1, z0, z1), _ in made:
                self.assertTrue(u1 > u0 and v1 > v0 and z1 > z0, b["name"])
                self.assertLessEqual(max(-u0, u1), b["size"][0] / 2 + 0.15, b["name"])
                self.assertLessEqual(max(-v0, v1), b["size"][1] / 2 + 0.15, b["name"])
                self.assertLessEqual(z1, b["size"][2] + 1e-9, b["name"])

    def test_things_do_not_stand_in_each_other(self):
        rings = [(b["name"], model.outline(b)) for b in self.things() if b["kind"] != "slab"]
        for i, (n, r) in enumerate(rings):
            for m, q in rings[:i]:
                hit = any(geom.inside(q, *p) for p in r) or any(geom.inside(r, *p) for p in q)
                self.assertFalse(hit, (n, m))

    def test_the_shed_roof_is_closed(self):
        _, faces = model.shed_roof(8.4, 3.9, 2.3)
        edges = [(f[i], f[(i + 1) % len(f)]) for f in faces for i in range(len(f))]
        self.assertEqual(len(edges), len(set(edges)))
        self.assertEqual({(b, a) for a, b in edges}, set(edges))

    def test_the_words_stand_on_their_boards(self):
        every = layout.load(HERE)["buildings"]
        plans = [b for b in every if b.get("style") == "name_board"]
        self.assertEqual(len(plans), 4)
        for b in plans:
            parts, words = model.board(b)
            u0, u1, _, _, z0, z1 = parts["panel"][0]
            self.assertTrue(words, b["name"])
            for u, z in (p for piece in words for p in piece):
                self.assertTrue(u0 < u < u1 and z0 < z < z1, (b["name"], u, z))


if __name__ == "__main__":
    unittest.main()
