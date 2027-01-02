"""The seats of the college's lounge (blender/scripted/lounge.py)."""

import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender" / "scripted"))

import fitout
import lounge
import rounded


class Lounge(unittest.TestCase):
    def setUp(self):
        self.f = fitout.Frame((0.0, 0.0), 90.0, 0.0)  # s is east, d is north

    def test_each_seat_has_the_height_and_the_size_of_a_real_one(self):
        for make, seat, top, wide in (
            (lounge.shell_chair, 0.46, 1.12, 0.8),
            (lounge.lounge_sofa, 0.45, 0.82, 1.35),
        ):
            made = make(self.f, {})
            tops = [p[5] for p in made]
            self.assertAlmostEqual(max(tops), top)
            self.assertTrue(any(abs(t - seat) < 1e-6 for t in tops), tops)
            s = [x for p in made for x, _ in p[3]]
            self.assertLess(abs(max(s) - min(s) - wide), 0.05)

    def test_the_arm_of_a_sofa_is_on_the_side_that_the_plan_names(self):
        for arm, side in (("left", -1), ("right", 1)):
            high = [p for p in lounge.lounge_sofa(self.f, dict(arm=arm)) if abs(p[5] - 0.64) < 1e-6]
            self.assertEqual(len(high), 1)
            self.assertGreater(side * sum(x for x, _ in high[0][3]), 0)

    def test_round_and_leaning_pieces_are_closed_and_look_outside(self):
        for make in lounge.KINDS.values():
            for part in make(self.f, {}):
                if len(part) < 7:
                    continue
                points, curved, flat = part[6]
                edges = Counter(
                    (a, b)
                    for face in curved + flat
                    for a, b in zip(face, face[1:] + face[:1], strict=True)
                )
                self.assertTrue(all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()))
                self.assertGreater(rounded._volume(points, curved + flat), 0, make.__name__)


if __name__ == "__main__":
    unittest.main()
