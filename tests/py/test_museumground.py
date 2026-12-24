"""The ground round the Yogi Berra Museum (scripted/museumground): step-free from the kerb to the
doors, the terrace on the field side one storey lower, and no more of the stadium than it needs."""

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

HERE = SCRIPTED / "museumground"
ORIGIN, ALONG = (205.5, 910.0), (0.572146, 0.820152)
# a step before each door (along the front, up toward the field), the surface, the model's sill
DOORS = {
    "south door": ((0.0, 1.27), "ym walk along the glass", 119.78),
    "double door to the field": ((14.0, 15.9), "ym terrace", 115.57),
    "red door to the field": ((44.7, 10.1), "ym terrace along the slanting wall", 115.60),
    "porch, north end": ((53.2, -1.6), "ym walk along the clubhouse", 119.70),
}


def world(s, u):
    dx, dy = ALONG
    return ORIGIN[0] + s * dx - u * dy, ORIGIN[1] + s * dy + u * dx


class MuseumGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.ring = geom.expand(cls.area["footprint"], True)
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def level(self, field, x, y):
        points = self.lay["fields"][field] if isinstance(field, str) else field
        return float(np.ravel(court_steps.Field(points)(x, y))[0])

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": "lawn"}

    def test_tiles_of_its_own_and_only_the_stadiums_ground_claimed(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["stadium"])

    def test_the_outline_keeps_off_the_seats_and_the_road(self):
        """The stadium is another plan's: half a metre of road, 23 m to the field."""
        dx, dy = ALONG
        for p in self.ring:
            x, y = p[0] - ORIGIN[0], p[1] - ORIGIN[1]
            self.assertLess(-x * dy + y * dx, 23.0)
        kerb = [q for c in self.lay["curbs"] for q in geom.expand(c["path"], False)]
        road = next(ring for s, ring in self.rings if s["name"] == "ym edge of the road")
        for x, y in ((p[0], p[1]) for p in self.ring):
            if geom.inside(road, x, y):
                self.assertLess(min(math.dist((x, y), q[:2]) for q in kerb), 1.6)

    def test_the_ground_at_every_door_is_level_with_its_sill(self):
        for door, (at, name, sill) in DOORS.items():
            with self.subTest(door):
                x, y = world(*at)
                top = self.on_top(x, y)
                self.assertEqual(top["name"], name)
                self.assertAlmostEqual(self.level(top["field"], x, y), sill, delta=0.04)

    def test_the_walk_along_the_glass_can_be_rolled(self):
        way = [world(s, -1.0) for s in range(-2, 27, 2)]
        z = [self.level("walk", *p) for p in way]
        for a, b, za, zb in zip(way, way[1:], z, z[1:], strict=False):
            self.assertLess(abs(zb - za) / math.dist(a, b), 1 / 20)

    def test_the_terrace_lies_a_storey_under_the_walk(self):
        self.assertAlmostEqual(self.level("terrace", *world(15, 21.5)), 115.56, delta=0.05)
        self.assertAlmostEqual(self.level("walk", *world(15, -1.0)), 119.73, delta=0.05)

    def test_trees_stand_in_their_pits(self):
        trees = [p for p in self.lay["points"] if p["kind"] == "tree"]
        street = [p for p in trees if "street" in p["name"]]
        self.assertEqual((len(street), len(trees)), (4, 7))
        for p in street:
            self.assertTrue(self.on_top(*p["at"])["name"].startswith("ym tree pit"), p["name"])
        for p in trees:
            if p not in street:
                self.assertEqual(self.on_top(*p["at"])["kind"], "lawn", p["name"])

    def test_the_catcher_leaves_the_walk_free(self):
        """A plate of 0.76 m in radius, with 1.2 m to the glass's side or the trees' to roll by."""
        figure = next(b for b in self.lay["buildings"] if b["style"] == "kneeling_catcher")
        x, y = figure["at"][0] - ORIGIN[0], figure["at"][1] - ORIGIN[1]
        u = -x * ALONG[1] + y * ALONG[0]
        self.assertGreater(-u - 0.76, 1.1)
        self.assertFalse(self.on_top(*figure["at"]).get("opening"))


if __name__ == "__main__":
    unittest.main()
