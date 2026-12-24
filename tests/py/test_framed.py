"""The framed windows and louvres of facade/framed.py: closed, inside their opening, and with the
raised band as far out as the numbers say."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "blender" / "scripted")]

from facade import framed  # noqa: E402
from facade.mass import Mass  # noqa: E402
from solids import bounds, faces_of, loose, openings, shared_planes, volume  # noqa: E402

N = {
    "side": 0.215,
    "head": 0.215,
    "sill": 0.23,
    "proud": 0.025,
    "back": 0.09,
    "bar": 0.045,
    "deep": 0.025,
    "trim": "trim",
    "frame": "frame",
    "pane": "glass",
}


class Framed(unittest.TestCase):
    def setUp(self):
        self.body = Mass((0, 6), (0, 4), (0, 5))
        framed.window(self.body, "east", (2, 3.8), (1.5, 3), N)
        framed.louvre(self.body, "north", (1, 2.8), (1.5, 3), {**N, "pane": "slat"}, 9)
        self.made = self.body.faces("wall", "wall")
        self.faces = faces_of(self.made.items())

    def test_the_wall_stays_one_closed_solid(self):
        self.assertEqual(loose(self.faces), [])
        self.assertGreater(volume(self.faces), 0)
        self.assertEqual(shared_planes(self.faces, self.faces), [])

    def test_the_glass_lies_inside_the_frame(self):
        found = openings([*self.made.items()], self.body.line("east"))
        self.assertEqual(len(found), 1)
        for got, want in zip(found[0][:4], (2.045, 3.755, 1.545, 2.955), strict=True):
            self.assertAlmostEqual(got, want, places=3)

    def test_the_band_stands_out_and_ends_where_it_should(self):
        self.assertAlmostEqual(bounds(self.faces)[1][0], -0.025)
        front = [p for f in self.made["trim"] for p in f if p[1] == -0.025]
        s, z = sorted(p[0] for p in front), sorted(p[2] for p in front)
        for got, want in zip((s[0], s[-1], z[0], z[-1]), (1.785, 4.015, 1.27, 3.215), strict=True):
            self.assertAlmostEqual(got, want, places=3)

    def test_a_post_is_wider_than_a_bar(self):
        body = Mass((0, 6), (0, 4), (0, 5))
        framed.window(body, "east", (2, 3.8), (1.5, 3), {**N, "post": 0.08})
        made = body.faces("wall", "wall")
        self.assertEqual(loose(faces_of(made.items())), [])
        across = sorted({round(p[0], 4) for f in made["glass"] for p in f})
        self.assertIn(2.86, across)
        self.assertIn(2.94, across)

    def test_the_louvre_has_its_slats(self):
        slats = {round(p[2], 3) for f in self.made["slat"] for p in f}
        self.assertGreaterEqual(len(slats), 18)


if __name__ == "__main__":
    unittest.main()
