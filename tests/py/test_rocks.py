"""Field stones and boulders (blender/scripted/rocks.py): each its own weathered shape."""

import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "blender/scripted"
sys.path.insert(0, str(SRC))

import rocks  # noqa: E402


def volume(verts, faces):
    """Signed volume of the closed shape: positive when every face is wound to look out."""
    out = 0.0
    for f in faces:
        a = verts[f[0]]
        for i in range(1, len(f) - 1):
            b, c = verts[f[i]], verts[f[i + 1]]
            out += (
                a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])
            ) / 6
    return out


class Rocks(unittest.TestCase):
    def test_a_stone_has_its_measured_size_and_goes_into_the_ground(self):
        for seed in ("a", "b", "-114.0,-34.6"):
            v, _ = rocks.stone(1.4, 0.9, 0.5, seed)
            for k, size in ((0, 1.4), (1, 0.9)):
                spread = max(p[k] for p in v) - min(p[k] for p in v)
                self.assertAlmostEqual(spread, size, places=6)
                self.assertAlmostEqual(max(p[k] for p in v), size / 2, places=6)
            self.assertAlmostEqual(max(p[2] for p in v), 0.5, places=6)
            self.assertLess(min(p[2] for p in v), -0.04)

    def test_the_same_place_gives_the_same_stone_and_another_place_another(self):
        self.assertEqual(rocks.stone(1, 1, 1, "x"), rocks.stone(1, 1, 1, "x"))
        self.assertNotEqual(rocks.stone(1, 1, 1, "x")[0], rocks.stone(1, 1, 1, "y")[0])

    def test_its_faces_look_out_and_are_few(self):
        for seed in "abcdefgh":
            v, f = rocks.stone(1.0, 0.7, 0.45, seed)
            foot = [i for i in range(len(v)) if v[i][2] < 0][: rocks.SIDES]
            body = volume(v, [*f, tuple(reversed(foot))])
            self.assertTrue(0.12 < body < 0.32, (seed, body))
            self.assertLess(sum(len(q) - 2 for q in f), 130)


if __name__ == "__main__":
    unittest.main()
