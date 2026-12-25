"""The Center for Environmental and Life Sciences outside: what the airborne scans (2017, 2023) and
the photographs whose cameras were solved say, checked on the finished faces; and that every part
closes. The frame's s runs along the long side to the north-north-east, u to the west."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import supersede  # noqa: E402
from celsexterior import gables, materials, porches, roof, terrace, walls  # noqa: E402
from facade import fittings, unseen  # noqa: E402
from facade.lines import Line  # noqa: E402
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

FOLDER = SCRIPTED / "celsexterior"
MODULES = {
    "walls": walls,
    "gables": gables,
    "roof": roof,
    "rooftop": fittings,
    "terrace": terrace,
    "porches": porches,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}

GROUND = 137.0  # the lowest ground beside the building
WEST = Line((52.91, 0.48), 180)  # `a` runs from the north corner to the south one
SOUTH = Line((-2.3, -12.0), 270)
EAST = Line((-2.3, -26.66), 0)


def of(name, label, *keys):
    return faces_of(ALL[name, label][0], *keys)


def rows(name, label, line, wide=(0.5, 2.0)):
    """The windows on a wall as {foot: [middle, ...]}; two lights beside a post are one window."""
    lights = {}
    for a0, a1, z0, _, _ in openings(ALL[name, label][0], line):
        lights.setdefault(round(z0, 1), []).append([a0, a1])
    found = {}
    for foot, spans in lights.items():
        whole = []
        for a0, a1 in sorted(spans):
            if whole and a0 - whole[-1][1] < 0.15:
                whole[-1][1] = a1
            else:
                whole.append([a0, a1])
        found[foot] = [round((a + b) / 2, 2) for a, b in whole if wide[0] < b - a < wide[1]]
    return found


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (parts, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(parts))[:3], [])
                for piece in islands(faces_of(parts)):
                    self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_no_two_faces_in_view_share_a_plane(self):
        whole = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        flat = [f for f in whole if max(p[2] for p in f) > GROUND]
        self.assertEqual(shared_planes(flat, whole)[:20], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for parts, _ in ALL.values() for key, faces in parts if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_building_stays_light(self):
        rings = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        rods = sum(len(rods) for _, rods in ALL.values())
        # Blender joins faces that lie in one plane: about 89,000 are left there, of a budget of
        # 90,000
        self.assertLess(sum(len(r) - 2 for r in rings) + 12 * rods, 107_000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        found = {
            label
            for n, m in MODULES.items()
            for label, _, _ in unseen.apart(m.parts(PLANS[n]), PLANS[n].get("unseen", []))
            if label.endswith("_UNVERIFIED")
        }
        self.assertEqual(
            found,
            {
                "_service_floor_UNVERIFIED",
                "_service_door_UNVERIFIED",
                "_north_porch_door_UNVERIFIED",
                "_south_porch_floor_UNVERIFIED",
                "_north_porch_floor_UNVERIFIED",
            },
        )
        for plan in PLANS.values():
            self.assertTrue(plan["evidence"] and plan["unverified"])

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_CELS_{name}{label}"), 63)


class Walls(unittest.TestCase):
    def test_the_outline_is_that_of_the_scans(self):
        s, u, z = bounds(of("walls", ""))
        self.assertAlmostEqual(s[1] - s[0], 58.67, delta=0.1)
        self.assertAlmostEqual(u[1] - u[0], 43.17, delta=0.1)
        self.assertLess(z[0], GROUND - 0.39)
        self.assertAlmostEqual(z[1], 158.85, delta=0.03)

    def test_the_west_front_has_its_windows_in_four_rows(self):
        found = rows("walls", "", WEST)
        top = [a for foot, at in found.items() if abs(foot - 152.9) < 0.15 for a in at]
        at = [52.91 - s for s in (50.94, 47.46, 45.02, 34.87, 32.37, 28.27, 25.78)]
        at += [52.91 - s for s in (21.63, 19.13, 9.08, 6.62, 3.07)]
        self.assertEqual(len(top), len(at))
        for a, b in zip(sorted(top), sorted(at), strict=True):
            self.assertAlmostEqual(a, b, delta=0.03)
        low = [a for foot, at in found.items() if abs(foot - 138.3) < 0.15 for a in at]
        self.assertEqual(len(low), 10)  # none beside the entrance

    def test_the_east_wall_has_a_window_every_three_metres(self):
        top = [a for foot, at in rows("walls", "", EAST).items() if foot > 152 for a in at]
        steps = [b - a for a, b in zip(sorted(top), sorted(top)[1:], strict=False)]
        self.assertEqual(len(top), 13)
        self.assertTrue(all(3.05 < v < 3.25 for v in steps[:9]))
        self.assertAlmostEqual(steps[-1], 1.12, delta=0.05)  # the three before the terrace's end

    def test_the_entrance_is_a_deep_arch(self):
        glass = [f for f in of("walls", "", "glass") if max(p[2] for p in f) > 145]
        arch = [f for f in glass if min(p[2] for p in f) < 138]
        (s, u, z) = bounds(arch)
        self.assertAlmostEqual(sum(s) / 2, 26.98, delta=0.03)
        self.assertAlmostEqual(s[1] - s[0], 5.06, delta=0.05)
        self.assertAlmostEqual(z[1], 145.95, delta=0.05)
        self.assertAlmostEqual(u[0], 0.48 - 1.38, delta=0.03)

    def test_the_name_is_over_the_doors(self):
        letters = islands(of("walls", "_entrance_name"))
        self.assertEqual(len(letters), len("CENTERFORENVIRONMENTALANDLIFESCIENCES"))
        s, _, z = bounds(of("walls", "_entrance_name"))
        self.assertAlmostEqual(z[1], 142.26, delta=0.03)
        self.assertAlmostEqual(sum(s) / 2, 26.98, delta=0.06)

    def test_the_terrace_door_has_two_leaves_between_side_lights(self):
        glass = [f for f in of("walls", "", "glass") if abs(bounds([f])[1][1] + 26.36) < 0.3]
        door = [f for f in glass if 31.4 < bounds([f])[0][0] < 34.6 and bounds([f])[2][0] < 151]
        self.assertEqual(len(door), 2 * 6 + 2 + 4 * 4)
        s, _, z = bounds(door)
        self.assertAlmostEqual(sum(s) / 2, 33.0, delta=0.03)
        self.assertAlmostEqual(z[1], 150.6, delta=0.03)

    def test_the_band_over_the_terrace_goes_round_the_corner(self):
        cap = [f for f in of("walls", "_courses", "pale") if 148 < bounds([f])[2][0] < 148.3]
        s, u, z = bounds(cap)
        self.assertAlmostEqual(z[1], 148.27, delta=0.02)
        self.assertAlmostEqual(s[1], 35.99, delta=0.03)  # inside the wing's wall
        self.assertAlmostEqual(u[0], -35.62, delta=0.03)  # up to the coping

    def test_the_downpipes(self):
        pipes = PLANS["walls"]["pipes"]["at"]
        self.assertEqual(len(pipes), 25)
        self.assertAlmostEqual(PLANS["walls"]["pipes"]["wide"], 0.135, delta=0.02)
        s, u, z = bounds(of("walls", "_downpipes"))
        self.assertAlmostEqual(z[1], 158.8, delta=0.02)
        eave = bounds(of("roof", "_eave"))
        self.assertTrue(eave[0][0] < s[0] and s[1] < eave[0][1])
        self.assertTrue(eave[1][0] < u[0] and u[1] < eave[1][1])

    def test_the_base_ends_in_a_tan_band_and_a_pale_moulding(self):
        low = [f for f in of("walls", "_courses", "stone") if bounds([f])[2][1] < 139]
        rim = [f for f in of("walls", "_courses", "pale") if bounds([f])[2][1] < 139]
        self.assertAlmostEqual(bounds(low)[2][0], 137.96, delta=0.01)
        self.assertAlmostEqual(bounds(rim)[2][0], 138.11, delta=0.01)
        self.assertAlmostEqual(bounds(rim)[2][1], 138.2, delta=0.01)

    def test_the_sills_are_slim(self):
        sill = [
            f
            for f in of("walls", "", "pale")
            if 152.6 < bounds([f])[2][0] < bounds([f])[2][1] < 152.88 and f[0][1] > 0.05
        ]
        z = bounds(sill)[2]
        self.assertAlmostEqual(z[1] - z[0], 0.12, delta=0.03)
        self.assertEqual(len({round(bounds([f])[2][0], 3) for f in sill}), 2)  # a lip and a step

    def test_a_sunk_panel_and_no_sill_under_the_third_floor(self):
        """The photographs show a panel as wide as each window with a slanting edge, and the raised
        field running on beside it."""
        front = [f for f in of("walls", "") if all(p[1] > 0.3 for p in f)]
        sills = [f for f in front if f in of("walls", "", "pale")]
        third = [f for f in sills if 148.0 < bounds([f])[2][0] and bounds([f])[2][1] < 148.3]
        s = bounds(third)[0]
        self.assertTrue(24 < s[0] and s[1] < 30, s)  # only over the entrance, where no panel is
        edges = [i for i in islands(of("walls", "_panel_edges")) if bounds(i)[1][0] > 0.4]
        at = sorted(sum(bounds(i)[0]) / 2 for i in edges)
        for a, b in zip(at, (3.07, 6.62, 9.08, 19.13, 21.63), strict=False):
            self.assertAlmostEqual(a, b, delta=0.02)
        self.assertEqual(len(at), 10)
        for i in edges:
            s, _, z = bounds(i)
            self.assertAlmostEqual(s[1] - s[0], 1.33, delta=0.03)
            self.assertAlmostEqual(z[0], 146.45, delta=0.02)
            self.assertAlmostEqual(z[1], 147.97, delta=0.02)

    def test_the_attic_is_open_up_to_the_soffit(self):
        board = bounds([f for f in of("walls", "", "soffit") if f[0][2] > 150])[2]
        self.assertAlmostEqual(board[0], 158.2, delta=0.01)
        self.assertGreater(board[1], 158.62)  # the soffit's underside
        wide = {v["wide"] for v in PLANS["walls"]["attic"]["louvres"] if v["front"] == "west"}
        self.assertEqual(wide, {2.3, 2.25, 1.95})  # piers of 0.9 m between them

    def test_a_downpipe_steps_over_the_sill_it_crosses(self):
        pipes = [i for i in islands(of("walls", "_downpipes")) if bounds(i)[1][0] > 0.4]
        out = {}
        for i in pipes:
            s = round(sum(bounds(i)[0]) / 2, 1)
            low = [p[1] for f in i for p in f if 152.3 < p[2] < 153.1]
            out[s] = max([out.get(s, 0.0), *low])
        self.assertEqual({s for s, u in out.items() if u > 0.7}, {33.6, 20.4})

    def test_the_string_course_runs_at_one_height(self):
        band = [f for f in of("walls", "_courses", "pale") if 142 < f[0][2] < 143]
        self.assertAlmostEqual(bounds(band)[2][0], 142.45, delta=0.03)
        self.assertAlmostEqual(bounds(band)[2][1], 142.77, delta=0.03)


class Gables(unittest.TestCase):
    MIDDLES = {
        "west_bay_south": 14.1,
        "west_bay_north": 40.02,
        "south_bay": -19.35,
        "north_bay": -19.3,
    }

    def test_each_gable_rises_to_the_same_height(self):
        for name, at in self.MIDDLES.items():
            with self.subTest(name):
                stone = of("gables", f"_{name}_trim", "pale")
                s, u, z = bounds([f for f in stone if min(p[2] for p in f) > 159])
                along = s if name.startswith("west") else u
                self.assertAlmostEqual(z[1], 161.97, delta=0.03)
                self.assertAlmostEqual(sum(along) / 2, at, delta=0.02)
                self.assertAlmostEqual(
                    along[1] - along[0], 6.4 if "th_b" in name else 6.7, delta=0.1
                )

    def test_the_gable_is_a_curve_and_not_a_step(self):
        for key in ("wide", "narrow"):
            half = PLANS["gables"]["gable"][key]
            turn = [
                abs(math.atan2(r[1] - q[1], r[0] - q[0]) - math.atan2(q[1] - p[1], q[0] - p[0]))
                for p, q, r in zip(half[-9:], half[-8:], half[-7:], strict=False)
            ]
            self.assertLess(max(turn), 0.3)

    def test_the_west_bays_hang_and_the_others_stand(self):
        for name in self.MIDDLES:
            foot = bounds(of("gables", f"_{name}"))[2][0]
            self.assertAlmostEqual(foot, 142.05 if "west" in name else 136.6, delta=0.03)

    def test_three_narrow_windows_in_the_west_bays_and_two_in_the_others(self):
        for bay in PLANS["gables"]["bays"]:
            line = gables.line_of(bay)
            found = rows("gables", "_" + bay["name"], line, (0.5, 1.2))
            top = [a for foot, at in found.items() if 152.5 < foot < 153.5 for a in at]
            self.assertEqual(len(top), 3 if "west" in bay["name"] else 2)

    def test_panels_under_the_windows_of_the_bays(self):
        for name in self.MIDDLES:
            rows_ = next(b for b in PLANS["gables"]["bays"] if b["name"] == name)["rows"]
            found = [bool(r.get("under")) for r in rows_]
            self.assertEqual(found, [name != "north_bay"] * 2 + [False], name)

    def test_a_tiled_hood_covers_the_top_windows_of_the_west_bays(self):
        for name in ("west_bay_south", "west_bay_north"):
            s, u, z = bounds(of("gables", f"_{name}_trim", "tile"))
            self.assertAlmostEqual(u[1], 2.32, delta=0.06)
            self.assertAlmostEqual(z[1], 156.26, delta=0.03)
            self.assertAlmostEqual(s[1] - s[0], 5.4, delta=0.1)


class Roof(unittest.TestCase):
    def test_the_slopes_rise_from_one_eave_to_one_crest(self):
        tile = of("roof", "", "tile")
        s, u, z = bounds(tile)
        self.assertAlmostEqual(z[0], 158.8, delta=0.15)
        self.assertAlmostEqual(z[1], 164.73, delta=0.05)
        self.assertAlmostEqual(s[1] - s[0], 60.77, delta=0.05)
        self.assertAlmostEqual(u[1] - u[0], 45.41, delta=0.05)
        # 33.7 degrees: 5 m in from the west and the east eave
        for at, eave in (((30.0, -3.23), 1.77), ((15.0, -22.85), -27.85)):
            self.assertAlmostEqual(
                height(tile, *at), 158.93 + 0.667 * abs(at[1] - eave), delta=0.02
            )

    def test_the_plant_stands_in_a_flat_well(self):
        deck = of("roof", "", "deck")
        for at in ((27.0, -13.0), (47.0, -25.0)):
            self.assertAlmostEqual(height(deck, *at), 163.68, delta=0.02)
            self.assertIsNone(height([f for f in of("roof", "", "tile")], *at))

    def test_a_small_roof_runs_back_from_each_gable(self):
        tile = of("roof", "", "tile")
        for at in ((14.1, 0.0), (40.02, 0.0), (-1.7, -19.35), (55.5, -19.3)):
            self.assertAlmostEqual(height(tile, *at), 161.35, delta=0.05)

    def test_sheet_metal_on_the_ridges_of_the_small_roofs(self):
        found = islands(of("roof", "_metal"))
        for g in PLANS["roof"]["gables"]:
            near = [i for i in found if abs(bounds(i)[2][1] - g["ridge"] - 0.04) < 0.001]
            gap = min(math.dist(p[:2], g["at"]) for i in near for f in i for p in f)
            self.assertAlmostEqual(gap, g["deep"] - 0.05, delta=0.01)

    def test_the_crest_shows_nothing_pale_beside_its_tiles(self):
        n = PLANS["roof"]
        reach = [abs(d) for d, _ in n["rim"]]
        self.assertLess(max(reach), n["cap"]["radius"])
        self.assertLess(min(n["strip"]["from_crest"]), n["cap"]["radius"])

    def test_the_snow_is_held_where_people_walk_below(self):
        clips = islands(of("roof", "_snow_guards"))
        rails = ALL["roof", "_snow_guards"][1]
        self.assertEqual(len(rails), 2)  # over the terrace, along its two sides
        s = [sum(bounds(i)[0]) / 2 for i in clips if bounds(i)[1][0] > 0.5]
        self.assertAlmostEqual((min(s) + max(s)) / 2, 26.8, delta=0.4)  # over the main entrance
        self.assertLess(max(s) - min(s), 8)
        self.assertFalse([i for i in clips if bounds(i)[0][0] > 50])  # none in the north

    def test_seven_fans_and_two_stacks_stand_over_the_crest(self):
        tops = [f for f in of("rooftop", "_fans", "fan") if bounds([f])[2][0] > 167.5]
        self.assertEqual(len(islands([f for f in tops if len(f) == 4])), 7)
        self.assertAlmostEqual(bounds(tops)[2][1], 168.7, delta=0.03)
        stacks = [f for f in of("rooftop", "_stacks", "fan") if bounds([f])[2][1] > 168]
        self.assertAlmostEqual(bounds(stacks)[2][1], 168.2, delta=0.03)


class Terrace(unittest.TestCase):
    def test_the_storey_under_the_terrace(self):
        s, u, _ = bounds(of("terrace", ""))
        self.assertAlmostEqual(s[0], -2.38, delta=0.02)  # the window sills in the south
        self.assertAlmostEqual(u[0], -36.19, delta=0.02)  # and in the east
        coping = [f for f in of("terrace", "_courses", "pale") if bounds([f])[2][0] > 148]
        self.assertAlmostEqual(bounds(coping)[2][1], 148.38, delta=0.02)

    def test_three_tall_bays_look_on_the_patio(self):
        glass = [f for f in of("terrace", "", "glass") if bounds([f])[2][1] > 145.9]
        middles = sorted(sum(bounds([f])[0]) / 2 for f in glass if bounds([f])[0][0] > 17)
        for at, want in zip(middles, (20.6, 26.83, 33.05), strict=True):
            self.assertAlmostEqual(at, want, delta=0.05)

    def test_the_bays_have_stout_posts_and_slim_rails(self):
        bays = PLANS["terrace"]["upper"]["bays"]
        self.assertAlmostEqual(bays["post"], 0.25, delta=0.03)
        self.assertLess(bays["bar"], 0.12)

    def test_the_doors_have_panes_down_to_the_foot(self):
        glass = [f for f in of("terrace", "", "glass") if len(f) == 4]
        for at, foot in ((12.4, 143.35), (16.12, 137.7)):
            near = [bounds([f])[2][0] for f in glass if abs(sum(bounds([f])[0]) / 2 - at) < 0.9]
            self.assertAlmostEqual(min(near), foot, delta=0.02)

    def test_the_stripes_of_the_paving_keep_one_grid(self):
        solids = islands(of("terrace", "_floor", "greyslab"))
        starts = {round(bounds(f)[0][0], 3) for f in solids}
        for s in starts:
            steps = (s - 4.5) / 1.214
            self.assertAlmostEqual(steps, round(steps), delta=0.01)
        self.assertEqual(len(starts), 25 + 2)  # the two before the south door

    def test_the_floor_lies_under_the_doors(self):
        s, u, z = bounds(of("terrace", "_floor"))
        self.assertTrue(147.4 <= z[0] and z[1] < 147.7)
        self.assertAlmostEqual(
            height(of("terrace", "_floor", "sedum"), 10, -32), 147.64, delta=0.01
        )
        self.assertAlmostEqual(height(of("terrace", "_floor", "pad"), 33, -30), 147.58, delta=0.01)

    def test_the_low_block(self):
        s, u, z = bounds(of("terrace", "_low_block"))
        self.assertAlmostEqual(s[1] - s[0], 16.9, delta=0.05)
        self.assertAlmostEqual(u[0], -42.52, delta=0.05)
        self.assertAlmostEqual(
            height(of("terrace", "_low_block", "deck"), 6, -39), 143.05, delta=0.01
        )
        self.assertLess(z[0], 136.1)  # the ground dips at its south-east corner
        stone = bounds(of("terrace", "_low_courses", "base"))
        self.assertLessEqual(stone[2][0], z[0])
        heads = [f for f in of("terrace", "_low_block", "glass") if bounds([f])[2][1] > 140.5]
        middles = sorted(sum(bounds([f])[0]) / 2 for f in heads)
        for at, want in zip(middles, (1.48, 6.17, 10.8), strict=True):
            self.assertAlmostEqual(at, want, delta=0.05)


class Porches(unittest.TestCase):
    def test_a_porch_in_the_corner_beside_each_side_door(self):
        for name, lo, hi in (("south", -2.25, 1.1), ("north", 52.77, 56.12)):
            with self.subTest(name):
                s, u, z = bounds(of("porches", f"_{name}_porch"))
                self.assertAlmostEqual(s[0], lo, delta=0.12)
                self.assertAlmostEqual(s[1], hi, delta=0.12)
                self.assertAlmostEqual(z[1], 142.12, delta=0.05)

    def test_the_stone_base_runs_round_the_porches(self):
        for name in ("south", "north"):
            s, u, z = bounds(of("porches", f"_{name}_porch", "base"))
            self.assertAlmostEqual(z[1], 137.96, delta=0.01)
            self.assertAlmostEqual(u[1], -9.27, delta=0.02)
            stone = of("porches", f"_{name}_porch", "stone")
            cornice = bounds([f for f in stone if f[0][2] > 140])
            self.assertAlmostEqual(cornice[2][0], 141.72, delta=0.02)


class Volumes(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]
    RING = [((s, u)) for s, u in ((-4.0, 3.0), (-4.0, -45.0), (58.4, -45.0), (58.4, 3.0))]

    @staticmethod
    def place(x, y):
        """A place on the map in the building's frame."""
        (x0, y0), (c, k) = (PLANS["walls"]["frame"][n] for n in ("origin", "toward"))
        return c * (x - x0) + k * (y - y0), -k * (x - x0) + c * (y - y0)

    def test_the_rules_are_those_the_export_takes(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES)), 2)

    def test_the_ring_holds_the_old_building_and_the_new_one(self):
        ring = [self.place(*p) for p in self.RULES[0]["ring"]]
        for p, q in zip(ring, self.RING, strict=True):
            self.assertLess(math.dist(p, q), 0.02)
        for name in MODULES:
            whole = [f for (n, _), (parts, _) in ALL.items() if n == name for f in faces_of(parts)]
            s, u, _ = bounds(whole)
            self.assertTrue(-3.7 < s[0] and s[1] < 58.1 and -44.7 < u[0] and u[1] < 2.7, name)

    def test_the_ring_leaves_the_lamps_and_the_halls_beside_it(self):
        lamps = ((38.07, 163.03), (48.12, 184.82))
        halls = ((130.0, 211.0), (43.0, 226.0), (89.0, 231.0), (77.0, 148.0))
        for at in (*lamps, *halls):
            s, u = self.place(*at)
            self.assertFalse(-4 < s < 58.4 and -45 < u < 3, at)

    def test_only_the_old_building_and_what_stood_on_it_go(self):
        stays = [re.compile(k) for k in self.RULES[0]["keep"]]
        goes = (
            "CELS east side (plan LiDAR 2017; details UNVERIFIED) COLE_stucco_plain_bq",
            "CCIS_building MSU_roof_tile_plain_red",
            "Roof_hvac (DSM boxes, positions UNVERIFIED) ek_HVAC_galv_panels",
            "Roof_vent Roof_vent_dark_metal",
            "el_vent_hoods ek_coping_metal",
        )
        for label in goes:
            self.assertFalse(any(k.search(label) for k in stays), label)
        for label in (
            "Terrain_LiDAR_DTM_1m_pf Ground_ortho_grass",
            "Footpaths_OSM Paving_concrete",
            "SW_ground_quads_concrete_0_1 SW_concrete_base",
            "Lamp_Post_Acorn_Period PowderCoat_Black",
        ):
            self.assertTrue(any(k.search(label) for k in stays), label)


if __name__ == "__main__":
    unittest.main()
