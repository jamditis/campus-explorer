"""The Kasser Theater's flat-roofed wings, checked on the finished faces against what five drone
photographs, the 2016 photograph of the north side and the 2023 laser scan say."""

import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade import blocks  # noqa: E402
from kassertheater import wings  # noqa: E402
from solids import bounds, faces_of, islands, loose, middle, openings, volume  # noqa: E402
from test_kassertheater_house import PLAN  # noqa: E402

WINGS = PLAN["wings"]


class Quatrefoil(unittest.TestCase):
    def test_it_is_wider_than_tall_and_has_round_lobes(self):
        made = wings.quatrefoil(WINGS["east"]["quatrefoil"])
        x, z = [p[0] for p in made], [p[1] for p in made]
        self.assertAlmostEqual(max(x), 0.828, delta=0.002)
        self.assertAlmostEqual(min(x), -0.828, delta=0.002)
        self.assertAlmostEqual(max(z), 0.7, delta=0.002)
        self.assertAlmostEqual(min(z), -0.7, delta=0.002)
        self.assertGreaterEqual(len(made), 64)
        self.assertEqual(len(made) % 4, 0)
        area = sum(a * d - b * c for (a, b), (c, d) in zip(made, made[1:] + made[:1], strict=True))
        self.assertAlmostEqual(area / 2, 1.473, delta=0.01)  # the four circles, counted


