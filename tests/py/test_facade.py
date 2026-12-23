"""The shapes that the outsides of scripted buildings are made of (blender/scripted/facade/): lines
and arcs in plan, walls with arches and windows, closed shells, bands, tiled roofs and pipes."""

import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade import blocks, lowroof, masonry, relief  # noqa: E402
from facade.lines import Arc, Line, grown, mitre, steps  # noqa: E402
from solids import loose, volume  # noqa: E402

ELL = [(0, 0), (8, 0), (8, 3), (4, 3), (4, 7), (0, 7)]  # an outline with an inner corner


def every(shell):
    return [ring for faces in shell.values() for ring in faces]


class Shells(unittest.TestCase):
    def test_a_block_with_a_flat_top_closes_and_holds_its_volume(self):
        made = every(blocks.shell(ELL, 1.0, 3.0))
        self.assertEqual(loose(made), [])
        self.assertAlmostEqual(volume(made, (0, 0, 0)), (8 * 3 + 4 * 4) * 2)

    def test_a_roof_lies_behind_the_parapet(self):
        made = blocks.shell(ELL, 1.0, 3.0, inset=0.5, roof=2.5)
        self.assertEqual(loose(every(made)), [])
        inner = 7 * 2 + 3 * 4
        self.assertAlmostEqual(volume(every(made), (0, 0, 0)), 40 * 2 - inner * 0.5)
        floor = made["dark"][-1]
        self.assertEqual({p[2] for p in floor}, {2.5})

    def test_a_roof_can_end_flush_with_a_side_that_another_block_hides(self):
        made = blocks.shell([(0, 0), (6, 0), (6, 4), (0, 4)], 0.0, 2.0, None, [0.5, 0, 0.5, 0], 1.6)
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made), (0, 0, 0)), 6 * 4 * 2 - 6 * 3 * 0.4)

    def test_walls_with_windows_join_their_plain_neighbours(self):
        skins = {}
        for k in (0, 3):
            line, length = blocks.side(ELL, k)
            panes = relief.window((1.0, 2.0), (1.5, 2.5), 0.1, 0.05)
            skins[k] = relief.skin(line, (0, length), (1.0, 3.0), panes)
        made = blocks.shell(ELL, 1.0, 3.0, skins, inset=0.4, roof=2.6)
        self.assertEqual(loose(every(made)), [])
        self.assertEqual(len([f for f in made["glass"] if len(f) == 4]), 2)

    def test_the_wall_of_a_side_runs_to_the_right_as_seen_from_outside(self):
        line, length = blocks.side(ELL, 1)
        self.assertEqual(length, 3)
        self.assertEqual([round(v, 9) for v in line.at(3, 1)], [7, 3])


class Bands(unittest.TestCase):
    PROFILE = [(-0.2, 0.0), (0.1, 0.0), (0.1, 0.3), (-0.2, 0.25)]

    def test_a_band_round_an_outline_closes(self):
        made = blocks.loop(ELL, self.PROFILE)
        self.assertEqual(loose(made), [])
        self.assertGreater(volume(made, (0, 0, 0)), 0)
        self.assertAlmostEqual(min(p[0] for f in made for p in f), -0.1)
        self.assertAlmostEqual(max(p[1] for f in made for p in f), 7.1)

    def test_a_band_along_a_path_closes_at_its_ends(self):
        made = blocks.strip([(0, 4), (0, 0), (6, 0)], self.PROFILE)
        self.assertEqual(loose(made), [])
        self.assertGreater(volume(made, (0, 0, 0)), 0)
        self.assertAlmostEqual(min(p[1] for f in made for p in f), -0.1)

    def test_a_turned_solid_closes(self):
        skin, ends = blocks.turned((2, 3), [(0.3, 0.0), (0.2, 0.4), (0.25, 0.5)], 24)
        self.assertEqual(loose(skin + ends), [])
        self.assertGreater(volume(skin + ends, (2, 3, 0)), 0.5 * math.pi * 0.2**2)

    def test_a_box_closes(self):
        made = blocks.box((0, 1), (2, 4), (5, 7))
        self.assertEqual(loose(made), [])
        self.assertAlmostEqual(volume(made, (0, 0, 0)), 4)


class Relief(unittest.TestCase):
    """A wall with windows as one skin."""

    def test_a_window_has_a_reveal_a_frame_and_a_pane(self):
        line = Line((0, 0), 0)
        made = relief.skin(line, (0, 4), (0, 3), relief.window((1, 2), (1, 2), 0.1, 0.05))
        depth = {k: {round(p[1], 3) for r in made[k] for p in r} for k in ("glass", "wall")}
        self.assertEqual(depth["glass"], {0.135})
        self.assertEqual(depth["wall"], {0.0, 0.1})  # the wall turns in to the frame
        for x, y, z in relief.rim(made):  # open only round its outline
            self.assertTrue(y == 0 and (x in (0, 4) or z in (0, 3)))


