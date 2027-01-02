"""The net of heights for the land past the far land's edge (tools/town/horizon.py)."""

import json
import re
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
            self.assertEqual((at[0], at[-1]), (box[0], box[-1][0]))
            steps = [(a, b - a) for a, b in zip(at, at[1:], strict=False)]
            self.assertTrue(all(0 < s <= horizon.WIDE * 1.1 for _, s in steps))
            self.assertTrue(all(s <= horizon.FINE * 1.05 for a, s in steps if -5000 <= a < 1950))
            self.assertTrue({-1950, 1950} <= set(at), "the campus's own ground ends on a line")

    def test_the_haze_hides_the_land_before_the_net_ends(self):
        text = (ROOT / "viewer" / "haze-math.js").read_text()
        hidden = int(re.search(r"HAZE_END = \[\d+, (\d+)\]", text)[1])
        town = json.loads((ROOT / "viewer" / "bloomfield.json").read_text())["limit"]
        # 1850: how far out a visitor flies round the campus (viewer/flight-math.js)
        for a, b, axis in (("x0", "x1", horizon.X), ("z0", "z1", horizon.Z)):
            self.assertLessEqual(axis[0], min(town[a], -1850) - hidden)
            self.assertGreaterEqual(axis[-1][0], max(town[b], 1850) + hidden)

    def test_the_ground_sinks_with_the_earth_and_ends_at_the_sea(self):
        self.assertEqual(horizon.net([0, 10000], [0], [100.0, 100.0]), [100, 93])
        self.assertEqual(horizon.net([0], [0], [-3.0]), [0])

    def test_the_file_is_whole(self):
        data = json.loads((ROOT / "viewer" / "horizon.json").read_text())
        self.assertEqual(data["xs"], horizon.axis(*horizon.X))
        self.assertEqual(data["zs"], horizon.axis(*horizon.Z))
        self.assertEqual(len(data["y"]), len(data["xs"]) * len(data["zs"]))


if __name__ == "__main__":
    unittest.main()
