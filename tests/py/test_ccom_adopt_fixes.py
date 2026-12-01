"""Fixes on adopted CCOM objects (blender/ccom_adopt_fixes.py): which faces go."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender"))
ADOPT = ROOT / "blender" / "scripted" / "ccom" / "adopt.json"
INTERIOR = ROOT / "blender" / "scripted" / "ccom" / "interior.json"

import ccom_adopt_fixes as fx  # noqa: E402


class LowFaces(unittest.TestCase):
    def test_faces_below_the_eave_band_go(self):
        cents = [(0, 0, 147.2), (1, 0, 145.5), (2, 0, 146.59), (3, 0, 146.61)]
        self.assertEqual(fx.low_faces(cents, 146.6), [1, 2])

    def test_every_rule_names_an_object_and_says_why(self):
        for name, below, why in fx.LOW + fx.CAP:
            self.assertTrue(name and below > 140 and len(why) > 20)


class Cap(unittest.TestCase):
    def test_heights_over_the_cap_come_down_to_it(self):
        self.assertEqual(fx.capped([137.7, 141.45, 144.9], 141.45), [137.7, 141.45, 141.45])

    def test_each_capped_object_is_in_a_group_that_runs_the_fix(self):
        groups = json.loads(ADOPT.read_text())["adopt"]["groups"]
        for name, _top, _why in fx.CAP:
            holders = [g for g in groups if name in g.get("objects", [])]
            self.assertTrue(holders, name)
            for g in holders:
                self.assertEqual(g.get("fix"), "ccom_adopt_fixes:apply", g["name"])

    def test_the_red_wall_stops_under_the_old_bay_floor(self):
        floors = json.loads(INTERIOR.read_text())["interiors"]
        slab = next(
            s
            for f in floors
            for s in f["slabs"]
            if s["name"] == "SW_CCOM_F2_slab_old_bay_UNVERIFIED"
        )
        top = {n: t for n, t, _w in fx.CAP}["NG 1F hallway S wall red W pier"]
        self.assertAlmostEqual(top, slab["z0"])


if __name__ == "__main__":
    unittest.main()
