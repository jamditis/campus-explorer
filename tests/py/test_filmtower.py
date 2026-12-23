"""The filming tower west of Pittser Field (blender/scripted/quads/filmtower.py)."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted")]

from quads import filmtower  # noqa: E402

PLANS = json.loads((ROOT / "blender/scripted/quads/structures.json").read_text())["buildings"]
PLAN = next(p for p in PLANS if p.get("style") == "filming_tower")


class FilmingTower(unittest.TestCase):
    def setUp(self):
        self.treads = filmtower.treads(PLAN)

    def test_the_stair_climbs_from_the_ground_to_the_deck_in_equal_steps(self):
        levels = [z for _, _, z in self.treads]
        rises = [b - a for a, b in zip(levels, levels[1:], strict=False)]
        self.assertAlmostEqual(min(rises), max(rises))
        self.assertTrue(0.15 < rises[0] < 0.22, rises[0])
        self.assertAlmostEqual(levels[0] - PLAN["foot"], rises[0])
        self.assertAlmostEqual(PLAN["deck_level"] - levels[-1], rises[0])

    def test_a_person_walks_under_the_turn_above(self):
        self.assertGreater(PLAN["pitch"], 2.1)
        for (a, b, z), (c, _, w) in zip(self.treads, self.treads[1:], strict=False):
            self.assertAlmostEqual(b, c)  # each tread starts where the one before ends
            self.assertAlmostEqual((b - a) / (2 * math.pi) * PLAN["pitch"], w - z)

    def test_the_stair_ends_at_the_open_side_of_the_deck(self):
        a = self.treads[-1][1]
        r = (PLAN["column"] + PLAN["reach"]) / 2
        x, y = PLAN["at"][0] + r * math.cos(a), PLAN["at"][1] + r * math.sin(a)
        x0, y0, x1, y1 = PLAN["deck"]
        self.assertTrue(x0 - 0.8 < x < x1 and y0 < y < y1 + 0.8, (x, y))
        g0, g1 = filmtower.gap(PLAN)
        self.assertTrue(0.6 < g1 - g0 < 1.6)

    def test_the_deck_has_a_rail_on_every_side_but_the_gap(self):
        length = sum(math.dist(p, q) for p, q in filmtower.rails(PLAN))
        x0, y0, x1, y1 = PLAN["deck"]
        g0, g1 = filmtower.gap(PLAN)
        self.assertAlmostEqual(length, 2 * (x1 - x0 + y1 - y0) - (g1 - g0))


if __name__ == "__main__":
    unittest.main()
