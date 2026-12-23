"""Chapin Hall's plan files: every part has its plan and its module, the numbers fit each other, the
names keep the area's rules and the old hall goes."""

import json
import math
import re
import sys
import unittest
from itertools import pairwise
from pathlib import Path

SCRIPTED = Path(__file__).parents[2] / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

from chapinhall import (  # noqa: E402
    belltower,
    entrance,
    gable,
    halfround,
    hall,
    lowwings,
    middle,
    recital,
    roofs,
    stairblock,
    towers,
)
from chapinhall.materials import MATERIALS  # noqa: E402

HERE = SCRIPTED / "chapinhall"
MODULES = {
    "hall": hall,
    "gable": gable,
    "roofs": roofs,
    "towers": towers,
    "middle": middle,
    "entrance": entrance,
    "halfround": halfround,
    "lowwings": lowwings,
    "recital": recital,
    "stairblock": stairblock,
    "belltower": belltower,
}
PLANS = {n: json.loads((HERE / f"{n}.json").read_text())["buildings"] for n in MODULES}
PLAN = {n: b[0] for n, b in PLANS.items()}


def landing(name):
    """The height that the quads' plan gives the head of a flight."""
    plan = json.loads((SCRIPTED / "quads/college_avenue_south.json").read_text())
    return next(f for f in plan["fences"] if f["name"] == name)["foot"][-1]


class Parts(unittest.TestCase):
    def test_each_part_has_one_plan_entry_that_builds(self):
        self.assertEqual({p.stem for p in HERE.glob("*.json")} - {"footprint"}, set(MODULES))
        for name, module in MODULES.items():
            with self.subTest(name):
                self.assertEqual([b["name"] for b in PLANS[name]], [name])
                self.assertEqual(PLAN[name]["style"], "chapin_hall")
                self.assertEqual(PLAN[name]["frame"], PLAN["hall"]["frame"])
                self.assertTrue(PLAN[name]["evidence"] and PLAN[name]["unverified"])
                self.assertIsInstance(module.parts(PLAN[name]), list)

    def test_names_and_materials_are_known(self):
        for name, module in MODULES.items():
            labels = []
            for label, pieces, rods in module.parts(PLAN[name]):
                labels.append(label)
                self.assertLessEqual(len("SW_Chapin_Hall_" + name + label), 63, label)
                for key in [k.split()[-1] for k, _ in pieces] + [r[0] for r in rods]:
                    self.assertIn(key, MATERIALS, label)
            self.assertEqual(len(labels), len(set(labels)), name)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        labels = [n + label for n, m in MODULES.items() for label, *_ in m.parts(PLAN[n])]
        self.assertEqual(
            {
                label.removesuffix("_UNVERIFIED")
                for label in labels
                if label.endswith("_UNVERIFIED")
            },
            {
                "belltower_belvedere_far_sides",
                "belltower_north_blocks",
                "hall_north_bay",
                "lowwings_passage",
                "lowwings_terrace_seats",
                "middle_link_east_end",
                "middle_service_block",
                "middle_yard_door",
                "recital_walls",
                "roofs_connector_walls",
                "roofs_south_brackets",
                "towers_stair",
            },
        )

    def test_the_style_is_registered(self):
        text = (SCRIPTED / "building.py").read_text()
        self.assertIn('"chapin_hall": chapin_hall.build,', text)


