"""tools/evidence/door_ways.py: the ground before a door, and the list of known places."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "evidence"))
import door_ways


def sheet(x0, y0, x1, y1, z=0.0):
    a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
    return np.array([[a, b, c], [a, c, d]], np.float32)


def parts(paved, soft):
    far = sheet(90, 90, 91, 91)  # no step or landing at the door
    return {k: door_ways.Bins(t) for k, t in (("paved", paved), ("soft", soft), ("hard", far))}


class DoorWays(unittest.TestCase):
    door = dict(x=0.0, y=0.0, z=0.0, face=0.0, wide=1.0)

    def test_foot_reads_paving_out_from_the_leaf(self):
        ground = parts(sheet(-3, -3, 3, 3), sheet(5, 5, 6, 6))
        self.assertEqual(set(door_ways.foot(ground, self.door)), {"P"})

    def test_foot_finds_grass_between_the_leaf_and_the_walk(self):
        ground = parts(sheet(-3, 0.5, 3, 3), sheet(-3, -3, 3, 0.5))
        row = door_ways.foot(ground, self.door)
        self.assertTrue(row.startswith("sssss"), row)
        self.assertTrue(row.endswith("PPP"), row)

    def test_judge_reports_new_faults_and_known_places_that_are_mended(self):
        bad = dict(self.door, fault="soft ground")
        good = dict(self.door, x=20.0, fault=None)
        known = [{"at": [20.0, 0.0], "why": "no walk"}]
        self.assertEqual(door_ways.judge([bad, good], known), ([bad], known))
        self.assertEqual(door_ways.judge([bad], [{"at": [0.3, 0.0], "why": "no walk"}]), ([], []))

    def test_a_paved_material_is_told_from_a_lawn(self):
        self.assertTrue(door_ways.is_paved({"mesh": "road_1", "material": "asphalt"}))
        self.assertFalse(door_ways.is_paved({"mesh": "walk", "material": "lawn"}))


if __name__ == "__main__":
    unittest.main()
