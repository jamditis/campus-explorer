"""The Kasser Theater's front wall with its curved top, windows and letters, checked on the finished
faces against what the photographs of 2006 to 2024 say."""

import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade.lines import Line  # noqa: E402
from kassertheater import front, letters  # noqa: E402
from solids import bounds, faces_of, islands, loose, openings, volume  # noqa: E402
from test_kassertheater_house import PLAN  # noqa: E402

WALL = PLAN["front"]
FACE = Line((WALL["face"], 0), 90)  # `a` is u


class Letters(unittest.TestCase):
    def test_every_letter_is_a_closed_plate_of_the_same_height(self):
        for name in sorted(set("ALEXANDERKASSERTHEATER")):
            with self.subTest(name):
                faces = letters.plate(FACE, 10.0, (2.0, 2.5), letters.glyph(name), (0.05, 0.1))
                self.assertEqual(loose(faces), [])
                self.assertGreater(volume(faces, (54, 10, 2)), 0.0005)
                (s0, s1), (u0, u1), (z0, z1) = bounds(faces)
                self.assertAlmostEqual(s0, WALL["face"] + 0.05)
                self.assertAlmostEqual(s1, WALL["face"] + 0.1)
                self.assertAlmostEqual(u0, 10.0, delta=0.005)
                self.assertTrue(0.2 < u1 - u0 < 0.45)
                self.assertAlmostEqual(z0, 2.0, delta=0.002)
                self.assertAlmostEqual(z1, 2.525 if name in "A" else 2.5, delta=0.004)


class FrontWall(unittest.TestCase):
    def setUp(self):
        self.walls, self.top = front.walls(WALL), front.coping(WALL)
        self.fittings = front.fittings(WALL)

    def test_every_part_closes(self):
        for name, made in (("walls", self.walls), ("top", self.top), ("rest", self.fittings)):
            with self.subTest(name):
                for solid in islands(faces_of(made)):
                    self.assertEqual(loose(solid)[:3], [])
                    middle = [sum(b) / 2 for b in bounds(solid)]
                    self.assertGreater(volume(solid, middle), 0)

    def test_it_stands_where_the_photographs_put_it(self):
        (s0, s1), (u0, u1), (z0, z1) = bounds(faces_of(self.walls))
        self.assertAlmostEqual(s1, 54.54, delta=0.005)
        self.assertAlmostEqual(s0, 53.97, delta=0.03)
        self.assertAlmostEqual(u1, 44.41, delta=0.005)
        self.assertTrue(u0 < 18.1)  # it runs on into the tower
        self.assertEqual(z0, 131.0)  # below the ground north of the terrace
        low = [p[1] for ring in faces_of(self.walls) for p in ring if p[2] < 135.3]
        self.assertEqual((min(low), max(low)), (42.2, 44.41))  # the rest is the arcade's

    def test_its_top_is_a_crown_and_two_flares(self):
        front_edge = [
            p for r in faces_of(self.top, "wall") for p in r if p[0] > 54.56 and p[2] > 145.1
        ]
        mid, crown, flare = 29.263, (122.322, 25.31), (164.34, 19.14)
        seen = {"crown": [], "flare": []}
        for _, u, z in front_edge:
            for drop in (0.0, 0.17):
                r = math.hypot(u - mid, z - crown[0])
                q = math.hypot(abs(u - mid) - 14.5, z - flare[0])
                if abs(u - mid) <= 8.3 and abs(r - crown[1] + drop) < 2e-3:
                    seen["crown"].append((drop, u))
                if abs(u - mid) >= 8.15 and abs(q - flare[1] - drop) < 2e-3:
                    seen["flare"].append((drop, u))
        self.assertGreaterEqual(sum(map(len, seen.values())), len(front_edge))
        line = sorted({round(u, 3) for drop, u in seen["crown"] + seen["flare"] if drop == 0})
        self.assertAlmostEqual(line[0], 17.8, delta=0.02)
        self.assertAlmostEqual(line[-1], 44.43, delta=0.02)
        self.assertLess(max(b - a for a, b in zip(line, line[1:], strict=False)), 0.5)
        self.assertAlmostEqual(max(z for _, _, z in front_edge), 147.632, delta=0.005)

    def test_the_coping_is_laid_in_pieces(self):
        pieces = islands(faces_of(self.top, "wall"))
        ends = sorted(bounds(p)[1][0] for p in pieces)
        self.assertEqual(len(pieces), 18)
        for a, b in zip(ends[1:], ends[2:], strict=False):
            self.assertAlmostEqual(b - a, 1.503, delta=0.01)
        for seen in (18.93, 20.42, 27.95, 29.45, 36.96):
            self.assertLess(min(abs(a - seen) for a in ends), 0.03)

    def test_eight_windows_in_five_groups(self):
        want = [
            (20.235, 22.037),
            (22.575, 24.394),
            (24.583, 26.405),
            (26.963, 29.096),
            (29.29, 31.436),
            (32.022, 33.824),
            (34.021, 35.839),
            (36.405, 38.219),
        ]
        seen = openings(self.walls, FACE)
        self.assertEqual(len(seen), len(want))
        for (a0, a1, z0, z1, deep), (b0, b1) in zip(seen, want, strict=True):
            self.assertAlmostEqual(a0 - 0.058, b0, delta=0.01)
            self.assertAlmostEqual(a1 + 0.058, b1, delta=0.01)
            self.assertAlmostEqual(z0, 138.053, delta=0.02)
            self.assertAlmostEqual(z1, 141.729, delta=0.02)
            self.assertAlmostEqual(deep, 0.102, delta=0.02)
        sills = [bounds(r) for r in islands(faces_of(self.fittings, "silver"))]
        sills = [b for b in sills if b[1][1] < 40]  # the handrail stands further north
        self.assertEqual(len(sills), 5)

    def test_the_letters_stand_off_the_wall_over_the_band(self):
        plates = [p for p in islands(faces_of(self.fittings, "letter")) if bounds(p)[0][1] > 54.63]
        self.assertEqual(len(plates), len("ALEXANDERKASSERTHEATER"))
        (s0, s1), (u0, u1), (z0, z1) = bounds([r for p in plates for r in p])
        self.assertGreater(s0, 54.57)
        self.assertAlmostEqual(s1, 54.64, delta=0.01)
        self.assertAlmostEqual(u0, 22.1, delta=0.02)
        self.assertAlmostEqual(u1, 36.28, delta=0.03)
        self.assertAlmostEqual(z0, 142.17, delta=0.01)
        self.assertAlmostEqual(z1, 142.685, delta=0.01)
        band = [r for r in faces_of(self.fittings, "wall") if bounds([r])[2][1] > 141.9]
        (_, out), (b0, b1), (low, high) = bounds(band)
        self.assertAlmostEqual(out, 54.567, delta=0.003)
        self.assertAlmostEqual((b0 + b1) / 2, 29.22, delta=0.01)
        self.assertEqual((low, high), (141.772, 142.03))

    def test_the_disc_is_a_shallow_round_recess(self):
        spots = {
            (round(u, 4), round(z, 4))
            for ring in faces_of(self.walls, "wall")
            for s, u, z in ring
            if abs(s - 54.515) < 1e-6 and abs(math.hypot(u - 29.2, z - 144.96) - 0.82) < 1e-3
        }
        self.assertGreaterEqual(len(spots), 32)


if __name__ == "__main__":
    unittest.main()
