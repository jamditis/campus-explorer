"""The university's buildings on Clove Road (Clinical Services, Vehicle Maintenance, University
Facilities): what the airborne scan (2023), the photograph of the entrance and the drone photograph
say, checked on the finished faces; and that every part closes. Also the low roofs of
`facade/gabled.py`."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from cloveroad import materials, shed  # noqa: E402
from facade import gabled  # noqa: E402
from facade.lines import frame  # noqa: E402
from solids import bounds, faces_of, islands, loose, middle, shared_planes, volume  # noqa: E402

FOLDER = SCRIPTED / "cloveroad"
NAMES = ("clinical", "vehicle", "facilities")
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in NAMES}
ALL = {(n, label): parts for n in NAMES for label, parts, _ in shed.parts(PLANS[n])}
VOLUMES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]
SMALL = {"rail", "steel"}


def of(name, label, key=None):
    return [f for k, faces in ALL[name, label] if key in (None, k) for f in faces]


def boxes(name, label, key):
    return [bounds(p) for p in islands(of(name, label, key))]


def panes(name, label, side):
    """The glass of one long side ("front" or "back"): {(s0, s1, z0, z1)}."""
    out = set()
    for f in of(name, label, "glass"):
        s, u, z = bounds([f])
        if u[1] - u[0] < 0.001 and (u[0] < 5) == (side == "front"):
            out.add((*(round(v, 2) for v in s), *(round(v, 2) for v in z)))
    return out


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, parts in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(parts))[:3], [])
                for piece in islands(faces_of(parts)):
                    self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_no_two_faces_in_view_share_a_plane(self):
        """The rails' posts and bars, all of one black, may meet."""
        for name in NAMES:
            mine = [parts for (n, _), parts in ALL.items() if n == name]
            whole = [f for parts in mine for f in faces_of(parts)]
            flat = [f for parts in mine for k, faces in parts if k not in SMALL for f in faces]
            self.assertEqual(shared_planes(flat, whole)[:20], [], name)

    def test_the_materials_are_those_in_use(self):
        used = {key for parts in ALL.values() for key, faces in parts if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Clove_Road_{PLANS[name]['name']}{label}"), 63)

    def test_the_buildings_stay_light(self):
        for name in NAMES:
            rings = [f for (n, _), parts in ALL.items() if n == name for f in faces_of(parts)]
            self.assertLess(sum(len(r) - 2 for r in rings), 25_000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        for key in (
            ("clinical", "_walls_back_UNVERIFIED"),
            ("clinical", "_head_walls_UNVERIFIED"),
            ("clinical", "_vestibule_UNVERIFIED"),
            ("vehicle", "_walls_rear_UNVERIFIED"),
            ("facilities", "_walls_UNVERIFIED"),
            ("facilities", "_rails_UNVERIFIED"),
            ("facilities", "_roof_ribs_UNVERIFIED"),
        ):
            self.assertIn(key, ALL)
        for plan in PLANS.values():
            self.assertTrue(plan["evidence"] and plan["unverified"])

    def test_guessed_ribs_leave_the_roof_as_it_was(self):
        plan = PLANS["facilities"]
        plain = plan | {"sheet": plan["sheet"] | {"guessed_ribs": False}}
        whole = dict(next(a for label, a, _ in shed.parts(plain) if label == "_roof"))
        apart = of("facilities", "_roof", "red_roof"), of("facilities", "_roof_ribs_UNVERIFIED")
        self.assertTrue(all(apart))
        self.assertCountEqual(whole["red_roof"], [*apart[0], *apart[1]])


class Clinical(unittest.TestCase):
    def test_nine_large_windows_and_the_entrance(self):
        front = panes("clinical", "_walls", "front")
        columns = sorted({p[0] for p in front if abs(p[3] - 103.44) < 0.05})
        starts = [s for i, s in enumerate(columns) if i == 0 or s - columns[i - 1] > 1.2]
        found = [s - 0.07 for s in starts]
        photo = [10.0, 17.1, 24.35, 31.65, 39.02, 46.2, 53.5, 60.9, 68.2, 75.6]
        self.assertEqual(len(found), 10)
        for a, b in zip(found, photo, strict=True):
            self.assertAlmostEqual(a, b, delta=0.05)

    def test_the_entrance_has_rails_at_the_heights_of_the_photograph(self):
        side = [p for p in panes("clinical", "_walls", "front") if 39.0 < p[0] < 39.2]
        self.assertEqual(len(side), 4)
        for low, z in zip(
            sorted(p[2] for p in side), (100.52, 101.255, 102.005, 102.755), strict=True
        ):
            self.assertAlmostEqual(low, z, delta=0.03)

    def test_the_roof(self):
        s, u, z = bounds(of("clinical", "_roof", "red_roof"))
        self.assertAlmostEqual(z[1], 105.58, delta=0.03)  # the ridge at 105.54 with its ribs
        self.assertAlmostEqual(s[0], -18.6, delta=0.05)
        self.assertAlmostEqual(u[1], 30.85, delta=0.05)

    def test_seven_steps_to_the_landing(self):
        noses = {
            round(z, 2)
            for f in of("clinical", "_landings")
            if bounds([f])[2][0] == bounds([f])[2][1] and 39 < bounds([f])[0][0] < 40
            for z in bounds([f])[2]
            if z > 99
        }
        self.assertEqual(len(noses), 6)  # and the landing itself
        self.assertAlmostEqual(min(noses), 100.45 - 6 * 0.174, delta=0.02)
        last = min(
            bounds([f])[1][0]
            for f in of("clinical", "_landings")
            if bounds([f])[2][1] > 99.3 and 39.4 < bounds([f])[0][0] < 39.6
        )
        self.assertAlmostEqual(last, -4.31, delta=0.03)

    def test_the_ramp_goes_down_in_two_runs(self):
        """Each at one in twelve or a little steeper, as the scan has it."""
        for n, down in zip(PLANS["clinical"]["ramps"], (0.59, 0.59), strict=True):
            (_, _), (a, h), (b, k), _ = n["section"]
            self.assertAlmostEqual(h - k, down, delta=0.01)
            self.assertLess(abs(h - k) / abs(b - a), 1 / 12)

    def test_the_letters_stand_over_the_entrance(self):
        s, _, z = bounds(of("clinical", "_letters"))
        for got, want in zip((*s, *z), (38.95, 43.8, 103.98, 104.2), strict=True):
            self.assertAlmostEqual(got, want, delta=0.03)

    def test_the_letters_on_the_end_read_from_outside(self):
        """The lines are as long as in the photograph and begin at the corner of the front."""
        got = bounds(of("clinical", "_end_letters_UNVERIFIED"))
        self.assertAlmostEqual(got[0][1], 80.92, delta=0.02)
        for a, b in zip((*got[1], *got[2]), (0.75, 10.05, 102.72, 104.39), strict=True):
            self.assertAlmostEqual(a, b, delta=0.03)

    def test_the_head_building(self):
        s, u, z = bounds(of("clinical", "_head_walls_UNVERIFIED", "white"))
        for got, want in zip((*s, *u), (-18.6, -0.2, -5.95, 26.2), strict=True):
            self.assertAlmostEqual(got, want, delta=0.02)
        self.assertAlmostEqual(z[1], 108.45, delta=0.02)
        self.assertAlmostEqual(
            bounds(of("clinical", "_head_box", "red_roof"))[2][1], 111.35, delta=0.02
        )
        self.assertAlmostEqual(bounds(of("clinical", "_vestibule_roof"))[2][1], 104.66, delta=0.02)


class Vehicle(unittest.TestCase):
    def test_three_red_doors(self):
        leaves = [b for b in boxes_of_door() if b[0][1] - b[0][0] > 4]
        starts = sorted({round(b[0][0] - 0.08, 1) for b in leaves if b[2][1] - b[2][0] < 1})
        self.assertEqual(starts, [13.3, 19.4, 25.4])

    def test_a_red_post_stands_at_each_side_of_each_door(self):
        posts = sorted(b[0][0] + 0.09 for b in boxes("vehicle", "_fittings", "bollard_red"))
        jambs = [13.3, 17.65, 19.35, 23.75, 25.45, 29.75]
        self.assertEqual(len(posts), 6)
        for s, jamb in zip(posts, jambs, strict=True):
            self.assertAlmostEqual(s, jamb, delta=0.5)

    def test_the_roof(self):
        s, u, z = bounds(of("vehicle", "_roof"))
        self.assertAlmostEqual(u[1], 31.3, delta=0.1)
        self.assertAlmostEqual(z[1], 105.02, delta=0.1)
        self.assertAlmostEqual(s[1], 31.65, delta=0.05)


def boxes_of_door():
    return [bounds([f]) for f in of("vehicle", "_walls", "door")]


class Facilities(unittest.TestCase):
    def test_vents_and_landings(self):
        self.assertGreaterEqual(len(PLANS["facilities"]["vents"]), 10)
        self.assertAlmostEqual(bounds(of("facilities", "_landings"))[2][1], 100.42, delta=0.04)
        self.assertAlmostEqual(
            bounds(of("facilities", "_roof", "red_roof"))[2][1], 105.24, delta=0.03
        )

    def test_the_doors_stand_at_the_landings(self):
        plan = PLANS["facilities"]
        landings = [n[0] for n in plan["slabs"][1:]]
        doors = plan["walls"][0]["openings"][0]["at"]
        self.assertEqual(len(doors), len(landings))
        for (a, b), (c, d) in zip(doors, landings, strict=True):
            self.assertTrue(c <= a < b <= d)


class Gabled(unittest.TestCase):
    LINE = [(0.0, 3.0), (2.0, 3.5), (5.0, 3.1)]
    N = {"pitch": 0.5, "rib": 0.04, "high": 0.04, "rake": (0.05, 0.2)}

    def test_a_roof_is_closed_over_level_walls(self):
        made = gabled.roof(self.LINE, 2.8, (0.0, 4.0), self.N)
        faces = [f for part in made.values() for f in part]
        self.assertEqual(loose(faces), [])
        for piece in islands(faces):
            self.assertGreater(volume(piece, middle(piece)), 0)
        self.assertAlmostEqual(bounds(made["trim"])[0][0], -0.05)
        self.assertAlmostEqual(bounds(made["wall"])[2][0], 2.8)

    def test_an_end_without_an_edge(self):
        made = gabled.roof(self.LINE, 2.8, (0.0, 4.0), self.N, (False, True))
        self.assertGreater(bounds(made["trim"])[0][0], 3.8)

    def test_a_gutter_hangs_outside(self):
        faces = gabled.gutter(-0.1, (0.0, 4.0), (2.7, 2.9), 0.13, -1)
        self.assertEqual([round(v, 2) for v in bounds(faces)[1]], [-0.23, -0.1])


class Place(unittest.TestCase):
    def old(self):
        for file in ("l60_north", "l60_south"):
            plan = json.loads((SCRIPTED / "lot60" / f"{file}.json").read_text())
            yield from plan["buildings"]

    def test_the_volumes_take_the_old_blocks_and_no_other(self):
        going = set()
        for v in VOLUMES:
            for b in self.old():
                if all(geom.inside(v["ring"], *p[:2]) for p in b["ring"]):
                    going.add(b["name"])
        self.assertEqual(
            going,
            {
                "L6N_University_Facilities",
                "L6N_Clinical_Services",
                "L6N_Clinical_Services_annex",
                "L6N_Clinical_Services_NE_strip",
                "L6N_Clinical_Services_entrance",
                "L6S_MSU_Vehicle_Maintenance_main",
                "L6S_MSU_Vehicle_Maintenance_annex",
            },
        )
        for b in self.old():
            if b["name"] not in going:
                for v in VOLUMES:
                    self.assertFalse(any(geom.inside(v["ring"], *p[:2]) for p in b["ring"]))

    def test_the_volumes_take_blocks_of_any_name(self):
        """The export joins the blocks of one material of a tile under the first block's name."""
        for v in VOLUMES:
            (keep,) = v["keep"]
            self.assertIsNone(re.match(keep, "SW_L60_north_L6N_tank_1_UNVERIFIED SW_glass_window"))
            for stays in ("SW_ground_lot60_asphalt_-1_9", "SW_L60_lot_L6L_lamp_spine_walk"):
                self.assertIsNotNone(re.match(keep, stays))

    def test_the_new_buildings_lie_inside_the_volumes(self):
        rings = dict(zip(("clinical", "facilities", "vehicle"), VOLUMES, strict=True))
        for (name, label), parts in ALL.items():
            if any(word in label for word in ("landings", "rails", "fittings")):
                continue
            line = frame(PLANS[name])
            for f in faces_of(parts):
                for s, u, _ in f:
                    self.assertTrue(geom.inside(rings[name]["ring"], *line(s, u, 0)[:2]), (s, u))

    def test_the_footprint_reads(self):
        self.assertEqual(len(supersede.check_volumes(VOLUMES)), 3)


if __name__ == "__main__":
    unittest.main()
