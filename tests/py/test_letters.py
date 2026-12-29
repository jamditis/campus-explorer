"""Capitals drawn as strokes (blender/scripted/letters.py): inlaid in paving or fixed to a wall."""

import math
import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "blender/scripted"
sys.path.insert(0, str(SRC))

import geom  # noqa: E402
import letters  # noqa: E402


def box(rings):
    pts = [p for ring in rings for p in ring]
    return (
        min(p[0] for p in pts), max(p[0] for p in pts),
        min(p[1] for p in pts), max(p[1] for p in pts),
    )  # fmt: skip


class Letters(unittest.TestCase):
    def test_every_letter_fills_its_box_and_faces_up(self):
        for c, (width, _) in letters.GLYPHS.items():
            rings = letters.pieces(c, 1.0)
            x0, x1, y0, y1 = box(rings)
            self.assertAlmostEqual(y0, 0, delta=0.01, msg=c)
            self.assertAlmostEqual(y1, letters.T if c == "." else 1, delta=0.01, msg=c)
            self.assertAlmostEqual(x1 - x0, width, delta=0.03, msg=c)
            self.assertAlmostEqual(x0 + x1, 0, delta=0.03, msg=c)
            for ring in rings:
                self.assertEqual(len(ring), 4)
                self.assertGreater(geom.area(ring), 0, msg=c)

    def test_the_marks_of_a_sign_to_an_entrance(self):
        head = max(p[1] for ring in letters.pieces("\u267f", 1.0) for p in ring)
        self.assertAlmostEqual(head, 1, delta=0.02)
        tip = max(p for ring in letters.pieces("\u2192", 1.0) for p in ring)
        self.assertAlmostEqual(tip[1], 0.5, delta=0.15)

    def test_a_line_reads_from_left_to_right_and_stands_in_its_middle(self):
        x0, x1, y0, y1 = box(letters.pieces("KASSER THEATER", 0.6))
        self.assertAlmostEqual(x0, -x1, delta=0.02)
        self.assertAlmostEqual(y1 - y0, 0.6, delta=0.01)
        self.assertGreater(x1 - x0, 0.6 * 8)
        one, two = letters.pieces("I", 1.0), letters.pieces("I I", 1.0)
        self.assertEqual(len(two), 2 * len(one))
        self.assertGreater(box(two)[1] - box(two)[0], 0.12 * 2 + letters.GAP)

    def test_a_word_fills_the_place_that_was_measured(self):
        rings = letters.fitted("C. KICKS", -1.36, -0.33, 0.86, 0.28)
        xs, ys = [x for r in rings for x, _ in r], [y for r in rings for _, y in r]
        self.assertAlmostEqual(min(xs), -1.36)
        self.assertAlmostEqual(max(xs), -0.33)
        self.assertAlmostEqual(min(ys), 0.86, delta=0.02)
        self.assertAlmostEqual(max(ys), 1.14, delta=0.02)
        dot = letters.pieces(".", 1.0)
        self.assertAlmostEqual(max(y for r in dot for _, y in r), letters.T)

    def test_measured_places_are_kept(self):
        rings = letters.pieces("INN", 0.24, places=[-1.0, 0.1, 1.2])
        self.assertAlmostEqual(sum(box(rings[:1])[:2]) / 2, -1.0, places=6)
        n = len(letters.pieces("N", 1.0))
        self.assertAlmostEqual(sum(box(rings[1 : 1 + n])[:2]) / 2, 0.1, places=3)
        with self.assertRaises(ValueError):
            letters.pieces("INN", 0.24, places=[0.0])
        with self.assertRaises(ValueError):
            letters.pieces("7", 0.24)

    def test_on_a_circle_the_feet_stand_on_it_and_the_heads_look_away_from_its_middle(self):
        put = letters.placer((3.0, 9.0), 0.0, 9.0)  # the reader stands at (3, 0) and looks north
        rings = [[put(*q) for q in ring] for ring in letters.pieces("LL", 0.24, places=[-1, 1])]
        r = [math.dist(p, (3.0, 0.0)) for ring in rings for p in ring]
        self.assertAlmostEqual(min(r), 9.0, delta=0.005)
        self.assertAlmostEqual(max(r), 9.24, delta=0.005)
        west, east = rings[0], rings[-1]
        self.assertLess(max(p[0] for p in west), 3.0)
        self.assertGreater(min(p[0] for p in east), 3.0)
        for ring in rings:
            self.assertGreater(geom.area(ring), 0)

    def test_without_a_radius_the_line_is_straight(self):
        put = letters.placer((1.0, 2.0), 90.0)
        self.assertAlmostEqual(put(2.0, 0.5)[0], 0.5)
        self.assertAlmostEqual(put(2.0, 0.5)[1], 4.0)


if __name__ == "__main__":
    unittest.main()
