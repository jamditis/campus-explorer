"""The headstones beside the campus (tools/web-export/farstone.py)."""

import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "web-export"))

import farstone as fs  # noqa: E402

BOX = (0.0, -400.0, 100.0, -320.0)


class Stones(unittest.TestCase):
    def test_they_stand_in_rows_as_on_the_aerial(self):
        at = fs.places(BOX)
        c, s = math.cos(math.radians(64)), math.sin(math.radians(64))
        across = np.array([y * c - x * s for x, y, *_ in at]) / 3.4
        self.assertLess(np.abs(across - np.round(across)).max(), 1e-6)
        self.assertTrue(all(BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3] for x, y, *_ in at))

    def test_as_many_as_the_aerial_has(self):
        # one bright stone in 40 m2 was counted there, and more stand in shade
        per = 100 * 80 / len(fs.places(BOX))
        self.assertTrue(22 < per < 40, per)

    def test_a_place_has_the_same_stone_whatever_the_box(self):
        few = {(i, j): (x, y) for x, y, i, j in fs.places((20.0, -380.0, 60.0, -340.0))}
        all_of_them = {(i, j): (x, y) for x, y, i, j in fs.places(BOX)}
        self.assertTrue(few)
        self.assertEqual({k: all_of_them[k] for k in few}, few)

    def test_along_the_avenue_the_rows_run_with_the_fence(self):
        # the west part on the map, simplified
        ring = [(206, -416), (-38, -313), (-236, -677), (34, -759), (206, -416)]
        (edge, *more) = [e for e in fs.across_rows(ring) if e[1] > -420 and e[3] > -420]
        self.assertFalse(more)
        self.assertAlmostEqual(math.degrees(edge[4]) % 180, 157, delta=1)
        self.assertTrue(fs.in_strip(edge, 84 - 5, -364.5 - 12))
        self.assertFalse(fs.in_strip(edge, 84 - 12, -364.5 - 30))

    def test_a_stone_is_closed_and_faces_outward_a_slab_where_a_visitor_passes(self):
        for near, triangles in ((False, 6), (True, 10)):
            with self.subTest(near=near):
                self.shut(fs.stone(10.0, -350.0, 3, 5, 90.0, 0.3, near=near)[0], triangles)

    def shut(self, faces, triangles):
        self.assertEqual(sum(len(f) - 2 for f in faces), triangles)
        edges = [(f[k - 1], f[k]) for f in faces for k in range(len(f))]
        foot = [e for e in edges if e[0][2] < 90 and e[1][2] < 90]
        shut = {e for e in edges if e not in foot}
        self.assertEqual({(b, a) for a, b in shut}, shut)
        self.assertEqual(len(foot), 4)
        mid = np.mean([p for f in faces for p in f], 0)
        for f in faces:
            p = np.array(f)
            self.assertGreater(float(np.cross(p[1] - p[0], p[2] - p[0]) @ (p.mean(0) - mid)), 0)


if __name__ == "__main__":
    unittest.main()
