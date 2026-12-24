"""The low houses with a flat roof behind a rim (blender/scripted/quads/lowhouse.py)."""

import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted")]

from quads import lowhouse  # noqa: E402

PLANS = json.loads((ROOT / "blender/scripted/quads/structures.json").read_text())["buildings"]
# a house with every part the plan format knows, and a porch without arches and units; no plan draws
# one now (the field house and the School of Business have models of their own), the style stays
PLAN = {
    "name": "house",
    "colours": dict.fromkeys(
        ("wall", "base", "edge", "roof", "door", "screen", "unit", "lamp"), "#cccccc"
    ),
    "at": [-275.4, 164.6],
    "angle": -10.9,
    "length": 20.9,
    "depth": 11.15,
    "foot": 133.45,
    "base": 134.45,
    "top": 137.82,
    "rim": 0.12,
    "arches": {
        "count": 7,
        "first": -9.75,
        "pitch": 2.85,
        "width": 2.4,
        "spring": 136.0,
        "crown": 136.55,
    },
    "lamps": {"at": [-9.98, -4.28, 4.28, 9.98], "level": 136.25},
    "screen": [-2.75, 4.6, -0.28, 3.72, 139.13],
    "units": [[-1.5, 0.85, 0.7, 2.15, 139.32], [1.6, 3.3, 0.55, 2.55, 139.05]],
    "doors": [
        {"side": "east", "at": 1.42, "width": 1.6, "head": 135.75},
        {"side": "north", "at": -3.46, "width": 1.0, "head": 135.7},
    ],
}
PORCH = {
    "name": "porch",
    "at": [-257.35, 186.03],
    "angle": -3.45,
    "length": 4.0,
    "depth": 1.7,
    "foot": 134.05,
    "base": 134.35,
    "top": 139.55,
    "rim": 0.55,
    "colours": dict.fromkeys(("wall", "base", "edge", "roof", "door"), "#cccccc"),
    "doors": [
        {"side": "south", "at": 0.2, "width": 1.5, "head": 137.0},
        {"side": "south", "at": -1.15, "width": 1.0, "sill": 135.1, "head": 137.0},
    ],
}


class LowHouse(unittest.TestCase):
    def setUp(self):
        self.boxes = lowhouse.boxes(PLAN)
        self.a, self.d = PLAN["length"] / 2, PLAN["depth"] / 2

    def test_every_box_of_every_house_has_a_body(self):
        for p in (PLAN, PORCH):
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

    def test_a_door_stands_in_the_wall_of_its_side(self):
        doors = [b for b in self.boxes if b[0] == "door"]
        self.assertEqual(len(doors), 2)
        (_, s0, s1, *_), (_, _, _, u0, u1, *_) = doors
        self.assertTrue(s0 < self.a < s1)
        self.assertTrue(u0 < self.d < u1)

    def test_the_field_house_of_the_red_bulls_is_drawn_once(self):
        """Its measured model is the area redbulls: nothing of it is left in this plan."""
        self.assertEqual([p["name"] for p in PLANS if "field house" in p["name"]], [])


if __name__ == "__main__":
    unittest.main()
