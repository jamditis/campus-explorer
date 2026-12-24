"""The TV tower of Montclair State University with its building and yard: what photographs with
solved cameras and the laser scan say, checked on the finished parts, and that all is closed."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import unseen  # noqa: E402
from solids import bounds, faces_of, height, islands, loose, shared_planes, volume  # noqa: E402
from tvmast import antennas, mast, materials, station, yard  # noqa: E402

FOLDER = SCRIPTED / "tvmast"
MODULES = {"mast": mast, "antennas": antennas, "station": station, "yard": yard}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
TOWER = PLANS["mast"]
INFERRED = {
    ("mast", "_beacons_UNVERIFIED"),
    ("station", "_walls_UNVERIFIED"),
    ("station", "_door_UNVERIFIED"),
    ("yard", "_rack_UNVERIFIED"),
    ("yard", "_cabinets_UNVERIFIED"),
}


def of(name, label, *keys):
    return faces_of(ALL[name, label][0], *keys)


def triangles(names=MODULES):
    parts = [v for (name, _), v in ALL.items() if name in names]
    faces = sum(len(f) - 2 for made, _ in parts for f in faces_of(made))
    return faces + sum(20 * len(rods) for _, rods in parts)


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                near = bounds(piece)
                with self.subTest((key, near)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in near)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        faces = [f for made, _ in ALL.values() for f in faces_of(made)]
        self.assertEqual(shared_planes(faces, faces)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {k.split()[-1] for made, _ in ALL.values() for k, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_TV_Tower_{name}{label}"), 63)

    def test_tower_and_yard_stay_light(self):
        self.assertLess(triangles(("mast", "antennas")), 25000)
        self.assertLess(triangles(), 40000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, INFERRED)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_TV_Tower_{name}{label}"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)


class Tower(unittest.TestCase):
    def side(self, z):
        return [math.dist(mast.leg(TOWER, i, z), mast.leg(TOWER, j, z)) for i, j in mast.FACES]

    def test_three_legs_as_the_scan_has_them(self):
        for z, wide in ((121.0, 19.6), (158.0, 13.75), (172.8, 11.4), (195.7, 8.95), (290.0, 2.25)):
            for side in self.side(z):
                self.assertAlmostEqual(side, wide, delta=0.2)

    def test_the_paint_changes_five_times(self):
        colours = [mast.colour(TOWER, z) for z in (125, 160, 190, 220, 250, 285)]
        self.assertEqual(colours, ["orange", "white", "red", "white", "red", "white"])

    def test_no_bar_has_the_wrong_paint(self):
        for key, _, a, b in ALL["mast", ""][1]:
            if key != "cable":
                self.assertEqual(key, mast.colour(TOWER, (a[2] + b[2]) / 2))
                for limit in TOWER["bands"]:
                    self.assertFalse(
                        min(a[2], b[2]) < limit - 0.06 and max(a[2], b[2]) > limit + 0.06
                    )

    def test_the_pole_ends_near_the_height_of_the_licence(self):
        top = max(z for _, _, a, b in ALL["mast", "_beacons_UNVERIFIED"][1] for _, _, z in (a, b))
        self.assertAlmostEqual(top, 120.9 + 200, delta=1.0)
        self.assertAlmostEqual(TOWER["levels"][-1], 120.9 + 172.7, delta=1.5)

    def test_every_leg_stands_in_its_footing(self):
        feet = islands(of("mast", "", "footing"))
        self.assertEqual(len(feet), 3)
        for k, piece in enumerate(feet):
            s, u, z = bounds(piece)
            leg = mast.leg(TOWER, k, TOWER["foot"])
            self.assertTrue(s[0] < leg[0] < s[1] and u[0] < leg[1] < u[1] and z[0] < leg[2] < z[1])

    def test_antennas_hang_beside_the_legs(self):
        for piece in islands(of("antennas", "")):
            middle = [sum(b) / 2 for b in bounds(piece)]
            near = min(math.dist(middle, mast.leg(TOWER, k, middle[2])) for k in range(3))
            self.assertLess(near, 3.3)


class Station(unittest.TestCase):
    def test_the_roof(self):
        faces = of("station", "_roof")
        s, u, _ = bounds(faces)
        self.assertAlmostEqual(s[1] - s[0], 13.7, delta=0.1)
        self.assertAlmostEqual(u[1] - u[0], 20.3, delta=0.1)
        self.assertAlmostEqual(height(faces, 11.0, 15.0), 126.36, delta=0.02)
        self.assertAlmostEqual(height(faces, 8.0, 4.5), 128.76, delta=0.02)
        self.assertAlmostEqual(height(faces, 4.0, 15.0), 128.02, delta=0.02)

    def test_the_walls_end_under_the_ground(self):
        self.assertLess(bounds(of("station", "_walls_UNVERIFIED"))[2][0], 120.4 - 0.4)


class Yard(unittest.TestCase):
    def test_the_tops_of_the_scan(self):
        for label, s, u, top in (
            ("_huts", 13.0, 35.0, 123.5),
            ("_huts", 45.0, 10.0, 119.93),
            ("_huts", 22.9, 15.1, 123.52),
            ("_container", 41.3, -3.05, 122.22),
            ("_bridges", 20.0, 8.0, 123.49),
            ("_bridges", 20.0, 11.45, 124.88),
            ("_bridges", 19.2, 21.6, 123.35),
            ("_rack_UNVERIFIED", 9.5, 24.8, 123.51),
        ):
            with self.subTest((label, s, u)):
                self.assertAlmostEqual(height(of("yard", label), s, u), top, delta=0.06)

    def test_the_dish_opens_to_the_south_and_a_little_up(self):
        bowl = max(islands(of("yard", "_dish", "dish")), key=lambda f: len(f))
        s, u, z = bounds(bowl)
        self.assertAlmostEqual(s[1] - s[0], 9.8, delta=0.1)
        self.assertAlmostEqual(z[1], 130.7, delta=0.15)
        self.assertAlmostEqual(z[0], 121.0, delta=0.15)
        self.assertAlmostEqual(u[1], -14.4, delta=0.2)  # the vertex, behind the rim
        low = min((p for f in bowl for p in f), key=lambda p: p[2])
        high = max((p for f in bowl for p in f), key=lambda p: p[2])
        self.assertLess(low[1], high[1] - 0.8)

    def test_the_fence_leaves_a_gate(self):
        spans = sorted(
            bounds([f])[0] for f in of("yard", "_fences", "wire") if bounds([f])[1][0] > -2.6
        )
        self.assertFalse(any(a < 27.9 < b for a, b in spans))


class Footprint(unittest.TestCase):
    def test_only_the_old_tower_and_its_building_go(self):
        import re

        volume_ = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"][0]
        kept = [
            n
            for n in (
                "SW_TV_mast_UNVERIFIED",
                "SW_TV_bldg_transmitter_UNVERIFIED",
                "SW_ground_tvtower_lawn",
                "SW_TV_yard_UNVERIFIED",
            )
            if any(re.search(k, n) for k in volume_["keep"])
        ]
        self.assertEqual(kept, ["SW_ground_tvtower_lawn", "SW_TV_yard_UNVERIFIED"])


if __name__ == "__main__":
    unittest.main()
