"""The low houses of the quads: the field house and a porch (blender/scripted/quads/lowhouse.py)."""

import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted")]

from quads import lowhouse  # noqa: E402

PLANS = json.loads((ROOT / "blender/scripted/quads/structures.json").read_text())["buildings"]
HOUSES = [p for p in PLANS if p.get("style") == "low_house"]
PLAN = next(p for p in HOUSES if p["name"] == "Pittser field house")


class FieldHouse(unittest.TestCase):
    def setUp(self):
        self.boxes = lowhouse.boxes(PLAN)
        self.a, self.d = PLAN["length"] / 2, PLAN["depth"] / 2

    def test_every_box_of_every_house_has_a_body(self):
        self.assertGreater(len(HOUSES), 1)
        for p in HOUSES:
            for kind, s0, s1, u0, u1, z0, z1 in lowhouse.boxes(p):
                self.assertTrue(s0 < s1 and u0 < u1 and z0 < z1, (p["name"], kind))
                self.assertIn(kind if kind != "rim" else "roof", p["colours"], p["name"])

    def test_the_base_the_wall_and_the_roof_stand_on_each_other(self):
        z = {kind: (z0, z1) for kind, *_, z0, z1 in self.boxes if kind in ("base", "wall")}
        self.assertEqual(z["base"][1], z["wall"][0])
        self.assertLess(z["base"][0], PLAN["foot"])
        tops = [b[6] for b in self.boxes if b[0] == "rim"]
        self.assertEqual({PLAN["top"]}, set(tops))

    def test_the_screen_and_the_units_stand_on_the_roof_and_inside_its_edge(self):
        over = [b for b in self.boxes if b[0] in ("screen", "unit")]
        self.assertGreater(len(over), 5)
        for _, s0, s1, u0, u1, z0, z1 in over:
            self.assertTrue(-self.a < s0 and s1 < self.a and -self.d < u0 and u1 < self.d)
            self.assertLessEqual(z0, PLAN["top"] - PLAN["rim"])
            self.assertGreater(z1, PLAN["top"])

    def test_the_arches_fill_the_south_wall_evenly(self):
        spans = lowhouse.spans(PLAN["arches"])
        self.assertEqual(len(spans), 7)
        self.assertAlmostEqual(spans[0][0], -spans[-1][1])
        for (_, right), (left, _) in zip(spans, spans[1:], strict=False):
            self.assertGreater(left - right, 0.3)
        self.assertLess(spans[-1][1], self.a)

    def test_an_arch_is_a_closed_band_that_ends_at_its_crown(self):
        verts, faces = lowhouse.band(PLAN, -1.2, 1.2)
        self.assertAlmostEqual(max(v[2] for v in verts), PLAN["arches"]["crown"])
        self.assertAlmostEqual(min(v[2] for v in verts), PLAN["base"])
        edges = Counter((f[i], f[(i + 1) % len(f)]) for f in faces for i in range(len(f)))
        self.assertTrue(all(n == 1 and edges[(b, a)] == 1 for (a, b), n in edges.items()))

    def test_a_door_stands_under_every_awning(self):
        c, k = math.cos(math.radians(PLAN["angle"])), math.sin(math.radians(PLAN["angle"]))
        x0, y0 = PLAN["at"]
        awnings = [p for p in PLANS if p["name"].startswith("field house awning")]
        self.assertEqual(len(awnings), len(PLAN["doors"]))
        for p in awnings:
            line = [
                ((x - x0) * c + (y - y0) * k, (y - y0) * c - (x - x0) * k) for x, y in p["wall"]
            ]
            side = p["name"].rsplit(" ", 1)[1]
            door = next(d for d in PLAN["doors"] if d["side"] == side)
            along = 0 if side in ("north", "south") else 1
            lo, hi = sorted(q[along] for q in line)
            self.assertLess(lo, door["at"] - door["width"] / 2)
            self.assertGreater(hi, door["at"] + door["width"] / 2)
            wall = self.d if along == 0 else self.a
            for q in line:
                self.assertAlmostEqual(abs(q[1 - along]), wall, delta=0.08)


if __name__ == "__main__":
    unittest.main()
