"""Dickson Hall's plan files: the parts agree on the measured frame, grid and heights, every opening
stands inside its wall and clear of the next, and the old hall's meshes are named exactly."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import supersede  # noqa: E402
from dicksonhall import east, ends, entrance, materials, portal, roof, west  # noqa: E402
from facade.lines import frame  # noqa: E402

FOLDER = SCRIPTED / "dicksonhall"
MODULES = {
    "west": west,
    "entrance": entrance,
    "ends": ends,
    "east": east,
    "portal": portal,
    "roof": roof,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
WEST, ENTRANCE, ENDS, EAST, PORTAL, ROOF = PLANS.values()
BUDGET = 130_000


def centre(bays, i):
    return bays["first"] + i * bays["step"]


def spans_apart(test, spans, inside, gap=0.05):
    """The spans follow each other with room between them and lie inside the wall."""
    ordered = sorted(tuple(sorted(s)) for s in spans)
    test.assertGreaterEqual(ordered[0][0], inside[0])
    test.assertLessEqual(ordered[-1][1], inside[1])
    for a, b in zip(ordered, ordered[1:], strict=False):
        test.assertGreater(b[0] - a[1], gap)


class Frame(unittest.TestCase):
    def test_every_part_has_the_same_frame_style_and_its_sources(self):
        for name, plan in PLANS.items():
            with self.subTest(name):
                self.assertEqual(plan["name"], name)
                self.assertEqual(plan["style"], "dickson_hall")
                self.assertEqual(plan["frame"], WEST["frame"])
                self.assertTrue(plan["evidence"] and plan["unverified"])

    def test_the_frame_stands_on_the_west_wing(self):
        """The four corners of the west wing in the model, from the walls fitted to the scan."""
        at = frame(WEST)
        for (s, u), (x, y) in {
            (0, 0): (-176.03, 159.09),
            (80.4, 0): (-181.96, 78.91),
            (80.4, 18.056): (-163.95, 77.58),
            (0, 18.056): (-158.02, 157.76),
        }.items():
            px, py, _ = at(s, u, 0)
            self.assertAlmostEqual(px, x, delta=0.02)
            self.assertAlmostEqual(py, y, delta=0.02)


class WestWing(unittest.TestCase):
    def test_the_bays_fill_the_wall_the_same_at_both_ends(self):
        bays = WEST["bays"]
        first, last = centre(bays, 0), centre(bays, bays["count"] - 1)
        self.assertAlmostEqual(first - WEST["s"][0], WEST["s"][1] - last, delta=0.03)
        widest = max(WEST["arched"]["half"], WEST["ground"]["half"])
        self.assertGreater(first - widest, WEST["s"][0])
        self.assertGreater(bays["step"], 2 * widest)

    def test_the_storeys_follow_each_other(self):
        a, (third, second), ground = WEST["arched"], WEST["upper"], WEST["ground"]
        levels = [*ground["apron"]["slope"], *ground["frame_bottom"], *ground["meeting"]]
        levels += [*ground["panel"], *WEST["band"]]
        for w in (second, third):
            levels += [*w["sill"], *w["meeting"], w["head"]]
        levels += [*WEST["large_blocks"], *a["meeting"], *a["transom"], a["spring"], a["crown"]]
        levels += [WEST["top"], ROOF["west"]["edge"]]
        self.assertEqual(levels, sorted(levels))

    def test_the_flat_arch_is_a_true_arc(self):
        a = WEST["arched"]
        rise = a["crown"] - a["spring"]
        self.assertAlmostEqual((a["half"] ** 2 + rise**2) / (2 * rise), a["radius"], delta=0.03)

    def test_the_brown_squares_stand_between_the_bays(self):
        low, high = WEST["squares"]["z"]
        self.assertAlmostEqual(high - low, WEST["squares"]["wide"], delta=0.01)
        self.assertGreater(low, WEST["upper"][1]["head"])
        self.assertLess(high, WEST["upper"][0]["sill"][0])
        i, j = WEST["entrance_bays"]
        self.assertFalse({i - 1, i, j} & set(WEST["squares"]["after_bays"]), "none at the entrance")

    def test_the_entrance_takes_two_whole_bays(self):
        bays, (i, j) = WEST["bays"], WEST["entrance_bays"]
        half = bays["step"] / 2
        self.assertEqual(ENTRANCE["s"], WEST["entrance"])
        self.assertAlmostEqual(centre(bays, i) - half, ENTRANCE["s"][0], delta=0.01)
        self.assertAlmostEqual(centre(bays, j) + half, ENTRANCE["s"][1], delta=0.01)
        spans_apart(self, ENTRANCE["openings"], ENTRANCE["group"], 0.7)
        self.assertAlmostEqual(sum(ENTRANCE["group"]) / 2, ENTRANCE["centre"], delta=0.02)
        self.assertEqual(ENTRANCE["top"], WEST["large_blocks"][0])


class Ends(unittest.TestCase):
    def test_the_south_end_is_the_same_on_both_sides_of_its_middle(self):
        mid = ENDS["middle"]
        self.assertAlmostEqual(mid, sum(ENDS["u"]) / 2, delta=0.06)
        centres = ENDS["top_windows"]["centres"]
        for a, b in zip(centres, reversed(centres), strict=True):
            self.assertAlmostEqual(a + b, 2 * mid, delta=0.03)
        (a, b), (c, d) = ENDS["panels"]["u"]
        self.assertAlmostEqual(a + d, 2 * mid, delta=0.08)
        self.assertAlmostEqual(b + c, 2 * mid, delta=0.08)
        self.assertAlmostEqual(sum(ENDS["group"]["u"]), 2 * mid, delta=0.03)

    def test_openings_stand_clear_of_each_other(self):
        top = ENDS["top_windows"]
        spans_apart(self, [(c - top["half"], c + top["half"]) for c in top["centres"]], ENDS["u"])
        spans_apart(self, [*ENDS["panels"]["u"], ENDS["ground"]["u"]], ENDS["u"], 0.7)
        self.assertLess(ENDS["south"]["door"]["head"], ENDS["ground"]["sill"][0])

    def test_the_wall_reaches_the_floor_of_the_areaway(self):
        self.assertLessEqual(ENDS["south"]["foot"][0][1], ENDS["areaway"]["floor"] - 0.35)
        self.assertEqual(WEST["foot"]["west"][-1][1], ENDS["south"]["foot"][0][1])


class EastWing(unittest.TestCase):
    def test_the_front_uses_the_grid_of_the_west_wing_and_is_symmetric(self):
        bays, front = EAST["front"]["bays"], EAST["front"]
        self.assertEqual((bays["first"], bays["step"]), (WEST["bays"]["first"], 2.946))
        middle = sum(EAST["s"]) / 2
        mirrored = [2 * middle - centre(bays, i) for i in bays["seen"]]
        for want, i in zip(sorted(mirrored), sorted(bays["inferred"]), strict=True):
            self.assertAlmostEqual(want, centre(bays, i), delta=0.1)
        every = [centre(bays, i) for i in bays["seen"] + bays["inferred"]]
        spans_apart(self, [(c - front["half"], c + front["half"]) for c in every], EAST["s"], 0.7)

    def test_the_brown_wall_lies_between_the_wing_and_the_projection(self):
        inside = EAST["u"][0], EAST["projections"]["u"][0]
        spans_apart(self, EAST["brown_wall"]["openings"], inside, 0.8)
        spans_apart(self, [EAST["projection_window"]["u"]], EAST["projections"]["u"])

    def test_the_portal_is_a_whole_number_of_blocks_and_stands_proud(self):
        s0, s1 = PORTAL["s"]
        self.assertAlmostEqual(s1 - s0, PORTAL["blocks_wide"] * WEST["block"], delta=0.02)
        self.assertAlmostEqual((s0 + s1) / 2, PORTAL["centre"], delta=0.01)
        self.assertEqual(PORTAL["u"][0], EAST["u"][1])
        spans_apart(self, [PORTAL["window"]["s"]], PORTAL["s"], 0.7)
        spans_apart(self, [ends for _, *ends in PORTAL["letters"]["at"]], PORTAL["s"], 0.005)
        self.assertLess(PORTAL["lintel"], PORTAL["letters"]["z"][0])
        self.assertLess(PORTAL["letters"]["z"][1], PORTAL["window"]["sill"][0])


class Roof(unittest.TestCase):
    def test_boxes_and_pads_stand_on_the_roofs(self):
        (s0, s1), (u0, u1) = ROOF["west"]["s"], ROOF["west"]["u"]
        for box in ROOF["boxes"]:
            self.assertTrue(s0 < box["s"][0] < box["s"][1] < s1)
            self.assertTrue(u0 < box["u"][0] < box["u"][1] < u1)
            eave = box["top"] - box["rise"] - ROOF["box"]["lip"]
            self.assertGreaterEqual(eave, ROOF["box"]["hood"]["z"][1])
        for rows, s, u in (
            ("west_pads", (s0, s1), (u0, u1)),
            ("east_pads", (EAST["projections"]["north"][0], EAST["s"][1]), EAST["u"]),
        ):
            for row in ROOF[rows]:
                for key, (low, high) in (("s", s), ("u", u)):
                    values = row[key] if isinstance(row[key], list) else [row[key]]
                    self.assertTrue(all(low < v < high for v in values), (rows, row))

    def test_walls_end_under_the_edge_of_their_roof(self):
        self.assertAlmostEqual(WEST["top"], ROOF["west"]["fascia"][0], delta=0.001)
        self.assertAlmostEqual(EAST["top"], ROOF["east"]["fascia"][0], delta=0.001)
        self.assertEqual(PORTAL["top"], EAST["top"])


class OldHall(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]

    def test_the_volumes_read(self):
        names = [v["name"] for v in supersede.check_volumes(self.RULES)]
        self.assertEqual(names, ["dickson_hall_old", "dickson_hall_in_shared_meshes"])

    def test_the_ring_takes_shared_pieces_and_leaves_ground_and_neighbours(self):
        (keep,) = (re.compile(k) for k in self.RULES[1]["keep"])
        for name in (
            "Roof_pent (DSM",
            "Roof_vent Roof_vent",
            "el_vent_hoods ek",
            "Finley Hall roof (",
        ):
            self.assertIsNone(keep.search(name), name)
        for name in ("Terrain_LiDAR", "SW_ground_quads", "Finley Hall walls", "Footpaths_OSM x"):
            self.assertIsNotNone(keep.search(name), name)


class Parts(unittest.TestCase):
    MADE = {name: module.parts(PLANS[name]) for name, module in MODULES.items()}

    def test_names_fit_and_materials_are_known(self):
        labels = [(n, label) for n, made in self.MADE.items() for label, _, _ in made]
        self.assertEqual(len(labels), len(set(labels)))
        for name, label in labels:
            self.assertLessEqual(len("SW_Dickson_Hall_" + name + label), 63)
        for made in self.MADE.values():
            for _, pieces, rods in made:
                used = {k.split()[-1] for k, *_ in pieces} | {k for k, *_ in rods}
                self.assertLessEqual(used, materials.MATERIALS.keys())

    def test_the_hall_stays_in_its_budget(self):
        faces = [
            f for m in self.MADE.values() for _, pieces, _ in m for _, made in pieces for f in made
        ]
        rods = sum(len(r) for made in self.MADE.values() for _, _, r in made)
        self.assertLessEqual(sum(len(f) - 2 for f in faces) + 20 * rods, BUDGET)


if __name__ == "__main__":
    unittest.main()
