"""The Center for Computing and Information Science: what the photographs (2018 to 2026) and the
2023 laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from ccisexterior import (  # noqa: E402
    bays,
    block,
    fittings,
    letters,
    materials,
    roof,
    rooftop,
    walls,
)
from facade.lines import Line, frame  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "ccisexterior"
MODULES = {
    "walls": walls,
    "bays": bays,
    "roof": roof,
    "fittings": fittings,
    "block": block,
    "rooftop": rooftop,
    "letters": letters,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
E, W = 22.9, 25.68  # the middles of the east and the west front
EAST, WEST = Line((E, -17.12), 0), Line((W, 2.83), 180)
NORTH, SOUTH = Line((47.39, 0), 90), Line((1.19, 0), 270)
SILL = 138.6  # the doors' sills: the walk before them
HIDDEN = {
    ("walls", "_west_grille_UNVERIFIED"),
    ("walls", "_north_light_foot_UNVERIFIED"),
    ("roof", "_well_seams_UNVERIFIED"),
    ("fittings", "_west_brackets_UNVERIFIED"),
    ("block", "_door_leaf_UNVERIFIED"),
}


def everything():
    return [f for made, _ in ALL.values() for f in faces_of(made)]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for (name, label), (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                with self.subTest((name, label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        flat = [f for f in everything() if bounds([f])[2][1] > 138.3]
        self.assertEqual(shared_planes(flat, everything()), [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_CCIS_{name}{label}"), 63)

    def test_the_building_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in everything()), 80000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, HIDDEN)

    def test_each_plan_names_its_evidence_and_what_is_not_certain(self):
        files = {p.stem for p in FOLDER.glob("*.json")} - {"footprint"}
        self.assertEqual(files, set(MODULES))
        for name, plan in PLANS.items():
            with self.subTest(name):
                self.assertGreater(len(plan["evidence"]), 60)
                named = any(n == name for n, _ in HIDDEN)
                self.assertEqual("named UNVERIFIED" in plan["unverified"], named)

    def test_the_walls_stand_in_the_ground(self):
        # 138.10 is the lowest ground beside the walls in the scan, at the east front
        for key in (("walls", ""), ("walls", "_stone_base"), ("block", "")):
            self.assertLess(bounds(faces_of(ALL[key][0]))[2][0], 138.10 - 0.4)


class Fronts(unittest.TestCase):
    def rows(self, line, deep=0.4):
        """{the sill of a row: [middles of its panes]} in the body's walls."""
        out = {}
        for a, b, z0, _, _ in openings(ALL["walls", ""][0], line, deep):
            out.setdefault(round(z0, 1), []).append(round((a + b) / 2, 2))
        return out

    def near(self, found, wanted, delta=0.06):
        self.assertEqual(len(found), len(wanted), (found, wanted))
        for a, b in zip(sorted(found), sorted(wanted), strict=True):
            self.assertAlmostEqual(a, b, delta=delta)

    def test_the_east_front_is_the_same_from_both_ends(self):
        for sill, middles in self.rows(EAST).items():
            with self.subTest(sill):
                self.near([-m for m in middles], middles)

    def test_the_windows_of_the_east_front(self):
        # pairs of windows of two lights each: two corner bays, two glazed bays, three arches
        pairs = [m + d for m in (-18.47, -6.13, 0, 6.13, 18.47) for d in (-1.36, 1.36)]
        under = [m + d for m in (-12.355, 12.355) for d in (-1.36, 1.36)]
        lights = {round(m + d, 2) for m in [*pairs, *under] for d in (-0.56, 0.56)}
        rows = self.rows(EAST)
        self.near(rows[139.6], sorted(lights))
        for sill in (142.4, 150.1):
            self.assertEqual(len(rows[sill]), 20)
            self.near(rows[sill], [m + d for m in pairs for d in (-0.56, 0.56)])

    def test_a_narrow_post_parts_the_two_windows_of_a_pair(self):
        # 0.42 m of stucco between windows 2.30 m wide (the photograph square to the west front),
        # whose frames lie 0.1 m back in the wall
        found = set()
        for f in faces_of(ALL["walls", ""][0], "wall"):
            (s0, s1), (u0, u1), (low, high) = bounds([f])
            if s1 - s0 < 1e-6 and u1 < -16.9 and abs(s0 - E) < 2.6 and 142 < low and high < 146:
                self.assertAlmostEqual(u1 - u0, 0.1, delta=0.001)
                found.add(round(s0 - E, 3))
        for a, wanted in zip(sorted(found), (-2.51, -0.21, 0.21, 2.51), strict=True):
            self.assertAlmostEqual(a, wanted, delta=0.02)

    def test_the_west_front_is_the_east_front_turned(self):
        east, west = self.rows(EAST), self.rows(WEST)
        for sill in (146.2, 150.1):
            self.near(west[sill], east[sill], 0.02)
        for sill in (139.6, 142.4):
            self.assertLess(set(west[sill]), set(east[sill]))

    def test_the_white_block_lifts_the_sills_behind_it(self):
        west, (a0, a1) = self.rows(WEST), PLANS["walls"]["west"]["block"]
        self.assertEqual(len(west[143.6]), 6)
        self.assertTrue(all(a0 < a < a1 for a in west[143.6]))
        top = bounds(faces_of(ALL["block", "_coping"][0]))[2][1]
        self.assertGreater(143.52 - top, 0.8)
        for sill in (139.6, 142.4):
            self.assertFalse([a for a in west[sill] if a0 < a < a1])

    def test_the_glazed_bays_have_four_lights_in_three_storeys(self):
        made = ALL["bays", ""][0]
        for b in PLANS["bays"]["bays"]:
            found = openings(made, Line(tuple(b["at"]), b["way"]), 0.4)
            here = [o for o in found if abs(o[0] + o[1]) / 2 < 3]
            with self.subTest(b["at"]):
                self.assertEqual(sorted({round(o[2], 2) for o in here}), [142.56, 146.16, 149.66])
                self.assertEqual(len(here), 12)
                low = [(o[0] + o[1]) / 2 for o in here if o[2] < 143]
                self.near([-a for a in low], low)

    def test_the_glazed_bays_of_the_two_fronts_are_each_other_turned(self):
        (s, u), at = PLANS["walls"]["turn"], [b["at"] for b in PLANS["bays"]["bays"][:4]]
        for x, y in at:
            self.assertLess(min(math.dist((2 * s - x, 2 * u - y), p) for p in at), 0.01)

    def test_two_corners_are_cut_and_two_are_plain(self):
        body = bounds(faces_of(ALL["walls", ""][0]))
        self.assertAlmostEqual(body[0][0], 1.19, delta=0.01)
        self.assertAlmostEqual(body[0][1], 47.39, delta=0.01)
        inside = [height(faces_of(ALL["walls", ""][0]), s, u) for s, u in
                  ((46.5, -16.5), (2.0, 2.2), (46.5, 2.2), (2.0, -16.5))]  # fmt: skip
        self.assertEqual([h is None for h in inside], [True, True, False, False])

    def test_a_slit_of_glass_stands_in_each_cut_corner(self):
        # two lights wide; solid bands part the storeys, not at quite the same heights in the two
        # corners, and glass is the lowest of all
        rows = {
            Line((44.617, -15.105), 0): [139.71, 140.28, 140.72, 144.0, 144.44, 147.62, 148.04],
            Line((3.963, 0.815), 180): [139.73, 140.17, 140.61, 143.94, 144.37, 147.48, 147.89],
        }
        for line, wanted in rows.items():
            found = openings(ALL["walls", ""][0], line, 0.4)
            left = [o for o in found if 0 < o[0] < 0.9 and o[2] < 149]
            for z, row in zip(
                sorted(z for o in left for z in o[2:4]), [*wanted, 148.9], strict=True
            ):
                self.assertAlmostEqual(z, row, delta=0.025)
            for o in left:
                self.assertAlmostEqual(o[0], 0.46, delta=0.02)
                self.assertAlmostEqual(o[1], 1.105, delta=0.02)

    def test_wall_shows_between_the_slit_and_the_pier_beside_it(self):
        slabs = [f for f in faces_of(ALL["walls", "_arches"][0]) if bounds([f])[2][0] < 138]
        pier = min(s for f in slabs for s, u, _ in f if s > 45 and -15.6 < u < -15.3)
        glazed = PLANS["walls"]["notch"]["slit"]["a"][1] + 44.617
        self.assertAlmostEqual(pier, 46.79, delta=0.02)
        self.assertAlmostEqual(pier - glazed, 0.19, delta=0.03)


