"""Roofs from a scan (tools/town/roofs.py): the form of the heights is the form that comes out."""

import importlib.util
import sys
import unittest
from pathlib import Path

try:
    import numpy as np
except ImportError:  # pragma: no cover
    np = None

ROOT = Path(__file__).resolve().parents[2]
if np:
    spec = importlib.util.spec_from_file_location("town_roofs", ROOT / "tools/town/roofs.py")
    roofs = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = roofs
    spec.loader.exec_module(roofs)


@unittest.skipUnless(np, "needs numpy")
class Roofs(unittest.TestCase):
    def grid(self, ni, nj, *parts, noise=0.08):
        """Heights of parts (i0, i1, j0, j1, kind, low, rise), the higher one where two meet."""
        z = np.full((nj, ni), np.nan)
        for i0, i1, j0, j1, kind, low, rise in parts:
            p = dict(i0=i0, i1=i1, j0=j0, j1=j1, kind=kind, low=low, rise=rise)
            z[j0:j1, i0:i1] = np.fmax(z[j0:j1, i0:i1], roofs.surface(p))
        return z + np.random.default_rng(1).normal(0, noise, z.shape)

    def test_one_roof_keeps_its_form(self):
        for kind in ("flat", "ridge_x", "ridge_y", "hip", "shed_n", "shed_w"):
            rise = 0.0 if kind == "flat" else 0.7
            got = roofs.parts_of(self.grid(18, 24, (0, 18, 0, 24, kind, 6.0, rise)))
            with self.subTest(kind):
                self.assertEqual([p["kind"] for p in got], [kind])
                self.assertAlmostEqual(got[0]["low"], 6.0, delta=0.15)
                self.assertAlmostEqual(got[0]["rise"], rise, delta=0.06)

    def test_a_house_with_a_low_porch_is_two_parts(self):
        z = self.grid(
            18, 28, (0, 18, 6, 28, "ridge_y", 6.0, 0.8), (0, 18, 0, 6, "shed_n", 2.8, 0.2)
        )
        house, porch = roofs.parts_of(z)
        self.assertEqual(house["kind"], "ridge_y")
        self.assertEqual((house["j0"], porch["j1"]), (6, 6))
        self.assertLess(roofs.top_of(porch), 4)

    def test_a_wing_across_leaves_the_corner_of_the_plot_bare(self):
        z = self.grid(
            34, 30, (0, 34, 0, 16, "ridge_x", 6.0, 0.7), (10, 22, 16, 30, "ridge_y", 6.0, 0.7)
        )
        got = roofs.parts_of(z)
        self.assertEqual(sorted(p["kind"] for p in got), ["ridge_x", "ridge_y"])
        wing = next(p for p in got if p["kind"] == "ridge_y")
        self.assertEqual((wing["i0"], wing["i1"], wing["j1"]), (10, 22, 30))

    def test_a_chimney_does_not_bend_the_roof(self):
        z = self.grid(20, 24, (0, 20, 0, 24, "hip", 5.0, 0.6))
        z[10:12, 4:6] = 12
        got = roofs.parts_of(z)
        self.assertEqual([p["kind"] for p in got], ["hip"])
        self.assertAlmostEqual(got[0]["rise"], 0.6, delta=0.06)

    def test_no_roof_is_no_part(self):
        self.assertEqual(roofs.parts_of(np.full((20, 20), np.nan)), [])


if __name__ == "__main__":
    unittest.main()
