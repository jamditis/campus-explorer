"""Stone Hall's plan files: every part has its plan and its module, the numbers are the measured
ones and fit each other and the ground, the names keep the area's rules and the old hall goes."""

import json
import math
import re
import unittest
from itertools import pairwise

from stonehall_parts import HERE, NAMES, ROOT, made, plan

from stonehall import walls  # isort: skip
from stonehall.materials import MATERIALS  # isort: skip


def world(s, u):
    (x, y), (c, n) = plan("slab")["frame"].values()
    return x + c * s - n * u, y + n * s + c * u


class Parts(unittest.TestCase):
    def test_each_part_has_one_plan_entry_that_builds(self):
        self.assertEqual({p.stem for p in HERE.glob("*.json")} - {"footprint"}, set(NAMES))
        listed = re.findall(r'^    "(\w+)": \1,$', (HERE / "model.py").read_text(), re.M)
        self.assertEqual(set(listed), set(NAMES))  # model.py itself needs Blender
        for name in NAMES:
            with self.subTest(name):
                p = plan(name)
                self.assertEqual((p["name"], p["style"]), (name, "stone_hall"))
                self.assertEqual(p["frame"], plan("slab")["frame"])
                self.assertTrue(p["evidence"] and p["unverified"])
        self.assertAlmostEqual(math.hypot(*plan("slab")["frame"]["toward"]), 1.0, places=5)

    def test_names_and_materials_are_known(self):
        used = set()
        for name in NAMES:
            labels = [label for label, *_ in made(name)]
            self.assertEqual(len(labels), len(set(labels)), name)
            for label, pieces, rods in made(name):
                self.assertLessEqual(len("SW_Stone_Hall_" + name + label), 63, label)
                used |= {k.split()[-1] for k, _ in pieces} | {r[0] for r in rods}
        self.assertEqual(used, set(MATERIALS))

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        end = "_UNVERIFIED"
        labels = [(name, label) for name in NAMES for label, *_ in made(name)]
        found = {(name, at.removesuffix(end)) for name, at in labels if at.endswith(end)}
        self.assertEqual(
            found,
            {
                ("eastblock", "_front"),
                ("eastblock", "_terrace_guard"),
                ("lounge", "_third_bar"),
                ("northwest", "_west_wall"),
                ("rooftop", "_machines"),
                ("slab", "_east_front"),
                ("slab", "_north_end"),
                ("slab", "_south_end"),
                ("stairwell", "_end"),
            },
        )
        for name, label in found:
            self.assertIn(label[1:].replace("_", " "), plan(name)["unverified"])

    def test_the_style_is_registered(self):
        text = (ROOT / "blender/scripted/building.py").read_text()
        self.assertIn('"stone_hall": stone_hall.build,', text)


class Measured(unittest.TestCase):
    def test_the_frame_puts_the_hall_where_the_scan_has_it(self):
        for (s, u), (x, y) in (((0, -0.1), (167.04, 302.64)), ((94.14, 13.05), (141.89, 210.97))):
            for a, b in zip(world(s, u), (x, y), strict=True):
                self.assertAlmostEqual(a, b, delta=0.03)

    def test_the_roofs_have_the_scan_s_heights(self):
        for name, sheet, edge in (("slab", 143.15, 143.24), ("lounge", 140.51, 140.65)):
            r = plan(name)["roof"]
            self.assertAlmostEqual(r["sheet"], sheet, delta=0.03)
            self.assertAlmostEqual(r["z"][1], edge, delta=0.03)
        self.assertAlmostEqual(plan("eastblock")["roof"]["sheet"], 140.5, delta=0.03)

    def test_the_upper_windows_reach_the_soffit_and_the_lower_ones_stand_below(self):
        kinds, r = plan("slab")["g"]["kinds"], plan("slab")["roof"]
        for kind in ("unit", "narrow"):
            self.assertTrue(0 < kinds[kind]["z"][1] - r["board"][0] < 0.05)
        self.assertEqual(kinds["low"]["z"][1], kinds["low_narrow"]["z"][1])
        self.assertAlmostEqual(kinds["unit"]["z"][0] - kinds["low"]["z"][1], 1.34, delta=0.05)

    def test_the_windows_of_a_wall_stand_clear_of_each_other(self):
        for block in plan("slab")["blocks"]:
            for things in block["sides"].values():
                places = {}
                for band in things.get("bands", ()):
                    places.setdefault(band["kind"], []).extend(walls.row(*band["row"]))
                for w in things.get("windows", ()):
                    places.setdefault(w["kind"], []).append(w["at"])
                upper = places.get("unit", []) + places.get("narrow", [])
                lower = places.get("low", []) + places.get("low_narrow", [])
                for of in ("doors", "recesses", "stairs"):
                    lower += [d["at"] for d in things.get(of, ())]
                upper += [d["at"] for d in things.get("stairs", ())]
                for row in (upper, lower):
                    for (_, a), (b, _) in pairwise(sorted(row)):
                        self.assertGreater(b - a, 0.3, block["label"])

    def test_the_low_roofs_edge_follows_the_scan(self):
        top = dict(plan("northwest")["edge"]["top"])
        self.assertAlmostEqual(top[22.4], 140.58, delta=0.03)
        self.assertAlmostEqual(top[28.0], 140.1, delta=0.03)
        self.assertAlmostEqual(top[37.24], 140.42, delta=0.05)


