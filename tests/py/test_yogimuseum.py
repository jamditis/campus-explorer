"""The Yogi Berra Museum of Montclair State University: what five photographs with solved cameras
and the laser scan of 2017 say, checked on the finished faces, and that every part is a closed
solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import unseen  # noqa: E402
from facade.lines import Line  # noqa: E402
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
from yogimuseum import box, clubhouse, materials, pavilion  # noqa: E402

FOLDER = SCRIPTED / "yogimuseum"
MODULES = {"pavilion": pavilion, "box": box, "clubhouse": clubhouse}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
SEEN = [f for made, _ in ALL.values() for f in faces_of(made)]
GLASS = -0.247  # the plane of the road front's glass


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
                near = bounds(piece)
                with self.subTest((key, near)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in near)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        self.assertEqual(shared_planes(SEEN, SEEN)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {k.split()[-1] for made, _ in ALL.values() for k, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Yogi_Berra_Museum_{name}{label}"), 63)

    def test_the_building_stays_light(self):
        rods = sum(20 for _, r in ALL.values() for _ in r)
        self.assertLess(sum(len(f) - 2 for f in SEEN) + rods, 60000)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Yogi_Berra_Museum_{name}{label}_1_4"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {key for key in ALL if key[1].endswith("_UNVERIFIED")}
        self.assertEqual(hidden, {("clubhouse", "_porch_door_UNVERIFIED")})

    def test_the_walls_stand_in_the_ground(self):
        """119.7 m at the road, 115.5 on the terrace by the field, 116.8 behind the pavilion."""
        self.assertLessEqual(bounds(of("pavilion", ""))[2][0], 116.6)
        self.assertLessEqual(bounds(of("box", ""))[2][0], 115.2)
        self.assertLessEqual(bounds(of("clubhouse", ""))[2][0], 115.2)


class Scan(unittest.TestCase):
    def test_the_roofs_lie_on_the_scan(self):
        """The planes of the scan of 2017, the box's roof and the pavilion's."""
        for s, u, z in (
            (36, 3, 124.327 + 0.034 + 0.60869 * 3), (30, 15, 132.611 + 0.063 - 0.3664 * 15),
            (40.23, 8.53, 129.57), (11, 6, 125.74), (4, 3, 123.65), (15, 1, 123.65),
            (14.6, 9.2, 127.5), (24.9, 5.4, 127.6),
        ):  # fmt: skip
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(SEEN, s, u), z, delta=0.08)

    def test_the_outline(self):
        roof = bounds(of("clubhouse", "", "roof"))
        self.assertAlmostEqual(roof[0][0], 24.06, delta=0.03)
        self.assertAlmostEqual(roof[1][1], 25.90, delta=0.03)
        self.assertAlmostEqual(roof[1][0], -1.65, delta=0.03)
        cream = bounds(of("box", "", "cream"))
        self.assertAlmostEqual(cream[0][0], 8.80, delta=0.01)
        self.assertAlmostEqual(cream[1][0], 1.90, delta=0.01)
        self.assertAlmostEqual(cream[1][1], 15.38, delta=0.01)
        self.assertAlmostEqual(bounds(of("box", "", "coping"))[2][1], 125.957, delta=0.01)


class RoadFront(unittest.TestCase):
    """Edges read in the photographs from the pavement, cameras solved to one pixel."""

    def test_twenty_one_mullions_a_metre_apart(self):
        panes = [f for f in of("pavilion", "", "glass", "column") if bounds([f])[2][0] < 119.9]
        front = [f for f in panes if bounds([f])[1][1] < -0.2]
        spans = sorted({bounds([f])[0] for f in front})
        gaps = [(a[1] + b[0]) / 2 for a, b in zip(spans, spans[1:], strict=False) if b[0] > a[1]]
        self.assertEqual(len(gaps), 21)
        for n, at in enumerate(gaps, 1):
            self.assertAlmostEqual(at, 0.652 + 1.067 * n, delta=0.02)

    def test_the_glass_and_the_eave(self):
        glass = [f for f in of("pavilion", "", "glass") if abs(bounds([f])[1][0] - GLASS) < 0.001]
        z = bounds(glass)[2]
        self.assertAlmostEqual(z[0], 119.873, delta=0.01)
        self.assertAlmostEqual(z[1], 123.378, delta=0.01)
        lip = bounds(of("pavilion", "", "lip"))
        self.assertAlmostEqual(lip[1][0], -0.42, delta=0.01)
        self.assertAlmostEqual(lip[2][0], 123.61, delta=0.01)

    def test_the_signature_and_the_name(self):
        signs = [f for f in of("pavilion", "", "letter") if bounds([f])[1][1] < -0.2]
        name = [p for p in islands(signs) if bounds(p)[2][1] < 121.1 and bounds(p)[2][0] > 120.69]
        s, _, z = bounds([f for p in name for f in p])
        self.assertAlmostEqual(s[0], 2.93, delta=0.03)
        self.assertAlmostEqual(s[1], 7.02, delta=0.03)
        self.assertAlmostEqual(z[1] - 120.732, 0.225, delta=0.03)
        s, _, z = bounds(signs)
        self.assertAlmostEqual(s[0], 1.80, delta=0.03)
        self.assertAlmostEqual(z[1], 122.6, delta=0.04)

    def test_the_signature_is_film_on_the_glass_behind_the_mullions(self):
        letters = [f for f in of("pavilion", "", "letter") if bounds([f])[1][1] < -0.2]
        u = bounds(letters)[1]
        self.assertAlmostEqual(u[0], GLASS - 0.0145, delta=0.001)
        self.assertGreater(u[0], -0.275 + 0.01)

    def test_the_number_shows_through_beside_the_signature(self):
        s, _, z = bounds(of("pavilion", "", "number"))
        self.assertAlmostEqual(sum(s) / 2, 6.7, delta=0.05)
        self.assertAlmostEqual(s[1] - s[0], 1.2, delta=0.05)
        self.assertGreater(z[0], 120.97)  # clear of the name

    def test_the_door_in_the_south_end(self):
        """Two leaves, 0.6 m of glass each; the aerial photograph's own error is 5 to 10 cm."""
        found = openings(ALL["pavilion", ""][0], Line((0.65, 6.0), 270), 0.1)
        leaves = [p for p in found if 3.8 < p[0] < 5.0 and p[2] < 120.2]
        self.assertEqual(len(leaves), 2)
        self.assertAlmostEqual((leaves[0][1] + leaves[1][0]) / 2, 4.68, delta=0.05)


