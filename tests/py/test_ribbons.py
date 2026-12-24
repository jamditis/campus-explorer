"""Ribbon windows between bands (`facade/ribbons.py`), eaves of standing seam metal
(`facade/skirt.py`) and the letters V and Y (`facade/moreletters.py`), on small shapes."""

import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import moreletters, ribbons, skirt  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import bounds, islands, loose, middle, shared_planes, volume  # noqa: E402

BOX = ribbons.corners([(270, 0.0), (0, 10.0), (90, 6.0), (180, 0.0)])
WINDOW = {
    "band": 2.0,
    "groove": 0.6,
    "joint": 0.02,
    "panel": 5.0,
    "back": 0.3,
    "deep": 0.08,
    "pane": 1.3,
    "post": 0.07,
    "sill": 0.09,
    "head": 0.3,
    "corner": 0.25,
}


class Ribbons(unittest.TestCase):
    def closed(self, faces):
        self.assertEqual(loose(faces)[:3], [])
        for piece in islands(faces):
            self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_corners_of_lines(self):
        want = [(0, 0), (10, 0), (10, 6), (0, 6)]
        for p, q in zip(sorted(BOX), sorted(want), strict=True):
            self.assertAlmostEqual(p[0], q[0])
            self.assertAlmostEqual(p[1], q[1])

    def test_a_storey_closes_and_no_faces_flicker(self):
        band = ribbons.band(BOX, (0.0, 2.0), [0, 1, 2, 3], WINDOW)
        above = ribbons.band(BOX, (4.0, 6.0), [0, 1, 2, 3], WINDOW)
        glass = [f for v in ribbons.core(BOX, (1.6, 4.4), 0.3).values() for f in v]
        frames = [f for k in range(4) for f in ribbons.frames(BOX, k, (2.0, 4.0), WINDOW)]
        walls = [f for part in (band, above) for faces in part.values() for f in faces]
        for faces in (walls, glass, frames):
            self.closed(faces)
        whole = [*walls, *glass, *frames]
        self.assertEqual(shared_planes(whole, whole), [])

    def test_the_first_joint_can_stand_elsewhere(self):
        long = max(range(4), key=lambda k: ribbons.side(BOX, k)[1])
        line, _ = ribbons.side(BOX, long)

        def places(n):
            made = ribbons.band(BOX, (0.0, 2.0), [long], n)["joint"]
            upright = [bounds([[line.reach(p[:2]) + (p[2],) for p in f]]) for f in made]
            return sorted(
                {
                    round(sum(b[0]) / 2, 2)
                    for b in upright
                    if b[2][1] - b[2][0] > 0.5 > b[0][1] - b[0][0]
                }
            )

        self.assertIn(5.0, places(WINDOW))
        moved = places(WINDOW | {"starts": {str(long): 3.0}})
        self.assertIn(3.0, moved)
        self.assertNotIn(5.0, moved)

    def test_frames_stand_before_the_glass_and_behind_the_wall(self):
        long = max(range(4), key=lambda k: ribbons.side(BOX, k)[1])
        line, _ = ribbons.side(BOX, long)
        deep = [
            line.reach(p[:2])[1] for f in ribbons.frames(BOX, long, (2.0, 4.0), WINDOW) for p in f
        ]
        self.assertGreater(min(deep), 0.1)
        self.assertAlmostEqual(max(deep), 0.33, delta=0.01)

    def test_a_grid_has_a_line_at_every_height(self):
        n = {"line": 0.07, "pane": 1.5}
        faces = ribbons.grid(BOX, 0, (0.0, 6.0), [2.0, 4.0, 9.0], n)
        self.closed(faces)
        level = [p for p in islands(faces) if bounds(p)[2][1] - bounds(p)[2][0] < 0.1]
        self.assertEqual(len(level), 2)


class Skirt(unittest.TestCase):
    KIND = {
        "run": 1.8,
        "rise": 1.17,
        "fascia": 0.28,
        "inner": 1.25,
        "rim": 0.3,
        "down": 1.1,
        "pitch": 0.6,
        "rib": 0.04,
        "high": 0.04,
    }

    def test_round_a_roof_and_along_one_side(self):
        for closed, points in ((True, BOX), (False, BOX[:3])):
            with self.subTest(closed=closed):
                made = skirt.skirt(points, 10.0, self.KIND, closed=closed)
                faces = [f for v in made.values() for f in v]
                self.assertEqual(loose(faces)[:3], [])
                for piece in islands(faces):
                    self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))
                self.assertAlmostEqual(bounds(made["green"])[2][1], 10 + 1.8 * 1.17, delta=0.08)
                self.assertAlmostEqual(bounds(made["fascia"])[2][0], 9.72, delta=0.01)


class Letters(unittest.TestCase):
    def test_v_and_y_close(self):
        faces = moreletters.word(
            Line((0, 0), 0), "SERVICE FACILITY", (0, 5), (1, 1.3), (-0.02, 0.03)
        )
        faces = faces if isinstance(faces, list) else [f for v in faces.values() for f in v]
        self.assertEqual(loose(faces)[:3], [])
        self.assertGreaterEqual(len(islands(faces)), 15)


if __name__ == "__main__":
    unittest.main()