class Doors(unittest.TestCase):
    def test_the_entrance_is_level_with_the_walk(self):
        # the ground before it lies at 136.79 (2023 laser scan)
        self.assertTrue(0 < plan("lounge")["entrance"]["z"][0] - 136.79 < 0.1)
        self.assertTrue(0 < plan("lounge")["north"]["doors"]["z"][0] - 136.85 < 0.1)

    def test_both_landings_lie_at_their_doors(self):
        north, south = plan("stoops")["stoops"]
        front = plan("slab")["blocks"][0]["sides"]["west"]
        (door,), (recess,) = front["doors"], front["recesses"]
        for t, d in ((north, door), (south, recess)):
            self.assertLessEqual(t["landing"][0], d["at"][1] - 0.7)
            self.assertAlmostEqual(t["top"], d["z"][0], delta=0.06)
            rise = (t["top"] - t["ground"]) / t["risers"]
            self.assertTrue(0.12 < rise < 0.19, rise)
        self.assertGreater(south["inner"]["u"][1], 1.2 + recess["deep"] - 0.05)

    def test_the_letters_stand_on_the_blank_wall(self):
        p = plan("lounge")
        s, z = p["letters"]["s"], p["letters"]["z"]
        self.assertEqual(p["letters"]["text"], "STONE HALL")
        self.assertTrue(p["entrance"]["s"][1] < s[0] < s[1] < p["slits"]["s"][0])
        self.assertAlmostEqual(z[1] - z[0], 0.27, delta=0.01)


class OldMeshes(unittest.TestCase):
    AREA = json.loads((HERE / "footprint.json").read_text())

    def test_only_the_old_building_goes(self):
        by_name, by_ring, _ = self.AREA["supersede"]["volumes"]
        for name in by_name["meshes"]:
            self.assertRegex(name, r"^(TI|TQ|WM|WS446)_Stone_")
        (keep,) = by_ring["keep"]
        self.assertTrue(re.search(keep, "SW_Stone_Hall_slab_west_front"))
        self.assertTrue(re.search(keep, "QW_DTM_north_edge_ramp_UNVERIFIED"))
        self.assertFalse(re.search(keep, "CELS east side (plan LiDAR 2017; details UNVERIFIED)"))

    def test_the_ring_holds_the_hall_and_ends_before_the_science_building(self):
        ring = self.AREA["supersede"]["volumes"][1]["ring"]
        (x, y), (c, n) = plan("slab")["frame"].values()
        along = [(a - x) * c + (b - y) * n for a, b in ring]
        self.assertLess(min(along), -1)
        self.assertTrue(95 < max(along) < 100)  # its east side begins at s 105

    def test_the_ground_opens_inside_the_basement_stair_s_walls(self):
        p = plan("stairwell")
        well = self.AREA["supersede"]["volumes"][2]
        (x, y), (c, n) = p["frame"].values()
        ring = [((a - x) * c + (b - y) * n, (b - y) * c - (a - x) * n) for a, b in well["ring"]]
        (inner, outer), stair, end = p["walls"], p["stair"], p["end"]
        for s, u in ring:
            on_wall = [w for w in (inner, outer) if w["u"][0] < u < w["u"][1]]
            self.assertEqual(len(on_wall), 1, (s, u))
            on_step = stair["s"][0] < s < stair["flights"][0]["from"]
            self.assertTrue(on_step or end["s"][0] < s < end["s"][1], (s, u))

    def test_the_basement_stair_goes_down_in_even_steps(self):
        flights = plan("stairwell")["stair"]["flights"]
        for f, after in zip(flights, [*flights[1:], None], strict=True):
            self.assertTrue(0.15 < (f["z"][0] - f["z"][1]) / f["risers"] < 0.19)
            if after:
                self.assertEqual(after["z"][0], f["z"][1])
                self.assertGreater(after["from"] - f["from"] - (f["risers"] - 1) * f["tread"], 0.9)

    def test_the_hall_has_tiles_of_its_own_and_no_ground(self):
        self.assertTrue(self.AREA["own_tiles"] and self.AREA["own_tiles_why"])
        self.assertNotIn("footprint", self.AREA)


if __name__ == "__main__":
    unittest.main()
