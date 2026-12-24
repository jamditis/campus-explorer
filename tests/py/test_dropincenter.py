"""The Health Drop-In Center: what the photograph of 2016 and the 2017 laser scan say, checked on
the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from dropincenter import fittings, letters, materials, roof, stonework, walls  # noqa: E402
from facade import rubble  # noqa: E402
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

FOLDER = SCRIPTED / "dropincenter"
MODULES = {"walls": walls, "roof": roof, "stonework": stonework, "fittings": fittings}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
SEEN = [f for made, _ in ALL.values() for f in faces_of(made)]
WEST = Line((0.0, 0.0), 0)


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
        used = {key for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Drop_In_Center_{name}{label}"), 63)

    def test_the_cottage_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in SEEN), 12000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {key for key in ALL if key[1].endswith("_UNVERIFIED")}
        self.assertEqual(
            hidden,
            {("walls", "_east_and_south_sides_UNVERIFIED"), ("roof", "_east_hood_UNVERIFIED")},
        )

    def test_walls_and_stones_stand_in_the_ground(self):
        """The ground runs from 138.37 to 138.80 m."""
        for key in ALL:
            if key[0] in ("walls", "stonework"):
                self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 138.1)


class Roof(unittest.TestCase):
    def test_the_slopes_lie_on_the_scan(self):
        """Points of the scan: ridge 143.43, slopes of 33.1 degrees."""
        shingles = [f for key in ALL if key[0] == "roof" for f in faces_of(ALL[key][0])]
        for s, u, z in ((5, 3.75, 143.41), (5, 1.75, 142.10), (3, 6.5, 141.62), (15, -0.9, 140.38)):
            self.assertAlmostEqual(height(shingles, s, u), z, delta=0.04)

    def test_the_east_hood(self):
        hood = faces_of(ALL["roof", "_east_hood_UNVERIFIED"][0])
        self.assertAlmostEqual(height(hood, 8.95, 8), 142.08, delta=0.03)
        self.assertAlmostEqual(height(hood, 7.0, 8), 140.87, delta=0.05)

    def test_the_copper_and_the_dark_shingles_at_the_north_chimney(self):
        s, _, z = bounds(dict(ALL["stonework", ""][0])["copper"])
        self.assertAlmostEqual(s[1], 0.65, delta=0.03)
        self.assertAlmostEqual(z[1], 143.0, delta=0.03)
        patch = bounds(dict(ALL["roof", ""][0])["patch"])
        self.assertAlmostEqual(patch[1][0], 1.88, delta=0.03)
        self.assertAlmostEqual(patch[2][0], 142.19, delta=0.05)

    def test_the_eave_board(self):
        red = dict(ALL["roof", ""][0])["red"]
        front = [f for f in red if {round(p[1], 2) for p in f} == {-0.36}]
        z = sorted({round(b, 3) for f in front for b in bounds([f])[2]})
        self.assertIn(140.5, z)
        self.assertIn(140.655, z)


class West(unittest.TestCase):
    """Edges read in the photograph laid on the west wall (about 1 cm a pixel, 3 cm sure)."""

    def test_the_two_windows(self):
        glass = openings(ALL["walls", ""][0], WEST, 0.2, ("glass",))
        for a0, a1, z0, z1 in ((1.97, 4.62, 139.10, 140.43), (7.33, 9.90, 139.13, 140.44)):
            inside = [p for p in glass if a0 < p[0] and p[1] < a1]
            self.assertEqual(len(inside), 3)
            self.assertLess(min(p[0] for p in inside) - a0, 0.16)
            self.assertLess(a1 - max(p[1] for p in inside), 0.16)
            self.assertTrue(all(z0 < p[2] and p[3] < z1 for p in inside))

    def test_the_letters(self):
        gold = dict(ALL["fittings", ""][0])["gold"]
        for z0, z1, a0, a1 in ((140.01, 140.12, 0.43, 1.87), (139.83, 139.91, 0.54, 1.75)):
            row = [f for f in gold if z0 - 0.01 < bounds([f])[2][0] < z1]
            s, _, z = bounds(row)
            self.assertAlmostEqual(s[0], a0, delta=0.01)
            self.assertAlmostEqual(s[1], a1, delta=0.01)
            self.assertAlmostEqual(z[1] - z[0], z1 - z0, delta=0.01)

    def test_the_chimneys(self):
        stones = faces_of(ALL["stonework", ""][0])
        self.assertAlmostEqual(height(stones, 0.3, 3.6), 144.35, delta=0.04)
        self.assertAlmostEqual(height(stones, 13, -0.4), 144.35, delta=0.04)
        west = [f for f in stones if bounds([f])[0][0] > 10]
        s, u, _ = bounds(west)
        self.assertAlmostEqual(s[0], 11.92, delta=0.05)
        self.assertAlmostEqual(s[1], 13.66, delta=0.05)
        self.assertAlmostEqual(u[0], -0.69, delta=0.08)


class Shapes(unittest.TestCase):
    def test_a_t_closes(self):
        made = letters.word(WEST, "T", (0, 0.1), (0, 0.1), (0.0, 0.02))
        self.assertEqual(loose(made), [])
        self.assertGreater(volume(made), 0)

    def test_stones_fill_their_wall_without_overlap(self):
        ring = [(0, 0), (2, 0), (2, 1.5), (0, 1.0)]
        cells = rubble.cells(ring, (0.3, 0.2), 3)

        def area(r):
            return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(r, r[1:] + r[:1], strict=True)) / 2

        self.assertAlmostEqual(sum(map(area, cells)), 2.5, places=3)
        self.assertGreater(len(cells), 25)

    def test_a_panel_of_stones_is_one_closed_solid(self):
        for out in (0, 90):
            line = Line((3.0, 2.0), out)
            made = rubble.panel(line, [(0, 0), (1, 0), (1, 1), (0, 1)], (0.3, 0.2), 1, ["stone"])
            faces = [f for v in made.values() for f in v]
            self.assertEqual(loose(faces), [])
            self.assertAlmostEqual(volume(faces), 0.03 + 0.008, delta=0.008)


if __name__ == "__main__":
    unittest.main()