class Entrances(unittest.TestCase):
    def sills(self):
        """The middles of the thresholds and their tops."""
        cap = faces_of([p for p in ALL["fittings", "_doorways"][0] if p[0] == "cap"])
        return [(*middle(p)[:2], bounds(p)[2][1]) for p in islands(cap)]

    def test_five_doors_and_two_tall_lights_stand_on_the_walk(self):
        found = self.sills()
        wanted = [(47.4, -10.05), (47.4, -7.39), (47.4, -4.96), (27.7, 2.7)]
        wanted += [(1.2, -4.37), (1.2, -7.7), (1.2, -10.02)]
        self.assertEqual(len(found), len(wanted))
        for s, u in wanted:
            near = min(found, key=lambda p: math.dist(p[:2], (s, u)))  # noqa: B023
            with self.subTest((s, u)):
                self.assertLess(math.dist(near[:2], (s, u)), 0.1)
                self.assertAlmostEqual(near[2], SILL, delta=0.02)

    def test_a_red_alarm_hangs_on_each_corner_pier_that_has_one(self):
        # on the piers' faces: two in the east, one in the west, one round the corner in the north
        made = islands(faces_of(ALL["fittings", "_alarms_and_lamps"][0], "alarm"))
        found = sorted(tuple(round(v, 1) for v in middle(p)[:2]) for p in made)
        self.assertEqual(found, [(1.4, -17.5), (4.2, 3.2), (38.3, -17.5), (47.7, 2.6)])

    def test_the_thresholds_lie_under_the_openings(self):
        sills = {(name, *ends) for name, *ends in PLANS["fittings"]["sills"]["doors"]}
        walls = PLANS["walls"]
        there = {(k, *v["u"]) for k in ("north", "south") for v in
                 walls[k]["doors"] + walls[k]["lights"]}  # fmt: skip
        self.assertEqual(sills, there)
        self.assertEqual(PLANS["fittings"]["sills"]["west"][2:],
                         [-a for a in walls["west"]["door"]["leaf"][::-1]])  # fmt: skip

    def test_the_double_door_has_two_equal_leaves(self):
        panes = [o for o in openings(ALL["walls", ""][0], NORTH, 0.4) if o[2] < 139]
        wide = sorted((o for o in panes if -8.3 < o[0] < -6.4), key=lambda o: o[0])
        self.assertEqual(len(wide), 2)
        self.assertAlmostEqual(wide[1][1] - wide[1][0], wide[0][1] - wide[0][0], delta=0.01)
        rods = [r for r in ALL["fittings", "_doorways"][1] if abs(r[2][2] - r[3][2]) > 1]
        rods = [r for r in rods if r[2][0] > 40]
        self.assertEqual(len(rods), 2)  # a long pull on each
        for rod, u in zip(sorted(rods, key=lambda r: r[2][1]), (-7.55, -7.255), strict=True):
            self.assertAlmostEqual(rod[2][1], u, delta=0.02)

    def test_every_steel_door_has_a_pull_before_its_leaf(self):
        upright = [r for r in ALL["fittings", "_doorways"][1] if abs(r[2][2] - r[3][2]) > 0.1]
        for name, line in (("north", NORTH), ("south", SOUTH)):
            here = [line.reach(r[2][:2]) for r in upright]
            here = [a for a, d in here if -0.2 < d < 0.2]
            for door in PLANS["walls"][name]["doors"]:
                a0, a1 = sorted(line.reach((line.start[0], u))[0] for u in door["u"])
                leaves = len(door.get("stiles", [0]))
                with self.subTest((name, a0)):
                    self.assertEqual(len([a for a in here if a0 + 0.1 < a < a1 - 0.1]), leaves)

    def test_beside_the_doors_a_light_comes_down_to_a_low_foot(self):
        # one each in the north and the south front: no stone base under it, one rail
        foot = bounds(faces_of(ALL["walls", "_north_light_foot_UNVERIFIED"][0]))
        self.assertTrue(foot[1][0] < -5.43 and foot[1][1] > -4.49)
        self.assertAlmostEqual(foot[2][1], 138.93, delta=0.01)
        for line, at, low in ((NORTH, -4.96, foot[2][0]), (SOUTH, 10.02, 138.93)):
            here = [o for o in openings(ALL["walls", ""][0], line, 0.4) if o[0] < at < o[1]]
            with self.subTest(at):
                self.assertEqual(len(here), 1)
                self.assertAlmostEqual(here[0][2], low, delta=0.03)
                self.assertGreater(here[0][3], 141.4)
                stone = faces_of(ALL["walls", "_stone_base"][0])
                s, u = line.at(at, -0.05)
                near = [f for f in stone if abs(f[0][0] - s) < 0.1
                        and bounds([f])[1][0] < u < bounds([f])[1][1]]  # fmt: skip
                self.assertEqual(near, [])

    def test_the_name_reads_from_the_left(self):
        words = PLANS["letters"]["words"]
        self.assertEqual([w[0] for w in words], ["COMPUTING", "AND", "INFORMATION", "SCIENCE"])
        self.assertEqual(sorted(words, key=lambda w: w[1]), words)
        made = faces_of(ALL["letters", ""][0])
        (_, front), across, (low, high) = bounds(made)
        self.assertAlmostEqual(high - low, 0.225, delta=0.01)
        self.assertAlmostEqual(across[0], -9.42, delta=0.03)
        self.assertAlmostEqual(front - 48.27, 0.03, delta=0.005)  # before the bay's face
        self.assertEqual(len(islands(made)), sum(len(w[0]) for w in words))