class FieldSide(unittest.TestCase):
    """The photograph from the far side of the field: 5 to 10 cm on the wall."""

    def test_three_glazed_bays(self):
        found = openings(ALL["box", ""][0], Line((25.0, 15.38), 180), 0.35)
        whole = [(6.75, 9.1), (9.8, 12.15), (12.9, 15.25)]
        for a0, a1 in whole:
            inside = [p for p in found if p[0] > a0 - 0.01 and p[1] < a1 + 0.01]
            self.assertTrue(inside)
            self.assertAlmostEqual(min(p[0] for p in inside), a0, delta=0.12)
            self.assertAlmostEqual(max(p[1] for p in inside), a1, delta=0.12)

    def test_the_number_on_the_glass_over_the_field(self):
        ring = [f for f in of("pavilion", "", "letter") if bounds([f])[1][0] > 5]
        s, u, z = bounds(ring)
        self.assertAlmostEqual(s[0], 3.3, delta=0.05)
        self.assertAlmostEqual(z[1], 122.6, delta=0.05)
        self.assertAlmostEqual(u[1], 5.538 - 0.028 + 0.0145, delta=0.001)

    def test_the_red_awning_with_its_letters(self):
        word = of("clubhouse", "", "letter")
        self.assertEqual(len(islands(word)), 7)
        z = bounds(word)[2]
        self.assertAlmostEqual(z[1] - z[0], 0.36, delta=0.05)
        wide = Line((55.39, -1.22), 134.253)
        a = [wide.reach(p[:2])[0] for f in word for p in f]
        self.assertAlmostEqual(min(a), 25.86, delta=0.05)
        self.assertAlmostEqual(max(a), 27.71, delta=0.05)

    def test_the_balcony(self):
        floor = bounds(of("clubhouse", "_balcony", "curb"))
        self.assertAlmostEqual(floor[1][1], 26.4, delta=0.05)
        self.assertAlmostEqual(floor[2][1], 119.3, delta=0.05)
