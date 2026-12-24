"""The round and the half lights on a wall (blender/scripted/facade/domelight.py): closed bodies
that stand out of the wall as far as they are told."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted"), str(ROOT / "tests/py")]

from facade.domelight import dome, hood  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import bounds, loose, volume  # noqa: E402

WALL = Line((0.0, 5.0), 0)  # a wall along s that looks toward smaller u


class Lights(unittest.TestCase):
    def test_a_round_light_is_closed_and_has_its_size(self):
        upper, lower, back = dome(WALL, 2.0, 3.0, 0.2, 0.25, 0.1)
        faces = [*upper, *lower, *back]
        self.assertEqual(loose(faces), [])
        self.assertGreater(volume(faces), 0.8 * 3.14 * 0.2**2 * 0.1)
        s, u, z = bounds(faces)
        for got, want in zip((*s, *u, *z), (1.8, 2.2, 4.75, 5.0, 2.8, 3.2), strict=True):
            self.assertAlmostEqual(got, want)
        self.assertGreaterEqual(bounds(upper)[2][0], 3.0 - 1e-9)
        self.assertLessEqual(bounds(lower)[2][1], 3.0 + 1e-9)

    def test_a_half_light_has_a_level_lens_that_looks_down(self):
        skin, lens = hood(WALL, 2.0, 3.0, 0.4, 0.15, 0.18)
        self.assertEqual(loose([*skin, *lens]), [])
        self.assertGreater(volume([*skin, *lens]), 0)
        self.assertEqual({p[2] for p in lens[0]}, {3.0})
        s, u, z = bounds(skin)
        self.assertAlmostEqual(s[1] - s[0], 0.4)
        self.assertAlmostEqual(5.0 - u[0], 0.18)
        self.assertAlmostEqual(z[1], 3.15)


if __name__ == "__main__":
    unittest.main()
