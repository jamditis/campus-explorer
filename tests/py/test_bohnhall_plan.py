"""Bohn Hall's plan files: every part has its plan and its module, the numbers fit each other and
the module of the grid, the names keep the area's rules and the old building goes."""

import json
import math
import re
import unittest
from itertools import pairwise

from bohnhall_parts import HERE, NAMES, ROOT, made, plan

from bohnhall.materials import MATERIALS  # isort: skip

MODULE, PIER, STOREY = 3.657, 0.331, 2.606


def shell(name, label):
    return next(q for q in plan(name)["shells"] if q["label"] == label)


class Parts(unittest.TestCase):
    def test_each_part_has_one_plan_entry_that_builds(self):
        self.assertEqual({p.stem for p in HERE.glob("*.json")} - {"footprint"}, set(NAMES))
        listed = re.findall(r'^    "(\w+)": \1,$', (HERE / "model.py").read_text(), re.M)
        self.assertEqual(set(listed), set(NAMES))  # model.py itself needs Blender
        for name in NAMES:
            with self.subTest(name):
                p = plan(name)
                self.assertEqual((p["name"], p["style"]), (name, "bohn_hall"))
                self.assertEqual(p["frame"], plan("tower")["frame"])
                self.assertTrue(p["evidence"] and p["unverified"])
        self.assertAlmostEqual(math.hypot(*plan("tower")["frame"]["toward"]), 1.0, places=5)

    def test_names_and_materials_are_known(self):
        used = set()
        for name in NAMES:
            labels = [label for label, *_ in made(name)]
            self.assertEqual(len(labels), len(set(labels)), name)
            for label, pieces, rods in made(name):
                self.assertLessEqual(len("SW_Bohn_Hall_" + name + label), 63, label)
                used |= {k.split()[-1] for k, _ in pieces} | {r[0] for r in rods}
        self.assertEqual(used, set(MATERIALS))

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        labels = [name + label for name in NAMES for label, *_ in made(name)]
        end = "_UNVERIFIED"
        self.assertEqual(
            {label.removesuffix(end) for label in labels if label.endswith(end)},
            {
                "dining_block",
                "entrance_corner_column",
                "entrance_south_run",
                "northwing_east_wall_south",
                "northwing_lower_walls",
                "northwing_north_wall",
                "rooftop_plant",
                "southwing_lower_walls",
                "southwing_south_west_corner",
                "southwing_stair_house_foot",
                "terrace_lower_wall",
                "tower_ground_floor",
                "tower_lower_walls",
                "tower_north_bay",
            },
        )

    def test_the_text_of_a_plan_names_its_unverified_parts(self):
        for name in NAMES:
            for label, *_ in made(name):
                if label.endswith("_UNVERIFIED"):
                    with self.subTest(name + label):
                        word = label.removesuffix("_UNVERIFIED")[1:]
                        self.assertIn(word, plan(name)["unverified"])

    def test_the_style_is_registered(self):
        text = (ROOT / "blender/scripted/building.py").read_text()
        self.assertIn('"bohn_hall": bohn_hall.build,', text)


class Places(unittest.TestCase):
    def test_the_grids_keep_one_module(self):
        for name, label, side in (
            ("tower", "_high_body", "west"),
            ("tower", "_high_body", "grid"),
            ("tower", "_high_body", "block"),
            ("southwing", "_body", "grid"),
            ("northwing", "_court_grid", "west"),
            ("dining", "_west_front", "west"),
        ):
            with self.subTest(name + label):
                q = next(w for w in shell(name, label)["windows"] if w["side"] == side)
                at = sorted(q["at"])
                for a, b in at:
                    self.assertAlmostEqual(b - a, MODULE - PIER, delta=0.002)
                for (_, a), (b, _) in pairwise(at):
                    self.assertAlmostEqual(b - a, PIER, delta=0.002)

    def test_the_storeys_of_all_wings_are_equal(self):
        rows = {n: plan(n)["rows"] for n in ("tower", "southwing", "northwing")}
        for name, of in rows.items():
            self.assertEqual({r["step"] for r in of.values()}, {STOREY}, name)
        top = rows["tower"]["main"]["top"]
        self.assertAlmostEqual(top - rows["northwing"]["court"]["top"], 3 * STOREY, delta=0.08)
        south = top - rows["southwing"]["south"]["top"]
        self.assertAlmostEqual(south, 6 * STOREY, delta=0.01)

    def test_the_columns_stand_under_the_piers_of_the_west_end(self):
        west = next(w for w in shell("tower", "_high_body")["windows"] if w["side"] == "west")
        edges = [v for at in west["at"] for v in at]
        first = [u for s, u in plan("entrance")["columns"]["at"] if s[0] == 0.52]
        self.assertEqual(len(first), 4)
        for (_, a), (b, _) in pairwise(first):
            self.assertAlmostEqual(min(abs(a - v) for v in edges), 0, delta=0.005)
            self.assertAlmostEqual(min(abs(b - v) for v in edges), 0, delta=0.005)
        self.assertEqual(
            [w["text"] for w in plan("entrance")["letters"]["words"]], ["BOHN", "HALL"]
        )

    def test_the_block_hangs_over_the_south_wing(self):
        band = shell("tower", "_hanging_band")
        self.assertGreater(band["z"][0], shell("southwing", "_body")["z"][1] + 0.4)

    def test_the_door_of_the_dining_wing_stands_beside_its_sunken_bed(self):
        d = plan("dining")
        door = next(q for q in shell("dining", "_west_front")["patches"] if q["what"] == "door")
        self.assertLessEqual(door["at"][1], d["wing_walls"]["u"][0][0])
        self.assertAlmostEqual(door["z"][0], 136.0, delta=0.05)


class OldMeshes(unittest.TestCase):
    AREA = json.loads((HERE / "footprint.json").read_text())

    def test_only_the_old_building_goes(self):
        by_name, by_ring = self.AREA["supersede"]["volumes"]
        for name in by_name["meshes"]:
            self.assertRegex(name, r"^(TK|TP|VW|WD)_Bohn_")
        (keep,) = by_ring["keep"]
        self.assertTrue(re.search(keep, "SW_Bohn_Hall_dining_west_front"))
        self.assertTrue(re.search(keep, "WF_east_dorm_LiDAR_terrain_patch_UNVERIFIED"))
        self.assertFalse(re.search(keep, "WI_joint"))

    def test_the_hall_has_tiles_of_its_own_and_no_ground(self):
        self.assertTrue(self.AREA["own_tiles"] and self.AREA["own_tiles_why"])
        self.assertNotIn("footprint", self.AREA)


if __name__ == "__main__":
    unittest.main()