class Wings(unittest.TestCase):
    def setUp(self):
        self.walls = wings.walls(WINGS)
        plan = PLAN["lids"]
        self.lids = [*wings.lids(plan), *wings.brackets(plan, False), *wings.brackets(plan, True)]
        self.rest = wings.fittings(WINGS, PLAN["flashings"])

    def test_every_solid_is_closed_and_looks_out(self):
        for name in ("walls", "lids", "rest"):
            for rings in islands(faces_of(getattr(self, name))):
                with self.subTest(name, at=bounds(rings)):
                    self.assertEqual(loose(rings), [])
                    self.assertGreater(volume(rings, middle(rings)), 0)

    def test_the_slim_windows_stand_where_the_photographs_show_them(self):
        line, _ = blocks.side(WINGS["east"]["ring"], 0)
        found = [o for o in openings(self.walls, line) if o[0] > 0 and o[1] - o[0] < 1.2]
        self.assertEqual(len(found), 7)
        for o, s in zip(found, (26.36, 28.90, 31.02, 33.52, 35.59, 38.14, 40.22), strict=True):
            self.assertAlmostEqual(line.at(o[0])[0], s, delta=0.06)
            self.assertAlmostEqual(o[2], 137.625, delta=0.06)
            self.assertAlmostEqual(o[3], 139.51, delta=0.06)

    def test_ten_small_square_windows_look_over_the_low_wing(self):
        line, _ = blocks.side(WINGS["west"]["ring"], 0)
        found = [o for o in openings(self.walls, line) if o[3] < 139]
        self.assertEqual(len(found), 10)
        for o in found:
            self.assertAlmostEqual(o[1] - o[0], 0.86, delta=0.06)
            self.assertAlmostEqual(o[3] - o[2], 0.73, delta=0.06)

    def test_the_south_wall_follows_the_arcade_not_the_hall(self):
        for wing in ("east", "west"):
            line, long = blocks.side(WINGS[wing]["ring"], 0)
            for a in (0, long):
                s, u = line.at(a)
                self.assertAlmostEqual(u, 4.30 + 0.0042 * s, delta=0.01)

    def test_the_lids_reach_as_far_as_the_scan_says(self):
        found = {}
        for rings in islands(faces_of(self.lids)):
            (s0, _), (u0, _), (_, z1) = b = bounds(rings)
            found[round(z1, 1), round(s0), round(u0)] = b
        for name, s, u, z in (
            ("block", 25.85, 53.36, 140.05),
            ("back part", 11.6, 53.25, 136.55),
            ("south wing, west", 24.27, 4.97, 140.06),
        ):
            with self.subTest(name):
                near = min(found.values(), key=lambda b: abs(b[2][1] - z) + abs(b[0][1] - s))
                self.assertAlmostEqual(near[0][1], s, delta=0.06)
                self.assertAlmostEqual(near[2][1], z, delta=0.03)
                if u > 5:
                    self.assertAlmostEqual(near[1][1], u, delta=0.06)
        (_, _), (u0, _), _ = bounds([r for r in faces_of(self.lids) if bounds([r])[0][1] < 24.3])
        self.assertAlmostEqual(u0, 3.30, delta=0.1)

    def test_the_lids_are_maroon_all_round_but_for_their_joints(self):
        self.assertEqual({key for key, _ in self.lids}, {"maroon", "gutter"})

    def test_the_arms_reach_from_the_walls_to_just_behind_the_lids_edges(self):
        arms = [bounds(r) for r in islands(faces_of(self.lids))]
        east = [b for b in arms if b[1][1] - b[1][0] < 0.12 and b[0][0] > 24.5]
        self.assertEqual(len(east), 2)
        for (s, across, z), u in zip(sorted(east, key=lambda b: b[1]), (48.10, 52.31), strict=True):
            self.assertAlmostEqual(sum(across) / 2, u, delta=0.03)
            self.assertAlmostEqual(s[0], 24.63, delta=0.02)
            self.assertAlmostEqual(s[1], 25.79, delta=0.03)
            self.assertAlmostEqual(z[0], 139.35, delta=0.05)
        north = [b for b in arms if b[0][1] - b[0][0] < 0.12 and b[1][0] > 52]
        self.assertEqual(len(north), 3)
        for _, u, _ in north:
            self.assertAlmostEqual(u[0], 52.63, delta=0.02)
            self.assertAlmostEqual(u[1], 53.30, delta=0.03)

    def test_every_arm_hangs_under_a_lid(self):
        pieces = [bounds(r) for r in islands(faces_of(self.lids))]
        arms = [b for b in pieces if min(b[0][1] - b[0][0], b[1][1] - b[1][0]) < 0.12]
        lids = [b for b in pieces if b not in arms]
        self.assertEqual((len(arms), len(lids)), (14, 7))
        for (s0, s1), (u0, u1), (_, z1) in arms:
            over = [
                b
                for b in lids
                if b[0][0] < s0 and s1 < b[0][1] and b[1][0] < u0 and u1 < b[1][1]
                if 0 < z1 - b[2][0] < 0.1
            ]
            self.assertEqual(len(over), 1, ((s0, s1), (u0, u1), z1))
        south = sorted((b[0][0] + b[0][1]) / 2 for b in arms if b[1][0] < 5)
        self.assertEqual(len(south), 9)
        for s, seen in zip(
            south, (4.94, 9.54, 14.2, 18.78, 23.4, 28.03, 32.69, 37.33, 41.95), strict=True
        ):
            self.assertAlmostEqual(s, seen, delta=0.05)

    def test_the_base_steps_up_with_the_lawn(self):
        made = wings.bases(PLAN["bases"])
        for rings in islands(faces_of(made)):
            with self.subTest(at=bounds(rings)):
                self.assertEqual(loose(rings), [])
                self.assertGreater(volume(rings, middle(rings)), 0)
        for u, top in (
            (44.2, 132.09),
            (46.8, 132.63),
            (48.4, 133.12),
            (50.0, 133.57),
            (52, 134.05),
        ):
            s = 54.6 if u < 44.5 else 24.68
            over = [r for r in faces_of(made) if all(abs(p[0] - s) < 0.15 for p in r)]
            tops = [b[2][1] for b in (bounds([r]) for r in over) if b[1][0] <= u <= b[1][1]]
            self.assertAlmostEqual(max(tops), top, delta=0.03)


if __name__ == "__main__":
    unittest.main()
