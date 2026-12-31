"""Closed bodies of a town look outside (tools/town/outward.py)."""

import importlib.util
import math
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import entrances
    import frame
    import mesh
    import outward

STONE = ("stone", "trim_888888", "#888888")
BOX = [(0, 0), (2, 0), (2, 1), (0, 1)]


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Outward(unittest.TestCase):
    def test_a_body_with_its_faces_inward_is_named_and_a_right_one_is_not(self):
        m = mesh.Mesh()
        m.prism(BOX, 0, 3, STONE, bottom=True)
        self.assertEqual([], outward.town(m))
        for _, _, idx in m.parts.values():
            idx[:] = [i for k in range(0, len(idx), 3) for i in idx[k : k + 3][::-1]]
        self.assertEqual([("trim_888888", [1.0, 0.5, 1.5], [2.0, 1.0, 3.0])], outward.town(m))

    def test_an_open_shape_is_left_alone(self):
        m = mesh.Mesh()
        m.poly([(0, 0, 0), (0, 1, 0), (1, 0, 0)], STONE)  # one face, seen from below
        self.assertEqual([], outward.town(m))

    def test_each_of_many_bodies_is_looked_at_on_its_own(self):
        m = mesh.Mesh()
        for k in range(5):
            m.prism([(x + 4 * k, y) for x, y in BOX], 0, 3, STONE, bottom=True)
        pos, _, idx = next(iter(m.parts.values()))
        third = slice(2 * len(idx) // 5, 3 * len(idx) // 5)
        idx[third] = idx[third][::-1]
        self.assertEqual([[9.0, 0.5, 1.5]], [at for _, at, _ in outward.town(m)])

    def test_a_slanting_rail_looks_outside(self):
        for turn in range(8):
            a, b = (0, 0, 1), (math.cos(turn), math.sin(turn), 0.4 * turn)
            m = mesh.Mesh()
            entrances.bar(m, a, b, 0.05, STONE)
            self.assertEqual([], outward.town(m))
            self.assertGreater(self.volume(m, a), 0)
            m = mesh.Mesh()  # this one has no ends
            frame.Frame(m, (0, 0), (0.6, 0.8)).bar(a, b, 0.05, STONE)
            self.assertGreater(self.volume(m, (0, 0, 1)), 0)

    def volume(self, m, o):
        out = 0
        for pos, _, idx in m.parts.values():
            for k in range(0, len(idx), 3):
                a, b, c = ([pos[i][j] - o[j] for j in range(3)] for i in idx[k : k + 3])
                out += sum(a[i] * (b[i - 2] * c[i - 1] - b[i - 1] * c[i - 2]) for i in range(3))
        return out


if __name__ == "__main__":
    unittest.main()
