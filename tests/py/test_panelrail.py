"""The maroon panel rail of the Kasser Theater's terrace and its court: a bay's bars."""

import math
import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "blender/scripted"
sys.path.insert(0, str(SRC))
import layout  # noqa: E402
import panelrail  # noqa: E402

A, B = (10.0, 5.0), (10.66, 5.88)  # two posts 1.1 m apart


class Bay(unittest.TestCase):
    def setUp(self):
        self.bars = panelrail.bay(A, B, 130.0, 130.4, 1.1)
        self.way = [(B[k] - A[k]) / 1.1 for k in (0, 1)]

    def along(self, p):
        return sum((p[k] - A[k]) * self.way[k] for k in (0, 1))

    def off(self, p):
        return (p[0] - A[0]) * self.way[1] - (p[1] - A[1]) * self.way[0]

    def test_it_stands_on_the_line_between_its_posts(self):
        for p, q, _ in self.bars:
            for e in (p, q):
                self.assertAlmostEqual(self.off(e), 0, places=6)
                self.assertTrue(-1e-6 <= self.along(e) <= 1.1 + 1e-6)

    def test_the_rails_follow_the_wall_under_them(self):
        top = [b for b in self.bars if b[2] == panelrail.TOP]
        self.assertEqual(len(top), 1)
        (p, q, thick) = top[0]
        self.assertAlmostEqual(p[2] + thick / 2, 131.1)
        self.assertAlmostEqual(q[2] + thick / 2, 131.5)

    def test_the_bars_climb_from_both_posts_to_the_middle(self):
        thin = [b for b in self.bars if b[2] == panelrail.BAR]
        left = [b for b in thin if max(self.along(b[0]), self.along(b[1])) < 0.551]
        self.assertEqual(len(left) * 2, len(thin))
        self.assertGreater(len(left), 6)
        for p, q, _ in thin:
            out, inner = sorted((p, q), key=lambda e: abs(self.along(e) - 0.55), reverse=True)
            self.assertGreater(inner[2] - out[2], 0)

    def test_the_bars_stay_inside_the_frame(self):
        for p, q, thick in self.bars:
            if thick != panelrail.BAR:
                continue
            for e in (p, q):
                wall = 130.0 + 0.4 * self.along(e) / 1.1
                self.assertGreater(e[2], wall + panelrail.BOTTOM - 1e-6)
                self.assertLess(e[2], wall + 1.1 - panelrail.SECOND + 1e-6)

    def test_no_gap_lets_a_ball_of_a_hand_through(self):
        """Between two bars of a level bay there is less than 0.1 m, square to their run."""
        thin = [b for b in panelrail.bay(A, B, 130.0, 130.0, 1.1) if b[2] == panelrail.BAR]
        half = [b for b in thin if max(self.along(b[0]), self.along(b[1])) < 0.551]
        for p, q, _ in half:
            self.assertAlmostEqual(q[2] - p[2], self.along(q) - self.along(p), places=6)
        apart = panelrail.PITCH * math.sin(math.radians(45))
        self.assertLess(apart - panelrail.BAR, 0.1)


class Plan(unittest.TestCase):
    def test_a_plan_may_ask_for_it(self):
        layout.check_fence({"name": "f", "kind": "rail_panels"})


if __name__ == "__main__":
    unittest.main()
