"""The trees of the town from the laser scan (tools/web-export/fartree.py)."""

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "web-export"))

import fartree as ft  # noqa: E402

HALF = 40.0


def land(*crowns):
    """80 m of flat ground with round crowns (x, y, radius, height): (top, ground, no building)."""
    r, c = np.mgrid[0:80, 0:80]
    x, y = c + 0.5 - HALF, HALF - r - 0.5
    ground = np.full((80, 80), 100.0)
    top = ground.copy()
    for a, b, rad, h in crowns:
        d = np.hypot(x - a, y - b)
        top = np.maximum(top, np.where(d < rad, 100 + h * (1 - 0.3 * (d / rad) ** 2), 0))
    return top, ground, np.zeros((80, 80), bool)


class Trees(unittest.TestCase):
    def test_a_lone_tree_stands_where_the_scan_has_it_and_as_high(self):
        (t,) = ft.treetops(ft.canopy(*land((4.5, -13.5, 4, 14))), 1.0, HALF, 9.0)
        self.assertLess(np.hypot(t[0] - 4.5, t[1] + 13.5), 2.5)
        self.assertAlmostEqual(t[3], 14, delta=0.5)

    def test_no_tree_on_a_building_a_lawn_a_wire_or_where_no_scan_is(self):
        top, ground, solid = land((-20, 20, 5, 9))
        solid[:40, :40] = True  # the "crown" is a house
        top[60, 60] = 112  # one cell alone: a wire or a bird
        top[70:, 70:] = np.nan
        self.assertEqual(len(ft.treetops(ft.canopy(top, ground, solid), 1.0, HALF, 9.0)), 0)

    def test_in_closed_wood_the_drawn_crowns_leave_no_ground(self):
        top, ground, solid = land()
        top += 18.0 + 2 * np.random.default_rng(1).random(top.shape)
        trees = ft.treetops(ft.canopy(top, ground, solid), 1.0, HALF, 9.0)
        r, c = np.mgrid[10:70, 10:70]
        x, y = c + 0.5 - HALF, HALF - r - 0.5
        under = np.zeros(x.shape, bool)
        for a, b, rad, _ in trees:
            under |= np.hypot(x - a, y - b) < rad * ft.FILL
        self.assertGreater(under.mean(), 0.95)

    def test_a_crown_on_four_patches_is_as_wide_as_the_scan_has_it(self):
        # the patches' corners lie at multiples of 9 m from the edge (-40): (-4, 4) is one
        trees = ft.treetops(ft.canopy(*land((-4.0, 4.0, 6.0, 16))), 1.0, HALF, 9.0)
        drawn = (np.pi * (trees[:, 2] * ft.FILL) ** 2).sum()
        self.assertGreater(drawn, np.pi * 6.0**2)
        self.assertLess(drawn, 2.2 * np.pi * 6.0**2)

    def test_each_metre_of_canopy_belongs_to_the_nearest_tree(self):
        h = np.zeros((80, 80), "f4")
        h[30:50, 10:70] = 12
        trees = np.array([[-15.0, 0, 0, 12], [15.0, 0, 0, 12]])
        self.assertEqual(ft.shares(h, trees, 1.0, HALF, 100.0).tolist(), [600, 600])
        # what lies far from both is nobody's
        self.assertLess(ft.shares(h, trees, 1.0, HALF, 9.0).sum(), 520)

    def test_one_crown_on_two_patches_is_one_tree(self):
        trees = ft.treetops(ft.canopy(*land((-4.0, 4.0, 4.4, 15))), 1.0, HALF, 9.0)
        self.assertLessEqual(len(trees), 2)
        p = trees[:, :2]
        for i in range(len(p)):
            for j in range(i):
                self.assertGreaterEqual(np.hypot(*(p[i] - p[j])), ft.APART * 9.0)

    def test_apart_keeps_the_higher_one(self):
        a = np.array([[0, 0, 3, 9.0], [2, 0, 3, 15.0], [20, 0, 3, 8.0]])
        self.assertEqual(sorted(ft.apart(a, 5.0)[:, 3].tolist()), [8.0, 15.0])


if __name__ == "__main__":
    unittest.main()
