"""The Kasser Theater's fly tower and what stands on the flat roofs, checked on the finished faces
against the 2023 laser scan and the drone photographs."""

import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from kassertheater import flytower, roofthings  # noqa: E402
from solids import bounds, faces_of, islands, loose, middle, volume  # noqa: E402
from test_kassertheater_house import PLAN  # noqa: E402

FLY, THINGS = PLAN["fly_tower"], PLAN["roof_things"]


class FlyTower(unittest.TestCase):
    def setUp(self):
        self.parts = {
            "walls": flytower.walls(FLY),
            "edges": flytower.edges(FLY),
            "roof": flytower.roof(FLY),
            "flashings": flytower.flashings(FLY, PLAN["hall"]),
            "air unit": roofthings.air_unit(THINGS["air_unit"]),
            "vents": roofthings.vents(THINGS),
            "boxes": roofthings.boxes(THINGS),
            "ladders": roofthings.ladders(THINGS),
            "downpipes": roofthings.downpipes(THINGS, PLAN["hall"]),
        }

    def test_every_solid_is_closed_and_looks_out(self):
        for name, parts in self.parts.items():
            for rings in islands(faces_of(parts)):
                with self.subTest(name, at=bounds(rings)):
                    self.assertEqual(loose(rings), [])
                    self.assertGreater(volume(rings, middle(rings)), 0)

    def test_the_coping_stands_where_the_photographs_and_the_scan_have_it(self):
        (s0, s1), (u0, u1), (z0, z1) = bounds(faces_of(self.parts["edges"], "wall"))
        self.assertAlmostEqual(s0, 11.42, delta=0.05)
        self.assertAlmostEqual(s1, 25.17, delta=0.03)
        self.assertAlmostEqual(u0, 16.32, delta=0.03)
        self.assertAlmostEqual(u1, 41.79, delta=0.03)
        self.assertAlmostEqual(z1, 151.304, delta=0.01)

    def test_the_air_unit_is_an_upright_box(self):
        case = islands(faces_of(self.parts["air unit"], "panel"))
        (s0, s1), (u0, u1), (z0, z1) = max(map(bounds, case), key=lambda b: b[2][1] - b[2][0])
        for found, read in zip(
            (s0, s1, u0, u1, z0, z1), (38.92, 42.0, 9.92, 11.24, 141.34, 142.42), strict=True
        ):
            self.assertAlmostEqual(found, read, delta=0.05)

    def test_three_ladders_end_in_hoops_over_the_edge(self):
        rings = [bounds(r) for r in islands(faces_of(self.parts["ladders"], "silver"))]
        rails = [b for b in rings if b[2][1] - b[2][0] > 2]
        self.assertEqual(len(rails), 6)
        for (s, u), top in {(24.2, 11.03): 142.465, (24.17, 11.62): 142.465,
                            (45.71, 9.85): 146.39, (45.82, 10.35): 146.39}.items():  # fmt: skip
            near = [
                b for b in rails if abs(sum(b[0]) / 2 - s) < 0.08 and abs(sum(b[1]) / 2 - u) < 0.08
            ]
            self.assertEqual(len(near), 1, (s, u))
            self.assertAlmostEqual(near[0][2][1], top, delta=0.03)

    def test_metal_covers_the_joint_between_the_tiles_and_the_fly_tower(self):
        faces = faces_of(flytower.flashings(FLY, PLAN["hall"]))
        self.assertEqual(loose(faces), [])
        (s0, s1), (u0, u1), (_, z1) = bounds(faces)
        self.assertAlmostEqual(s0, 24.25, delta=0.03)
        self.assertAlmostEqual(z1, 147.33, delta=0.05)  # over the ridge, read in one photograph
        self.assertTrue(s1 > 25.09 and u0 < 16.33 and u1 > 41.6)

    def test_two_rows_of_smoke_vents_lie_on_the_roof(self):
        lids = [bounds(r) for r in islands(faces_of(self.parts["roof"], "clay"))]
        self.assertEqual(len(lids), 11)
        for _, _, (_, z1) in lids:
            self.assertTrue(151.25 < z1 < 151.55)

    def test_the_low_part_ends_level_with_the_fly_tower(self):
        roof = [f for f in faces_of(self.parts["walls"], "dark") if len(f) == 4]
        low = [f for f in roof if {round(p[2], 2) for p in f} == {141.03}]
        self.assertEqual(len(low), 1)
        (s0, _), (u0, u1), _ = bounds(low)
        self.assertAlmostEqual(s0, 9.53, delta=0.03)
        self.assertTrue(16.4 < u0 < 16.5 and 41.5 < u1 < 41.7)

    def test_the_vents_have_round_caps_at_their_measured_heights(self):
        caps = [bounds(r) for r in islands(faces_of(self.parts["vents"], "round panel", "panel"))]
        caps = sorted((b for b in caps if b[2][1] > 140), key=lambda b: b[2][1])
        for ((s0, s1), _, (_, top)), wide, high in zip(
            caps, (0.77, 1.09, 0.96), (140.52, 140.69, 140.74), strict=True
        ):
            self.assertAlmostEqual(top, high, delta=0.02)
            self.assertAlmostEqual(s1 - s0, wide, delta=0.06)  # its collar


if __name__ == "__main__":
    unittest.main()
