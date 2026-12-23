"""Panzer Athletic Center's plan files: every part has its plan and its module, the numbers fit each
other and the ground, the names keep the area's rules and the old building goes."""

import json
import math
import re
import unittest
from itertools import pairwise

from panzercenter_parts import HERE, NAMES, ROOT, made, plan

from panzercenter.materials import MATERIALS  # isort: skip

QUADS = ROOT / "blender/scripted/quads"


def court():
    """The heights the quads' plan gives the forecourt, as {(s, u): z} of this frame."""
    fields = json.loads((QUADS / "college_avenue_south.json").read_text())["fields"]
    (x, y), (c, n) = plan("front")["frame"].values()
    return {
        ((a - x) * c + (b - y) * n, (b - y) * c - (a - x) * n): z
        for a, b, z in fields["sw Panzer court"]
    }


class Parts(unittest.TestCase):
    def test_each_part_has_one_plan_entry_that_builds(self):
        self.assertEqual({p.stem for p in HERE.glob("*.json")} - {"footprint"}, set(NAMES))
        listed = re.findall(r'^    "(\w+)": \1,$', (HERE / "model.py").read_text(), re.M)
        self.assertEqual(set(listed), set(NAMES))  # model.py itself needs Blender
        for name in NAMES:
            with self.subTest(name):
                p = plan(name)
                self.assertEqual((p["name"], p["style"]), (name, "panzer_center"))
                self.assertEqual(p["frame"], plan("front")["frame"])
                self.assertTrue(p["evidence"] and p["unverified"])
        self.assertAlmostEqual(math.hypot(*plan("front")["frame"]["toward"]), 1.0, places=5)

    def test_names_and_materials_are_known(self):
        used = set()
        for name in NAMES:
            labels = [label for label, *_ in made(name)]
            self.assertEqual(len(labels), len(set(labels)), name)
            for label, pieces, rods in made(name):
                self.assertLessEqual(len("SW_Panzer_center_" + name + label), 63, label)
                used |= {k.split()[-1] for k, _ in pieces} | {r[0] for r in rods}
        self.assertEqual(used, set(MATERIALS))

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        labels = [name + label for name in NAMES for label, *_ in made(name)]
        end = "_UNVERIFIED"
        self.assertEqual(
            {label.removesuffix(end) for label in labels if label.endswith(end)},
            {
                "frontroof_well_unit",
                "gym_east_wall",
                "middle_roof_units",
                "south_walls",
                "westblock_platform",
                "westblock_roof_fence",
                "westblock_roof_units",
                "westblock_west_front",
                "wings_north_walls",
                "wings_south_walls",
            },
        )

    def test_the_style_is_registered(self):
        text = (ROOT / "blender/scripted/building.py").read_text()
        self.assertIn('"panzer_center": panzer_center.build,', text)


class Places(unittest.TestCase):
    def test_the_front_doors_stand_a_little_over_the_forecourt(self):
        p = plan("front")
        sill = p["door_walls"]["z"][0]
        near = [
            z
            for (s, u), z in court().items()
            if p["walls"]["s"][0] - 1 < s < p["walls"]["s"][1] + 1 and u > -1.7
        ]
        self.assertGreater(len(near), 3)
        for z in near:
            self.assertTrue(0 < sill - z < 0.1, z)

    def test_the_front_is_three_bays_between_four_pilasters(self):
        p = plan("front")
        piers = p["pilasters"]["s"]
        self.assertEqual((len(piers), len(p["windows"]["s"])), (4, 3))
        for (_, a), (b, _), window, bay in zip(
            piers, piers[1:], p["windows"]["s"], p["door_walls"]["bays"], strict=False
        ):
            for s0, s1 in (window, bay["s"]):
                self.assertTrue(a < s0 < s1 < b)
        words = [w for w, _ in p["letters"]["words"]]
        self.assertEqual(words, ["PANZER", "ATHLETIC", "CENTER"])

    def test_the_gable_s_columns_have_one_width_and_fill_the_end_walls_gap(self):
        posts, gym = plan("gable")["posts"]["u"], plan("gym")
        self.assertEqual(len(posts) - 1, 23)
        self.assertEqual(len(plan("gable")["lower"]), 23)
        for a, b in pairwise(posts):
            self.assertAlmostEqual(b - a, 1.217, delta=0.04)
        (_, east), (west, _) = gym["end_walls"]["u"]
        self.assertEqual((posts[0], posts[-1]), (east, west))
        middle = (posts[11] + posts[12]) / 2
        self.assertAlmostEqual(middle, gym["roof"]["ridge"]["u"], delta=0.03)

    def test_the_gymnasium_s_roof_lies_on_its_pillars(self):
        g = plan("gym")
        r, (east, west) = g["roof"], g["roof"]["u"]
        self.assertAlmostEqual((east + west) / 2, r["ridge"]["u"], delta=0.03)
        eave = r["ridge"]["z"] - r["slope"] * (r["ridge"]["u"] - east)
        self.assertTrue(0 < eave - r["thick"] - g["pillars"]["cap"]["top"] < 0.2)
        for a, b in pairwise(g["pillars"]["s"]):
            self.assertAlmostEqual(a - b, 7.68, delta=0.1)

    def test_the_link_closes_the_way_between_the_gymnasium_and_the_middle_block(self):
        south, north = plan("link")["block"]["s"]
        self.assertLess(south, plan("middle")["block"]["s"][1])
        self.assertGreater(north, plan("gym")["end_walls"]["south"])


class OldMeshes(unittest.TestCase):
    AREA = json.loads((HERE / "footprint.json").read_text())["supersede"]["volumes"]

    def test_only_the_old_building_goes_by_name(self):
        for name in self.AREA[0]["meshes"]:
            self.assertRegex(name, r"^WS(158|160|161)_(Panzer|letters_ATHLETIC$|gooseneck_)")

    def test_the_quads_leave_the_new_building(self):
        volumes = json.loads((QUADS / "footprint.json").read_text())["supersede"]["volumes"]
        scripted = [v for v in volumes if v["name"].endswith("_scripted")]
        kept = [v for v in scripted if any("Chapin_Hall" in k for k in v["keep"])]
        self.assertGreaterEqual(len(kept), 2)
        for v in kept:
            self.assertTrue(any(re.search(k, "SW_Panzer_center_front_walls") for k in v["keep"]))


if __name__ == "__main__":
    unittest.main()
