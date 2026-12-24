"""The ground round Stone Hall and Bohn Hall (blender/scripted/stonebohn): its levels at the doors,
the drops that need a wall, and the wavy benches."""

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
import gaps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402

from stonebohn import wave  # isort: skip  # noqa: E402

HERE = SCRIPTED / "stonebohn"


def level(lay, field, x, y):
    return float(np.ravel(court_steps.Field(lay["fields"][field])(x, y))[0])


class StoneBohn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())

    def named(self, kind, name):
        return next(q for q in self.lay[kind] if q["name"] == name)

    def on_top(self, x, y):
        """The surface a visitor stands on at (x, y)."""
        order = {"lawn": 0, "mulch": 1, "asphalt": 3, "concrete_worn": 4.9, "concrete": 5}
        found = [s for s in self.lay["surfaces"] if geom.inside(geom.expand(s["ring"], True), x, y)]
        return max(found, key=lambda s: s.get("layer", order.get(s["kind"], 6)))["name"]

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["core", "webster"])
        self.assertEqual(self.area["supersede"]["closes_gap_to"], ["quads"])

    def test_every_corner_beside_the_quads_reaches_across_the_gap(self):
        """One that does not leaves a strip of the old ground standing in the street."""
        quads = json.loads((SCRIPTED / "quads/footprint.json").read_text())["footprint"]
        near = [p for p in self.area["footprint"] if gaps._nearest(quads, *p[:2])[0] < 0.23]
        self.assertGreater(len(near), 20)
        for p in near:
            self.assertIsNotNone(gaps.across(p, [quads], gaps.CUT), p)

    def test_the_kerb_of_stone_street_is_straight(self):
        """In the ortho it runs straight from the walk's bend to the arm and on to webster's."""
        path = self.named("curbs", "sb kerb along College Avenue and Stone Street")["line"]
        for (ax, ay), (bx, by) in (
            ((125.63, 249.64), (138.36, 280.76)),
            ((138.36, 280.76), (162.15, 336.09)),
        ):
            long = math.hypot(bx - ax, by - ay)
            for x, y in path:
                if ay <= y <= by:
                    self.assertLess(abs((x - ax) * (by - ay) - (y - ay) * (bx - ax)) / long, 0.02)

    def test_bohn_hall_is_entered_without_a_step(self):
        """The sills are 136.02 and 136.03 (bohnhall); the LiDAR has the court at 135.9 to 136.0."""
        self.assertAlmostEqual(level(self.lay, "west end", 208.9, 381.95), 136.01, delta=0.02)
        self.assertAlmostEqual(level(self.lay, "court", 216.2, 402.3), 135.96, delta=0.03)
        for x, y in ((207.5, 392.0), (212.0, 395.0), (226.0, 395.5)):
            self.assertAlmostEqual(level(self.lay, "court", x, y), 135.95, delta=0.06)

    def test_the_lounge_door_of_stone_hall_is_level_with_its_walk(self):
        self.assertAlmostEqual(level(self.lay, "lounge door", 140.4, 271.57), 136.86, delta=0.03)

    def test_the_north_west_door_of_stone_hall_is_level_with_its_path(self):
        block = json.loads((SCRIPTED / "stonehall/northwest.json").read_text())["buildings"][0]
        sill = block["door"]["z"][0]
        door = level(self.lay, "north-west door", 148.45, 279.62)
        self.assertAlmostEqual(door, sill, delta=0.03)
        end = level(self.lay, "north-west door", 150.6, 278.35)
        self.assertLess((door - end) / math.dist((148.45, 279.62), (150.6, 278.35)), 1 / 12)

    def test_the_light_well_has_a_wall_and_a_rail_along_its_edge(self):
        self.assertAlmostEqual(level(self.lay, "light well floor", 224.0, 387.0), 132.0, delta=0.05)
        wall = self.named("fences", "sb wall of the light well")
        rail = self.named("fences", "sb rail of the light well")
        self.assertLess(wall["foot"], 132.0)
        self.assertLess(abs(wall["top"] - 136.0), 0.05)
        self.assertGreater(rail["height"], 1.0)
        for (x, y), (u, v) in zip(wall["path"], rail["path"], strict=True):
            self.assertLess(math.hypot(x - u, y - v), 0.1)

    def test_the_lower_windows_of_the_dining_wing_stand_free(self):
        """The bed falls from the lawn to 0.5 m under the lower windows' sills (133.07)."""
        for x, y in ((217.3, 404.7), (218.6, 408.0), (219.9, 411.0)):
            self.assertLess(level(self.lay, "sunken bed", x, y), 133.05)
        self.assertGreater(level(self.lay, "sunken bed", 211.4, 405.6), 135.4)

    def test_both_flights_reach_both_levels(self):
        flights = [b for b in self.lay["buildings"] if b["style"] == "court_steps"]
        self.assertEqual(len(flights), 2)
        for b in flights:
            rows = court_steps.lines(b)
            up, down = (court_steps.Field(b[side]) for side in ("upper", "lower"))
            drop = up(*rows[0].T) - down(*rows[-1].T)
            self.assertTrue((drop > 1.8).all(), b["name"])
            self.assertTrue((abs(drop / b["risers"] - 0.165) < 0.015).all(), b["name"])

    def test_the_basement_stair_of_stone_hall_stays_open(self):
        self.assertEqual(self.on_top(165.4, 263.4), "sb basement stair")
        self.assertTrue(self.named("surfaces", "sb basement stair")["opening"])

    def test_the_walks_reach_the_doors(self):
        for x, y, name in (
            (143.8, 257.8, "sb entrance concrete"),
            (151.1, 267.0, "sb walk to the court door"),
            (152.6, 277.6, "sb court patio"),
            (216.0, 402.5, "sb apron of the dining door"),
            (207.0, 383.0, "sb paving under the west end"),
        ):
            self.assertEqual(self.on_top(x, y), name)

    def test_no_tree_stands_on_paving(self):
        hard = [s for s in self.lay["surfaces"] if s["kind"] in ("asphalt", "concrete")]
        hard = [geom.expand(s["ring"], True) for s in hard if not s.get("opening")]
        for p in self.lay["points"]:
            if p["kind"] == "tree":
                self.assertFalse(any(geom.inside(r, *p["at"]) for r in hard), p["name"])


