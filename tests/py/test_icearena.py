"""The Montclair State University Ice Arena: what the photographs of 2025 and 2026 and the
laser scan of 2023 say, checked on the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import unseen  # noqa: E402
from facade.lines import Line  # noqa: E402
from icearena import hall, materials, plant, porch, wings  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "icearena"
MODULES = {"hall": hall, "wings": wings, "porch": porch, "plant": plant}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
SEEN = [f for made, _ in ALL.values() for f in faces_of(made)]
MIDDLE = 25.427  # the gable's middle


def of(name, label, *keys):
    return faces_of(ALL[name, label][0], *keys)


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
        self.assertEqual(shared_planes(SEEN, SEEN)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {k.split()[-1] for made, _ in ALL.values() for k, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Ice_Arena_{name}{label}"), 63)

    def test_the_building_stays_light(self):
        rods = sum(20 for _, r in ALL.values() for _ in r)
        self.assertLess(sum(len(f) - 2 for f in SEEN) + rods, 60000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {key for key in ALL if key[1].endswith("_UNVERIFIED")}
        self.assertEqual(
            hidden,
            {
                ("hall", "_unseen_sides_UNVERIFIED"),
                ("hall", "_big_door_UNVERIFIED"),
                ("hall", "_roof_machines_UNVERIFIED"),
                ("wings", "_east_end_UNVERIFIED"),
                ("wings", "_roof_machines_UNVERIFIED"),
                ("plant", "_old_towers_UNVERIFIED"),
            },
        )

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Ice_Arena_{name}{label}_1_4"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_the_walls_stand_in_the_ground(self):
        """The ground runs from 110.7 to 111.3 m round the walls."""
        for name, label in (("hall", ""), ("wings", ""), ("porch", "")):
            self.assertLessEqual(bounds(of(name, label))[2][0], 110.5)


class Scan(unittest.TestCase):
    def test_the_roofs_lie_on_the_scan(self):
        for s, u, z in (
            (42.15, 30, 120.2), (10, 30, 118.84), (75, 50, 118.81), (MIDDLE, -7, 118.43),
            (23.5, -7, 117.45), (28.5, -5, 116.86), (35, -5, 115.4), (16, -6, 115.4),
            (39.3, 63, 121.0), (45, 63, 121.0),
            (51, -5, 117.4), (51, -1, 118.97), (47.5, -1, 118.97),
        ):  # fmt: skip
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(SEEN, s, u), z, delta=0.06)

    def test_the_outline(self):
        s, u, _ = bounds(of("hall", "", "sheet"))
        self.assertAlmostEqual(s[0], 0.0, delta=0.2)
        self.assertAlmostEqual(s[1], 84.0, delta=0.2)
        self.assertAlmostEqual(u[1], 67.55, delta=0.2)
        self.assertAlmostEqual(bounds(of("porch", "", "white"))[1][0], -14.593, delta=0.01)


class Front(unittest.TestCase):
    """Edges read in the photograph, its camera solved to 1.2 pixels: 1 to 3 cm."""

    def test_the_gable(self):
        s, _, z = bounds([f for f in of("porch", "", "white") if bounds([f])[1][1] < -14.58])
        self.assertAlmostEqual(s[0], 21.275, delta=0.01)
        self.assertAlmostEqual(s[1], 29.579, delta=0.01)
        self.assertAlmostEqual(z[1], 118.24, delta=0.01)
        self.assertAlmostEqual(z[0], 114.103, delta=0.01)
        cap = [f for f in of("porch", "", "coping") if bounds([f])[1][1] < -10]
        self.assertAlmostEqual(bounds(cap)[2][1], 118.41, delta=0.03)

    def test_the_fan_window(self):
        glass = [f for f in of("porch", "", "glass") if -14.0 < bounds([f])[1][0] < -13.8]
        self.assertEqual(len(glass), 8)
        s, _, z = bounds(glass)
        self.assertAlmostEqual(sum(s) / 2, MIDDLE, delta=0.01)
        self.assertAlmostEqual(z[1], 116.52, delta=0.03)
        self.assertAlmostEqual(z[0], 114.23, delta=0.04)

    def test_the_sign(self):
        s, u, z = bounds(of("porch", "", "sign"))
        self.assertAlmostEqual(s[0], 22.38, delta=0.01)
        self.assertAlmostEqual(s[1], 28.475, delta=0.01)
        self.assertAlmostEqual(z[0], 113.437, delta=0.01)
        self.assertAlmostEqual(z[1], 114.0, delta=0.01)
        s, _, _ = bounds(of("porch", "", "letter"))
        self.assertAlmostEqual(s[0], 22.57, delta=0.02)
        self.assertAlmostEqual(s[1], 28.33, delta=0.02)
        self.assertEqual(len(islands(of("porch", "", "letter"))), 35)  # 32 letters, 3 i dots

    def test_the_four_columns(self):
        round_ = [*of("porch", "", "shaft"), *of("wings", "", "shaft")]
        found = sorted(tuple(sum(b) / 2 for b in bounds(p)[:2]) for p in islands(round_))
        at = ((12.75, -12.4), (17.45, -12.5), (21.88, -14.05), (28.97, -14.05))
        self.assertEqual(len(found), 4)
        for p, q in zip(found, at, strict=True):
            self.assertAlmostEqual(p[0], q[0], delta=0.01)
            self.assertAlmostEqual(p[1], q[1], delta=0.01)

    def test_two_pairs_of_doors(self):
        panes = openings(ALL["porch", ""][0], Line((0, -10.17), 0), 0.2)
        low = [p for p in panes if p[2] < 111.5 and p[1] - p[0] > 0.6]
        self.assertEqual(len(low), 5)  # four leaves and the light between the pairs
        del low[2]
        meet = [(low[0][1] + low[1][0]) / 2, (low[2][1] + low[3][0]) / 2]
        self.assertAlmostEqual(meet[0], 23.70, delta=0.02)
        self.assertAlmostEqual(meet[1], 27.155, delta=0.02)

    def test_the_windows_in_the_block_walls(self):
        east = openings(ALL["wings", ""][0], Line((0, -11.245), 0), 0.2)
        self.assertEqual(len(east), 1)
        for v, w in zip(east[0], (30.07, 32.60, 111.49, 113.23), strict=False):
            self.assertAlmostEqual(v, w, delta=0.03)
        west = openings(ALL["wings", ""][0], Line((0, -10.3), 0), 0.2)
        self.assertAlmostEqual(west[-1][0], 18.32, delta=0.03)
        self.assertAlmostEqual(west[-1][1], 20.87, delta=0.03)

    def test_the_camera_under_the_soffit(self):
        """It hangs from the soffit just east of the right column."""
        small = [p for p in islands(of("porch", "", "black")) if bounds(p)[1][1] < -12]
        self.assertEqual(len(small), 1)
        s, u, z = bounds(small[0])
        self.assertAlmostEqual(sum(s) / 2, 28.96, delta=0.03)
        self.assertAlmostEqual(sum(u) / 2, -13.04, delta=0.03)
        self.assertGreater(z[1], 114.103)

    def test_the_block_courses(self):
        """Joints every 20.3 cm down from 114.10 m."""
        tan = [f for f in of("wings", "", "block") if bounds([f])[1] == (-11.245, -11.245)]
        heads = {round(bounds([f])[2][1] + 0.005, 2) for f in tan if bounds([f])[0][1] < 29.9}
        self.assertLessEqual({113.90, 113.69, 113.49, 113.29}, heads)


class Plant(unittest.TestCase):
    """The photograph of 2026, its camera solved on the hall's roof line: half a metre at worst."""

    def test_the_platform_and_the_condenser(self):
        brown = bounds(of("plant", "", "coil"))
        self.assertAlmostEqual(brown[0][1] - brown[0][0], 5.8, delta=0.4)
        self.assertGreater(brown[2][0], 115.4)
        self.assertAlmostEqual(brown[2][1], 117.55, delta=0.1)
        rails = [r for r in ALL["plant", ""][1] if r[2][2] == r[3][2] and r[2][2] > 116.5]
        self.assertTrue(rails)

    def test_the_lean_to_before_the_north_door(self):
        """A red roof over white, 1.2 m deep; the flue beside it stands over the eave."""
        red = bounds(of("hall", "", "coping"))
        self.assertAlmostEqual(red[0][0], 38.1, delta=0.1)
        self.assertAlmostEqual(red[0][1], 45.35, delta=0.1)
        self.assertAlmostEqual(red[1][1], 68.76, delta=0.1)
        self.assertAlmostEqual(height(of("hall", "", "black"), 49.2, 67.7), 120.95, delta=0.1)


if __name__ == "__main__":
    unittest.main()
