"""Cole Hall's west front, the wings' ends, the east wing's outer wall and the gable wing toward the
Alumni Green: what the photographs (2020 to 2024) say, checked on the finished faces, and that
every part is a closed solid."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from coleexterior import capitals, curtain, materials, north, west  # noqa: E402
from facade import patchwork  # noqa: E402
from facade.corners import Cornered, strip  # noqa: E402
from facade.lines import Line  # noqa: E402
from facade.patchwork import Piece, box  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "coleexterior"
PLANS = {
    n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in ("west", "north")
}
PARTS = {
    label: (pieces, rods)
    for name, module in (("west", west), ("north", north))
    for label, pieces, rods in module.parts(PLANS[name])
}
GREEN = PLANS["north"]["green"]


def faces(label, *keys):
    return faces_of(PARTS[label][0], *keys)


def panes(label, line):
    """(middle, width, foot, head) of the panes behind a wall face."""
    return [
        ((a0 + a1) / 2, a1 - a0, z0, z1) for a0, a1, z0, z1, *_ in openings(PARTS[label][0], line)
    ]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for label in PARTS:
            with self.subTest(label):
                self.assertEqual(loose(faces(label))[:3], [])
                for solid in islands(faces(label)):
                    self.assertGreater(volume(solid, middle(solid)), 0.0)

    def test_every_material_is_known(self):
        used = {key.removeprefix("round ") for made, _ in PARTS.values() for key, _ in made}
        used |= {rod[0] for _, rods in PARTS.values() for rod in rods}
        self.assertEqual(used - set(materials.MATERIALS), set())

    def test_the_sides_stay_light(self):
        self.assertLess(sum(len(f) - 2 for label in PARTS for f in faces(label)), 55000)

    def test_small_things_do_not_flicker(self):
        for label in ("_green_coping", "_green_fittings", "_east_door", "_lamps"):
            with self.subTest(label):
                self.assertEqual(shared_planes(faces(label), faces(label))[:4], [])


class Walls(unittest.TestCase):
    """Middles read in the photographs, against the glass of the finished walls."""

    def rows(self, label, line, low, high):
        spots = sorted(a for a, _, z0, z1 in panes(label, line) if low < z0 and z1 < high)
        groups = []
        for a in spots:
            if groups and a - groups[-1][-1] < 1.0:
                groups[-1].append(a)
            else:
                groups.append([a])
        return [(g[0] + g[-1]) / 2 for g in groups]

    def check(self, seen, want, off=0.05):
        self.assertEqual(len(seen), len(want))
        for a, b in zip(sorted(seen), sorted(want), strict=True):
            self.assertAlmostEqual(a, b, delta=off)

    def test_the_east_wall_is_no_mirror_image(self):
        line = Line((50.63, -56.63), 90)
        seen = [a - 56.63 for a in self.rows("_east_wall_rooms", line, 139.2, 141.8)]
        want = [-37.76, -39.435, -41.12, -42.79, -44.45, -47.70, -51.28, -52.97, -54.55]
        self.check(seen, want)
        line = Line((-50.53, 0.0), -90)
        seen = [-a for a in self.rows("_wall_rooms", line, 139.2, 141.8)]
        want = [-37.774, -39.415, -41.056, -42.697, -44.338, -47.666, -51.229, -52.855, -54.481]
        self.check(seen, want)

    def test_the_wings_meet_at_their_corners(self):
        ends = {"_wing_west": -50.61, "_wing_east": 50.63}
        for label, s in ends.items():
            low, high = bounds(faces(label))[0]
            self.assertAlmostEqual(max(abs(low), abs(high)), abs(s) + 0.16, delta=0.01)
        for label in ("_wall_rooms", "_east_wall_rooms"):
            self.assertAlmostEqual(bounds(faces(label))[1][0], -56.63 - 0.16, delta=0.01)

    def test_walls_reach_under_the_ground_and_into_the_soffit(self):
        feet = {"_wall_hall": 129.9, "_wall_rooms": 129.9, "_east_wall_hall": 131.8,
                "_east_wall_rooms": 131.5, "_wing_west": 130.1, "_green_west": 131.1}  # fmt: skip
        for label, z in feet.items():
            with self.subTest(label):
                low, high = bounds(faces(label))[2]
                self.assertLess(low, z)
                self.assertGreater(high, 142.44)


class LowBlock(unittest.TestCase):
    def test_two_porches_and_not_one_canopy(self):
        north_roof, south_roof = (
            bounds(faces(f"_porch_{n}_roof", "clay")) for n in ("north", "south")
        )
        self.assertGreater(north_roof[1][0] - south_roof[1][1], 4.0)
        for roof, u in ((north_roof, -29.42), (south_roof, -39.20)):
            self.assertAlmostEqual(sum(roof[1]) / 2, u, delta=0.05)
            self.assertLess(roof[0][0], -54.2)

    def test_the_block_ends_below_the_wing_s_windows(self):
        (s0, _), (u0, u1), (_, z1) = bounds(faces("_block", "wall"))
        self.assertAlmostEqual(s0, -53.32, delta=0.12)  # the base stands out
        self.assertAlmostEqual(u1, -22.04, delta=0.12)
        self.assertAlmostEqual(u0, -46.26, delta=0.12)
        self.assertLess(z1, 134.4)


class Gable(unittest.TestCase):
    def test_the_outline(self):
        (s0, s1), _, (_, top) = bounds(faces("_green_coping", "slab"))
        self.assertAlmostEqual((s0 + s1) / 2, GREEN["middle"], delta=0.01)
        self.assertAlmostEqual(top, 149.2, delta=0.06)
        (s0, s1), (_, u1), _ = bounds(faces("_green_front", "wall"))
        self.assertAlmostEqual(s1 - s0, 19.28, delta=0.02)
        self.assertAlmostEqual(u1, -1.13, delta=0.01)

    def test_the_great_window_fills_its_arch(self):
        made = faces("_green_front", "glass")
        glass = [f for f in made if min(p[2] for p in f) > 137.4 and abs(f[0][0]) < 3]
        (s0, s1), _, (z0, z1) = bounds(glass)
        a = GREEN["arch"]
        self.assertAlmostEqual(z1, a["spring"] + a["half"] - GREEN["glass"]["case"], delta=0.02)
        self.assertAlmostEqual(s1 - s0, 5.11, delta=0.05)
        self.assertGreater(z0, 137.4)
        at = (GREEN["middle"] + GREEN["axis"], a["spring"])
        reach = max(math.dist((p[0], p[2]), at) for f in glass for p in f if p[2] > at[1])
        self.assertLess(reach, a["half"] - 0.15)

    def test_both_long_sides_are_alike(self):
        one, two = (bounds(faces(f"_green_{side}")) for side in ("west", "east_UNVERIFIED"))
        self.assertAlmostEqual(one[0][0] + two[0][1], 2 * GREEN["middle"], delta=0.001)
        for a, b in zip(sum(one[1:], ()), sum(two[1:], ()), strict=True):
            self.assertAlmostEqual(a, b)

    def test_the_name(self):
        (s0, s1), _, (z0, z1) = bounds(faces("_green_fittings", "letter"))
        self.assertAlmostEqual(s1 - s0, 3.42, delta=0.01)
        self.assertAlmostEqual(z1 - z0, 0.32, delta=0.03)


class Labels(unittest.TestCase):
    def test_a_mirrored_side_says_that_it_is_inferred(self):
        names = [label for label, _, _ in north.parts(PLANS["north"])]
        self.assertIn("_green_east_UNVERIFIED", names)
        self.assertIn("_green_west", names)


class Kit(unittest.TestCase):
    def test_walls_round_a_corner_meet_without_overlap(self):
        one = Cornered((0.0, 0.0), 0, 4.0, (False, True))
        two = Cornered((4.0, 0.0), 90, 3.0, (True, False))
        self.assertEqual([round(v, 6) for v in one.at(4.0, 0.3)], [3.7, 0.3])
        for d in (-0.2, 0.0, 0.3):
            for p, q in zip(one.at(4.0, d), two.at(0.0, d), strict=True):
                self.assertAlmostEqual(p, q)
        band = [(-0.03, 1.0), (0.1, 1.0), (0.1, 1.3), (-0.03, 1.3)]
        made = strip(one, 0, 4.0, band)
        self.assertEqual(loose(made), [])
        self.assertAlmostEqual(volume(made), 0.13 * 0.3 * (4.0 + 0.035), delta=0.001)

    def test_a_square_window_leaves_no_gap(self):
        w = {"half": 1.0, "case": 0.1, "z": [0.0, 2.0], "bars": [-0.3, 0.3], "levels": [1.0],
             "wide": 0.06, "pane": 0.05}  # fmt: skip
        pieces = curtain.square(2.0, w, 0.1, (1,))
        self.assertEqual(sum(p.what == "glass" for p in pieces), 5)
        made = patchwork.skin(Line((0, 0), 0), [*pieces, Piece(box(0, 1, 0, 2), 0.0, "wall")], 0.3)
        self.assertEqual(loose([f for part in made.values() for f in part]), [])

    def test_a_pane_under_an_arch_keeps_inside_it(self):
        self.assertEqual(len(curtain.under((-0.2, 0.2, 0.0, 0.5), (0.0, 1.0), 1.0)), 4)
        ring = curtain.under((0.2, 0.9, 1.2, 2.0), (0.0, 1.0), 1.0)
        self.assertLess(max(math.dist(p, (0.0, 1.0)) for p in ring), 1.0001)
        self.assertEqual(curtain.under((0.9, 1.0, 1.8, 2.0), (0.0, 1.0), 1.0), [])

    def test_words_keep_to_their_place(self):
        line = Line((0.0, 0.0), 0)
        for text in ("SUSAN A. COLE HALL", "FDC"):
            made = capitals.word(line, text, (1.0, 3.0), (5.0, 5.3), (0.0, 0.02))
            self.assertEqual(loose(made), [])
            (s0, s1), _, (z0, z1) = bounds(made)
            self.assertAlmostEqual(s0, 1.0, delta=0.02)
            self.assertAlmostEqual(s1, 3.0, delta=0.02)
            self.assertAlmostEqual(z1 - z0, 0.3, delta=0.02)


if __name__ == "__main__":
    unittest.main()
