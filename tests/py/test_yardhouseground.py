"""The upper yard round the Great Notch Yard House (scripted/yardhouseground): level with the door,
and a whole retaining wall that holds it up over the lots on Clove Road."""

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
from yardhouseground import model  # noqa: E402

HERE = SCRIPTED / "yardhouseground"
TURN = math.radians(-43.85)


def world(s, u):
    """The frame of the Center for Clinical Services: u runs from its front to the tracks."""
    c, n = math.cos(TURN), math.sin(TURN)
    return -144.58 + s * c - u * n, 1446.60 + s * n + u * c


def middle(ring):
    return [sum(p[i] for p in ring) / len(ring) for i in (0, 1)]


class YardHouseGround(unittest.TestCase):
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

    def test_tiles_of_its_own_and_only_the_lots_claimed(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["lot60"])

    def test_the_ground_before_the_door_is_level_with_its_sill(self):
        self.assertAlmostEqual(self.level("yg walk along the house", 8.0, 82.3), 102.12, delta=0.06)

    def test_the_wall_holds_up_the_yard_all_along(self):
        """Every piece reaches from under the lots to over the yard, and no piece stands alone."""
        walls = [f for f in self.lay["fences"] if f["name"].startswith("yg wall")]
        self.assertEqual(len(walls), 13)
        up, low = (court_steps.Field(self.lay["fields"][k]) for k in ("up", "low"))
        for f in walls:
            tops = np.ravel(f["top"])
            for (x, y), top in ((f["path"][0][:2], tops[0]), (f["path"][-1][:2], tops[-1])):
                with self.subTest(f["name"]):
                    self.assertGreater(top, float(np.ravel(up(x, y))[0]))
                    self.assertLess(f["foot"], float(np.ravel(low(x, y))[0]))
        ends = [(tuple(f["path"][0][:2]), tuple(f["path"][-1][:2])) for f in walls]
        for i, pair in enumerate(ends):
            others = [p for j, e in enumerate(ends) if j != i for p in e]
            touching = sum(min(math.dist(p, q) for q in others) < 0.6 for p in pair)
            self.assertGreaterEqual(touching, 1, walls[i]["name"])

    def test_the_joints_lie_on_the_face_of_the_wall(self):
        """Upright, a panel's width of 3.05 m apart, between the lots and the band on top."""
        (plan,) = [b for b in self.lay["buildings"] if b["style"] == "panel_joints"]
        walls = [f for f in self.lay["fences"] if f["name"].startswith("yg wall")]
        self.assertGreater(len(plan["at"]), 70)
        for x, y, _, low, high in plan["at"]:
            gap = min(geom.line_distance(f["path"], x, y) for f in walls)
            with self.subTest(at=(x, y)):
                self.assertAlmostEqual(gap, 0.3, delta=0.09)
                self.assertGreater(high - low, 0.3)
                self.assertLessEqual(high, 103.45)
        self.assertEqual(len(model.joints(plan)), len(plan["at"]) + len(plan["courses"]))

    def test_the_fence_stands_on_the_yard_behind_the_wall(self):
        (fence,) = [f for f in self.lay["fences"] if f["kind"].startswith("chain_link")]
        yard = next(r for s, r in self.rings if s["name"] == "yg gravel behind the wall")
        for p in fence["path"]:
            self.assertTrue(geom.inside(yard, *p[:2]), p)

    def test_the_arched_shed(self):
        """Eleven metres wide and five and a half high in the scan, and its old block goes."""
        (plan,) = [b for b in self.lay["buildings"] if b["style"] == "arched_shed"]
        faces = [p for part in model.shed(plan).values() for f in part for p in f]
        self.assertAlmostEqual(plan["at"][2] + max(p[2] for p in faces), 104.25, delta=0.1)
        self.assertAlmostEqual(max(p[1] for p in faces) - min(p[1] for p in faces), 11.8, delta=0.1)
        self.assertGreaterEqual(min(p[2] for p in faces), 0.0)
        (volume,) = self.area["supersede"]["volumes"]
        self.assertTrue(volume["scripted"])
        old = json.loads((SCRIPTED / "lot60/l60_north.json").read_text())["buildings"]
        going = [b["name"] for b in old if geom.inside(volume["ring"], *middle(b["ring"]))]
        self.assertEqual(going, ["L6N_white_shed"])


if __name__ == "__main__":
    unittest.main()
