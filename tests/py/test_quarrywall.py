"""The rock wall behind Lot 60 (blender/scripted/quarrywall): its foot and top as the laser scan of
2017 has them, the lot level up to its foot, no cone of lawn, and rock without gaps."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
from quarrywall import face  # noqa: E402

AREA = SCRIPTED / "quarrywall"


def load(name):
    return json.loads((AREA / f"{name}.json").read_text(encoding="utf-8"))


class Quarrywall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = load("rock")
        cls.wall = next(b for b in cls.plan["buildings"] if b["style"] == "rock_face")

    def near(self, field, x, y):
        return min(self.plan["fields"][field], key=lambda p: math.dist(p[:2], (x, y)))[2]

    def test_the_wall_is_as_high_as_measured(self):
        # foot and top in the scan, x y foot top, to 1 m
        for x, y, foot, top in (
            (-298.5, 1481.8, 99.1, 116.6),
            (-290.4, 1507.6, 100.1, 117.1),
            (-275.0, 1529.3, 99.8, 116.3),
            (-255.2, 1543.3, 98.3, 115.5),
        ):
            k = min(
                range(len(self.wall["foot"])),
                key=lambda i: math.dist(self.wall["foot"][i][:2], (x, y)),
            )
            self.assertAlmostEqual(self.wall["foot"][k][2], foot, delta=1.0)
            self.assertAlmostEqual(self.wall["top"][k][2], top, delta=1.0)

    def test_no_cone_of_lawn_stands_before_the_rock(self):
        # the lot's side is level with the lot up to the rock at (-257, 1547) and beside it
        for x, y in ((-252, 1546), (-250, 1550), (-268, 1528), (-288, 1505)):
            self.assertLess(self.near("low", x, y), 101)
        for x, y in ((-262, 1547), (-284, 1530), (-300, 1500)):
            self.assertGreater(self.near("high", x, y), 113)

    def test_the_rock_has_no_gap_and_looks_at_the_lot(self):
        corners, faces = face.surface(self.wall)
        edges = {}
        for f in faces:
            for a, b in zip(f, f[1:] + f[:1], strict=True):
                edges[(a, b)] = edges.get((a, b), 0) + 1
        self.assertTrue(all(n == 1 for n in edges.values()))  # each edge once each way round
        rim = [e for e in edges if e[::-1] not in edges]
        columns = 2 * len(self.wall["foot"]) + 1
        self.assertEqual(len(rim), 2 * (columns - 1) + 2 * (face.ROWS - 1))
        area = [0.0, 0.0]
        for f in faces:
            a, b, c = (corners[i] for i in f)
            u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
            area[0] += u[1] * v[2] - u[2] * v[1]
            area[1] += u[2] * v[0] - u[0] * v[2]
        self.assertGreater(area[0], 0)  # east, where the lot is
        self.assertLess(area[1], 0)  # and south
        self.assertLess(len(faces), 800)

    def test_the_rock_is_the_same_every_time(self):
        self.assertEqual(face.surface(self.wall), face.surface(self.wall))

    def test_the_ground_beside_the_wall_leaves_its_strip_free(self):
        rock = [p[:2] for p in self.wall["foot"]] + [p[:2] for p in reversed(self.wall["top"])]
        for name in ("low", "high"):
            for x, y, _ in self.plan["fields"][name]:
                on_the_line = geom.line_distance(rock, x, y, closed=True) < 0.02
                self.assertTrue(on_the_line or not geom.inside(rock, x, y), (name, x, y))

    def test_the_ground_meets_the_rock(self):
        # else a slot stands open under the rock's foot, as it did at its west end
        for x, y, z in self.wall["foot"]:
            self.assertAlmostEqual(self.near("low", x, y), z, delta=0.9)
        for x, y, z in self.wall["top"]:
            self.assertAlmostEqual(self.near("high", x, y), z, delta=0.9)

    def test_the_rock_reaches_under_the_ground_all_round(self):
        # behind the top, so that nobody looks through between rock and grass, and at the foot
        corners, _ = face.surface(self.wall)
        for k in range(0, len(corners), face.ROWS):
            column = corners[k : k + face.ROWS]
            self.assertLess(column[-1][2], column[-2][2] - 0.3)
        lows = [c[2] for c in corners[face.ROWS :: 2 * face.ROWS]]
        for z, p in zip(lows, self.wall["foot"], strict=True):
            self.assertAlmostEqual(z, p[2] - face.UNDER, delta=0.01)

    def test_the_trees_stand_beside_the_rock(self):
        plan = json.loads((AREA / "planting.json").read_text(encoding="utf-8"))
        rock = [p[:2] for p in self.wall["foot"]] + [p[:2] for p in reversed(self.wall["top"])]
        for t in plan["points"]:
            self.assertFalse(geom.inside(rock, *t["at"]), t["name"])
            self.assertLess(t["height"], 26, t["name"])

    def test_what_is_not_measured_says_so(self):
        for b in self.plan["buildings"]:
            self.assertIn("unverified", b)
