"""The ground behind the College of Communication and Media (blender/scripted/eastbank): the facts
measured in the 2023 scan and the aerials."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402

LISTS = ("surfaces", "fences", "buildings", "points")
# the road's edge toward the wood, read every 5 m from the brightness of the ground returns
EDGE = [(22.7, -28.2), (26.9, -23.1), (29.9, -19.2), (32, -15.6), (35, -9.9), (39.8, -0.9),
        (42.5, 5), (45.5, 12.2), (47.6, 17.3), (51.2, 23.3), (54.8, 29.6), (57.9, 37.4),
        (62.9, 43.9), (66.5, 51.8), (67.9, 57.9), (71.9, 62.2)]  # fmt: skip
# head and foot of the nine flights, from the single ground returns along the stair
FLIGHTS = [(134.01, 131.9), (131.84, 130.92), (130.87, 129.4), (128.13, 126.06), (125.89, 123.96),
           (123.87, 122.05), (121.78, 119.85), (119.73, 117.7), (117.71, 115.61)]  # fmt: skip


class EastBank(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "eastbank")
        cls.quads = layout.load(SCRIPTED / "quads")
        cls.flights = [b for b in cls.lay["buildings"] if b["style"] == "court_steps"]
        cls.road = next(s for s in cls.lay["surfaces"] if s["name"] == "eb service road and yard")

    def on(self, x, y, lay=None):
        """The kind of ground that shows at a place."""
        hit = [s for s in (lay or self.lay)["surfaces"] if geom.inside(s["ring"], x, y)]
        return max(hit, key=lambda s: s["layer"])["kind"] if hit else "lawn"

    def test_everything_names_its_source_and_a_guess_says_so(self):
        names = []
        for key in LISTS:
            for o in self.lay[key]:
                names.append((key, o["name"]))
                self.assertTrue(o.get("evidence"), o["name"])
        self.assertEqual(len(names), len(set(names)))

    def test_the_road_keeps_its_measured_edge(self):
        for x, y in EDGE:
            self.assertLess(geom.line_distance(self.road["ring"], x, y, True), 0.5, (x, y))

    def test_the_road_runs_without_a_break_from_the_yard_to_life_halls_yard(self):
        """Before, the asphalt ended in the lawn at (20, -30)."""
        way = [(16, -29), (20.5, -28), (24, -23), (28, -14), (33, -8), (38, 1), (42, 10), (46, 20),
               (51, 30), (54.5, 38), (59, 46), (62, 55), (64, 65)]  # fmt: skip
        line = geom.resample(way, 0.5)
        for x, y, *_ in line:
            mine = self.on(x, y) if geom.inside(self.lay["footprint"], x, y) else None
            quad = self.on(x, y, self.quads) if geom.inside(self.quads["footprint"], x, y) else None
            self.assertIn("asphalt", (mine, quad, "asphalt" if not (mine or quad) else 0), (x, y))
            gap = geom.line_distance(self.lay["footprint"], x, y, True)
            self.assertTrue(mine or quad or gap < 0.11, (x, y))

    def test_the_road_has_no_kerb_rail_or_gate(self):
        """The scan shows a step under 3 cm at the edge and nothing upright along it."""
        self.assertEqual(self.lay["curbs"], [])
        for f in self.lay["fences"]:
            self.assertTrue(f["name"].startswith("eb stair "), f["name"])

    def test_the_lawn_behind_the_yard_is_lawn(self):
        """The asphalt ended at the wrong place there: (62, 86) lies in the lawn."""
        for x, y in ((62, 86), (59, 80), (64, 76), (54.5, 62)):
            self.assertEqual(self.on(x, y), "lawn", (x, y))
        self.assertEqual(self.on(54, 52), "mulch")  # the bed under the evergreen

    def test_the_stair_has_the_measured_heights(self):
        fields, got = self.lay["fields"], []
        for b in self.flights:
            ends = [fields[b[k]] if isinstance(b[k], str) else b[k] for k in ("upper", "lower")]
            got.append(tuple(round(float(p[0][2]), 2) for p in ends))
        for a, b in zip(got, FLIGHTS, strict=True):
            self.assertAlmostEqual(a[0], b[0], delta=0.06)
            self.assertAlmostEqual(a[1], b[1], delta=0.06)

    def test_the_stair_can_be_climbed(self):
        for b, (top, foot) in zip(self.flights, FLIGHTS, strict=True):
            self.assertTrue(0.15 < (top - foot) / b["risers"] < 0.19, b["name"])
            self.assertGreater(b["run"] / (b["risers"] - 1), 0.27, b["name"])

    def test_the_handrails_run_with_the_steps(self):
        """0.9 m over the noses all the way: four levels given for a rail of uneven parts once made
        it level, steep and level again."""
        rails = [f for f in self.lay["fences"] if f["kind"] == "rail_tubes"]
        self.assertEqual(len(rails), 6)
        for b, (top, foot) in zip(self.flights, FLIGHTS, strict=True):
            sides = court_steps.lines(b)
            first, last = sides[0], sides[-1]
            for side in (0, -1):
                a, c = first[side], last[side]
                for t in (0.1, 0.5, 0.9):
                    x, y = (a[k] + (c[k] - a[k]) * t for k in (0, 1))
                    rail = min(rails, key=lambda f: geom.line_distance(f["path"], x, y))
                    line = geom.resample(rail["path"], 0.05)
                    zs = geom.graded(line, rail["foot"])
                    z = min(zip(line, zs, strict=True), key=lambda q: math.dist(q[0][:2], (x, y)))
                    nose = top + (foot + (top - foot) / b["risers"] - top) * t
                    self.assertAlmostEqual(z[1], nose, delta=0.09, msg=(b["name"], t))

    def test_one_way_leads_down_the_stair(self):
        """From the pad beside the drive to the walk at the house below: paving or a flight all
        along, and between two flights a landing that starts where the flight ends."""
        way = [
            (-4.0, -60.3),
            (5.3, -61.5),
            (7.3, -63.0),
            (9.0, -65.05),
            (10.3, -65.8),
            (15.0, -66.1),
            (17.35, -66.15),
            (37.8, -78.8),
            (40.0, -79.9),
            (40.0, -80.7),
        ]
        for x, y, *_ in geom.resample(way, 0.25):
            if not geom.inside(self.lay["footprint"], x, y):
                continue
            self.assertEqual(self.on(x, y), "concrete", (x, y))
        for a, b in zip(self.flights, self.flights[1:], strict=False):
            foot, head = court_steps.lines(a)[-1], court_steps.lines(b)[0]
            gap = math.dist(foot.mean(0), head.mean(0))
            self.assertLess(gap, 9.5, (a["name"], b["name"]))

    def test_no_tree_stands_on_paving(self):
        for p in self.lay["points"]:
            if p["kind"] == "tree":
                x, y = p["at"]
                self.assertIn(self.on(x, y), ("lawn", "mulch"), p["name"])
                self.assertTrue(geom.inside(self.lay["footprint"], x, y), p["name"])
                for b in self.flights:
                    self.assertFalse(geom.inside(court_steps.outline(b), x, y), p["name"])

    def test_the_wood_closes(self):
        """82 percent of the wood lies under crowns in the scan of March 2023, before the leaves,
        and nearly all of it in the photograph of August. The tree meshes fill 0.8 of the circle
        that their farthest leaf draws."""
        ring = next(s["ring"] for s in self.lay["surfaces"] if s["name"].startswith("eb wood"))
        trees = [p for p in self.lay["points"] if p["kind"] == "tree"]
        x0, y0, x1, y1 = geom.bounds(ring)
        under = []
        for i in range(int(x1 - x0) + 1):
            for j in range(int(y1 - y0) + 1):
                x, y = x0 + i, y0 + j
                if geom.inside(ring, x, y):
                    under.append(any(math.dist(p["at"], (x, y)) < 0.4 * p["crown"] for p in trees))
        self.assertGreater(sum(under) / len(under), 0.78)

    def test_the_slanting_covers_are_planes_and_not_stairs(self):
        """Two pale slopes of 28 degrees, smooth to 12 mm in the scans of 2017 and 2023: 2.4 m
        high at the auditorium's wall, 1.25 m at the wing. No one can climb them."""
        slabs = [b for b in self.lay["buildings"] if b["style"] == "sloped_slab"]
        self.assertEqual(len(slabs), 3)
        for name, top in (("auditorium", 138.78), ("wing", 137.52)):
            s = next(b for b in slabs if b["name"] == f"eb slanting cover at the {name}")
            low, high = (sorted(p[2] for p in s["corners"])[k] for k in (0, -1))
            a, b = ([p for p in s["corners"] if p[2] == z] for z in (low, high))
            run = math.dist([(a[0][k] + a[1][k]) / 2 for k in (0, 1)],
                            [(b[0][k] + b[1][k]) / 2 for k in (0, 1)])  # fmt: skip
            self.assertAlmostEqual((high - low) / run, 0.536, delta=0.02)
            self.assertAlmostEqual(high, top, delta=0.12)
            self.assertIn("unverified", s)

    def test_no_pin_oak_hangs_over_a_way(self):
        """The pin oak's crown hangs to the ground: one beside the road covered half of it."""
        for p in self.lay["points"]:
            if p["kind"] == "tree" and p["species"] == "pin_oak":
                (x, y), r = p["at"], 0.4 * p["crown"]
                for k in range(24):
                    a = math.tau * k / 24
                    at = (x + r * math.cos(a), y + r * math.sin(a))
                    self.assertNotIn(self.on(*at), ("asphalt", "concrete"), (p["name"], at))

    def test_the_wood_is_as_tall_as_the_scan_shows(self):
        tall = [p for p in self.lay["points"] if p["kind"] == "tree" and p["height"] > 25]
        self.assertGreater(len(tall), 45)

    def test_only_trees_and_two_false_lamps_go(self):
        rules = json.loads((SCRIPTED / "eastbank/footprint.json").read_text())["supersede"]
        for v in rules["volumes"]:
            for name, goes in (("Tree_PinOak_LOD1", "tree" in v["name"]), ("SW_Kasser", False),
                               ("Lamp_Post_Acorn_Period", "lamp" in v["name"])):  # fmt: skip
                self.assertEqual(not any(re.search(k, name) for k in v["keep"]), goes, v["name"])

    def test_the_head_of_the_stair_meets_the_drive(self):
        """The pad reaches the asphalt of Morehead Hall's drive: no strip of lawn between them."""
        seen = []
        for x, y, *_ in geom.resample([(-6.5, -60.6), (-2.6, -60.6)], 0.1):
            inside = geom.inside(self.lay["footprint"], x, y)
            seen.append(self.on(x, y, self.lay if inside else self.quads))
        self.assertEqual(set(seen), {"asphalt", "concrete"})

    def test_the_ground_reaches_the_colleges_north_wall(self):
        """Behind the shrubs a strip of up to 1.9 m along the wall had no ground at all. The wall
        runs from (-10.0, 39.5) to (0.0, 37.1)."""
        for k in range(1, 20):
            x = -10.0 + k / 2
            wall = 39.5 - (x + 10.0) * 0.24
            for out in (0.05, 0.7, 1.4, 2.0):
                self.assertTrue(geom.inside(self.quads["footprint"], x, wall + out), (x, out))

    def test_the_alumni_green_keeps_its_few_large_trees(self):
        """The scan of 2023 has a tree of 22 m in the ring of boulders and a second pine; aerials
        of July and November 2026 show the ring empty and one pine: no large tree may come back."""
        tall = [
            p["at"]
            for p in self.quads["points"]
            if p["kind"] == "tree"
            and p["height"] > 10
            and -97 < p["at"][0] < -45
            and -70 < p["at"][1] < -12
        ]
        want = [(-78.5, -35.7), (-57.6, -17.9), (-47.1, -32.9)]
        self.assertEqual(len(tall), len(want), tall)
        for w in want:
            self.assertLess(min(math.dist(w, t) for t in tall), 0.6, w)
        for p in self.quads["points"]:
            if p["kind"] == "tree":
                self.assertGreater(math.dist(p["at"], (-65, -43.5)), 4.0, p["name"])


if __name__ == "__main__":
    unittest.main()
