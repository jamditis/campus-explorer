"""Yogi Berra Drive with the walk on its west side, its two lots and Lot 24 (scripted/yogidrive):
one walk from the crossing at the parking deck to the ball park that can be rolled, the entrance the
two lots share, and the stair to the tennis courts."""

import json
import math
import pathlib
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402

HERE = SCRIPTED / "yogidrive"
HARD = ("asphalt", "concrete", "concrete_worn", "pavers")
# middle of the walk from the crossing of the deck's drive over the crossing at the field house to
# the forecourt of the ball park
WALK = [
    (56.75, 644.4), (57.4, 646.4), (58.87, 646.88), (59.79, 647.02), (61.17, 647.36),
    (62.45, 647.98), (63.58, 648.84), (64.51, 649.92), (65.2, 651.15), (65.96, 652.89),
    (67.84, 657.18), (72.66, 668.01), (77.8, 679.02), (81.39, 686.26), (92.3, 706.9),
    (101.6, 724.6), (108.2, 739.1), (113.6, 755.1), (118.86, 769.92), (121.1, 776.13),
    (122.03, 778.71), (123.06, 781.47), (129.25, 796.0), (136.33, 809.64), (144.43, 822.71),
    (153.3, 835.09), (162.19, 847.17), (171.07, 859.26), (178.36, 869.17), (179.4, 870.55),
]  # fmt: skip


class YogiDrive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def level(self, field, x, y):
        points = self.lay["fields"][field] if isinstance(field, str) else field
        return float(np.ravel(court_steps.Field(points)(x, y))[0])

    def on_top(self, x, y):
        """The surface a visitor stands on at (x, y); where the plan draws none, the lawn."""
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": "lawn"}

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["northeast", "stadium"])
        for rule in self.area["supersede"]["volumes"]:
            self.assertEqual(rule["scripted"], "shared", rule["name"])

    def test_the_west_walk_is_one_line_of_concrete_that_can_be_rolled(self):
        z = []
        for (x0, y0), (x1, y1) in zip(WALK, WALK[1:], strict=False):
            n = max(2, round(math.dist((x0, y0), (x1, y1)) / 0.5))
            for i in range(n):
                x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                top = self.on_top(x, y)
                self.assertEqual(top["kind"], "concrete", (round(x, 1), round(y, 1), top["name"]))
                z.append((x, y, self.level(top["field"], x, y)))
        for a, b in zip(z, z[4:], strict=False):  # two metres on
            self.assertLess(abs(b[2] - a[2]) / math.dist(a[:2], b[:2]), 0.09, a[:2])
        for a, b in zip(z, z[1:], strict=False):
            self.assertLess(abs(b[2] - a[2]), 0.06, a[:2])

    def test_the_walk_starts_without_a_kink_at_its_corner(self):
        """The older walk falls 7.5 % across the end of this one, so its first metres twist; with
        that twist the fall stays under 13 % (it was 35 % at the north corner)."""
        ring = next(ring for s, ring in self.rings if s["name"] == "yd west walk, start")
        for i in range(116, 136):
            for j in range(1292, 1310):
                x, y = i / 2, j / 2 - 0.1
                around = [(x - 0.05, y), (x + 0.05, y), (x, y - 0.05), (x, y + 0.05)]
                if not all(geom.inside(ring, *p) for p in around):
                    continue
                w, e, s, n = (self.level("yd walk at the start", *p) for p in around)
                self.assertLess(math.hypot(e - w, n - s) / 0.1, 0.13, (x, y))

    def test_the_walk_begins_level_with_the_drive_of_the_deck(self):
        """The parking deck's ground (deckground) ends at the crossing; the walk begins there."""
        deck = layout.load(SCRIPTED / "deckground")
        drive = next(s for s in deck["surfaces"] if s["name"] == "drive to the north way in")
        for x, y in ((56.0, 643.9), (56.4, 643.7), (56.8, 643.55), (57.4, 650.2)):
            here = self.on_top(x + 0.25, y + 0.2)
            self.assertEqual(here["kind"], "concrete", (x, y))
            step = self.level(here["field"], x, y) - self.level(drive["field"], x, y)
            self.assertLess(abs(step), 0.03, (x, y))

    def test_kerb_ramps_where_the_walk_crosses(self):
        """No standing kerb lies across the walk at a crossing or at the forecourt."""
        gaps = [
            ((56.0, 643.95), (56.7, 643.65)),
            ((121.4, 776.8), (122.4, 779.5)),
            ((176.9, 872.6), (180.0, 871.31)),
        ]
        for (x0, y0), (x1, y1) in gaps:
            for c in self.lay["curbs"]:
                run = geom.resample(geom.expand(c["path"], bool(c.get("closed"))), 0.1)
                run = np.array(run, float)[:, :2]
                along = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(run, axis=0).T))])
                low = c.get("fall") or [0, 0]
                full = run[(along > low[0]) & (along < along[-1] - low[1])]
                for t in (0.0, 0.5, 1.0):
                    p = np.array([x0 + (x1 - x0) * t, y0 + (y1 - y0) * t])
                    if len(full):
                        self.assertGreater(np.hypot(*(full - p).T).min(), 0.6, c["name"])

    def test_both_lots_have_one_entrance_between_two_planted_islands(self):
        for x, y in (
            (136.5, 780.0),
            (140.0, 778.0),
            (147.0, 775.0),
            (150.0, 770.0),
            (150.0, 782.0),
        ):
            self.assertEqual(self.on_top(x, y)["kind"], "asphalt", (x, y))
        for side in ("south", "north"):
            name = "yd island at the entrance, " + side
            ring = next(ring for s, ring in self.rings if s["name"] == name)
            self.assertGreater(abs(geom.area(ring)), 60, name)

    def test_the_walk_down_reaches_the_drive_of_the_deck(self):
        # the area's edge takes its material from what lies on it: a walk that ended 4 mm short of
        # the edge left a strip of lawn, 0.2 m wide, between the walk and the deck's drive
        (ax, ay), (bx, by) = [56.06, 643.93], [57.03, 643.47]
        self.assertTrue([ax, ay] in self.area["footprint"] and [bx, by] in self.area["footprint"])
        for f in np.linspace(0.02, 0.98, 25):
            at = (ax + f * (bx - ax), ay + f * (by - ay))
            self.assertIn(self.on_top(*at)["kind"], HARD, at)

    def test_the_stair_climbs_between_its_landings(self):
        flights = [b for b in self.lay["buildings"] if b["style"] == "flight"]
        self.assertEqual(sum(b["risers"] for b in flights), 33)
        for b in flights:
            sides = [
                court_steps.Field(self.lay["fields"][v] if isinstance(v, str) else v)
                for v in (b["upper"], b["lower"])
            ]
            (x0, y0), (x1, y1) = b["line"][0][:2], b["line"][-1][:2]
            x, y = np.array([(x0 + x1) / 2]), np.array([(y0 + y1) / 2])
            rise = float(np.ravel(sides[0](x, y) - sides[1](x, y))[0]) / b["risers"]
            self.assertTrue(0.14 < rise < 0.19, (b["name"], rise))

    def test_no_tree_stands_on_paving(self):
        trees = [p for p in self.lay["points"] if p["kind"] == "tree"]
        self.assertGreater(len(trees), 110)
        for p in trees:
            self.assertNotIn(self.on_top(*p["at"])["kind"], HARD, p["name"])


if __name__ == "__main__":
    unittest.main()
