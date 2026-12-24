"""The Great Notch Yard House: what the airborne scan (2023) and the drone photograph say, checked
on the finished faces, and that every part closes."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade import unseen  # noqa: E402
from facade.lines import frame  # noqa: E402
from solids import bounds, faces_of, islands, loose, middle, shared_planes, volume  # noqa: E402
from yardhouse import house, materials  # noqa: E402

FOLDER = SCRIPTED / "yardhouse"
(PLAN,) = json.loads((FOLDER / "house.json").read_text())["buildings"]
ALL = {label: parts for label, parts, _ in house.parts(PLAN)}
VOLUMES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]


def of(label, key=None):
    return [f for k, faces in ALL[label] if key in (None, k) for f in faces]


def on_roof(s, u):
    """The height of the main roof's plane over a point."""
    for ring in house.planes(PLAN["roof"])["slopes"]:
        if geom.inside([p[:2] for p in ring], s, u):
            (a, b, c), (d, e, f), (g, h, i) = ring[0], ring[1], ring[2]
            n = (
                (e - b) * (i - c) - (f - c) * (h - b),
                (f - c) * (g - a) - (d - a) * (i - c),
                (d - a) * (h - b) - (e - b) * (g - a),
            )
            return c - (n[0] * (s - a) + n[1] * (u - b)) / n[2]
    return None


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for label, parts in ALL.items():
            with self.subTest(label):
                self.assertEqual(loose(faces_of(parts))[:3], [])
                for piece in islands(faces_of(parts)):
                    self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_no_two_faces_in_view_share_a_plane(self):
        whole = [f for parts in ALL.values() for f in faces_of(parts)]
        self.assertEqual(shared_planes(whole, whole)[:20], [])

    def test_the_materials_are_those_in_use(self):
        used = {key for parts in ALL.values() for key, faces in parts if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_it_stays_light(self):
        self.assertLess(sum(len(f) - 2 for parts in ALL.values() for f in faces_of(parts)), 25_000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertIn("_walls_rear_UNVERIFIED", ALL)
        self.assertFalse(of("_walls", "door"))
        self.assertTrue(PLAN["evidence"] and PLAN["unverified"])

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        parts, zones = house.parts(PLAN), PLAN["unseen"]
        apart = unseen.apart(parts, zones)
        labels = {label for label, _, _ in apart}
        self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
        self.assertEqual(len(labels), len(apart))
        before, after = (
            sorted(str(f) for _, pieces, _ in p for f in faces_of(pieces)) for p in (parts, apart)
        )
        self.assertEqual(before, after)


class Measures(unittest.TestCase):
    def test_the_roof_lies_on_the_scan(self):
        """The planes fitted to the scan's points, z over (s, u)."""
        for (s, u), z in (
            ((17, 0.0), 106.17),
            ((17, 5.0), 109.49),
            ((8, 12.0), 106.26),
            ((8, 8.0), 108.92),
            ((2, 6.0), 106.91),
            ((33, 6.0), 107.0),
        ):
            self.assertAlmostEqual(on_roof(s, u), z, delta=0.05)

    def test_the_underside_of_the_main_roof_is_one_face(self):
        """One face for each slope does not survive the joining of faces in one plane."""
        (floor,) = house.main_roof(PLAN["roof"])["soffit"]
        self.assertEqual(len(floor), 4)

    def test_the_cross_gable_reaches_toward_the_yard(self):
        far = [f for f in of("_roof", "red") if bounds([f])[1][1] > 13.3]
        s, u, z = bounds(far)
        self.assertAlmostEqual(u[1], 13.37, delta=0.03)
        self.assertAlmostEqual((s[0] + s[1]) / 2, 16.27, delta=0.05)
        self.assertAlmostEqual(z[1], 110.2, delta=0.1)

    def test_three_low_windows_and_four_at_the_end(self):
        """The slots stand over the pale band, the end's windows under their pale lintel."""
        glass = [bounds([f]) for f in of("_walls", "glass")]
        front = [b for b in glass if b[1][1] < 0.2]
        end = [b for b in glass if b[0][0] > 34]
        self.assertEqual((len(front), len(end)), (3, 8))
        band = [b for b in map(bounds, islands(of("_walls", "band")) or []) if b]
        self.assertGreater(min(b[2][0] for b in front), 104.86)
        self.assertLess(max(b[2][1] for b in end), 105.32)
        self.assertTrue(band)

    def test_the_eaves_stand_out(self):
        walls = bounds([*of("_walls", "brick"), *of("_walls_rear_UNVERIFIED", "brick")])
        s0, s1, u0, u1 = PLAN["roof"]["lip"]
        for out in (walls[0][0] - s0, s1 - walls[0][1], walls[1][0] - u0):
            self.assertAlmostEqual(out, 0.4, delta=0.02)
        self.assertGreater(u1, 12.15)


class Place(unittest.TestCase):
    FAR = [(-78.9, 1478.0), (-69.7, 1487.4), (-93.9, 1510.6), (-103.0, 1501.2)]

    def test_the_volume_takes_the_far_block_only(self):
        """`FAR`: the outline of the block in the published far field."""
        (v,) = supersede.check_volumes(VOLUMES)
        for p in self.FAR:
            self.assertTrue(geom.inside(VOLUMES[0]["ring"], *p), p)
        (keep,) = v["keep"]
        self.assertIsNone(re.match(keep, "far_houses_osm far_houses"))
        self.assertIsNotNone(re.match(keep, "SW_ground_lot60_asphalt_-1_9 SW_asphalt_base"))

    def test_the_house_stands_where_the_block_stood(self):
        line = frame(PLAN)
        for f in of("_foot"):
            for s, u, _ in f:
                self.assertTrue(geom.inside(VOLUMES[0]["ring"], *line(s, u, 0)[:2]), (s, u))
        s = [line(p, u, 0) for p, u in ((0.95, 0), (34.35, 0))]
        for got, want in zip(s, (self.FAR[3], self.FAR[0]), strict=True):
            self.assertLess(abs(got[0] - want[0]) + abs(got[1] - want[1]), 1.5)


if __name__ == "__main__":
    unittest.main()
