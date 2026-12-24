"""Words in raised letters of different breadth (blender/scripted/facade/words.py)."""

import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade.lines import Line  # noqa: E402
from facade.words import word  # noqa: E402
from solids import bounds, loose  # noqa: E402

SHAPES = {
    "I": ([(0, 0), (0.2, 0), (0.2, 1), (0, 1)], None),
    "O": (
        [(0, 0), (0.8, 0), (0.8, 1), (0, 1)],
        [(0.2, 0.2), (0.2, 0.8), (0.6, 0.8), (0.6, 0.2)],
    ),
}


class Words(unittest.TestCase):
    def setUp(self):
        self.faces = word(SHAPES, Line((0, 0), 0), (1.0, 4.0), (2.0, 3.0), (0.0, -0.05), "IOI", 0.3)

    def test_the_word_fills_its_place_and_stands_off_the_wall(self):
        (s0, s1), (u0, u1), (z0, z1) = bounds(self.faces)
        for got, want in zip((s0, s1, z0, z1, u1 - u0), (1, 4, 2, 3, 0.05), strict=True):
            self.assertAlmostEqual(got, want)

    def test_every_letter_is_closed(self):
        self.assertEqual(loose(self.faces), [])


if __name__ == "__main__":
    unittest.main()
