"""The Children's Center from outside: what the 2017 laser scan and the photographs of 2016 and 2018
say, checked on the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from childrenscenter import materials, porch, roof, tower, walls  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    plane,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "childrenscenter"
MODULES = {"walls": walls, "roof": roof, "porch": porch, "tower": tower}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
SEEN = [f for made, _ in ALL.values() for f in faces_of(made)]
ROOF = [f for (n, _), (made, _) in ALL.items() if n in ("roof", "tower") for f in faces_of(made)]


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                box = bounds(piece)
                with self.subTest((key, box)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in box)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        """Undersides do not count: those in the ground, and those of the tiles along the gables."""
        flat = [f for f in SEEN if (p := plane(f)) and p[0][2] > -0.85]
        self.assertEqual(shared_planes(flat, SEEN)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_viewer_keeps_the_colour_of_the_roof(self):
        """viewer/tone.js (fixClayRoofTone) gives pale and dull red tiles the clay of the halls."""
        code = materials.MATERIALS["tile"][2]
        r, g, b = (((int(code[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (1, 3, 5))
        self.assertFalse(r > 0.4 and g > 0.25 and r - b > 0.15)
        self.assertFalse(0.3 < r < 0.5 and r > 2.4 * g)
        self.assertTrue(r > 2 * g > 2 * b)  # a red orange all the same

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Childrens_Center_{name}{label}"), 63)

    def test_the_house_stays_light(self):
        """The old one had 55,000 triangles."""
        self.assertLess(sum(len(f) - 2 for f in SEEN), 25000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {key for key in ALL if key[1].endswith("_UNVERIFIED")}
        self.assertEqual(
            hidden,
            {
                ("walls", "_south_wall_UNVERIFIED"),
                ("roof", "_south_bay_UNVERIFIED"),
                ("roof", "_feet_of_bays_UNVERIFIED"),
                ("tower", "_south_side_UNVERIFIED"),
            },
        )

    def test_the_walls_stand_in_the_ground(self):
        """The ground round the house runs from 110.35 to 110.76 m."""
        for key in (("walls", "_north_bar"), ("walls", "_wing"), ("porch", "_columns")):
            self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 110.1)


class Roof(unittest.TestCase):
    def test_the_slopes_lie_on_the_scan(self):
        """Heights of the 2017 scan on every roof, 10 cm."""
        for e, n, z in (
            (-6.0, 15.0, 115.53), (7.0, -12.0, 115.11), (-7.0, 34.5, 116.19), (7.0, -29.0, 116.19),
            (4.0, 42.0, 115.73), (17.0, 4.0, 116.38), (-10.0, 2.0, 116.24), (-5.0, 0.4, 122.03),
        ):  # fmt: skip
            with self.subTest((e, n)):
                self.assertAlmostEqual(height(ROOF, e, n), z, delta=0.1)

    def test_ten_dormers_stand_on_the_roofs(self):
        """Three broad ones on each half and a narrow one at each end."""
        for e, n, z in (
            (8.0, 20.1, 116.75),
            (7.0, 34.55, 118.08),
            (13.65, 6.0, 117.65),
            (0, 43, 118.36),
        ):
            for k in (1, -1):
                with self.subTest((e, k * n)):
                    self.assertAlmostEqual(height(ROOF, e + 0.03, k * n + 0.03), z, delta=0.12)


class Openings(unittest.TestCase):
    def test_the_glass_stands_inside_its_walls(self):
        """The west front of both end pavilions has the same five windows, mirrored."""
        for name in ("_north_pavilion", "_south_pavilion"):
            glass = [
                f for f in faces_of(ALL["walls", name][0], "glass") if abs(f[0][0] + 10.9) < 0.1
            ]
            with self.subTest(name):
                self.assertEqual(len(glass), 7)  # two of the five have two lights
                self.assertTrue(all(111.6 < z < 113.2 for f in glass for *_, z in f))
        plans = {b["name"]: b for b in PLANS["walls"]["blocks"]}
        north, south = (plans[k]["openings"]["west"] for k in ("north_pavilion", "south_pavilion"))
        for a, b in zip(north, south, strict=True):
            self.assertAlmostEqual(sum(a["at"]) / 2, -sum(b["at"]) / 2, delta=0.35)

    def test_a_visitor_walks_through_the_porch_to_the_doors(self):
        """Between the middle columns a way of 1.5 m is free, and no part of the house stands in the
        ground before the doors: the floor belongs to the area childrensground."""
        c = PLANS["porch"]["columns"]
        free = c["n"][2] - c["n"][1] - 2 * c["pedestal"]["half"]
        self.assertGreater(free, 1.5)
        door = PLANS["porch"]["door"]
        self.assertGreater(2 * door["leaf"], 1.6)


if __name__ == "__main__":
    unittest.main()
