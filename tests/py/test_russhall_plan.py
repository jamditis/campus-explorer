"""Russ Hall's plan files: every part has its plan and its module, the numbers fit each other, the
names keep the area's rules and the old hall goes."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).parents[2] / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

from russhall import annex, bay, fronts, roof, south, towers  # noqa: E402
from russhall.materials import MATERIALS  # noqa: E402

HERE = SCRIPTED / "russhall"
MODULES = {
    "fronts": fronts,
    "bay": bay,
    "roof": roof,
    "towers": towers,
    "south": south,
    "annex": annex,
}
PLANS = {n: json.loads((HERE / f"{n}.json").read_text())["buildings"] for n in MODULES}
PLAN = {n: b[0] for n, b in PLANS.items()}


class Parts(unittest.TestCase):
    def test_each_part_has_one_plan_entry_that_builds(self):
        for name, module in MODULES.items():
            with self.subTest(name):
                self.assertEqual([b["name"] for b in PLANS[name]], [name])
                self.assertEqual(PLAN[name]["style"], "russ_hall")
                self.assertEqual(PLAN[name]["frame"], PLAN["fronts"]["frame"])
                self.assertTrue(PLAN[name]["evidence"] and PLAN[name]["unverified"])
                self.assertIsInstance(module.parts(PLAN[name]), list)

    def test_names_and_materials_are_known(self):
        for name, module in MODULES.items():
            labels = []
            for label, pieces, rods in module.parts(PLAN[name]):
                labels.append(label)
                self.assertLessEqual(len("SW_Russ_Hall_" + name + label), 63, label)
                for key in [k for k, _ in pieces] + [r[0] for r in rods]:
                    self.assertIn(key.split()[-1], MATERIALS, label)
            self.assertEqual(len(labels), len(set(labels)), name)

    def test_the_style_is_registered(self):
        text = (SCRIPTED / "building.py").read_text()
        self.assertIn('"russ_hall": russ_hall.build,', text)


class Numbers(unittest.TestCase):
    def test_the_hall_is_the_same_on_both_sides_of_its_axis(self):
        f = PLAN["fronts"]
        two = 2 * f["axis"]["s"]
        west, east = f["west_wing"]["s"], f["east_wing"]["s"]
        self.assertAlmostEqual(west[1] + east[0], two, delta=0.03)
        self.assertAlmostEqual(sum(f["west_wing"]["u"]) / 2, f["axis"]["u"], delta=0.02)
        # the photographs have these two walls nearer the axis than their mirror images
        self.assertTrue(0.15 < two - west[0] - east[1] < 0.3)
        self.assertTrue(0.05 < sum(f["centre"]["u"]) / 2 - f["axis"]["u"] < 0.2)

    def test_windows_keep_clear_of_each_other_and_of_the_corners(self):
        f = PLAN["fronts"]
        north, centre = f["north"]["centre"], f["centre"]["s"]
        half = north["wide"] / 2
        self.assertGreater(north["at"][0] - half, centre[0])
        self.assertLess(north["at"][-1] + half, centre[1])
        for a, b in zip(north["at"], north["at"][1:], strict=False):
            self.assertGreater(b - a, 2 * half + 0.5)

    def test_each_storey_lies_between_its_string_courses(self):
        f = PLAN["fronts"]
        rows, strings = f["rows"], f["strings"]
        self.assertLessEqual(rows["ground"][1], strings["second"][0])
        self.assertLessEqual(strings["second"][1], rows["second"][0])
        self.assertLess(rows["second"][1], strings["third"][0])
        self.assertLessEqual(strings["third"][1], rows["third"][0])
        self.assertLess(rows["third"][1], f["soffit"])

    def test_a_wing_s_planes_meet_in_its_ridge(self):
        wings = PLAN["roof"]["wings"]
        for side, ridge in zip(("west", "east"), wings["ridge_s"], strict=True):
            low, high = wings[side]["s"]
            self.assertAlmostEqual((low + high) / 2, ridge, delta=0.05)
            top = wings["at"] + wings["slope"] * (high - low) / 2
            self.assertAlmostEqual(top, wings["ridge"], delta=0.03)

    def test_the_roof_has_fifteen_dormers(self):
        d = PLAN["roof"]["dormers"]
        count = sum(len(d[k]["s"]) for k in ("north_hips", "south_hips", "south", "north_small"))
        self.assertEqual(count + len(d["west"]["u"]) + len(d["east"]["u"]), 15)

    def test_the_towers_stand_on_the_south_wall(self):
        t, f = PLAN["towers"], PLAN["fronts"]
        half = t["shaft"]["half"]
        for s, u in t["centres"]:
            self.assertLess(u - half, f["centre"]["u"][0])
            self.assertLess(f["centre"]["u"][0], u + half)
            self.assertTrue(f["centre"]["s"][0] - 1 < s < f["centre"]["s"][1] + 1)
        ledge = PLAN["south"]["basement_ledge"]["s"]
        self.assertAlmostEqual(ledge[0], t["centres"][0][0] + half, delta=0.01)
        self.assertAlmostEqual(ledge[1], t["centres"][1][0] - half, delta=0.01)

    def test_the_bow_ends_on_the_annex_s_west_wall(self):
        a = PLAN["annex"]
        (s, u), radius, bow = a["bow"]["centre"], a["bow"]["radius"], a["bow"]["u"]
        self.assertAlmostEqual(s - radius, a["bow"]["front"], delta=0.01)
        for end in bow:
            reach = ((a["outline"]["s"][0] - s) ** 2 + (end - u) ** 2) ** 0.5
            self.assertAlmostEqual(reach, radius, delta=0.15)


class OldHall(unittest.TestCase):
    VOLUMES = json.loads((HERE / "footprint.json").read_text())["supersede"]["volumes"]

    def test_only_the_old_hall_goes_by_name(self):
        for name in self.VOLUMES[0]["meshes"]:
            self.assertRegex(name, r"^(RUSSF_|WS132_Russ_Hall_)")
            self.assertNotRegex(name, r"court_paving|terrace|walk|bed")

    def test_the_ring_takes_nothing_but_the_piece_in_chapins_mesh(self):
        keep = re.compile(self.VOLUMES[1]["keep"][0])
        self.assertIsNone(keep.search("CHAPF_gable_bay_UNVERIFIED stucco"))
        for other in ("SW_ground_quads", "Footpaths_OSM", "RUSSF_court_paving_concrete", "tree"):
            self.assertIsNotNone(keep.search(other))


if __name__ == "__main__":
    unittest.main()
