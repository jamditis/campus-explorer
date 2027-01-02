"""The painted stalls of Bloomfield's car parks: rows as numbers (stalls.json), lines from them."""

import importlib.util
import json
import math
import unittest
from pathlib import Path

PLACE = Path(__file__).resolve().parents[2] / "tools/town/bloomfield"
SPEC = importlib.util.spec_from_file_location("stallrows", PLACE / "stallrows.py")
stallrows = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(stallrows)


def middle(ring):
    return sum(q[0] for q in ring) / 4, sum(q[1] for q in ring) / 4


class Stalls(unittest.TestCase):
    def test_a_row_is_its_lines_from_the_first_to_the_last(self):
        rings = stallrows.lines([10, 5, 18, 5, 4, 90, 5])
        self.assertEqual(len(rings), 4)
        for ring, x in zip(rings, (10, 12.667, 15.333, 18), strict=True):
            self.assertAlmostEqual(middle(ring)[0], x, 2)
            self.assertAlmostEqual(math.dist(ring[0], ring[1]), 5, 2)
            self.assertAlmostEqual(math.dist(ring[1], ring[2]), stallrows.WIDE, 2)
            self.assertEqual(sorted({round(q[1], 2) for q in ring}), [2.5, 7.5])

    def test_a_long_line_is_two_stalls_with_a_line_between_them(self):
        rings = stallrows.lines([0, 0, 2.7, 0, 2, 90, 10])
        self.assertEqual([round(middle(q)[1], 2) for q in rings], [-2.5, 2.5, -2.5, 2.5, 0])
        between = rings[-1]
        self.assertEqual(sorted({q[0] for q in between}), [0, 2.7])
        self.assertAlmostEqual(math.dist(between[1], between[2]), stallrows.WIDE, 3)

    def test_every_row_has_stalls_that_a_car_fits(self):
        for row in stallrows.ROWS:
            ax, ay, bx, by, n, turn, long = row
            pitch, way = math.dist((ax, ay), (bx, by)) / (n - 1), math.atan2(by - ay, bx - ax)
            clear = pitch * abs(math.sin(math.radians(turn) - way))  # square to the lines
            self.assertTrue(n >= 3 and 2.1 < clear < 3.7 and 3 < long < 12, row)

    def test_no_two_rows_paint_the_same_line(self):
        found = [(middle(q), i) for i, r in enumerate(stallrows.ROWS) for q in stallrows.lines(r)]
        for k, (q, i) in enumerate(found):
            for p, j in found[:k]:
                self.assertFalse(i != j and math.dist(p, q) < 1, (stallrows.ROWS[i], q))

    def test_the_rows_stand_in_place_of_what_the_plan_has(self):
        data = {"stall": ["a guess"], "lot": 1}
        stallrows.mend(data)
        self.assertGreaterEqual(len(data["stall"]), sum(r[4] for r in stallrows.ROWS))
        self.assertEqual(data["lot"], 1)
        self.assertEqual(json.loads((PLACE / "plan.json").read_text())["stall"], [])


if __name__ == "__main__":
    unittest.main()