class Roofs(unittest.TestCase):
    def test_the_heights_of_the_scan(self):
        main = faces_of(ALL["roof", ""][0])
        self.assertAlmostEqual(height(main, 24, -7), 154.1, delta=0.02)  # the well's floor
        ridge = max(z for f in main for *_, z in f)
        self.assertAlmostEqual(ridge, 156.95, delta=0.1)
        # the slope, 34.9 degrees, over the piers between two glazed bays
        low, high = height(main, 23, -17.5), height(main, 23, -14.5)
        self.assertAlmostEqual(math.degrees(math.atan((high - low) / 3)), 34.9, delta=0.4)

    def test_five_low_roofs_stand_over_the_glazed_bays(self):
        low = faces_of(ALL["roof", "_raised_roofs"][0])
        for b in PLANS["bays"]["bays"]:
            line = Line(tuple(b["at"]), b["way"])
            with self.subTest(b["at"]):
                out, back = height(low, *line.at(0, -1.0)), height(low, *line.at(0, 0.5))
                self.assertAlmostEqual(math.degrees(math.atan((back - out) / 1.5)), 22.5, delta=1.0)
                self.assertGreater(out, 154.0)

    def test_the_machines_stand_in_the_well_under_the_ridge(self):
        made = faces_of(ALL["rooftop", ""][0])
        ring = [tuple(p) for p in PLANS["roof"]["main"]["gutter"]]
        self.assertLess(bounds(made)[2][1], 156.6)
        self.assertLess(bounds(made)[2][0], 154.1)
        crest = PLANS["roof"]["main"]["crest"]
        (s0, s1), (u0, u1) = [(min(v) + crest, max(v) - crest) for v in zip(*ring, strict=True)]
        for ring in made:
            for s, u, _ in ring:
                self.assertTrue(s0 < s < s1 and u0 < u < u1, (s, u))

    def test_the_walkway_mats_run_between_the_machines(self):
        roof = PLANS["rooftop"]
        for s, u in roof["mats"]["at"]:
            for *_, (s0, s1), (u0, u1), _top in roof["boxes"]:
                apart = s[1] < s0 or s1 < s[0] or u[1] < u0 or u1 < u[0]
                self.assertTrue(apart, (s, u, s0, u0))

    def test_the_downspouts(self):
        feet = [
            middle(p)[:2] for p in islands(faces_of(ALL["fittings", "_downspouts"][0], "white"))
        ]
        east = sorted(s for s, u in feet if u < -16.5)
        for a, b in zip(east, [1.67, 7.8, 20.08, 26.22, 38.0], strict=True):
            self.assertAlmostEqual(a, b, delta=0.1)
        # flat ones, 3 by 4 inches, their narrow side out
        self.assertEqual((PLANS["fittings"]["pipes"]["wide"], PLANS["fittings"]["pipes"]["deep"]),
                         (0.08, 0.11))  # fmt: skip
        # the west front's north corner has none (photographs from the north and north-west)
        self.assertFalse([p for p in feet if p[1] > 2 and p[0] > 42])


