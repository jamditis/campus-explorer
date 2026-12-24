"""The shared shapes of timber houses: lapped boards, sashes and casings, gable roofs and posts."""

import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import clapboards, gables, timbersash  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import bounds, height, islands, loose, middle, volume  # noqa: E402

WALL = Line((0.0, 0.0), 0)
BEAT = {"from": 0.0, "high": 0.125, "out": 0.02}
CROWN = [(-0.02, -0.2), (0.1, -0.2), (0.2, 0.0), (-0.02, 0.0)]


class Closed(unittest.TestCase):
    def solid(self, faces):
        self.assertEqual(loose(faces)[:3], [])
        for piece in islands(faces):
            self.assertGreater(volume(piece, middle(piece)), 0)


class Boards(Closed):
    def test_a_wall_with_a_window(self):
        ring = [(0, 0), (4, 0), (4, 3), (0, 3)]
        faces = clapboards.courses(WALL, ring, [(1.5, 2.5, 1.0, 2.0)], BEAT)
        self.solid(faces)
        s, u, z = bounds(faces)
        self.assertEqual((s, z), ((0, 4), (0, 3)))
        self.assertAlmostEqual(u[0], -0.02)
        inside = [f for f in faces if 1.5 < middle([f])[0] < 2.5 and 1.0 < middle([f])[2] < 2.0]
        self.assertEqual(inside, [])

    def test_a_gable_ends_on_its_slopes(self):
        faces = clapboards.courses(WALL, [(0, 0), (4, 0), (2, 2)], [], BEAT)
        self.solid(faces)
        for ring in faces:
            for s, _, z in ring:
                self.assertLessEqual(z, min(s, 4 - s) + 1e-6)


class Gables(Closed):
    def test_a_sheet_over_two_planes(self):
        left = [(0, 0, 0), (2, 0, 1), (2, 3, 1), (0, 3, 0)]
        right = [(2, 0, 1), (4, 0, 0), (4, 3, 0), (2, 3, 1)]
        faces = gables.sheet([left, right], 0.1)
        self.solid(faces)
        self.assertAlmostEqual(volume(faces), 4 * 3 * 0.1)
        self.assertAlmostEqual(height(faces, 1, 1.5), 0.5)

    def test_the_climbing_cornice_stands_on_the_level_one(self):
        faces = gables.rake(WALL, (3, 4), 0.5, 3.0, CROWN)
        self.solid(faces)
        s, u, z = bounds(faces)
        self.assertAlmostEqual(z[0], 3.0)
        self.assertAlmostEqual(z[1], 4.0)
        self.assertAlmostEqual(s[0], 1.0)
        self.assertAlmostEqual(u[0], -0.2)

    def test_unequal_slopes_meet_over_the_apex(self):
        faces = gables.rake(WALL, (3, 4), (0.5, 1.0), 3.0, CROWN)
        self.solid(faces)
        self.assertAlmostEqual(bounds(faces)[0][0], 1.0)
        self.assertAlmostEqual(bounds(faces)[0][1], 4.0)

    def test_a_low_gable_is_cut_upright(self):
        faces = gables.pitched(WALL, (3, 4), 0.2, 1.5, CROWN)
        self.solid(faces)
        self.assertEqual(bounds(faces)[0], (1.5, 4.5))

    def test_a_square_post_with_its_edges_off(self):
        faces = gables.squared((1, 2), [(0.1, 0), (0.1, 2), (0.2, 2.1)], 0.02)
        self.solid(faces)
        self.assertAlmostEqual(bounds(faces)[2][1], 2.1)
        self.assertAlmostEqual(bounds(faces)[0][1], 1.2)


class Joinery(Closed):
    def test_a_sash_leaves_its_lights_open(self):
        faces = timbersash.sash(WALL, (0, 1), (0, 1), (0.0, 0.03), (3, 2), 0.05, 0.02)
        self.solid(faces)
        self.assertIsNone(height([[(x, z, y) for x, y, z in f] for f in faces], 0.2, 0.25))
        self.assertIsNotNone(height([[(x, z, y) for x, y, z in f] for f in faces], 0.2, 0.5))

    def test_the_casing_reaches_over_the_edge_of_the_opening(self):
        faces = timbersash.casing(WALL, (1, 2), (0, 2), 0.1, 0.03)
        self.solid(faces)
        self.assertEqual(tuple(round(v, 3) for v in bounds(faces)[0]), (0.9, 2.1))
        left = [f for f in faces if bounds([f])[0][1] < 1.1]
        self.assertAlmostEqual(bounds(left)[0][1], 1.015)

    def test_a_ledge_returns_to_the_wall(self):
        faces = timbersash.ledge(
            WALL, (0, 1), 1.0, [(-0.02, 0), (0.05, 0), (0.05, 0.1), (-0.02, 0.1)]
        )
        self.solid(faces)
        self.assertAlmostEqual(bounds(faces)[0][0], -0.05)
        self.assertAlmostEqual(bounds(faces)[1][0], -0.05)


if __name__ == "__main__":
    unittest.main()
