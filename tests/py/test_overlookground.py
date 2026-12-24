"""The ground round the Overlook Corporate Center (scripted/overlookground): the way to the porch,
the wall over the service yard, and no tree inside the building."""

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

HERE = SCRIPTED / "overlookground"
TURN = math.radians(-7.5)


def world(s, u):
    """The frame of the building: s runs east along the south side, u north."""
    c, n = math.cos(TURN), math.sin(TURN)
    return 84.880 + s * c - u * n, 1245.548 + s * n + u * c


def local(x, y):
    """The other way: a place of the model in the building's frame."""
    c, n, x, y = math.cos(TURN), math.sin(TURN), x - 84.880, y - 1245.548
    return x * c + y * n, y * c - x * n


class OverlookGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def level(self, name, s, u):
        """The height a surface has at a place of the building's frame."""
        x, y = world(s, u)
        found, ring = next(t for t in self.rings if t[0]["name"] == name)
        self.assertTrue(geom.inside(ring, x, y), f"{name} at {s}, {u}")
        return float(np.ravel(court_steps.Field(found["field"])(x, y))[0])

    def test_tiles_of_its_own_and_only_the_overlook_claimed(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["overlook"])

    def test_the_steps_climb_from_the_way_to_the_terrace(self):
        (flight,) = [b for b in self.lay["buildings"] if b.get("style") == "court_steps"]
        top, foot = flight["upper"], flight["lower"]
        fields = [v if not isinstance(v, str) else self.lay["fields"][v] for v in (top, foot)]
        x, y = (sum(p[i] for p in flight["line"]) / 2 for i in (0, 1))
        upper, lower = (float(np.ravel(court_steps.Field(f)(x, y))[0]) for f in fields)
        self.assertAlmostEqual(upper, 118.2, delta=0.06)
        self.assertAlmostEqual((upper - lower) / flight["risers"], 0.155, delta=0.02)
        ends = [local(*p) for p in flight["line"]]
        middle = [sum(q) / 2 for q in zip(*ends, strict=True)]
        self.assertLess(math.dist(middle, (86.3, -19.35)), 0.2)  # where the scan climbs

    def test_the_steps_stand_in_the_gap_of_the_terrace(self):
        (flight,) = [b for b in self.lay["buildings"] if b.get("style") == "court_steps"]
        porch = json.loads((SCRIPTED / "overlookcenter/porch.json").read_text())["buildings"][0]
        terrace = [tuple(p) for p in porch["terrace"]["ring"]]
        ring = [local(*p) for p in court_steps.outline(flight)]
        s0, u0 = (sum(p[i] for p in ring) / len(ring) for i in (0, 1))
        for s, u in ring:
            with self.subTest(at=(round(s, 2), round(u, 2))):
                at = s0 + (s - s0) * 0.95, u0 + (u - u0) * 0.95
                self.assertFalse(geom.inside(terrace, *at))
                self.assertLess(geom.line_distance([*terrace, terrace[0]], s, u), 1.9)

    def test_a_marked_way_joins_the_place_and_the_blue_bays(self):
        """Two blue lines over the drive, then along it, as from above in 2025."""
        plan = json.loads((HERE / "lot.json").read_text())
        marks = {m["name"]: m for m in plan["markings"]}
        way = {n: m for n, m in marks.items() if n.startswith("ov marked way")}
        self.assertEqual(len(way), 4)
        outer = [local(*p) for p in marks["ov marked way to the bays, outer"]["path"]]
        inner = [local(*p) for p in marks["ov marked way to the bays, inner"]["path"]]
        for s, u in inner[1:-1]:
            gap = geom.line_distance(outer, s, u)
            self.assertTrue(1.0 < gap < 2.2, (s, u, gap))
        self.assertEqual(len([n for n in marks if n.startswith("ov wheelchair bay")]), 2)

    def test_the_kerb_beside_the_drive_lies_where_the_scan_has_it(self):
        ring = next(r for s, r in self.rings if s["name"] == "ov island of the lot")
        for s in (-8.0, -2.0, 4.0):
            u = -0.985 * s - 15.15
            self.assertTrue(geom.inside(ring, *world(s - 0.2, u - 0.2)), s)
            self.assertFalse(geom.inside(ring, *world(s + 0.2, u + 0.2)), s)

    def test_every_tree_stands_on_soft_ground_and_outside_the_building(self):
        trees = [p for p in self.lay["points"] if p["kind"] == "tree"]
        self.assertGreater(len(trees), 20)
        for p in trees:
            on = [s for s, ring in self.rings if geom.inside(ring, *p["at"][:2])]
            top = max(on, key=lambda s: s["layer"])["kind"] if on else "lawn"
            with self.subTest(p["name"]):
                self.assertIn(top, ("lawn", "mulch", "river_stone", "gravel"))

    def test_the_old_trees_go(self):
        """One of them stood inside the building, on the terrace of the porch."""
        (volume,) = [v for v in self.area["supersede"]["volumes"] if "Tree_" in str(v.get("keep"))]
        ring = [tuple(p) for p in volume["ring"]]
        self.assertTrue(geom.inside(ring, *world(100.0, -14.0)))


if __name__ == "__main__":
    unittest.main()