class Block(unittest.TestCase):
    def test_a_low_block_with_slanted_corners(self):
        made = faces_of(ALL["block", ""][0])
        self.assertAlmostEqual(height(made, 18, 8), 142.5, delta=0.02)
        for s, u, there in ((24.5, 3.5, True), (24.5, 9, False), (12, 9, False), (18, 11.2, True)):
            self.assertEqual(height(made, s, u) is not None, there, (s, u))
        self.assertAlmostEqual(bounds(faces_of(ALL["block", "_coping"][0]))[2][1], 142.62)

    def test_its_door_looks_west_and_stands_on_the_walk(self):
        leaf = bounds(faces_of(ALL["block", "_door_leaf_UNVERIFIED"][0]))
        self.assertAlmostEqual(leaf[2][0], SILL, delta=0.02)
        self.assertGreater(leaf[1][0], 11.0)

    def test_its_grey_foot_ends_as_high_as_the_buildings_own(self):
        own = bounds(faces_of(ALL["walls", "_stone_base"][0], "foot"))[2]
        self.assertEqual(bounds(faces_of(ALL["block", ""][0], "foot"))[2], own)

    def test_it_meets_the_building_without_a_gap(self):
        self.assertLess(bounds(faces_of(ALL["block", ""][0]))[1][0], 2.83)


