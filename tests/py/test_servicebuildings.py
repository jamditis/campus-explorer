"""The service buildings: what the scans, the aerials and two photographs of the plant say,
checked on the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import unseen  # noqa: E402
from servicebuildings import cogeneration, flat, greenhouse, materials  # noqa: E402
from solids import bounds, faces_of, islands, loose, shared_planes, volume  # noqa: E402

FOLDER = SCRIPTED / "servicebuildings"
MODULES = {
    "police": flat,
    "maintenance": flat,
    "fieldhouse": flat,
    "cogeneration": cogeneration,
    "greenhouse": greenhouse,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): dict(a) for n, m in MODULES.items() for label, a, _ in m.parts(PLANS[n])}
UNVERIFIED = {
    ("police", "_walls_UNVERIFIED"),
    ("maintenance", "_walls_UNVERIFIED"),
    ("fieldhouse", "_walls_UNVERIFIED"),
    ("fieldhouse", "_lean_to_UNVERIFIED"),
    ("cogeneration", "_walls_UNVERIFIED"),
    ("maintenance", "_awning_UNVERIFIED"),
    ("cogeneration", "_dish_UNVERIFIED"),
    ("cogeneration", "_annex_fittings_UNVERIFIED"),
    ("greenhouse", "_bars_UNVERIFIED"),
}


def of(name):
    """All faces of a building."""
    return [f for (n, _), made in ALL.items() if n == name for f in faces_of(made.items())]


def level(faces, z, near=0.005):
    """The faces that lie level at height z."""
    return [f for f in faces if all(abs(p[2] - z) < near for p in f)]


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, made in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made.items()))[:3], [])

    def test_every_solid_looks_out(self):
        for key, made in ALL.items():
            for piece in islands(faces_of(made.items())):
                box = bounds(piece)
                with self.subTest((key, box)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in box)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        for name in MODULES:
            with self.subTest(name):
                self.assertEqual(shared_planes(of(name), of(name))[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made in ALL.values() for key, faces in made.items() if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_what_is_guessed_carries_the_mark(self):
        self.assertEqual({k for k in ALL if k[1].endswith("_UNVERIFIED")}, UNVERIFIED)
        for name, plan in PLANS.items():
            with self.subTest(name):
                self.assertTrue(plan["evidence"] and plan["unverified"])

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Service_{PLANS[name]['name']}{label}"), 63)

    def test_the_buildings_stay_light(self):
        for name in MODULES:
            self.assertLess(sum(len(f) - 2 for f in of(name)), 4000)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Service_{PLANS[name]['name']}{label}"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)


class Police(unittest.TestCase):
    def test_the_walls_stand_where_the_scan_has_them(self):
        made = ALL["police", "_walls_UNVERIFIED"]
        (s, u, z) = bounds([*made["wall"], *made["round wall"]])
        for got, want in zip((*s, *u, z[1]), (-2.6, 21.5, -2.5, 23.93, 126.38), strict=True):
            self.assertAlmostEqual(got, want, delta=0.03)
        self.assertLess(z[0], 120.2)  # 0.4 m under the lowest ground at the walls

    def test_the_main_block_ends_where_the_scan_has_its_north_rim(self):
        made = ALL["police", "_walls_UNVERIFIED"]["wall"]
        self.assertAlmostEqual(max(p[1] for f in made for p in f if p[0] > 9), 14.35, 2)

    def test_the_bay_in_the_south_wall_is_round(self):
        faces = ALL["police", "_walls_UNVERIFIED"]["round wall"]
        self.assertEqual(len(faces), 18)
        for p in (p for f in faces for p in f):
            self.assertAlmostEqual(((p[0] - 4.9) ** 2 + (p[1] + 0.15) ** 2) ** 0.5, 2.35, 2)

    def test_the_dark_roof_lies_in_its_pale_rim(self):
        deck = level(ALL["police", "_walls_UNVERIFIED"]["police_deck"], 126.24)
        self.assertTrue(deck)
        self.assertAlmostEqual(bounds(ALL["police", "_roof"]["coping"])[2][1], 126.41, 2)

    def test_the_sheds_that_are_gone_are_on_record_and_not_built(self):
        self.assertEqual(len(PLANS["police"]["sheds"]), 2)
        self.assertEqual(flat.sheds(PLANS["police"]), {})

    def test_a_shed_that_stands_closes(self):
        plan = {"sheds": [{"s": [0, 3], "u": [0, 2], "z": [0, 2.4, 3.1]}]}
        faces = [f for fs in flat.sheds(plan).values() for f in fs]
        self.assertEqual(loose(faces), [])
        self.assertAlmostEqual(volume(faces), 3 * 2 * 2.75, 6)


class Maintenance(unittest.TestCase):
    def test_two_roofs_on_two_levels(self):
        deck = ALL["maintenance", "_walls_UNVERIFIED"]["maintenance_deck"]
        self.assertTrue(level(deck, 124.97) and level(deck, 125.77))

    def test_the_white_canopy_fills_the_north_corner_over_open_ground(self):
        slab = [
            i for i in islands(ALL["maintenance", "_roof"]["white"]) if bounds(i)[0][0] == 11.55
        ]
        (s, u, z) = bounds(slab[0])
        self.assertEqual((s, u, z), ((11.55, 17.5), (9.8, 12.35), (124.46, 124.76)))

    def test_the_round_canopy_covers_the_door_in_the_notch(self):
        s, u, z = bounds(ALL["maintenance", "_awning_UNVERIFIED"]["awning"])
        self.assertAlmostEqual(z[1], 124.08, 2)
        leaves = [bounds([f]) for f in ALL["maintenance", "_walls_UNVERIFIED"]["door"]]
        door = [b for b in leaves if b[0][0] > 60]
        self.assertEqual(len(door), 1)
        self.assertTrue(s[0] < door[0][0][0] < door[0][0][1] < s[1])
        self.assertTrue(door[0][1][1] < 2.2 < u[1])

    def test_no_coping_where_the_low_block_runs_into_the_high_one(self):
        for f in ALL["maintenance", "_roof"]["coping"]:
            if max(p[2] for p in f) < 125.5:
                self.assertLess(max(p[0] for p in f), 17.6)


class FieldHouse(unittest.TestCase):
    def test_the_rectangle_and_its_roof(self):
        made = ALL["fieldhouse", "_walls_UNVERIFIED"]
        s, u, _ = bounds(made["wall"])
        self.assertEqual((s, u), ((0.0, 23.65), (0.0, 18.95)))
        self.assertTrue(level(made["field_deck"], 122.15))

    def test_twelve_white_vents(self):
        vents = [i for i in islands(ALL["fieldhouse", "_roof"]["white"]) if bounds(i)[2][0] > 122]
        self.assertEqual(len(vents), 12)

    def test_the_lean_to_falls_away_from_the_wall(self):
        roof = ALL["fieldhouse", "_lean_to_UNVERIFIED"]["lean_deck"][0]
        heights = {round(p[1], 2): round(p[2], 2) for p in roof}
        self.assertLess(heights[-4.0], heights[0.05])


class Cogeneration(unittest.TestCase):
    def test_the_red_edge_falls_round_the_roof(self):
        made = ALL["cogeneration", "_roof_plate"]
        s, u, z = bounds(made["red"])
        self.assertEqual((s, u, z), ((-0.08, 31.1), (-0.08, 17.55), (132.25, 133.17)))
        self.assertEqual(len(level(made["plant_deck"], 133.17)), 1)

    def test_six_white_piers_stand_before_each_end_wall(self):
        found = [bounds(i) for i in islands(ALL["cogeneration", "_piers"]["wall"])]
        tall = [b for b in found if b[2][1] - b[2][0] > 10]
        self.assertEqual(sum(b[0][1] < 1.73 for b in tall), 6)
        self.assertEqual(sum(b[0][0] > 29.2 for b in tall), 6)

    def test_the_slab_round_each_pair_stops_short_of_the_wall(self):
        found = [bounds(i) for i in islands(ALL["cogeneration", "_piers"]["wall"])]
        slabs = [b for b in found if abs(b[2][1] - 125.25) < 0.001]
        self.assertEqual(len(slabs), 6)
        self.assertTrue(all(b[0][1] < 1.0 or b[0][0] > 30.0 for b in slabs))

    def test_the_dish_looks_up_to_the_west_as_the_scan_has_it(self):
        n = PLANS["cogeneration"]["dish"]
        s, _, z = bounds(ALL["cogeneration", "_dish_UNVERIFIED"]["white"])
        self.assertAlmostEqual(z[1], 135.5, delta=0.05)
        # the scan's slope: 134.05 at s 22.4 to 22.8, 135.29 at s 23.15
        self.assertTrue(22.0 < s[0] and s[1] > 23.15 and n["rise"] < 45)

    def test_the_end_walls_stand_back_under_the_plate(self):
        s, _, _ = bounds(ALL["cogeneration", "_walls_UNVERIFIED"]["wall"])
        self.assertEqual(s, (1.73, 29.2))

    def test_no_dark_slot_in_the_east_and_west_walls(self):
        for f in ALL["cogeneration", "_walls_UNVERIFIED"]["slot"]:
            across = {round(p[1], 3) for p in f}
            self.assertEqual(len(across), 1)

    def test_the_annex_stands_against_the_north_wall(self):
        self.assertTrue(level(ALL["cogeneration", "_walls_UNVERIFIED"]["annex_deck"], 127.25))


class Greenhouse(unittest.TestCase):
    def test_the_ridge_and_the_eaves(self):
        s, u, z = bounds(ALL["greenhouse", "_glass"]["glass"])
        self.assertEqual((s, u), ((0.0, 24.05), (0.0, 5.8)))
        self.assertAlmostEqual(z[1], 116.8, 2)

    def test_the_pale_band_lies_on_the_south_slope_under_the_ridge(self):
        (face,) = ALL["greenhouse", "_glass"]["shade"]
        _, u, z = bounds([face])
        self.assertLessEqual(u[1], 2.9)
        self.assertAlmostEqual(z[1], 116.8, 2)

    def test_four_white_fans_before_the_north_wall(self):
        boxes = [b for i in islands(ALL["greenhouse", "_fans"]["white"]) if (b := bounds(i))]
        stand = [b for b in boxes if b[2][0] < 112.5]
        self.assertEqual(len(stand), 4)
        self.assertTrue(all(b[1][0] > 5.8 for b in stand))


if __name__ == "__main__":
    unittest.main()
