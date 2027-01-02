"""The net of heights for the land that only the town sees (tools/town/horizon.py)."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "town"))
import horizon  # noqa: E402


class Horizon(unittest.TestCase):
    def test_the_axes_rise_and_are_fine_near_the_place(self):
        for box in (horizon.X, horizon.Z):
            at = horizon.axis(*box)
            self.assertEqual((at[0], at[-1]), (box[0], box[3]))
            steps = [b - a for a, b in zip(at, at[1:], strict=False)]
            self.assertTrue(all(0 < s <= horizon.WIDE * 1.1 for s in steps))
            inner = {b - a for a, b in zip(at, at[1:], strict=False) if a >= box[1] and b <= box[2]}
            self.assertEqual(inner, {horizon.FINE})

    def test_the_ground_sinks_with_the_earth_and_ends_at_the_sea(self):
        self.assertEqual(horizon.net([0, 10000], [0], [100.0, 100.0]), [100, 93])
        self.assertEqual(horizon.net([0], [0], [-3.0]), [0])

    def test_the_file_of_bloomfield_is_whole(self):
        data = json.loads((ROOT / "viewer" / "horizon-bloomfield.json").read_text())
        self.assertEqual(data["xs"], horizon.axis(*horizon.X))
        self.assertEqual(data["zs"], horizon.axis(*horizon.Z))
        self.assertEqual(len(data["y"]), len(data["xs"]) * len(data["zs"]))


if __name__ == "__main__":
    unittest.main()