class WavyBench(unittest.TestCase):
    PLAN = {"at": [10.0, 5.0], "angle": 30.0, "foot": 100.0, "width": 2.0, "row": 2}

    def test_it_is_one_closed_sheet_facing_out(self):
        verts, faces = wave.sheet(self.PLAN)
        edges = [e for f in faces for e in zip(f, f[1:] + f[:1], strict=True)]
        self.assertEqual(len(edges), len(set(edges)))
        self.assertTrue(all((b, a) in set(edges) for a, b in edges))
        volume = 0.0
        for f in faces:
            for q, r in zip(f[1:], f[2:], strict=False):
                (a, b, c), (d, e, g), (h, i, j) = (
                    [v - o for v, o in zip(verts[k], (10.0, 5.0, 100.0), strict=True)]
                    for k in (f[0], q, r)
                )
                volume += (a * (e * j - g * i) - b * (d * j - g * h) + c * (d * i - e * h)) / 6
        self.assertAlmostEqual(volume, 8.0 * wave.THICK, delta=0.02)  # 4 by 2 m of sheet

    def test_it_stands_on_the_ground_as_high_as_the_scan_has_it(self):
        z = [v[2] - 100.0 for v in wave.sheet(self.PLAN)[0]]
        self.assertGreater(min(z), 0.0)
        self.assertLess(min(z), 0.05)
        self.assertTrue(0.6 < max(z) < 0.85)


if __name__ == "__main__":
    unittest.main()
