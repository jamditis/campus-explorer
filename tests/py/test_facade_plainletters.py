"""Plain capitals (blender/scripted/facade/plainletters.py) as raised letters."""

import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade.lines import Line  # noqa: E402
from facade.plainletters import SHAPES  # noqa: E402
from facade.words import word  # noqa: E402
from solids import bounds, loose, volume  # noqa: E402

LINE = Line((0, 0), 0)


class PlainLetters(unittest.TestCase):
    def test_every_letter_is_closed_and_as_high_as_its_line(self):
        for c in SHAPES:
            with self.subTest(c):
                faces = word(SHAPES, LINE, (0.0, 0.8), (0.0, 1.0), (0.0, 0.1), c, 0)
                self.assertEqual(loose(faces), [])
                self.assertGreater(volume(faces), 0.015)
                (s0, s1), _, (z0, z1) = bounds(faces)
                self.assertTrue(abs(s0) < 0.01 and 0.75 < s1 < 0.81, (s0, s1))
                self.assertTrue(-0.02 < z0 <= 0 and 1 <= z1 < 1.02, (z0, z1))


if __name__ == "__main__":
    unittest.main()
