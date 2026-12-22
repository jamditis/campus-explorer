"""The railway bridge's plan (blender/scripted/railbridge/footprint.json) against what is known."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = json.loads((ROOT / "blender/scripted/railbridge/footprint.json").read_text())["buildings"][0]
RAIL_TOP = 115.71  # metres: the published rails under the deck
WIRE_TOP = 122.62  # the published overhead wire's highest point there


class RailwayBridge(unittest.TestCase):
    def test_it_has_the_size_the_bridge_inventory_gives(self):
        a, b = PLAN["abutments"]["at"]
        p, q = PLAN["piers"]["at"]
        self.assertAlmostEqual(b - a, 36, delta=0.3)  # structure length
        self.assertAlmostEqual(q - p, 18.3, delta=0.1)  # longest span
        self.assertAlmostEqual(2 * PLAN["deck"]["half"], 12.5, delta=0.2)  # deck width
        self.assertAlmostEqual(PLAN["deck"]["slab"] - RAIL_TOP, 7.09, delta=0.05)  # clear height
        self.assertGreater(PLAN["deck"]["slab"], WIRE_TOP + 0.1)

    def test_strips_run_west_to_east_with_no_step_and_fit_the_deck(self):
        for name, rows in {"road": PLAN["road"], **PLAN["walks"]}.items():
            for a, b in zip(rows, rows[1:], strict=False):
                for p, q in zip(a, b, strict=True):
                    self.assertLess(p[0], q[0], name)
                    self.assertLess(abs(q[2] - p[2]) / (q[0] - p[0]), 0.05, name)  # slope
            for row in rows:
                self.assertEqual(sorted(p[1] for p in row), [p[1] for p in row], name)
                for s, t, _ in row:
                    if PLAN["parapets"]["from"] < s < PLAN["parapets"]["to"]:
                        self.assertLess(abs(t), PLAN["deck"]["half"], name)

    def test_road_and_walks_share_their_edges(self):
        road = {p[0]: p[1] for row in PLAN["road"] for p in row[:1]}
        for row in PLAN["walks"]["south"]:
            if row[1][0] in road:
                self.assertEqual(road[row[1][0]], row[1][1])


if __name__ == "__main__":
    unittest.main()