class Bridge(unittest.TestCase):
    """The bridge to Schmitt Hall is built in schmitthall/ and ends in this south wall."""

    LINK = json.loads((SCRIPTED / "schmitthall" / "link.json").read_text())["buildings"][0]

    def corners(self):
        at, (ox, oy) = frame(self.LINK), PLANS["walls"]["frame"]["origin"]
        c, n = PLANS["walls"]["frame"]["toward"]
        for u in self.LINK["u"]:
            x, y, _ = at(self.LINK["s"][1], u, 0)
            yield (x - ox) * c + (y - oy) * n, (y - oy) * c - (x - ox) * n

    def test_it_ends_inside_the_wall(self):
        for s, _ in self.corners():
            self.assertGreater(s - 1.19, 0.02)
            self.assertLess(s - 1.19, 0.25)

    def test_the_doors_under_it_are_free(self):
        z0, z1 = self.LINK["z"]
        us = [u for _, u in self.corners()]
        for a, b, low, high, _ in openings(ALL["walls", ""][0], SOUTH, 0.4):
            self.assertFalse(low < z1 and high > z0, (a, b, low, high))
            if low < z0 and a > 2.9:  # the doors and the window beside them
                self.assertTrue(min(us) < -b and -a < max(us), (a, b))


class Old(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]

    def test_the_rules_are_sound(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES)), 1)

    def test_the_ring_takes_only_what_stood_on_this_building(self):
        keep = re.compile(self.RULES[0]["keep"][0])
        for name in (
            "CCIS_building MSU_roof_tile_plain_red",
            "QF_CCIS_lettering",
            "Roof_vent",
            "el_vent_hoods",
            "OS_skirt_sill_drip_grime",
        ):
            self.assertIsNone(keep.search(name), name)
        for name in (
            "CCIS_north_walk",
            "Terrain_LiDAR_DTM_1m_pf",
            "Footpaths_OSM",
            "SW_ground_quads_concrete_-1_0",
            "SW_CCIS_walls",
            "SW_Schmitt_Hall_link",
            "PB2_walk_lawn_fillet",
            "Tree_PinOak_LOD1",
        ):
            self.assertIsNotNone(keep.search(name), name)

    def test_the_ring_covers_the_building_with_space_to_spare(self):
        ring, at = self.RULES[0]["ring"], frame(PLANS["walls"])
        for s, u in [*PLANS["walls"]["ring"], *PLANS["block"]["path"]]:
            x, y = at(s, u, 0)[:2]
            self.assertTrue(geom.inside(ring, x, y), (s, u))
            self.assertGreater(geom.line_distance(ring, x, y, True), 0.8, (s, u))
        for s, u in {tuple(round(c, 1) for c in p[:2]) for f in everything() for p in f}:
            self.assertTrue(geom.inside(ring, *at(s, u, 0)[:2]), (s, u))

    def test_the_quads_leave_the_new_building_alone(self):
        rules = json.loads((SCRIPTED / "quads" / "footprint.json").read_text())["supersede"]
        for rule in rules["volumes"]:
            if rule.get("scripted") and "keep" in rule and rule["name"].startswith("old_"):
                held = any(re.search(k, "SW_CCIS_walls") for k in rule["keep"])
                self.assertTrue(held, rule["name"])


if __name__ == "__main__":
    unittest.main()
