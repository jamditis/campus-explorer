"""The Energy Plant of Montclair State University: what three drone photographs with solved cameras
and the laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import math
import sys
import unittest
from itertools import pairwise
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from energyplant import annex, fittings, hall, materials, roofworks, yard  # noqa: E402
from facade import unseen  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    shared_planes,
    volume,
    within,
)

FOLDER = SCRIPTED / "energyplant"
MODULES = {
    "hall": hall,
    "fittings": fittings,
    "roofworks": roofworks,
    "yard": yard,
    "annex": annex,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
INFERRED = {
    ("hall", "_west_front_UNVERIFIED"),
    ("yard", "_tower_supports_UNVERIFIED"),
    ("annex", "_north_wall_UNVERIFIED"),
}


def of(name, label, *keys):
    return faces_of(ALL[name, label][0], *keys)


def seen(frame):
    """The faces of the parts in one frame: the annex stands in one of its own."""
    return [
        f
        for (n, _), (a, _) in ALL.items()
        if (n == "annex") == (frame == "annex")
        for f in faces_of(a)
    ]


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
        for frame in ("plant", "annex"):
            with self.subTest(frame):
                self.assertEqual(shared_planes(seen(frame), seen(frame))[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {k.split()[-1] for made, _ in ALL.values() for k, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Energy_Plant_{name}{label}"), 63)

    def test_the_plant_stays_light(self):
        rods = sum(20 for _, r in ALL.values() for _ in r)
        faces = sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made))
        self.assertLess(faces + rods, 70000)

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
                    self.assertLessEqual(len(f"SW_Energy_Plant_{name}{label}"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)


class Hall(unittest.TestCase):
    def test_the_heights_of_the_scan(self):
        faces = of("hall", "")
        for s, u, z in (
            (25, 12, 134.61),
            (4, 12, 135.79),
            (20, 0.2, 138.70),
            (0.2, 12, 138.70),
            (8.0, 0.2, 139.04),
            (41.0, 24.4, 139.04),
        ):
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(faces, s, u), z, delta=0.05)

    def test_the_hoods(self):
        """Five on the south, three on each end, none on the north; the lips where the three
        cameras see them."""
        red = [p for p in islands(of("hall", "", "red")) if bounds(p)[2][0] < 135.6]
        south = [p for p in red if bounds(p)[1][0] < -1]
        self.assertEqual(len(red), 11)
        self.assertEqual(len(south), 5)
        s, u, z = bounds([f for p in red for f in p])
        self.assertAlmostEqual(u[0], -1.37, delta=0.04)
        self.assertAlmostEqual(s[1], 42.54, delta=0.08)
        self.assertLess(u[1], 23.6)
        for p, (a, b) in zip(
            sorted(south, key=lambda p: bounds(p)[0][0]),
            ((0.6, 7.7), (8.46, 15.35), (15.99, 22.84), (23.51, 30.14), (30.97, 40.01)),
            strict=True,
        ):
            self.assertAlmostEqual(bounds(p)[0][0], a, delta=0.08)
            self.assertAlmostEqual(bounds(p)[0][1], b, delta=0.08)

    def test_the_arches_of_the_east_end(self):
        slats = bounds(of("hall", "", "slot"))
        self.assertAlmostEqual(slats[1][0], 2.65, delta=0.06)
        self.assertAlmostEqual(slats[1][1], 21.85, delta=0.06)
        self.assertAlmostEqual(slats[2][1], 134.3, delta=0.04)

    def test_the_door_and_the_roller_door(self):
        roll = bounds(of("hall", "", "roller"))
        self.assertAlmostEqual(roll[1][0], 11.32, delta=0.03)
        self.assertAlmostEqual(roll[1][1], 15.32, delta=0.03)
        self.assertAlmostEqual(roll[2][1], 130.97, delta=0.03)
        door = [f for f in of("hall", "", "tan") if bounds([f])[1][1] < 11]
        self.assertAlmostEqual(bounds(door)[2][1], 128.74, delta=0.03)

    def test_the_walls_reach_the_floor_of_the_western_pit(self):
        self.assertLessEqual(bounds(of("hall", "_west_front_UNVERIFIED"))[2][0], 119.25)

    def test_no_wall_ends_over_the_ground_of_the_other_sides(self):
        self.assertLessEqual(bounds(of("hall", "", "wall"))[2][0], 125.25)

    def test_the_stone_leaves_the_arches_free(self):
        stone = of("hall", "", "stone")
        self.assertAlmostEqual(bounds(stone)[2][1], 128.69, delta=0.02)
        for f in stone:
            s, u, _ = bounds([f])
            if u[1] < -0.02:
                for m in PLANS["hall"]["arches"]["south"]:
                    self.assertFalse(s[0] < m < s[1])


class Yard(unittest.TestCase):
    def test_the_cooling_towers(self):
        faces = of("yard", "")
        for s, u in ((1.5, 31.2), (18.0, 37.0), (22.6, 31.2), (30.4, 37.2)):
            self.assertAlmostEqual(height(faces, s, u), 134.8, delta=0.05)
        blades = islands(of("yard", "", "blade"))
        self.assertEqual(len(blades), 6 * 9)  # six fans of eight blades and a hub

    def test_the_generator_and_the_platforms(self):
        faces = of("yard", "")
        self.assertAlmostEqual(height(faces, 43.6, 31.0), 129.47, delta=0.03)
        self.assertAlmostEqual(height(faces, 33.0, 32.0), 128.55, delta=0.03)
        self.assertAlmostEqual(height(faces, 40.2, 33.0), 128.5, delta=0.03)

    def test_the_tall_fence_hides_the_generator_from_the_drive(self):
        f = PLANS["yard"]["tall_fence"]
        self.assertEqual(f["line"]["points"][0], [42.5, 25.2])
        black = of("yard", "", "black")
        for s, u in ((43.3, 26.08), (45.7, 28.47), (50.7, 33.85)):
            self.assertAlmostEqual(height(black, s, u), 129.75, delta=0.06)
        s, u, z = bounds([q for q in black if bounds([q])[0][0] > 41 and bounds([q])[2][1] > 130])
        self.assertAlmostEqual(z[1], 130.23, delta=0.01)  # the post of the gate
        self.assertAlmostEqual(s[0], 41.67, delta=0.02)

    def test_no_pipe_ends_in_the_air(self):
        """The ends of the thick pipes in the yard lie in the ground, or in a cap."""
        ends = [q["points"][k][2] for q in PLANS["yard"]["pipes"][:2] for k in (0, -1)]
        self.assertEqual([round(z, 1) for z in ends], [125.3, 127.5, 125.3, 127.5])
        for n in ("yard", "fittings"):
            for q in PLANS[n]["pipes"]:
                for p, r in pairwise(q["points"]):
                    self.assertGreaterEqual(math.dist(p, r), 1.5 * q.get("bend", 0))

    def test_the_sign_in_the_lawn_can_be_read_from_the_east(self):
        white = [q for q in of("yard", "", "sign") if bounds([q])[1][0] < -5]
        s, u, z = bounds(white)
        self.assertAlmostEqual(s[1], 19.17, delta=0.02)
        self.assertTrue(-7.26 < u[0] and u[1] < -5.92 and 127.7 < z[0] and z[1] < 128.27)


class Annex(unittest.TestCase):
    def test_the_box_of_the_photographs(self):
        s, u, _ = bounds(of("annex", "", "wall"))
        self.assertAlmostEqual(s[1], 12.0, delta=0.03)
        self.assertAlmostEqual(u[1], 21.55, delta=0.03)
        red = of("annex", "", "red")
        self.assertAlmostEqual(bounds(red)[0][1], 12.92, delta=0.06)
        self.assertAlmostEqual(bounds(red)[1][0], -0.92, delta=0.06)
        self.assertAlmostEqual(height(red, 6.0, -0.2), 131.98, delta=0.05)

    def test_the_blind_arches_of_the_east_wall(self):
        """Three shallow grounds behind the face of the wall, between the joints."""
        wall = [q for q in of("annex", "", "wall") if bounds([q])[0][0] > 11.9]
        ground, face = (
            [
                q
                for q in wall
                if abs(bounds([q])[0][1] - s) < 0.001 and len({round(p[0], 4) for p in q}) == 1
            ]
            for s in (11.95, 12.0)
        )
        self.assertEqual((len(ground), len(face)), (1, 1))
        for a0, a1 in PLANS["annex"]["blinds"]["u"]:
            m = (a0 + a1) / 2
            self.assertFalse(within(m, 128.5, face[0], 1, 2))
            self.assertTrue(within(m, 127.0, face[0], 1, 2))
            self.assertFalse(any(a0 - 0.3 < u < a1 + 0.3 for u in PLANS["annex"]["joints_east"]))

    def test_the_door(self):
        s, _, z = bounds(of("annex", "", "tan"))
        self.assertAlmostEqual(s[0], 2.36, delta=0.03)
        self.assertAlmostEqual(z[1], 128.5, delta=0.03)

    def test_the_walls_end_under_the_roof(self):
        for s in (0.1, 6.0, 11.0):
            p = PLANS["annex"]
            self.assertLess(height(of("annex", "", "wall"), s, 1.0), annex.fall(p, s))


if __name__ == "__main__":
    unittest.main()