class Lines(unittest.TestCase):
    def test_right_is_right_and_in_is_in(self):
        south = Line((0, 0), 0)  # seen from the south, right is east and in is north
        self.assertEqual([round(c, 9) for c in south.at(2, 1)], [2, 1])
        front = Arc((10, 0), 8)  # seen from its middle, right is north and in is away
        self.assertAlmostEqual(front.at(1, 0)[1], 8 * math.sin(1 / 8))
        self.assertEqual(front.at(0, 1), (1, 0))
        for line in (south, front):
            for a, d in ((1.5, 0.3), (-2.0, 0.0)):
                self.assertAlmostEqual(math.dist(line.reach(line.at(a, d)), (a, d)), 0)

    def test_steps_and_corners(self):
        self.assertEqual(steps(0, 1, 0.5), [0, 0.5, 1])
        self.assertEqual(len(steps(3, 0, 0.7)), 6)
        self.assertEqual(mitre((1, 0), (0, 1)), (1, 1))
        self.assertEqual(grown([(0, 0), (1, 0), (1, 1), (0, 1)], 1)[0], (-1, -1))


class Masonry(unittest.TestCase):
    def test_a_wall_with_an_arch_is_solid(self):
        line, hole = Line((0, 0), 30), masonry.arch(1, 3, 3.0)
        faces = masonry.wall(line, (0, 4), (0, 4), 0.5, [hole])
        self.assertEqual(loose(faces), [])
        arch = 2 * 2 + 0.5 * masonry.ARCH * math.sin(math.pi / masonry.ARCH)
        self.assertAlmostEqual(volume(faces), 0.5 * (16 - arch), 6)

    def test_a_window_stands_on_a_wall(self):
        line, hole = Line((0, 0), 90), masonry.arch(1, 3, 3.0, foot=1.5)
        faces = masonry.wall(line, (0, 4), (0, 4), 0.5, [hole])
        self.assertEqual(loose(faces), [])
        self.assertGreaterEqual(masonry.ARCH, 16)

    def test_a_panel_closes_with_its_panes(self):
        made = masonry.panel(Line((0, 0), 90), (0, 4), (0, 3), 0.4, [(1, 2, 1, 2)], 0.15)
        self.assertEqual(loose(made["wall"] + made["glass"]), [])
        self.assertAlmostEqual(volume(made["wall"] + made["glass"]), 0.4 * 12 - 0.15)
        self.assertEqual({round(p[0], 9) for f in made["glass"] for p in f}, {-0.15})


class LowRoof(unittest.TestCase):
    def test_a_pipe_keeps_its_width_round_its_bends(self):
        run = [(0, 0, 3), (0, 0, 2.5), (1, 0.3, 2.0), (1, 0.3, 0)]
        skin, ends = lowroof.pipe(run, 0.05, sides=12)
        self.assertEqual(loose(skin + ends), [])
        self.assertGreater(volume(skin + ends), 0.9 * 0.05**2 * math.pi * 3.5)
        for x, y, _ in ends[1]:
            self.assertAlmostEqual(math.dist((x, y), (1, 0.3)), 0.05)
        self.assertEqual(len(lowroof.rounded(run)), 8)

    def test_a_square_pipe_keeps_two_sides_along_the_wall(self):
        run, wall = [(0, 0, 3), (0, 0, 2.5), (0.3, -0.4, 2.0), (0.3, -0.4, 0)], (0.8, 0.6)
        made = lowroof.square_pipe(run, 0.1, wall)
        self.assertEqual(loose(made), [])
        self.assertGreater(volume(made), 0.9 * 0.1**2 * 3.2)
        foot = [(x - 0.3, y + 0.4) for x, y, z in made[-1]]
        for x, y in foot:  # half its width along the wall and as much out from it
            self.assertAlmostEqual(abs(x * wall[0] + y * wall[1]), 0.05)
            self.assertAlmostEqual(abs(x * wall[1] - y * wall[0]), 0.05)

    def test_tiles_and_caps_are_solid(self):
        made = lowroof.row([(0, 0, 1), (0, 1, 1)], [(1, 0), (1, 0)], 0.25, 0.4, 0.1)
        made += lowroof.ridge([(0, 0, 1), (-1, 1, 1.3), (-3, 2, 1.8)], 0.4, 0.12, 0.02)
        for skin, shut, end in [*made, *map(lowroof.opened, made)]:
            self.assertEqual(loose([*skin, *shut, end]), [])
            self.assertGreater(volume([*skin, *shut, end]), 0)


if __name__ == "__main__":
    unittest.main()
