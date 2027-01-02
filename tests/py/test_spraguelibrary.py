"""Sprague Library's walls, windows, cafe and roofs: what the photographs (2016 to 2026) and the
2023 laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade.carved import Side  # noqa: E402
from facade.lines import frame  # noqa: E402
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
from spraguelibrary import (  # noqa: E402
    cafe,
    fittings,
    front,
    materials,
    north,
    roof,
    screens,
    south,
)

FOLDER = SCRIPTED / "spraguelibrary"
MODULES = {
    "south": south,
    "front": front,
    "north": north,
    "screens": screens,
    "cafe": cafe,
    "roof": roof,
    "fittings": fittings,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
# the screens are strips that show the same from both sides: not solids
SOLID = {key: made for key, made in ALL.items() if key[0] != "screens"}
WALLS = ALL["south", "_walls"][0]
HIDDEN = {
    ("front", "_raised_back_UNVERIFIED"),
    ("front", "_west_wing_side_UNVERIFIED"),
    ("south", "_west_wall_UNVERIFIED"),
    ("south", "_west_part_north_side_UNVERIFIED"),
    ("north", "_north_side_behind_trees_UNVERIFIED"),
    ("cafe", "_north_end_UNVERIFIED"),
    ("cafe", "_back_wall_north_UNVERIFIED"),
    ("cafe", "_canopy_north_end_UNVERIFIED"),
}
# the strokes of the cafe's script cross a few millimetres apart; they have one colour and look one
# way, so nothing shows where they do
SCRIPT = ("fittings", "_cafe_sign")
EAST_UP, EAST_LOW = Side(0.05, 0).line, Side(0.0, 0).line


def flat(name):
    """The faces of one plan's parts that lie flat: letters and rails cross their neighbours."""
    made = [made for key, (made, _) in SOLID.items() if key[0] == name and key != SCRIPT]
    return [f for part in made for f in faces_of(part)]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in SOLID.items():
            if not faces_of(made):
                continue
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made), middle(faces_of(made))), 0)

    def test_every_single_solid_looks_out(self):
        for (name, label), (made, _) in SOLID.items():
            for piece in islands(faces_of(made)):
                with self.subTest((name, label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        for (name, label), (made, _) in SOLID.items():
            if (name, label) == SCRIPT:
                continue
            with self.subTest((name, label)):
                self.assertEqual(shared_planes(faces_of(made), faces_of(made))[:4], [])

    def test_no_face_of_one_part_flickers_with_another_part(self):
        for names in (
            ("front", "south"),
            ("north", "south", "cafe"),
            ("roof", "north", "south"),
            ("fittings", "south", "front", "north", "cafe"),
        ):
            with self.subTest(names):
                both = [f for name in names for f in flat(name)]
                self.assertEqual(shared_planes(both, both)[:4], [])

    def test_the_cafe_sign_hangs_on_the_edge_of_the_canopy(self):
        faces = faces_of(ALL[SCRIPT][0])
        s, u, z = bounds(faces)
        edge = PLANS["cafe"]["canopy"]["edge"]
        self.assertTrue(70.0 < s[0] < s[1] < 72.9)
        self.assertTrue(edge[1][0] < z[1] < edge[0][1] and z[0] > 140.8)
        self.assertTrue(3.94 < u[0] < u[1] < PLANS["cafe"]["canopy"]["u"][0])
        self.assertLess(2 * len(faces), 1400)
        self.assertRegex(materials.MATERIALS["cafe_sign"][1], "lit")  # viewer/lamp-math.js LIT

    def test_the_screens_show_from_both_sides(self):
        made = faces_of(ALL["screens", "_east"][0])
        rings = {tuple(ring) for ring in made}
        self.assertTrue(all(tuple(ring[::-1]) in rings for ring in made))

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Sprague_Library_{name}{label}"), 63)

    def test_the_library_stays_light(self):
        self.assertLess(sum(len(f) - 2 for a, _ in ALL.values() for f in faces_of(a)), 100000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, HIDDEN)

    def test_the_hidden_parts_fill_their_gaps(self):
        for name in ("south", "north", "front"):
            full = MODULES[name].parts({**PLANS[name], "zones": []})[0][1]
            held = [
                volume(faces_of(a), (0, 0, 138))
                for (n, label), (a, _) in ALL.items()
                if n == name and label not in ("_arch", "_bay")  # bodies of their own
            ]
            self.assertAlmostEqual(sum(held), volume(faces_of(full), (0, 0, 138)), delta=0.02)

    def test_the_unseen_walls_of_the_front_carry_it_in_their_names(self):
        back = bounds(faces_of(ALL["front", "_raised_back_UNVERIFIED"][0]))
        side = bounds(faces_of(ALL["front", "_west_wing_side_UNVERIFIED"][0]))
        self.assertAlmostEqual(back[0][1], 3.73, delta=0.001)
        self.assertAlmostEqual(side[1][1], 41.28, delta=0.001)
        seen = faces_of(ALL["front", "_body"][0])
        for axis, end in ((0, back[0][0]), (1, 41.25)):
            found = [f for f in seen if all(p[axis] > end + 0.001 for p in f)]
            if axis == 1:  # the wing's brick front, which the photographs show, goes on
                found = [f for f in found if any(p[0] > -3.7 for p in f)]
            self.assertEqual(found, [])

    def test_the_walls_stand_in_the_ground(self):
        """The lowest ground is 133.85 beside the north block, 134.3 beside the south block."""
        for key in (("south", "_walls"), ("front", "_body"), ("north", "_walls")):
            self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 133.45)
        for label in ("_glass", "_columns"):
            self.assertLessEqual(bounds(faces_of(ALL["cafe", label][0]))[2][0], 137.8)


class EastFront(unittest.TestCase):
    """Thirteen bays, as solved in photographs of July 2026 and February 2020."""

    def test_thirteen_wide_windows_on_one_pitch(self):
        found = [p for p in openings(WALLS, EAST_UP) if p[2] > 142.4]
        columns = sorted({round(p[0], 1) for p in found})
        self.assertGreaterEqual(len(columns), 26)
        for k in range(13):
            left = 0.12 + 3.655 * k
            inside = [p for p in found if left - 0.02 < p[0] and p[1] < left + 3.04]
            self.assertAlmostEqual(min(p[0] for p in inside), left + 0.07, delta=0.03)
            self.assertAlmostEqual(max(p[1] for p in inside), left + 2.945, delta=0.03)
            self.assertAlmostEqual(max(p[3] for p in inside), 145.1, delta=0.03)

    def test_thirteen_arched_windows_below(self):
        found = [p for p in openings(WALLS, EAST_LOW) if p[3] < 140.8 and p[1] < 47.6]
        self.assertGreaterEqual(len(found), 13)
        for k in range(13):
            mid = 0.12 + 3.655 * k + 1.51
            here = [p for p in found if abs((p[0] + p[1]) / 2 - mid) < 0.75]
            self.assertAlmostEqual(min(p[0] for p in here), mid - 0.76, delta=0.03)
            self.assertAlmostEqual(min(p[2] for p in here), 138.03, delta=0.06)

    def test_the_name_reads_from_the_left_on_both_walls(self):
        white = islands(faces_of(ALL["fittings", "_name"][0], "white"))
        east = sorted(bounds(p)[0][0] for p in white if bounds(p)[1][0] < 0.0)
        self.assertEqual(len(east), 14)
        self.assertAlmostEqual(east[0], 44.29, delta=0.02)
        court = [bounds(p)[1] for p in white if bounds(p)[0][1] > 47.81]
        self.assertEqual(len(court), 14)
        self.assertAlmostEqual(min(u[0] for u in court), 0.42 + 0.69, delta=0.02)


class Front(unittest.TestCase):
    def test_the_arch(self):
        """Spring 142.88, crown 145.52, from u 23.13 to 36.60."""
        brick = faces_of(ALL["front", "_arch"][0], "buff")
        under = [p for f in brick for p in f if 142.8 < p[2] < 145.6 and 23.0 < p[1] < 36.7]
        self.assertAlmostEqual(max(p[2] for p in under), 145.52, delta=0.02)
        self.assertAlmostEqual(min(p[1] for p in under), 23.13, delta=0.02)
        self.assertAlmostEqual(max(p[1] for p in under), 36.60, delta=0.02)

    def test_the_bay_comes_forward_to_its_posts(self):
        """The glass runs from 0.99 m behind the brick at the jamb to 0.14 m in the middle."""
        glass = faces_of(ALL["front", "_bay"][0], "glass")
        (s0, s1), (u0, u1), _ = bounds(glass)
        self.assertAlmostEqual(s0, -4.43 + 0.14, delta=0.04)
        self.assertAlmostEqual(s1, -4.43 + 0.99, delta=0.08)
        self.assertAlmostEqual(u0 + u1, 23.13 + 36.6, delta=0.02)

    def test_the_letters_over_the_door(self):
        dark = islands(faces_of(ALL["fittings", "_name"][0], "dark"))
        found = sorted((bounds(p)[1] for p in dark), reverse=True)
        self.assertEqual(len(found), 14)
        self.assertAlmostEqual(found[0][1], 31.02, delta=0.02)
        self.assertAlmostEqual(found[-1][0], 28.54, delta=0.02)
        self.assertLess(found[8][1] - found[8][0], 0.05)  # the I of LIBRARY


class NorthBlock(unittest.TestCase):
    MADE = [f for (n, _), (a, _) in ALL.items() if n == "north" for f in faces_of(a)]

    def test_the_piers_follow_one_module(self):
        plan = PLANS["north"]
        for way, first in (("south", 11.35), ("west", 32.5), ("east", 32.5)):
            for at, *_ in plan["sides"][way]:
                k = (at - first) / 7.315
                self.assertAlmostEqual(k, round(k), delta=0.01)

    def test_the_screens_hang_before_the_glass_of_their_slots(self):
        """23 slots: a screen on each floor, but only one on the floor over the cafe."""
        places = screens.places(PLANS["screens"])
        by = {way: sum(1 for p in places if p[0] == way) for way in ("south", "west", "east")}
        self.assertEqual(by, {"south": 16, "west": 20, "east": 5})
        glass = [f for (n, _), (a, _) in ALL.items() if n == "north" for f in faces_of(a, "glass")]
        for way, (a, b), (low, _) in places:
            axis = 1 if way == "south" else 0
            near = [
                f
                for f in glass
                if abs(sum(p[axis] for p in f) / len(f) - (a + b) / 2) < 0.1
                and min(p[2] for p in f) < low
            ]
            self.assertTrue(near, (way, a, b))

    def test_the_doors_stand_on_their_landings(self):
        """The landings before the two north doors lie at 137.97 and 137.875."""
        found = [bounds(p) for p in islands(self.MADE) if len(p) < 4000]
        self.assertTrue(found)
        for u, foot in PLANS["north"]["north_doors"]["at"]:
            leaf = [f for f in self.MADE if {round(p[0], 2) for p in f} == {80.11}]
            here = [f for f in leaf if u - 1 < min(p[1] for p in f) < u + 1]
            self.assertTrue(here, u)
            self.assertAlmostEqual(min(p[2] for f in here for p in f), foot, delta=0.001)


class Roofs(unittest.TestCase):
    """White in the drone photographs of October 2024 and the aerial photograph of 2025."""

    def test_the_south_roof_the_addition_and_the_canopy_are_bright(self):
        for key, s, u, z in (
            (("south", "_walls"), 20, 15, 146.06),
            (("front", "_body"), -2, 30, 147.14),
            (("north", "_walls"), 76, 40, 146.19),
            (("cafe", "_canopy"), 65, 8, 141.72),
        ):
            with self.subTest(key):
                deck = height(faces_of(ALL[key][0], "bright_roof"), s, u)
                self.assertAlmostEqual(deck, z, delta=0.001)

    def test_the_parapets_are_white_up_to_a_narrow_rim(self):
        white = faces_of(ALL["south", "_walls"][0], "bright_roof")
        top = [p for f in white if min(p[2] for p in f) == 146.25 for p in f]
        self.assertAlmostEqual(min(p[1] for p in top), 0.05 + 0.04, delta=0.001)
        self.assertAlmostEqual(max(p[0] for p in top), 47.7 - 0.04, delta=0.001)


class Court(unittest.TestCase):
    def test_the_soffit_falls_to_the_doors(self):
        """Read on the court's brick wall in October 2025: (u, z)."""
        read = ((5.41, 141.41), (6.78, 141.18), (7.71, 141.04), (9.06, 140.83), (10.19, 140.63))
        for u, z in read:
            self.assertAlmostEqual(cafe.falls(PLANS["cafe"], u), z, delta=0.025)
        low = min(p[2] for f in faces_of(ALL["cafe", "_soffit"][0], "soffit") for p in f)
        self.assertGreater(low, PLANS["cafe"]["entrance"]["z"][1] + 0.3)

    def test_the_skylight_is_open_from_the_soffit_to_its_pane(self):
        """s 49.3 to 52.0, u 7.6 to 9.75; the pane is over the roof."""
        for label in ("_soffit", "_canopy"):
            for key, faces in ALL["cafe", label][0]:
                for f in faces:
                    if key != "glass" and min(p[2] for p in f) == max(p[2] for p in f):
                        (s0, s1), (u0, u1), _ = bounds([f])
                        self.assertFalse(s0 < 50.6 < s1 and u0 < 8.7 < u1, (label, key))
        pane = bounds(faces_of(ALL["cafe", "_canopy"][0], "glass"))
        self.assertGreater(pane[2][0], PLANS["cafe"]["canopy"]["roof"])

    def test_the_lights_hang_in_the_soffit(self):
        for piece in islands(faces_of(ALL["fittings", "_soffit_lights"][0])):
            _, u, z = bounds(piece)
            self.assertAlmostEqual(z[0], cafe.falls(PLANS["cafe"], sum(u) / 2) - 0.02, delta=0.001)

    def test_six_columns_lean_out(self):
        faces = faces_of(ALL["cafe", "_columns"][0])
        found = sorted(bounds(p) for p in islands(faces))
        self.assertEqual(len(found), 6)
        for (s, u, _), want in zip(found, (48.08, 54.58, 61.93, 69.25, 76.8, 84.28), strict=True):
            self.assertAlmostEqual(sum(s) / 2, want, delta=0.02)
            self.assertAlmostEqual(u[1] - u[0], 0.53 + 0.22, delta=0.03)

    def test_the_glass_stands_on_one_pitch(self):
        """25 posts of 1.226 m from s 54.58, read in three photographs (0.7 pixels)."""
        plan = PLANS["cafe"]
        stops = cafe.front_posts(plan)
        self.assertEqual(len(stops), 25)
        self.assertAlmostEqual(stops[-1], 84.01, delta=0.02)
        front_face = plan["glass"]["u"]
        found = {
            round(min(p[0] for p in f), 2)
            for f in faces_of(ALL["cafe", "_glass"][0], "bronze")
            if all(abs(p[1] - front_face) < 0.001 for p in f)
        }
        for s in stops[2:12]:
            self.assertTrue(any(abs(at - (s - 0.03)) < 0.011 for at in found), s)

    def test_the_canopy_of_the_scan(self):
        faces = faces_of(ALL["cafe", "_canopy"][0])
        self.assertAlmostEqual(height(faces, 65, 8), 141.72, delta=0.03)
        (s0, s1), (u0, _), _ = bounds(faces)
        self.assertAlmostEqual(s1, 85.84, delta=0.02)
        self.assertAlmostEqual(u0, 4.03, delta=0.02)
        self.assertAlmostEqual(height(faces, 65, 4.08), 141.79, delta=0.02)
        self.assertAlmostEqual(height(faces, 50.6, 7.55), 141.9, delta=0.02)  # the skylight

    def test_one_stands_upright_in_front_of_the_glass(self):
        self.assertGreater(cafe.falls(PLANS["cafe"], PLANS["cafe"]["glass"]["u"]), 141.1)
        self.assertGreater(bounds(faces_of(ALL["cafe", "_canopy"][0], "canopy"))[2][0], 141.1)

    def test_the_doors_meet_the_court(self):
        """The court lies at 137.82 to 137.90: no door may leave a gap over it."""
        for label, keys in (("_entrance", ("alloy", "grey_door")), ("_glass", ("alloy", "bronze"))):
            faces = faces_of(ALL["cafe", label][0], *keys)
            self.assertLess(bounds(faces)[2][0], 137.9)


class Heights(unittest.TestCase):
    def test_the_roofs_of_the_scan(self):
        for name, s, u, z in (
            ("south", 20, 15, 146.06),
            ("south", 20, 0.2, 146.25),
            ("front", -2, 30, 147.14),
            ("front", -4.2, 30, 147.715),
            ("front", -2, 20, 141.85),
            ("north", 50, 40, 146.14),
            ("north", 76, 40, 146.19),
            ("north", 71, 12.5, 148.18),
        ):
            with self.subTest((name, s, u)):
                self.assertAlmostEqual(height(flat(name), s, u), z, delta=0.03)

    def test_no_roof_sheet_shows_in_a_wall(self):
        """Before the coping of the south front the felt once stood out 7 cm from the brick."""
        sheet = faces_of(ALL["south", "_walls"][0], "bright_roof")
        shown = [f for f in sheet if min(p[0] for p in f) < -0.64]
        self.assertEqual([f for f in shown if min(p[1] for p in f) < 44.5], [])

    def test_what_stands_on_a_roof_touches_it(self):
        deck = flat("north") + flat("south")
        for label in ("_units", "_ducts"):
            for piece in islands(faces_of(ALL["roof", label][0])):
                (s0, s1), (u0, u1), (z0, _) = bounds(piece)
                under = height(deck, (s0 + s1) / 2, (u0 + u1) / 2)
                self.assertLess(z0, under + 1.2, (label, s0, u0))


class Old(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]

    def test_the_rules_are_sound(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES)), 2)

    def test_the_things_on_the_courts_floor_stay(self):
        for name in self.RULES[0]["meshes"]:
            self.assertNotRegex(name, "patio|trash|bw_|dM_|dL_|SW_ground")

    def test_the_ring_takes_only_what_stood_on_this_building(self):
        keep = re.compile(self.RULES[1]["keep"][0])
        for name in ("Roof_vent", "el_vent_hoods", "CCOM atrium glass (arched, 7x10 grid)"):
            self.assertIsNone(keep.search(name))
        for name in (
            "Terrain_LiDAR_DTM_1m_pf",
            "SW_ground_quads_concrete_-1_0",
            "Tree_PinOak_LOD1",
            "SW_Sprague_Library_south_walls",
            "bw_table_round",
        ):
            self.assertIsNotNone(keep.search(name))

    def test_the_ring_covers_the_building_with_space_to_spare(self):
        ring, at = self.RULES[1]["ring"], frame(PLANS["south"])
        corners = [(0, 0), (47.8, 0), (47.8, 4.05), (85.8, 4.05), (80.4, 62.8), (32.2, 62.8)]
        for s, u in [*corners, (7.5, 48.2), (-0.7, 48.2), (-4.43, 41.5), (-4.43, 18.3)]:
            x, y = at(s, u, 0)[:2]
            self.assertTrue(geom.inside(ring, x, y), (s, u))
            self.assertGreater(geom.line_distance(ring, x, y, True), 0.8, (s, u))

    def test_the_quads_leave_the_new_building_alone(self):
        rules = json.loads((SCRIPTED / "quads" / "footprint.json").read_text())["supersede"]
        for rule in rules["volumes"]:
            if rule.get("scripted") and "keep" in rule and rule["name"].startswith("old_"):
                held = any(re.search(k, "SW_Sprague_Library_south_walls") for k in rule["keep"])
                self.assertTrue(held, rule["name"])


if __name__ == "__main__":
    unittest.main()
