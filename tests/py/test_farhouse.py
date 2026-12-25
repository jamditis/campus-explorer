"""The light houses of the town (tools/web-export/farhouse.py)."""

import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "web-export"))

import farhouse as fh  # noqa: E402

PLAIN = [(0, 0), (12, 0), (12, 8), (0, 8)]
WINGED = [(0, 0), (12, 0), (12, 8), (8, 8), (8, 14), (3, 14), (3, 8), (0, 8)]


def turned(ring, deg, x=0.0, y=0.0):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return [(x + c * u - s * v, y + s * u + c * v) for u, v in ring]


def scan(r, kind, eave, ridge):
    """A roof's points as the scan gives them, one in a square metre: (x, y, height).

    They lie about 3 cm off its planes. Exact planes would not do: most points of a hip roof lie
    on a gable too, so both fit to the last digit and the rounding of the machine picks one.
    """
    n, m = math.ceil(r.half), math.ceil(r.side)
    u, v = (a.ravel() for a in np.mgrid[-n : n + 1, -m : m + 1].astype(float))
    on = (abs(u) <= r.half) & (abs(v) <= r.side)
    u, v = u[on], v[on]
    c, s = math.cos(r.angle), math.sin(r.angle)
    up = fh._rise(kind, r, u, v) if kind != "flat" else 0 * u
    off = np.random.default_rng(1).normal(0, 0.03, u.shape)
    return r.x + c * u - s * v, r.y + s * u + c * v, eave + (ridge - eave) * up + off


def normal(face):
    a = np.array(face)
    n = sum(np.cross(a[i] - a[0], a[i + 1] - a[0]) for i in range(1, len(a) - 1))
    return n / np.linalg.norm(n)


class Outlines(unittest.TestCase):
    def test_a_plain_house_is_one_rectangle_whichever_way_it_stands(self):
        for deg in (0, 27, 64, 118):
            (r,) = fh.rectangles(turned(PLAIN, deg, 40, -30))
            self.assertAlmostEqual(r.half, 6, places=5)
            self.assertAlmostEqual(r.side, 4, places=5)
            self.assertAlmostEqual(math.cos(2 * (r.angle - math.radians(deg))), 1, places=5)

    def test_a_wing_is_a_rectangle_of_its_own_and_the_largest_comes_first(self):
        main, wing = fh.rectangles(turned(WINGED, 15))
        self.assertAlmostEqual(main.half * main.side * 4, 96, places=4)
        self.assertAlmostEqual(wing.half * wing.side * 4, 30, places=4)

    def test_a_drawn_outline_loses_the_corners_that_lie_on_a_wall(self):
        self.assertEqual(len(fh.straight([(0, 0), (6, 0.2), (12, 0), (12, 8), (0, 8), (0, 0)])), 4)


class Roofs(unittest.TestCase):
    def test_the_roof_of_the_scan_comes_back(self):
        for deg in range(0, 180, 11):
            r = fh.rectangles(turned(PLAIN, deg))[0]
            for kind, eave, ridge in (("gable", 5.2, 8.1), ("hip", 3.0, 5.4), ("flat", 6.0, 6.0)):
                q, got = fh.roof_of(r, *scan(r, kind, eave, ridge))
                self.assertEqual(got.kind, kind, deg)
                self.assertAlmostEqual(got.eave, eave, delta=0.05)
                self.assertAlmostEqual(got.ridge, ridge, delta=0.05)

    def test_a_ridge_across_the_house_turns_the_rectangle(self):
        r = fh.rectangles(PLAIN)[0]
        q, got = fh.roof_of(r, *scan(fh.across(r), "gable", 4.0, 8.0))
        self.assertEqual((got.kind, q.half, q.side), ("gable", r.side, r.half))

    def test_a_crown_over_a_corner_does_not_lift_the_roof(self):
        r = fh.rectangles(PLAIN)[0]
        x, y, z = scan(r, "gable", 5.0, 8.0)
        z = np.where((x > 9) & (y > 5), 13.0, z)
        self.assertAlmostEqual(fh.roof_of(r, x, y, z)[1].ridge, 8.0, delta=0.3)

    def test_too_few_points_give_no_roof(self):
        self.assertIsNone(fh.roof_of(fh.rectangles(PLAIN)[0], [5, 6], [4, 4], [6, 6]))


class Tones(unittest.TestCase):
    STREET = (87, 102, 93)  # asphalt in the state's 2020 aerial: the picture is a little green

    def test_a_roof_is_as_dark_as_beside_the_streets_of_the_picture(self):
        seen = {(55, 71, 70): 0, (80, 95, 88): 1, (100, 118, 105): 2, (200, 215, 200): 5}
        for rgb, light in seen.items():
            self.assertEqual(fh.tone(rgb, self.STREET), light, rgb)

    def test_the_cast_of_the_picture_is_no_colour_and_a_brown_roof_is(self):
        self.assertEqual(fh.tone((78, 72, 62), self.STREET), 3)
        self.assertEqual(fh.tone((112, 104, 86), self.STREET), 4)

    def test_white_walls_are_half_of_all_as_on_valley_road(self):
        self.assertEqual(fh.WALLS.count(fh.WALLS[0]) * 2, len(fh.WALLS))


class Faces(unittest.TestCase):
    def test_a_plain_house_has_fourteen_triangles_or_fewer_and_every_face_looks_outward(self):
        r = fh.rectangles(turned(PLAIN, 20))[0]
        for kind, most in (("gable", 14), ("hip", 14), ("flat", 10)):
            faces = fh.block(r, fh.Roof(kind, 5.0, 5.0 if kind == "flat" else 8.0), 100.0)
            self.assertLessEqual(fh.triangles(faces), most, kind)
            for _, f in faces:
                out = np.mean(f, 0) - (r.x, r.y, 103.0)
                self.assertGreater(float(normal(f) @ out), 0, kind)

    def test_every_wall_reaches_from_its_foot_to_the_eave(self):
        r = fh.rectangles(PLAIN)[0]
        faces = fh.block(r, fh.Roof("gable", 5.0, 8.0), 100.0)
        walls = [f for c, f in faces if c == fh.WALL and len(f) == 4]
        self.assertEqual(len(walls), 4)
        for f in walls:
            self.assertEqual(sorted({p[2] for p in f}), [100.0, 105.0])

    def test_a_wing_goes_on_under_the_roof_of_the_house_and_has_no_wall_there(self):
        main, wing = fh.rectangles(WINGED)
        r, end = fh.joined(main, wing)
        self.assertNotEqual(end, 0)
        self.assertGreater(r.half, wing.half)
        walls = [f for c, f in fh.block(r, fh.Roof("gable", 4.0, 6.0), 0.0, end) if c == fh.WALL]
        self.assertEqual(sum(len(f) == 4 for f in walls), 3)

    def test_a_large_building_keeps_its_outline(self):
        ring = [(0, 0), (40, 0), (40, 20), (25, 20), (25, 35), (0, 35)]
        faces = fh.slab(ring, 9.0, 50.0)
        roof = [f for c, f in faces if c == fh.ROOF]
        self.assertAlmostEqual(sum(fh.area([p[:2] for p in f]) for f in roof), fh.area(ring))
        self.assertEqual(len(faces) - len(roof), 6)


if __name__ == "__main__":
    unittest.main()