class OldHall(unittest.TestCase):
    def test_windows_keep_clear_of_each_other_and_of_the_gable(self):
        h, g = PLAN["hall"], PLAN["gable"]
        south, north = h["axes"]["east"]["south_half"], h["axes"]["east"]["north_half"]
        self.assertEqual((len(south), len(north), len(h["axes"]["west"])), (7, 7, 13))
        for row in (south, north, h["axes"]["west"][::-1]):
            for a, b in pairwise(row):
                self.assertLess(a[0], a[1])
                self.assertGreater(b[0] - a[1], 0.6)
        self.assertGreater(south[0][0], h["walls"]["s"][0])
        self.assertLess(south[-1][1], g["wall"]["s"][0])
        self.assertGreater(north[0][0], g["wall"]["s"][1])
        self.assertLess(north[-1][1], h["walls"]["s"][1])

    def test_each_storey_lies_between_its_strings(self):
        h = PLAN["hall"]
        rows = h["rows"]["east"]
        table, string = ([z for _, z in h[k]["profile"]] for k in ("water_table", "string"))
        self.assertLess(rows["cellar"][1], min(table))
        self.assertLess(max(table), rows["first"][0] - h["sill"]["high"])
        self.assertLess(h["blind_arch"]["top"], min(string))
        self.assertLess(max(string) - 0.03, rows["second"][0])
        for side in h["rows"].values():
            self.assertLess(side["third"][1], h["eave"]["z"])

    def test_the_gable_is_the_same_on_both_sides_of_its_axis(self):
        g = PLAN["gable"]
        two = 2 * g["axis"]
        for a, b in (g["bay"]["at"], g["first"]["at"], g["wall"]["s"]):
            self.assertAlmostEqual(a + b, two, delta=0.11)
        for at in (g["portal"]["at"], g["centre"]["at"], g["quatrefoil"]["at"][0]):
            self.assertAlmostEqual(at, g["axis"], delta=0.03)
        self.assertAlmostEqual(PLAN["roofs"]["cross"]["ridge"]["s"], g["axis"], delta=0.06)

    def test_the_roof_s_planes_meet_in_its_ridge(self):
        r = PLAN["roofs"]["main"]
        (s0, s1), (u0, u1) = r["eave"]["s"], r["eave"]["u"]
        low, slope, ridge = r["eave"]["z"], r["slope"], r["ridge"]
        self.assertAlmostEqual((u0 + u1) / 2, ridge["u"], delta=0.03)
        self.assertAlmostEqual(low + slope * (u1 - u0) / 2, ridge["z"], delta=0.05)
        for run in (ridge["s"][0] - s0, s1 - ridge["s"][1]):
            self.assertAlmostEqual(low + slope * run, ridge["z"], delta=0.1)
        self.assertEqual(r["eave"], PLAN["hall"]["eave"])

    def test_the_dormers_stand_in_one_step_and_on_the_roof(self):
        r = PLAN["roofs"]
        d = r["dormers"]
        for a, b in pairwise(d["west"]["s"]):
            self.assertAlmostEqual(b - a, 3.885, delta=0.06)
        # each window's foot stands a little over the tiles before it
        e, slope, foot = r["main"]["eave"], r["main"]["slope"], d["window"]["z"][0]
        for run in (
            e["u"][1] - d["west"]["front"],
            d["east"]["front"] - e["u"][0],
            e["s"][1] - d["north"]["front"],
        ):
            self.assertAlmostEqual(e["z"] + slope * run, foot, delta=0.35)
            self.assertLess(e["z"] + slope * run, d["ridge"])

    def test_the_small_towers_are_square_with_the_apex_in_the_middle(self):
        for name in ("stair", "middle", "north"):
            tower = PLAN["towers"][name]
            for (low, high), at in zip(
                (tower["eave"]["s"], tower["eave"]["u"]), tower["apex"], strict=False
            ):
                self.assertAlmostEqual((low + high) / 2, at, delta=0.1, msg=name)


