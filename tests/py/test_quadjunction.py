"""The road junction north of University Hall (blender/scripted/quadjunction): one carriageway where
the aerials have it, the painted rocks on the grass, planters a wheelchair can pass, its shapes."""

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
from quadjunction import model  # noqa: E402

PAVED = ("asphalt", "concrete")


def outward(verts, faces):
    """Six times the volume the faces enclose: positive when they are wound outward."""
    v = np.array(verts, float)
    return sum(
        float(np.dot(v[f[0]], np.cross(v[f[i]], v[f[i + 1]])))
        for f in faces
        for i in range(1, len(f) - 1)
    )


class Junction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "quadjunction")
        cls.area = json.loads((SCRIPTED / "quadjunction/footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]
        cls.curbs = [geom.expand(c["path"], bool(c.get("closed"))) for c in cls.lay["curbs"]]
        cls.fields = {}

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"])

    def level(self, x, y):
        field = self.on_top(x, y)["field"]
        if id(field) not in self.fields:
            self.fields[id(field)] = court_steps.Field(field)
        return float(np.ravel(self.fields[id(field)](x, y))[0])

    def rolls(self, path, steepest, kinds=PAVED):
        for a, b in zip(path, path[1:], strict=False):
            n = max(1, round(math.dist(a, b)))
            at = [tuple(a[k] + (b[k] - a[k]) * t / n for k in (0, 1)) for t in range(n + 1)]
            for p in at:
                self.assertIn(self.on_top(*p)["kind"], kinds, p)
            z = [self.level(*p) for p in at]
            for p, q, where in zip(z, z[1:], at, strict=False):
                self.assertLess(abs(q - p) / (math.dist(a, b) / n), steepest, where)

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["webster"])
        self.assertIn("studentcourt", self.area["supersede"]["closes_gap_to"])

    def test_one_road_runs_through_from_the_west_to_the_diner(self):
        """Past the rocks, round the island's south side, and into Quad Road: no step anywhere."""
        north = [(-190, 315), (-168, 325), (-140, 331), (-112, 338), (-95, 356), (-62, 390)]
        self.rolls([*north, (-46, 401)], 0.12, ("asphalt",))
        south = [(-190, 314.6), (-180, 318.4), (-160, 316.2), (-140, 314.5), (-107, 312.5)]
        self.rolls([*south, (-104, 310)], 0.08, ("asphalt",))
        self.rolls([(-104, 310), (-103, 345), (-88, 362), (-70, 362)], 0.08, ("asphalt",))

    def test_the_kerbs_lie_where_the_aerials_have_them(self):
        """Points on the bright kerb lines of 2020 and 2023."""
        for x, y in (
            (-150.0, 332.4),  # north side, west of the rocks
            (-106.7, 350.85),  # north side by the rocks
            (-108.65, 324.5),  # the island's round end
            (-140.0, 317.8),  # the island's south side
            (-95.3, 331.3),  # along the Annex
            (-97.45, 344.5),  # the return into the lot
        ):
            near = min(geom.line_distance(k, x, y, False) for k in self.curbs)
            self.assertLess(near, 0.25, (x, y))

    def test_the_painted_rocks_stand_on_the_grass(self):
        rocks = json.loads((ROOT / "viewer/finds.json").read_text())["art"]["rocks"]
        ring = geom.expand(self.area["footprint"], True)
        here = [(r["x"], -r["z"]) for r in rocks if geom.inside(ring, r["x"], -r["z"])]
        self.assertGreaterEqual(len(here), 4)
        for x, y in here:
            self.assertNotIn(self.on_top(x, y)["kind"], PAVED, (x, y))

    def test_a_wheelchair_passes_between_the_planters(self):
        pots = [p["at"][:2] for p in self.lay["points"] if p["kind"] == "planter"]
        self.assertEqual(len(pots), 12)
        for i, a in enumerate(pots):
            near = min(math.dist(a, b) for j, b in enumerate(pots) if j != i)
            self.assertGreater(near - 0.9, 1.0, a)

    def test_the_walk_along_university_hall_rolls_from_end_to_end(self):
        self.rolls([(-118.5, 307.9), (-140, 309.3), (-160, 311.2), (-177, 314)], 1 / 12)

    def test_the_pole_has_its_measured_top_and_seven_arm_ends(self):
        plan = next(b for b in self.lay["buildings"] if b["style"] == "power_pole")
        rods = model.pole(plan)
        self.assertEqual(rods[0][1][2], 188.4)
        self.assertEqual(len(rods), 8)
        self.assertEqual(len(model.strings(plan)), 7)
        for top, bottom in model.strings(plan):
            self.assertLess(bottom[2], top[2])

    def built(self, style):
        return next(b for b in self.lay["buildings"] if b["style"] == style)

    def test_the_barrier_in_the_west_spans_the_road_and_leaves_its_middle_open(self):
        """Two arms 1 m over the road, not a painted line; a wheelchair passes between them, and
        on the walk beside the south post."""
        plan = self.built("road_barrier")
        rods = model.barrier(plan)
        self.assertEqual(len(rods), 4)
        north, south = (b for _a, b, _w in rods[2:])
        self.assertGreater(math.dist(north[:2], south[:2]), 1.0)
        for post in plan["posts"]:
            self.assertEqual(self.on_top(*post[:2])["kind"], "lawn")
            self.assertLess(abs(self.level(*post[:2]) - post[2]), 0.15)
        for tip in (north, south):
            self.assertEqual(self.on_top(*tip[:2])["kind"], "asphalt")
            self.assertAlmostEqual(tip[2] - self.level(*tip[:2]), 1.0, delta=0.15)
        drawn = json.loads((SCRIPTED / "quadjunction/plan.json").read_text())["markings"]
        self.assertFalse([m for m in drawn if m["type"] == "line" and m["colour"] == "white"])

    def test_the_solar_panel_faces_the_road_and_looks_up(self):
        plan = self.built("solar_mast")
        a, b, c, d = np.array(model.panel(plan["panel"]))
        up = np.cross(b - a, d - a)
        self.assertGreater(up[2], 0)
        self.assertGreater(up[0], 0)  # south-east, where the road is
        self.assertLess(up[1], 0)
        self.assertAlmostEqual(math.dist(a, b), 1.9, places=6)
        self.assertAlmostEqual(math.dist(b, c), 1.1, places=6)
        self.assertEqual(self.on_top(*plan["at"][:2])["kind"], "lawn")

    def test_the_lamps_on_the_island_are_the_low_walk_lamps(self):
        """Their shadows give 4.6 m; the LiDAR has nothing higher there."""
        self.assertFalse([p for p in self.lay["points"] if p["kind"] == "street_lamp"])
        lamps = [p for p in self.lay["points"] if p["kind"] == "post_lamp"]
        self.assertEqual(sum(1 for p in lamps if p["at"][1] > 325), 2)

    def test_a_road_block_is_closed_and_wound_outward(self):
        verts, faces = model.block()
        self.assertGreater(outward(verts, faces), 0)
        edges = [(f[i], f[(i + 1) % len(f)]) for f in faces for i in range(len(f))]
        self.assertEqual(len(edges), len(set(edges)))
        self.assertTrue(all((b, a) in set(edges) for a, b in edges))


if __name__ == "__main__":
    unittest.main()
