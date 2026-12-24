"""The pure part of tools/teaser/finish.py: how long each picture stays on the screen."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "teaser"))

import finish  # noqa: E402


class Holds(unittest.TestCase):
    PLAN = {"frames": 200, "shots": [{"start": 0, "end": 80}, {"start": 80, "end": 200}]}

    def test_every_frame_of_a_full_film_is_its_own_picture(self):
        got = finish.holds({**self.PLAN, "step": 1})
        self.assertEqual(got, [(f, 1) for f in range(200)])

    def test_a_preview_is_as_long_as_the_film_and_cuts_where_it_cuts(self):
        got = finish.holds({**self.PLAN, "step": 24})
        self.assertEqual(got[:4], [(0, 24), (24, 24), (48, 24), (72, 8)])
        self.assertEqual(sum(n for _, n in got), 200)
        at = 0
        for f, n in got:  # a picture comes at its own frame: words and sound stay with it
            self.assertEqual(at, f)
            at += n


if __name__ == "__main__":
    unittest.main()
