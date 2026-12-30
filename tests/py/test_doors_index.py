"""The doors a tile carries (tools/web-export/doors_index.py): one record per door, from DOOR_*
leaves and from the doorway cuts' `doorways` property."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "web-export"))

import doors_index  # noqa: E402


def leaf(i, span, facing=90.0, sill=137.4, head=140.0):
    return {"id": i, "building": "ccom_main", "kind": "swing", "hinge": [*span[0], sill],
            "axis": [0, 0, 1], "open": -90, "span": span, "facing": facing, "sill": sill,
            "head": head, "plan": "ccom"}  # fmt: skip


class Leaves(unittest.TestCase):
    def test_a_pair_is_one_door_across_both_leaves(self):
        # an east-facing wall (facing 90) runs north-south: the pair spans y 10..12
        recs = doors_index.records(
            [("DOOR_b", leaf("ccom_A", [[5.0, 11.0], [5.0, 12.0]])),
             ("DOOR_a", leaf("ccom_A", [[5.0, 10.0], [5.0, 11.0]]))], [])  # fmt: skip
        self.assertEqual(len(recs), 1)
        r = recs[0]
        self.assertEqual(r["at"], [5.0, 11.0, 137.4])
        self.assertAlmostEqual(r["width"], 2.0)
        self.assertAlmostEqual(r["height"], 2.6)
        self.assertEqual(r["leaves"], ["DOOR_a", "DOOR_b"])
        self.assertEqual(r["entrance"], {"plan": "ccom"})
        self.assertIsNone(r["step_free"])

    def test_two_pairs_are_two_doors(self):
        recs = doors_index.records(
            [("DOOR_a", leaf("ccom_A", [[5.0, 10.0], [5.0, 11.0]])),
             ("DOOR_c", leaf("ccom_B", [[5.0, 20.0], [5.0, 21.0]]))], [])  # fmt: skip
        self.assertEqual([r["id"] for r in recs], ["ccom_A", "ccom_B"])

    def test_a_door_inside_the_building_is_no_entrance(self):
        # the second row of a vestibule opens for the walker, but no route starts at it
        inner = {**leaf("ccom_lobby_A", [[8.7, 10.0], [8.7, 11.0]]), "inner": True}
        outer = leaf("ccom_A", [[5.0, 10.0], [5.0, 11.0]])
        recs = doors_index.records([("DOOR_a", outer), ("DOOR_i", inner)], [])
        self.assertEqual([r["id"] for r in recs], ["ccom_A"])

    def test_a_pair_without_spans_spans_its_hinges_and_faces_out(self):
        # the published CCOM pair A (sw_t_-1_0.glb): hinged at both ends, opening west of the wall
        a1 = {
            "id": "ccom_main_A",
            "building": "ccom_main",
            "kind": "swing",
            "hinge": [-20.009, 11.476, 137.45],
            "axis": [0, 0, 1],
            "open": -90,
        }
        a2 = {**a1, "hinge": [-20.464, 9.569, 137.45], "open": 90}  # fmt: skip
        (r,) = doors_index.records([("DOOR_A1", a1), ("DOOR_A2", a2)], [])
        self.assertEqual(r["at"], [-20.236, 10.523, 137.45])
        self.assertAlmostEqual(r["width"], 1.961, places=3)
        self.assertAlmostEqual(r["facing"], 283.4, places=1)
        self.assertIsNone(r["entrance"])  # no plan in the extras

    def test_a_leaf_without_a_span_still_gives_a_record_at_its_hinge(self):
        d = {"id": "x_A", "building": "x", "kind": "swing", "hinge": [1.0, 2.0, 130.0],
             "axis": [0, 0, 1], "open": 90}  # fmt: skip
        (r,) = doors_index.records([("DOOR_x", d)], [])
        self.assertEqual(r["at"], [1.0, 2.0, 130.0])
        self.assertIsNone(r["width"])


class Openings(unittest.TestCase):
    def test_a_doorway_record_is_kept_whole_and_filled_out(self):
        way = {"id": "feliciano2", "building": "Feliciano School of Business", "kind": "opening",
               "at": [-215.72, 167.25, 134.16], "facing": 183.0, "width": 2.0, "height": 2.24,
               "level": 1, "step_free": True, "entrance": {"plan": "feliciano"}}  # fmt: skip
        (r,) = doors_index.records([], [[way]])
        self.assertEqual(r["leaves"], [])
        self.assertTrue(r["step_free"])
        self.assertEqual(set(r), set(doors_index.FIELDS))

    def test_facing_is_a_compass_bearing(self):
        self.assertEqual(doors_index.facing_of(1.0, 0.0), 90.0)
        self.assertEqual(doors_index.facing_of(0.0, -1.0), 180.0)
        self.assertEqual(doors_index.facing_of(-1.0, 0.0), 270.0)


if __name__ == "__main__":
    unittest.main()
