"""Words on their boards (tools/town/boards.py): a word never runs past the face behind it, in
pure boxes without a font."""

import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/town"))

import boards  # noqa: E402
import facade  # noqa: E402
import letters  # noqa: E402
import mesh  # noqa: E402

INK, BOARD = ("metal", "trim_111111", "#111111"), ("metal", "trim_eeeeee", "#eeeeee")


class Sign:
    """A board 0.1 m before a wall that runs to the north-east, far from the middle of the map, with
    lines of words [(text, width, height, middle, foot)], each one box of ink."""

    def __init__(self, wide, high, *lines, free=False, ink=0.12):
        self.m = mesh.Mesh()
        w = self.w = facade.Wall(self.m, (300, -200), (310, -190), {"ink": INK, "board": BOARD})
        w.slab(7 - wide / 2, 7 + wide / 2, 40, 40 + high, 0.1, "board")
        for text, long, tall, s, z in lines:
            part = self.m._part(INK, *w.at(s, z, ink)[:2])
            a = len(part[0])
            w.flat(s - long / 2, s + long / 2, 40 + z, 40 + z + tall, "ink", ink)
            self.m.words.append(
                boards.Word(text, part, a, len(part[0]), w.at(s, 40 + z, ink), (*w.u, 0), (*w.n, 0),
                            (-long / 2, 0, long / 2, tall), tall, free)
            )  # fmt: skip
        self.did, self.wrong = boards.fit(self.m)

    def box(self, k=0):
        """(from, to, foot, head) of a line on its wall, as it stands now."""
        word = self.m.words[k]
        pts = word.part[0][word.a : word.b]
        s = [(x - 300) * self.w.u[0] + (y + 200) * self.w.u[1] for x, y, _ in pts]
        z = [q[2] - 40 for q in pts]
        return min(s), max(s), min(z), max(z)


class Fit(unittest.TestCase):
    def test_a_word_with_room_stays(self):
        sign = Sign(3, 1, ("OPEN", 1.5, 0.4, 7, 0.3))
        self.assertEqual((sign.did, sign.wrong), ([], []))

    def test_a_long_word_gets_smaller_and_keeps_its_shape(self):
        sign = Sign(1.4, 0.5, ("PHARMACY", 1.6, 0.2, 7, 0.15))
        a, b, low, high = sign.box()
        self.assertEqual(sign.wrong, [])
        self.assertAlmostEqual((b - a) / (high - low), 8, 3)
        for gap in (a - 6.3, 7.7 - b, low, 0.5 - high):
            self.assertGreaterEqual(gap, 0.12 * 0.5 - 0.005)

    def test_the_lines_of_a_sign_shrink_as_one(self):
        rows = ("SERVICE &", 1.6, 0.2, 7, 0.92), ("DELIVERY", 1.3, 0.2, 7, 0.56)
        sign = Sign(1.4, 1.3, *rows)
        one, two = sign.box(0), sign.box(1)
        self.assertAlmostEqual(one[3] - one[2], two[3] - two[2], 5)
        self.assertLess(one[3] - one[2], 0.2)
        self.assertAlmostEqual(one[0] + one[1], two[0] + two[1], 5)

    def test_a_word_beside_the_middle_moves_first(self):
        sign = Sign(2, 0.6, ("BANK", 1.2, 0.2, 7.5, 0.2))
        a, b, low, high = sign.box()
        self.assertAlmostEqual(high - low, 0.2, 5)
        self.assertLess(b, 8 - 0.07)

    def test_a_word_that_would_get_tiny_is_a_fault(self):
        sign = Sign(1.4, 0.5, ("DEPARTMENT STORE", 2.6, 0.2, 7, 0.15))
        self.assertEqual(len(sign.wrong), 1)
        self.assertIn("'DEPARTMENT STORE' at 305.0, -195.1", sign.wrong[0])

    def test_a_word_half_below_its_board_is_a_fault(self):
        self.assertEqual(len(Sign(3, 0.5, ("CAFE", 1, 0.3, 7, -0.2)).wrong), 1)

    def test_words_that_lie_on_one_another_are_a_fault(self):
        sign = Sign(3, 1, ("ONE", 1, 0.3, 7, 0.3), ("TWO", 1, 0.3, 7.2, 0.35))
        self.assertIn("lies over 'ONE'", sign.wrong[0])

    def test_letters_before_an_open_wall_stay(self):
        for sign in (Sign(1.4, 0.5, ("THEATER", 3, 0.3, 7, 0.1), free=True),
                     Sign(1.4, 0.5, ("THEATER", 3, 0.3, 7, 2.0), ink=0.9)):  # fmt: skip
            self.assertEqual((sign.did, sign.wrong), ([], []))

    def test_what_is_written_is_noted(self):
        m = mesh.Mesh()
        wall = facade.Wall(m, (0, 0), (4, 0), {"ink": INK})
        with mock.patch.object(letters, "word", lambda *a, **k: ([[(-1, 0), (1, 0), (0, 1)]], 2)):
            letters.write(wall, "ONE", 0.3, 1.0, 2.0, "ink", 0.1, 0.5)
            letters.write(wall, "TWO", 0.3, 3.0, 2.0, "ink", 0.1, free=True)
        one, two = m.words
        self.assertEqual((one.a, one.b, two.a, two.b), (0, 3, 3, 6))
        self.assertEqual((one.rect, one.high, one.free), ((-0.5, 0, 0.5, 1), 0.3, False))
        self.assertEqual(one.part[0][:3], [(0.5, -0.1, 2.0), (1.5, -0.1, 2.0), (1.0, -0.1, 3.0)])
        self.assertTrue(two.free)

    def test_raised_letters_get_their_sides(self):
        """An L 0.1 m thick: a side for each edge of its outline, which looks away from it."""
        m = mesh.Mesh()
        w = facade.Wall(m, (0, 0), (10, 0), {"ink": INK})
        points = [(1, 1), (3, 1), (3, 1.5), (1.5, 1.5), (1.5, 4), (1, 4)]
        faces = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]
        letters.sides(w, points, faces, 0.3, 0.1, INK, (1, 0, 1))
        ((pts, ways, idx),) = m.parts.values()
        pts, ways, idx = np.array(pts), np.array(ways), np.array(idx).reshape(-1, 3)
        assert len(idx) == 2 * len(points)
        a, b, c = (pts[idx[:, k]] for k in range(3))
        turn = np.cross(b - a, c - a)
        turn /= np.linalg.norm(turn, axis=1)[:, None]
        assert np.allclose(turn, ways[idx[:, 0]])
        inside = np.array([1.25, a[0, 1], 1.25])
        assert turn[np.argmin(pts[idx[:, 0], 2])] @ (inside - a[np.argmin(pts[idx[:, 0], 2])]) < 0
        off = np.abs(pts @ np.array([*w.n, 0]))
        assert np.allclose(sorted({round(float(v), 6) for v in off}), [0.2, 0.3])


if __name__ == "__main__":
    unittest.main()