class MusicSchool(unittest.TestCase):
    def test_the_doors_stand_on_the_landing_of_the_steps(self):
        e = PLAN["entrance"]
        for side in ("south", "north"):
            top = landing(f"sw guard of the music school steps, {side}")
            self.assertAlmostEqual(e["doors"]["z"][0], top, delta=0.01)
        for a, b in e["doors"]["pairs"]:
            self.assertTrue(e["frame_s"][0] < a < b < e["frame_s"][1])

    def test_the_half_round_s_arc_meets_its_south_wall(self):
        h = PLAN["halfround"]
        angle = math.degrees(
            math.asin((h["south_wall"]["rim"] - h["centre"][0]) / h["radius"]["rim"])
        )
        for window in h["openings"]["windows"]:
            self.assertGreater(window["degrees"][0], angle)
            self.assertGreater(window["z"][0], h["foot"])
            self.assertLess(window["z"][1], h["fascia"][0])

    def test_the_half_round_goes_round_the_hall_s_corner_to_the_bay(self):
        h, hall_plan = PLAN["halfround"], PLAN["hall"]
        (s, u), (end_s, end_u) = h["east_end"]["rim"]
        reach = math.hypot(s - h["centre"][0], u - h["centre"][1])
        self.assertAlmostEqual(reach, h["radius"]["rim"], delta=0.05)
        angle = math.degrees(math.atan2(s - h["centre"][0], u - h["centre"][1]))
        self.assertAlmostEqual(angle, h["arc_ends"][1], delta=0.5)
        self.assertAlmostEqual(end_u, hall_plan["bay"]["u"][1], delta=0.01)
        self.assertTrue(hall_plan["bay"]["s"][0] < end_s < hall_plan["bay"]["s"][1])
        # the wing hides the hall's north wall as far as the bay: no window of the first row there
        for _, high in hall_plan["axes"]["north_first_row"]:
            self.assertLess(high, hall_plan["bay"]["u"][0])
        self.assertGreater(hall_plan["rows"]["north"]["second"][0], h["fascia"][1])

    def test_the_glass_box_stands_behind_its_ledge_under_its_rim(self):
        m = PLAN["middle"]
        box, ledge = m["glass_box"], m["ledge"]
        self.assertLess(box["north"], ledge["north"])
        self.assertLess(box["west"], ledge["west"])
        self.assertTrue(ledge["z"] < box["z"][0] < box["z"][1] < m["rim"])
        for a, b in [*pairwise(box["posts_north_u"]), *pairwise(box["posts_west_s"])]:
            self.assertAlmostEqual(b - a, 1.2, delta=0.06)

    def test_the_tower_steps_back_storey_by_storey(self):
        t = PLAN["belltower"]
        walls = [t["base"], t["middle"], t["upper"]]
        for low, high in pairwise(walls):
            self.assertLess(low["south"], high["south"])
            self.assertGreater(low["west"], high["west"])
        for low, high in pairwise(t["cornices"]):
            self.assertLess(low["z"][1], high["z"][0])
        slab, piers = t["belvedere"]["slab"], t["belvedere"]["piers"]
        for axis in ("s", "u"):
            self.assertLess(slab[axis][0], piers[axis][0])
            self.assertGreater(slab[axis][1], piers[axis][1])
            self.assertAlmostEqual(sum(slab[axis]), sum(piers[axis]), delta=0.1)

    def test_the_arched_windows_stand_in_the_middle_between_the_blocks(self):
        t = PLAN["belltower"]
        for key in ("south_u", "west_s"):
            blocks = t["blocks"][key]
            middle = (blocks[0] + blocks[-1]) / 2
            self.assertAlmostEqual(sum(t["arched"][key]) / 2, middle, delta=0.03)
            for a, b in pairwise(blocks):
                self.assertAlmostEqual(abs(b - a), 2.63, delta=0.12)
        # their foot is hidden: the glass goes down behind the cornice's edge
        self.assertLess(t["arched"]["z"][0], t["cornices"][1]["z"][1])
        self.assertLess(t["blocks"]["z"] + 0.15, t["cornices"][2]["z"][0])

    def test_the_dome_rises_from_the_slab_to_the_lantern(self):
        t = PLAN["belltower"]
        dome, lantern = t["dome"], t["lantern"]
        half = (dome["s"][1] - dome["s"][0]) / 2
        self.assertAlmostEqual(half - dome["profile"][-1][0], lantern["half"], delta=0.02)
        self.assertGreater(dome["profile"][0][1], t["belvedere"]["slab"]["z"][1])
        steep = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in pairwise(dome["profile"])]
        self.assertEqual(steep, sorted(steep, reverse=True))  # round outward all the way up
        self.assertLess(dome["profile"][-1][1], lantern["slab"]["z"][0])

    def test_the_recital_hall_s_roof_reaches_its_ridge(self):
        r = PLAN["recital"]["roof"]
        run = r["ridge"]["u"] - r["eave"]["east_u"]
        self.assertAlmostEqual(r["eave"]["z"] + r["slope"] * run, r["ridge"]["z"], delta=0.05)


class OldMeshes(unittest.TestCase):
    VOLUMES = json.loads((HERE / "footprint.json").read_text())["supersede"]["volumes"]

    def test_only_the_old_hall_goes_by_name(self):
        for name in self.VOLUMES[0]["meshes"]:
            self.assertRegex(name, r"^(CHAPF_|WS1(05|07|08|22|23|24)_Chapin_|WS119_coping$)")
            self.assertNotRegex(name, r"plaza|bed|walk|gable_bay")

    def test_the_ring_takes_nothing_but_its_mesh(self):
        (gable_bay,) = (re.compile(v["keep"][0]) for v in self.VOLUMES[1:])
        self.assertIsNone(gable_bay.search("CHAPF_gable_bay_UNVERIFIED MSU_roof_tile_plain_red"))
        for other in ("SW_ground_quads", "Footpaths_OSM", "RUSSF_centre_UNVERIFIED", "tree"):
            self.assertIsNotNone(gable_bay.search(other))

    def test_the_gable_s_ring_leaves_russ_hall_s_front(self):
        frame = PLAN["hall"]["frame"]
        (x, y), (dx, dy) = frame["origin"], frame["toward"]
        for at in self.VOLUMES[1]["ring"]:
            s = (at[0] - x) * dx + (at[1] - y) * dy
            u = (at[1] - y) * dx - (at[0] - x) * dy
            self.assertTrue(-31.1 < s < 53.1 and -2.1 < u < 38.1)


if __name__ == "__main__":
    unittest.main()
