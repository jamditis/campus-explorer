"""The railway bridge's plan (blender/scripted/railbridge/footprint.json) against what is known."""

import json
import math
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

    def test_the_ends_meet_the_streets_with_no_kerb_across_the_walk(self):
        """The south walk's kerb crossed the walk at the avenue, and the lawn of the railway's cut
        showed between the bridge and both streets."""
        (ox, oy), (ux, uy) = PLAN["origin"], PLAN["axis"]

        def along(x, y):
            dx, dy = x - ox, y - oy
            return ux * dx + uy * dy, ux * dy - uy * dx

        def samples(area):
            d = json.loads((ROOT / f"blender/scripted/{area}/edge_heights.json").read_text())
            return [(*along(x, y), z) for x, y, z in d["samples"]]

        for area, end in (("uppermountain", 0), ("collegebend", -1)):
            road, south, north = (
                r[end] for r in (PLAN["road"], PLAN["walks"]["south"], PLAN["walks"]["north"])
            )
            # one kerb line on each side: the walks begin where the road ends
            self.assertLess(math.dist(south[1][:2], road[0][:2]), 0.05)
            self.assertLess(math.dist(north[0][:2], road[2][:2]), 0.15)
            for t, z in ((p[1], p[2]) for p in (*south, *road, *north)):
                near = min(samples(area), key=lambda q, t=t: abs(q[1] - t) + abs(q[0] - road[1][0]))
                self.assertLess(abs(near[2] - z), 0.05, (area, t))
        # the ground under the ends lies below them, so that it does not come through
        for s, t, z in samples("trackbed"):
            if abs(t) < 3 and (abs(s + 23.4) < 0.4 or abs(s - 24.25) < 0.4):
                over = min(p[2] for p in PLAN["road"][0 if s < 0 else -1])
                self.assertLess(z, over, (s, t))


if __name__ == "__main__":
    unittest.main()
