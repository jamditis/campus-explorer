"""The Kasser Theater's hall with its tiled gable roof, checked on the finished faces against the
2023 laser scan and the drone photographs."""

import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from kassertheater import hall  # noqa: E402
from solids import bounds, faces_of, height, islands, loose, middle, volume  # noqa: E402
from test_kassertheater_house import PLAN  # noqa: E402

HALL = PLAN["hall"]


class Hall(unittest.TestCase):
    def setUp(self):
        self.parts = {
            "walls": hall.walls(HALL),
            "roof": hall.roof(HALL),
            "eaves": hall.eaves(HALL),
        }

    def test_every_solid_is_closed_and_looks_out(self):
        for name, parts in self.parts.items():
            for rings in islands(faces_of(parts)):
                with self.subTest(name, at=bounds(rings)):
                    self.assertEqual(loose(rings), [])
                    self.assertGreater(volume(rings, middle(rings)), 0)

    def test_the_roof_lies_on_the_scanned_planes(self):
        roof = [f for f in faces_of(self.parts["roof"]) if len(f) > 3]
        for s, u, z in ((30, 16, 143.85), (40, 24, 145.83), (30, 36, 145.36), (45, 43, 143.64)):
            self.assertAlmostEqual(height(roof, s, u), z, delta=0.03)
        top = bounds(faces_of(self.parts["roof"]))[2][1]
        self.assertAlmostEqual(top, 147.15, delta=0.04)

    def test_the_eaves_stand_where_the_photographs_show_them(self):
        (s0, s1), (u0, u1), _ = bounds(faces_of(self.parts["roof"], "tile"))
        self.assertAlmostEqual(u0, 12.09, delta=0.03)
        self.assertAlmostEqual(u1, 45.55, delta=0.03)
        self.assertAlmostEqual(s0, 24.3, delta=0.06)
        self.assertAlmostEqual(s1, 54.23, delta=0.06)
        south = [r for r in faces_of(self.parts["eaves"], "gutter") if r[0][1] < 20]
        self.assertAlmostEqual(max(p[0] for r in south for p in r), 46.6, delta=0.05)

    def test_the_north_eave_hangs_as_the_ground_photographs_show_it(self):
        _, (_, u1), (_, z1) = bounds(faces_of(self.parts["eaves"], "gutter"))
        self.assertAlmostEqual(u1, 45.7, delta=0.02)  # the gutter's lip
        self.assertAlmostEqual(z1, 142.97, delta=0.03)
        tiles = [p for r in faces_of(self.parts["roof"], "tile") for p in r]
        crown = max(z for s, u, z in tiles if s > 54.03 and abs(u - 45.54) < 0.05)
        self.assertAlmostEqual(crown, 143.10, delta=0.03)
        soffit = [
            bounds([r]) for r in faces_of(self.parts["roof"], "maroon") if bounds([r])[1][1] > 45
        ]
        flat = [z for *_, z in soffit if z[0] == z[1]]
        self.assertAlmostEqual(flat[0][0], 142.61, delta=0.02)

    def test_the_brackets_of_the_two_eaves_stand_half_a_bay_apart(self):
        arms = [bounds(r) for r in islands(faces_of(self.parts["eaves"], "maroon"))]
        arms = [b for b in arms if b[0][1] - b[0][0] < 0.12]
        north = sorted((sum(b[0]) / 2, b[1][1]) for b in arms if b[1][0] > 44 and b[1][1] < 45.3)
        south = sorted(sum(b[0]) / 2 for b in arms if b[1][1] < 14.2)
        self.assertEqual((len(north), len(south)), (7, 4))
        for s, u in ((53.90, 44.98), (49.26, 45.01)):  # the two seen past the front wall
            near = min(north, key=lambda n: abs(n[0] - s))
            self.assertAlmostEqual(near[0], s, delta=0.06)
            self.assertAlmostEqual(near[1], u, delta=0.05)
        bay = south[1] - south[0]
        self.assertAlmostEqual((north[1][0] - south[0]) / bay, 0.5, delta=0.03)

    def test_the_metal_valley_lies_between_the_tiles_and_the_tower(self):
        (valley,) = faces_of(self.parts["roof"], "zinc")
        (s0, s1), (u0, u1), (z0, z1) = bounds([valley])
        self.assertAlmostEqual(u1, 20.42)
        self.assertTrue(144.3 < z0 < z1 < 145.0)
        self.assertTrue(47 < s0 < s1 < 54.3)


if __name__ == "__main__":
    unittest.main()
