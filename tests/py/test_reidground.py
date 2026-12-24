"""The ground round Irvin D. Reid Hall (blender/scripted/reidground)."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402

ORIGIN, TURN = (73.43, 304.15), math.radians(-23.35)  # the hall's frame: s east, u north


def at(s, u):
    c, d = math.cos(TURN), math.sin(TURN)
    return ORIGIN[0] + s * c - u * d, ORIGIN[1] + s * d + u * c


class ReidGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "reidground")
        cls.quads = layout.load(SCRIPTED / "quads")

    def on(self, s, u, lay=None):
        """The surface that shows at a place in the hall's frame."""
        x, y = at(s, u)
        hit = [q for q in (lay or self.lay)["surfaces"] if geom.inside(q["ring"], x, y)]
        return max(hit, key=lambda q: q["layer"])["kind"] if hit else "lawn"

    def test_the_ground_reaches_the_walls(self):
        """10 cm outside the walls that people walk along there is ground of this area or quads."""
        walls = [((-10.28, 16.5), (-10.28, 22), (-1, 0)), ((-10, 16.3), (-4.6, 16.3), (0, -1)),
                 ((-4.3, 4.05), (6.8, 4.05), (0, -1)), ((13, 4.05), (53.4, 4.05), (0, -1)),
                 ((53.55, 4.2), (53.55, 14), (1, 0)),
                 ((53.72, 23), (53.72, 26.8), (1, 0))]  # fmt: skip
        rings = self.lay["footprint"], self.quads["footprint"]
        for a, b, (ds, du) in walls:
            for i in range(31):
                s, u = (a[k] + (b[k] - a[k]) * i / 30 for k in (0, 1))
                x, y = at(s + 0.1 * ds, u + 0.1 * du)
                near = any(geom.line_distance(r, x, y, True) < 0.12 for r in rings)
                inside = any(geom.inside(r, x, y) for r in rings)
                self.assertTrue(inside or near, f"s {s:.2f} u {u:.2f}")

    def test_concrete_from_the_broad_walk_to_the_west_entrance(self):
        """NJ 2020 ortho: paved all the way, and wide enough for two wheelchairs."""
        for s, u in ((-29, 14), (-17, 12), (-12, 12), (-8, 12), (-5, 12), (-5, 10), (-15, 9.5)):
            self.assertEqual(self.on(s, u), "concrete", (s, u))
        self.assertTrue(any("west entrance" in q["name"] for q in self.lay["lifts"]))

    def test_the_yard_between_the_halls_is_paved_in_both_areas(self):
        for s in (14, 19, 28, 36, 39.5):
            self.assertEqual(self.on(s, -0.3), "concrete", s)
            self.assertEqual(self.on(s, -8.0, self.quads), "concrete", s)

    def test_the_corner_floor_lies_half_a_metre_down(self):
        """LiDAR 2017: 137.35 m over the steps, 136.8 m on the floor."""
        flight = next(b for b in self.lay["buildings"] if b["style"] == "court_steps")
        self.assertAlmostEqual(flight["risers"] * flight["rise"], 137.35 - 136.8, delta=0.03)
        floor = [z for *_, z in self.lay["fields"]["corner floor"]]
        self.assertTrue(all(136.65 < z < 136.85 for z in floor))

    def test_no_kerb_stands_across_the_walk_and_the_lane(self):
        """Drone photo July 2017: Stone Street's kerb is flush at the walk and the lane."""
        street = layout.load(SCRIPTED / "stonebohn")
        for u in (11.0, 12.0, 14.0, 16.0, 18.0):
            x, y = at(60.8, u)
            for c in street["curbs"]:
                if "Stone Street" in c["name"]:
                    self.assertGreater(geom.line_distance(c["path"], x, y, False), 0.3, (u, c))

    def test_the_seam_with_the_quads_has_one_height(self):
        """The old model's walk stood 0.33 m over the scan here: neither area keeps it."""
        for area in ("quads", "reidground"):
            edge = json.loads((SCRIPTED / area / "edge_heights.json").read_text())["samples"]
            near = [z for x, y, z in edge if 66 < x < 71 and 303.5 < y < 306.5]
            self.assertTrue(near, area)
            self.assertLess(max(near), 137.95, area)

    def test_quad_road_with_its_kerbs_and_the_walk_beyond(self):
        """LiDAR 2023: asphalt 7.1 to 7.5 m wide, kerbs on both sides; 2020 ortho: the walk."""
        for s in (-20, -10, 0, 20, 40):
            wide = sum(self.on(s, 34 + i / 10) == "asphalt" for i in range(121))
            self.assertAlmostEqual(wide / 10, 7.3, delta=0.25, msg=f"s {s}")
        for u in (36.5, 44.0):
            x, y = at(10, u)
            kerbs = [c for c in self.lay["curbs"] if "Quad Road" in c["name"]]
            near = min(geom.line_distance(c["path"], x, y, False) for c in kerbs)
            self.assertLess(near, 0.35, u)
        self.assertEqual(self.on(10, 45.3), "concrete")

    def test_the_broad_walk_is_as_wide_as_the_ortho_shows(self):
        """NJ 2020 ortho and LiDAR intensity: 5.9 m."""
        ring = next(q for q in self.lay["surfaces"] if q["name"] == "rg broad walk")["ring"]
        wide = sum(geom.inside(ring, *at(-36 + i / 20, 20)) for i in range(280)) / 20
        self.assertAlmostEqual(wide, 5.9, delta=0.15)

    def test_the_garden_stands_beside_the_road(self):
        """Nineteen beds inside the fence's ground, none on the road or a walk."""
        beds = [q for q in self.lay["fences"] if "raised bed" in q["name"]]
        self.assertEqual(len(beds), 19)
        ground = next(q for q in self.lay["surfaces"] if "community garden" in q["name"])["ring"]
        for bed in beds:
            for x, y in (c[:2] for c in bed["path"]):
                self.assertTrue(geom.inside(ground, x, y), bed["name"])

    def test_plants_and_furniture_stand_off_the_paving(self):
        """No plant, rock or lamp on the road or on the walk beside it."""
        paved = [q["ring"] for q in self.lay["surfaces"]
                 if "Quad Road" in q["name"] or q["name"] == "rg broad walk"]  # fmt: skip
        plaza = next(q["ring"] for q in self.lay["surfaces"] if "small plaza" in q["name"])
        for q in self.lay["points"]:
            if "manhole" in q["name"] or geom.inside(plaza, *q["at"][:2]):
                continue
            self.assertFalse(any(geom.inside(r, *q["at"][:2]) for r in paved), q["name"])


if __name__ == "__main__":
    unittest.main()
