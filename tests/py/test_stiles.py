"""Clay S tiles as real tiles (blender/scripted/facade/stiles.py)."""

import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade import stiles  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import bounds, height, islands, loose, middle, volume  # noqa: E402

TILE = {
    "pitch": 0.3,
    "shape": [[0, 0], [0.01, 0.04], [0.1, 0.08], [0.2, 0.04], [0.27, 0.004]],
    "first": 0.05,
    "show": 0.4,
    "step": 0.02,
    "thick": 0.014,
}
SLOPE = stiles.Slope(Line((0.0, 0.0), 0), 10.0, 0.5)


class Tiles(unittest.TestCase):
    def closed(self, *limits):
        skin, rest = stiles.field(SLOPE, TILE, (0.0, 3.0), 1.0, *limits)
        self.assertEqual(loose(skin + rest), [])
        for piece in islands(skin + rest):
            self.assertGreater(volume(piece, middle(piece)), 0)
        return skin + rest

    def test_a_slope_rises_and_its_height_is_square_to_it(self):
        n = math.hypot(1, 0.5)
        self.assertAlmostEqual(math.dist(SLOPE.at(1, 0), SLOPE.at(1, 2)), 2.0)
        self.assertAlmostEqual(SLOPE.at(0, n)[2], 10.5)
        self.assertAlmostEqual(math.dist(SLOPE.at(1, 1), SLOPE.at(1, 1, 0.1)), 0.1)

    def test_barrels_stand_a_pitch_apart_with_pans_between(self):
        points = stiles.profile(TILE, 0.0, 3.0)
        self.assertEqual((points[0][0], points[-1][0]), (0.0, 3.0))
        tops = [a for a, h in points if abs(h - 0.08) < 1e-9]
        self.assertEqual(len(tops), 10)
        for k, a in enumerate(tops):
            self.assertAlmostEqual(a, 0.15 + 0.3 * k)
        self.assertEqual(points, sorted(points))

    def test_a_field_closes_and_every_course_lies_on_the_one_below(self):
        faces = self.closed()
        u = [(d - 0.04) * SLOPE.level for d in (0.37, 0.43)]  # beside the second course's low edge
        low, high = (height(faces, 0.15, v) - 0.5 * v for v in u)
        self.assertGreater(high - low, 0.015)

    def test_the_lowest_tiles_are_hollow(self):
        skin, rest = stiles.field(SLOPE, TILE, (0.0, 3.0), 0.4)
        self.assertLess(volume(skin + rest), 3.4 * 0.435 * 0.014 * 1.4)

    def test_a_hip_on_both_sides_and_a_gable_cut_the_tiles(self):
        whole = volume(self.closed())
        hip = [(0.0, 0.0), (1.5, 1.0), (3.0, 0.0)]
        faces = self.closed((None, hip))
        self.assertLess(volume(faces), 0.5 * whole)  # the lower half of the slope is hollow
        for f in faces:
            for s, u, z in f:
                d = (u + (z - 10 - 0.5 * u) * 0.4) / SLOPE.level  # back to the slope's plane
                self.assertLess(d, min(s, 3 - s) / 1.5 + 1e-6)
        valley = [(0.0, 0.5), (3.0, 0.5)]
        self.assertGreater(bounds(self.closed((valley, None)))[1][0], 0.35)


if __name__ == "__main__":
    unittest.main()
