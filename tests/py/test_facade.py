"""The shapes that the outsides of scripted buildings are made of (blender/scripted/facade/): lines
and arcs in plan, walls with arches and windows, closed shells, bands, tiled roofs and pipes."""

import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade import (  # noqa: E402
    beams,
    blocks,
    blockwork,
    bow,
    capitals,
    carved,
    clip,
    doorleaf,
    drawn,
    eaves,
    fanlight,
    fitted,
    grilles,
    inlay,
    lapped,
    lines,
    lowroof,
    masonry,
    mass,
    metalroof,
    moulding,
    outline,
    panes,
    patchwork,
    plates,
    relief,
    seams,
    sheeting,
    steelwork,
    surround,
    tiled,
    transoms,
    typed,
    unseen,
)
from facade.lines import Arc, Line, grown, mitre, steps  # noqa: E402
from solids import bounds, islands, loose, volume  # noqa: E402

ELL = [(0, 0), (8, 0), (8, 3), (4, 3), (4, 7), (0, 7)]  # an outline with an inner corner


def every(shell):
    return [ring for faces in shell.values() for ring in faces]


def _area(ring):
    """The area of a flat ring."""
    x, total = ring[0], [0.0, 0.0, 0.0]
    for p, q in zip(ring[1:], ring[2:], strict=False):
        a, b = ([c - o for c, o in zip(v, x, strict=True)] for v in (p, q))
        total = [t + a[k - 2] * b[k - 1] - a[k - 1] * b[k - 2] for k, t in enumerate(total)]
    return math.hypot(*total) / 2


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


class Carved(unittest.TestCase):
    WALL = ((0, 10), (0, 0.4), (0, 3), "wall")

    def test_a_wall_with_openings_shows_both_its_faces(self):
        holes = [((a, a + 2), (0, 0.4), (1, 2), None) for a in (1, 4)]
        made = carved.shell([self.WALL, *holes])
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 0.4 * (30 - 4))
        for u in (0, 0.4):
            face = [r for r in made["wall"] if {p[1] for p in r} == {u}]
            self.assertAlmostEqual(sum(_area(r) for r in face), 26)

    def test_later_boxes_take_the_place_of_earlier_ones(self):
        pane = ((1, 3), (0.1, 0.4), (1, 2), "glass")
        made = carved.shell([self.WALL, ((1, 3), (0, 0.4), (1, 2), None), pane])
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 0.4 * 30 - 0.1 * 2)
        self.assertEqual(len(made["glass"]), 2)  # its front, and its back in the wall's

    def test_what_looks_into_a_room_takes_the_rooms_key(self):
        room = ((1, 4), (1, 3), (1, 3), "room")
        made = carved.shell([((0, 5), (0, 4), (0, 4), "wall"), room], {"room": "plaster"})
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 80 - 12)
        self.assertEqual((len(made["plaster"]), len(made["wall"])), (6, 6))

    def test_a_box_along_a_wall_lies_behind_its_face(self):
        s, u, z, what = carved.on(Line((5, 2), 90), (1, 3), (0, 0.4), (0, 1), "wall")
        self.assertEqual([round(v, 9) for v in (*s, *u, *z)], [4.6, 5, 3, 5, 0, 1])
        self.assertEqual(what, "wall")


class Grilles(unittest.TestCase):
    SIZES = {
        "rail": (0.03, 0.03),
        "plate": (0.012, 0.09),
        "pitch": 0.125,
        "slope": 1.2,
        "bar": 0.016,
    }

    def test_bars_fill_their_field_and_no_more(self):
        line = Line((0, 0), 0)
        made = grilles.bars(line, (1, 1.6), (0, 0.45), 0.2, 0.125, 1.2, 0.016, 1)
        self.assertEqual(loose(made), [])
        at = [p for ring in made for p in ring]
        self.assertGreaterEqual(min(p[0] for p in at), 1 - 1e-9)
        self.assertLessEqual(max(p[0] for p in at), 1.6 + 1e-9)
        self.assertEqual(
            {round(min(p[2] for p in at), 6), round(max(p[2] for p in at), 6)}, {0, 0.45}
        )
        self.assertEqual({round(p[1], 6) for p in at}, {0.2})
        self.assertEqual(len(made), 2 * math.ceil((0.6 + 0.45 / 1.2) / 0.125))

    def test_a_field_that_leans_the_other_way_is_its_mirror_image(self):
        line, where = Line((0, 0), 0), ((0, 0.6), (0, 0.45), 0.2, 0.125, 1.2, 0.016)
        right, left = (
            {round(x, 6) for r in grilles.bars(line, *where, k) for x, _, _ in r} for k in (1, -1)
        )
        self.assertEqual(left, {round(0.6 - x, 6) + 0.0 for x in right})

    def test_a_guard_has_an_upright_at_every_stop(self):
        line, leans = Line((0, 0), 0), [[1, -1], [-1, 1]]
        frame, slanted = grilles.field(line, [0, 0.6, 1.2], [0, 0.7, 1.4], 0.2, leans, self.SIZES)
        self.assertEqual((loose(frame), loose(slanted)), ([], []))
        self.assertEqual(len(frame), 6 * (3 + 3))
        self.assertGreater(volume(frame), 0)
        size = {**self.SIZES, "mullion": 0.035, "least": 0.15}
        light, few = grilles.field(line, [0, 0.6, 1.2], [0, 0.7, 1.4], 0.2, leans, size, {1})
        self.assertEqual((len(light), loose(few)), (6 * (3 + 2), []))
        self.assertLess(len(few), len(slanted))

    def test_a_light_guard_keeps_the_top_rail_and_the_inner_uprights_as_boxes(self):
        where = Line((0, 0), 0), [0, 0.6, 1.2], [0, 0.7, 1.4], 0.2, [[1, -1], [-1, 1]], self.SIZES
        (frame, slanted), (few, more) = (grilles.field(*where, light=k) for k in (False, True))
        self.assertEqual((len(few), loose(few), loose(more)), (6 * (1 + 1), [], []))
        self.assertEqual(len(more) - len(slanted), 2 * (2 + 2))
        for axis in range(3):  # as wide, as deep and as high as the other
            ends = [
                [round(f(p[axis] for r in made for p in r), 3) for f in (min, max)]
                for made in (frame + slanted, few + more)
            ]
            self.assertLess(max(abs(a - b) for a, b in zip(*ends, strict=True)), 0.01)


class Plates(unittest.TestCase):
    @staticmethod
    def floor(s, u, side):
        return s, u, 0.1 * s - 0.2 * side

    def test_a_ramp_closes_and_holds_its_volume(self):
        made = plates.plate([(0, 4, [[(0, 0), (3, 3)]]), (4, 6, [[(0, 0), (3, 3)]])], self.floor)
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 6 * 3 * 0.2)
        self.assertEqual((len(made["face"]), len(made["rim"])), (2, 6))

    def test_strips_of_different_width_meet_without_an_open_edge(self):
        strips = [(0, 2, [[(1, 1), (3, 3)]]), (2, 5, [[(0, 0), (2, 1.5), (4, 4)]])]
        made = plates.plate(strips, self.floor)
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 0.2 * (4 + 12))
        self.assertEqual(len(made["face"]), 3)  # the fold parts the wide strip

    def test_a_wall_with_a_slanted_sill(self):
        line = Line((0, 0), 90)
        strips = [
            (0, 1, [[(0, 0), (3, 3)]]),
            (1, 2, [[(0, 0), (1, 0.5)], [(2.5, 2.5), (3, 3)]]),
            (2, 3, [[(0, 0), (3, 3)]]),
        ]
        made = plates.plate(strips, lambda a, z, side: (*line.at(a, 0.4 * side), z))
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 0.4 * (9 - (1.5 + 2) / 2))
        self.assertEqual({round(p[0], 9) for ring in made["face"] for p in ring}, {0})

    def test_a_strip_may_end_in_a_point(self):
        made = plates.plate([(0, 2, [[(0, 0), (0, 1)]]), (2, 3, [[(0, 0), (1, 1)]])], self.floor)
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 0.2 * 2)

    def test_a_bar_hangs_under_the_line_between_its_ends(self):
        made = plates.bar(((0, 0, 5), (3, 4, 6)), 0.2, 0.5)
        self.assertEqual(loose(made), [])
        self.assertAlmostEqual(volume(made), 5 * 0.2 * 0.5)
        self.assertEqual({round(p[2], 6) for ring in made for p in ring}, {4.5, 5, 5.5, 6})


class Lines(unittest.TestCase):
    def test_a_frame_puts_its_points_into_the_model(self):
        at = lines.frame({"frame": {"origin": [-10, 4], "toward": [3, -4]}})
        self.assertEqual(at(0, 0, 7), (-10, 4, 7))
        x, y, z = at(5, 10, 1)  # five metres along (3, -4) / 5, ten to the left of it
        self.assertAlmostEqual(x, -10 + 3 + 8)
        self.assertAlmostEqual(y, 4 - 4 + 6)
        self.assertEqual(z, 1)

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


class Patchwork(unittest.TestCase):
    """Walls of pieces of any outline. A wall of 6 by 4 m, 0.5 m thick."""

    LINE, WALL = Line((2.0, 1.0), 20), patchwork.box(0, 6, 0, 4)

    def wall(self, holes, *more):
        rest = [patchwork.Piece(r, 0, "wall") for r in patchwork.around(self.WALL, holes)]
        return patchwork.skin(self.LINE, [*rest, *more], 0.5)

    def test_a_way_through_the_wall(self):
        made = self.wall([patchwork.box(1, 2, 1, 2)])
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), (24 - 1) * 0.5)

    def test_several_holes_in_a_row_and_in_a_ring_of_others(self):
        holes = [patchwork.box(a, a + 0.5, z, z + 0.5) for a in (1, 2, 3) for z in (1, 2, 3)]
        made = self.wall(holes)
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), (24 - 9 * 0.25) * 0.5)

    def test_an_arched_window_and_its_reveal(self):
        light = patchwork.arched(2, 4, 1, 3.5)
        made = self.wall([light], patchwork.Piece(light, 0.2, "glass"))
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 24 * 0.5 - patchwork.area(light) * 0.2)
        self.assertAlmostEqual(patchwork.area(light), 2 * 1.5 + math.pi / 2, delta=0.01)
        # the reveal is smooth in the arch and flat at the sill and up the sides
        self.assertEqual(len(made["round wall"]), 28)

    def test_a_raised_band_shares_its_edges_with_the_wall(self):
        ring = patchwork.arc((3, 2), 1, 0, 360, 24)[:-1]
        made = self.wall([ring], patchwork.Piece(ring, -0.1, "wall", "stone"))
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 24 * 0.5 + patchwork.area(ring) * 0.1)
        self.assertEqual(len(made["round stone"]), 24)

    def test_three_depths_at_one_point(self):
        parts = [(0, 3, 0, 4, 0), (3, 6, 0, 2, 0.1), (3, 6, 2, 4, 0.2)]
        pieces = [patchwork.Piece(patchwork.box(*p[:4]), p[4], "wall") for p in parts]
        made = every(patchwork.skin(self.LINE, pieces, 0.5))
        self.assertEqual(loose(made), [])
        self.assertAlmostEqual(volume(made), 12 * 0.5 + 6 * 0.4 + 6 * 0.3)

    def test_pieces_that_overlap_are_refused(self):
        twice = [patchwork.Piece(self.WALL, d, "wall") for d in (0, 0.1)]
        with self.assertRaises(ValueError):
            patchwork.skin(self.LINE, twice, 0.5)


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

    def test_a_flat_pipe_is_as_deep_as_told(self):
        made = lowroof.square_pipe([(0, 0, 2), (0, 0, 0)], 0.08, (0.8, 0.6), 0.11)
        self.assertAlmostEqual(volume(made), 0.08 * 0.11 * 2)
        for x, y, _ in made[-1]:
            self.assertAlmostEqual(abs(x * 0.8 + y * 0.6), 0.04)

    def test_tiles_and_caps_are_solid(self):
        made = lowroof.row([(0, 0, 1), (0, 1, 1)], [(1, 0), (1, 0)], 0.25, 0.4, 0.1)
        made += lowroof.ridge([(0, 0, 1), (-1, 1, 1.3), (-3, 2, 1.8)], 0.4, 0.12, 0.02)
        for skin, shut, end in [*made, *map(lowroof.opened, made)]:
            self.assertEqual(loose([*skin, *shut, end]), [])
            self.assertGreater(volume([*skin, *shut, end]), 0)

    def test_a_tongue_ends_flush_with_the_roof(self):
        fall, low = 0.25, 0.03
        made = lowroof.row([(0, 0, 1 - low)], [(1, 0)], fall, 0.4, 0.1, low)
        (skin, shut, end), (full, *_) = made[0], lowroof.barrel((0, 0, 1), (-0.4, 0, 1.1), 0.1, 0.1)
        self.assertEqual(loose([*skin, *shut, end]), [])
        self.assertGreater(volume([*skin, *shut, end]), 0)
        self.assertLess(len(skin), len(full))
        back = [p for ring in skin for p in ring if p[0] < -0.39]
        self.assertTrue(back)
        for s, _, z in back:  # just under the roof's face there
            self.assertAlmostEqual(z, 1 - s * fall - 0.005)

    def test_a_ridge_cap_may_have_fewer_sides(self):
        way = [(0, 0, 1), (-1, 1, 1.3), (-3, 2, 1.8)]
        six, four = (lowroof.ridge(way, 0.4, 0.12, 0.02, parts=n) for n in (6, 4))
        self.assertEqual(lowroof.ridge(way, 0.4, 0.12, 0.02), six)
        for skin, shut, end in four:
            self.assertEqual(loose([*skin, *shut, end]), [])
        self.assertLess(len(four[0][0]), len(six[0][0]))


class Inlay(unittest.TestCase):
    def test_an_arch_in_a_wall_of_rectangles_closes(self):
        line, ring = Line((0, 0), 0), patchwork.arched(1.0, 2.0, 0.5, 2.0)
        cut = inlay.hole(ring, 0.1)
        beside = relief.Patch(3.0, 3.5, 0.7, 1.2, 0.1, "glass")
        made = relief.skin(line, (0.0, 4.0), (0.0, 3.0), [beside, cut])
        pieces = [patchwork.Piece(ring, 0.2, "glass")]
        whole = inlay.fill(line, made, cut, pieces, ring)
        plain = relief.skin(line, (0.0, 4.0), (0.0, 3.0), [])
        self.assertEqual(len(relief.rim(whole)), len(relief.rim(made)) - len(relief.rim(plain)))
        area = sum(_area(r) for r in whole["glass"])
        self.assertAlmostEqual(area, 0.25 + 1.0 + math.pi / 8, delta=0.01)
        with self.assertRaises(ValueError):
            inlay.fill(line, plain, cut, pieces, ring)


class Mouldings(unittest.TestCase):
    """A moulding along a line on a wall: closed, on the line's outer side, mitred at corners."""

    PROFILE = [(0.02, 0.0), (0.02, 0.2), (-0.1, 0.2), (-0.05, 0.0)]

    def test_a_band_over_an_arch_ends_square(self):
        path = patchwork.arc((2.0, 1.0), 1.0, 180, 0, 24)
        made = moulding.along(Line((5, 5), 90), path, self.PROFILE)
        self.assertEqual(loose(made), [])
        self.assertAlmostEqual(volume(made), 0.019 * math.pi * 1.105, delta=0.001)
        self.assertAlmostEqual(max(p[2] for f in made for p in f), 2.2, delta=0.01)

    def test_a_frame_round_a_panel_has_full_corners(self):
        path = [(0, 0), (0, 1), (2, 1), (2, 0)]
        made = moulding.along(Line((0, 0), 0), path, self.PROFILE, closed=True)
        self.assertEqual(loose(made), [])
        self.assertGreater(volume(made), 0.019 * 6)
        self.assertAlmostEqual(min(p[0] for f in made for p in f), -0.2)
        self.assertAlmostEqual(max(p[2] for f in made for p in f), 1.2)


class Bows(unittest.TestCase):
    """A wall on a circle: closed with its lid, floor and back, and round to the measured radius."""

    def test_a_round_wall_with_a_window_and_a_base_closes(self):
        face = bow.Bow((3.0, 5.0), 10.0)
        patches = [
            relief.Patch(30, 35, 1.0, 2.0, 0.06, "maroon"),
            relief.Patch(30.5, 34.5, 1.1, 1.9, 0.12, "glass"),
            relief.Patch(30, 35, 0.95, 1.0, -0.04, "wall"),
            relief.Patch(10, 35, 0.1, 1.5, -0.03, "base"),
            relief.Patch(32, 40, 1.5, 2.5, 0.03, "wall"),
        ]
        marks = [b for p in patches for b in p.a]
        stops = face.points(0, 80, 5.0, marks)
        made = bow.skin(face, stops, (0, 3), patches)
        arc = [face.at(b) for b in stops]
        behind = [(3.0, 5.0)]
        for p, q in ((arc[-1], behind[0]), (behind[0], arc[0])):
            made.setdefault("wall", []).append([(*p, 0), (*q, 0), (*q, 3), (*p, 3)])
        made["wall"].append([(*p, 3) for p in arc + behind])
        made["wall"].append([(*p, 0) for p in (arc + behind)[::-1]])
        self.assertEqual(loose(every(made)), [])
        self.assertAlmostEqual(volume(every(made)), 100 * math.radians(80) / 2 * 3, delta=0.6)
        for key in ("round glass", "round maroon", "maroon", "round base"):
            self.assertTrue(made[key], key)


class Masses(unittest.TestCase):
    """A block that gets its windows by the frame's own numbers on whichever side they lie."""

    BLOCK = ((0.0, 10.0), (0.0, 6.0), (0.0, 5.0))
    GLAZING = {"back": 0.1, "bar": 0.08, "deep": 0.05, "frame": "maroon", "pane": "glass"}

    def test_windows_on_two_sides_stand_where_the_frame_says(self):
        m = mass.Mass(*self.BLOCK)
        m.window("west", (2.0, 4.0), (1.0, 3.0), self.GLAZING, posts=[3.0], rails=[2.0])
        m.window("north", (1.0, 2.5), (1.0, 3.0), self.GLAZING, fill={(0, 0): "frosted"})
        made = m.faces("brick", "membrane")
        self.assertEqual(loose(every(made)), [])
        self.assertLess(volume(every(made)), 10 * 6 * 5)
        s = [p[0] for f in made["glass"] for p in f]
        self.assertAlmostEqual(min(s), 2.08)
        self.assertAlmostEqual(max(s), 3.92)
        self.assertEqual({round(p[1], 3) for f in made["glass"] for p in f}, {5.85})
        self.assertAlmostEqual(max(p[1] for f in made["frosted"] for p in f), 2.42)
        self.assertNotIn("wall", made)

    def test_a_door_leaf_has_its_lights_between_the_stiles(self):
        m = mass.Mass(*self.BLOCK)
        g = self.GLAZING | {"step": 0.015, "leaf": "door", "stile": 0.12}
        m.window("south", (1.0, 2.0), (0.5, 3.0), g)
        m.leaf("south", (1.1, 1.9), (0.52, 2.9), g, [[0.8, 1.6]])
        made = m.faces()
        self.assertEqual(loose(every(made)), [])
        u = [p[1] for f in made["door"] for p in f]
        self.assertAlmostEqual(min(u), 1.1)
        self.assertAlmostEqual(max(u), 1.9)

    def test_slabs_and_bars_close_and_look_out(self):
        slab = mass.upright(Line((0, 0), 0), [(0, 0), (2, 0), (1, 1)], (0.0, 0.5))
        self.assertEqual(loose(slab), [])
        self.assertAlmostEqual(volume(slab), 0.5)
        sides, ends = mass.extruded([(0, 0), (2, 0), (0, 1)], (1.0, 4.0))
        self.assertEqual((len(sides), len(ends)), (3, 2))
        self.assertEqual(loose([*sides, *ends]), [])
        self.assertAlmostEqual(volume([*sides, *ends]), 3.0)


class Outlines(unittest.TestCase):
    """What mass.py does for four walls, for an outline with an inner corner."""

    def test_patches_stand_where_the_frame_says_on_every_side(self):
        m = outline.Outline(ELL, (0.0, 5.0), {"south": 0, "notch": 2, "west": 5})
        for side, places in (("south", (1.0, 3.0)), ("notch", (5.0, 7.0)), ("west", (2.0, 6.0))):
            cut = relief.Patch(*m.a(side, *places), 1.0, 2.0, 0.25, side)
            m.patches[side] = [cut]
        made = m.faces("brick", "membrane")
        self.assertEqual(loose(every(made)), [])
        self.assertGreater(volume(every(made)), 0)
        bounds = {"south": (0, 1.0, 3.0), "notch": (0, 5.0, 7.0), "west": (1, 2.0, 6.0)}
        depth = {"south": 0.25, "notch": 2.75, "west": 0.25}
        for side, (k, low, high) in bounds.items():
            points = [p for ring in made[side] for p in ring]
            self.assertAlmostEqual(min(p[k] for p in points), low)
            self.assertAlmostEqual(max(p[k] for p in points), high)
            self.assertEqual({round(p[1 - k], 3) for p in points}, {depth[side]})
        self.assertNotIn("wall", made)

    def test_a_course_stops_at_its_gaps(self):
        profile = [(0.0, 4.0), (0.1, 4.0), (0.1, 4.2), (0.0, 4.2)]
        whole = outline.course(ELL, profile)
        parted = outline.course(ELL, profile, [(0, 2.0, 5.0)])
        self.assertEqual((loose(whole), loose(parted)), ([], []))
        self.assertAlmostEqual(volume(whole) - volume(parted), 3.0 * 0.1 * 0.2, places=5)


class DoorLeaf(unittest.TestCase):
    N = {"stile": 0.17, "top": 0.17, "foot": 0.33, "thick": 0.05, "bar": 1.0, "pull": [0.85, 1.13]}

    def test_a_leaf_is_closed_but_for_its_pane_and_stays_within_its_width(self):
        made = doorleaf.leaf(0.93, 10.0, 12.4, 0.05, self.N)
        for key in ("frame", "steel"):
            self.assertEqual(loose(made[key]), [])
            self.assertGreater(volume(made[key]), 0)
            for a, _, z in (p for ring in made[key] for p in ring):
                self.assertTrue(-1e-9 <= a <= 0.93 + 1e-9 and 10.0 <= z <= 12.4)
        ((a0, _, z0), _, (a1, _, z1), _) = made["glass"][0]
        self.assertAlmostEqual(a1 - a0, 0.93 - 2 * 0.17)
        self.assertAlmostEqual(z0, 10.33)
        self.assertAlmostEqual(z1, 12.23)

    def test_the_bow_stands_outside_and_the_bar_inside(self):
        d = [p[1] for ring in doorleaf.leaf(0.9, 0.0, 2.4, 0.05, self.N)["steel"] for p in ring]
        self.assertLess(min(d), -0.05)
        self.assertGreater(max(d), 0.1)

    def test_a_flat_bow_reaches_over_the_pane(self):
        bow = {"plate": [0.02, 0.11], "reach": 0.2, "out": 0.05, "rod": 0.0125, "bend": 0.03}
        steel = doorleaf.leaf(0.9, 0.0, 2.4, 0.05, dict(self.N, bow=bow))["steel"]
        self.assertEqual(loose(steel), [])
        pull = [r for r in islands(steel) if min(p[0] for ring in r for p in ring) > 0.69]
        self.assertEqual(len(pull), 2)  # the plate and the bow
        (a0, a1), _, (z0, z1) = bounds([ring for body in pull for ring in body])
        self.assertAlmostEqual(a0, 0.9 - 0.2, places=2)
        self.assertAlmostEqual(a1, 0.9 - 0.02, places=3)
        self.assertAlmostEqual(z1 - z0, self.N["pull"][1] - self.N["pull"][0], places=2)
        for body in pull:
            self.assertGreater(volume(body), 0)


class StandingSeams(unittest.TestCase):
    SLOPE = [(0.0, 0.0, 1.0), (8.0, 0.0, 1.0), (5.0, 3.0, 2.5), (3.0, 3.0, 2.5)]

    def test_the_way_up_a_slope(self):
        (x, y), slope = seams.fall(self.SLOPE)
        self.assertAlmostEqual(x, 0.0)
        self.assertAlmostEqual(y, 1.0)
        self.assertAlmostEqual(slope, 0.5)

    def test_the_seams_run_down_the_slope_and_stay_on_it(self):
        made = seams.ribs(self.SLOPE, 0.5, 0.04, 0.05, 0.1)
        self.assertEqual(loose(made), [])
        self.assertGreater(volume(made), 0)
        self.assertEqual(len(made), 5 * 14)  # the two shortest, in the corners, stay away
        for ring in made:
            for _, u, z in ring:
                self.assertTrue(-0.03 < u < 3.0)
                self.assertTrue(-0.02 < z - (1 + 0.5 * u) < 0.07)


class LappedCourses(unittest.TestCase):
    """Boards and shingles that lap over one another, on a wall and on a slope."""

    WALL = staticmethod(lapped.upright(Line((0, 0), 0)))
    GABLE = [(0.0, 0.0), (8.0, 0.0), (8.0, 3.0), (4.0, 5.0), (0.0, 3.0)]

    def test_a_gable_with_a_window_closes(self):
        made = lapped.lapped(self.WALL, self.GABLE, 0.25, 0.012, 0.08, [(3.0, 4.0, 1.1, 2.4)])
        faces = every(made)
        self.assertEqual(loose(faces), [])
        self.assertAlmostEqual(volume(faces), (24 + 8 - 1.3) * 0.086, delta=0.02)
        (_, _), (d0, d1), (z0, z1) = bounds(faces)
        self.assertAlmostEqual(d0, -0.012)  # the foot of a course stands out
        self.assertAlmostEqual(d1, 0.08)
        self.assertEqual((z0, z1), (0.0, 5.0))

    def test_a_slope_rises_from_its_eave(self):
        slope = lapped.Slope(Line((0, 0), 0), 10.0, 0.75)
        s, u, z = slope.at(2.0, 0.0, 5.0)
        self.assertAlmostEqual(s, 2.0)
        self.assertAlmostEqual(u, 4.0)
        self.assertAlmostEqual(z, 13.0)
        s, u, z = slope.at(2.0, 1.0, 0.0)  # into the roof is down and in
        self.assertAlmostEqual(u, 0.6)
        self.assertAlmostEqual(z, 9.2)

    def test_what_is_left_of_a_ring_over_a_line(self):
        left = lapped.kept([(0, 0), (4, 0), (4, 4), (0, 4)], lambda a, h: a + h - 4)
        self.assertEqual({tuple(p) for p in left}, {(4, 0), (4, 4), (0, 4)})


class FittedParts(unittest.TestCase):
    """Windows, doors and shutters that stand in the openings of a lapped wall."""

    AT = staticmethod(lapped.upright(Line((0, 0), 0)))
    G = {"casing": [0.09, 0.03], "sash": 0.03, "pane": 0.02, "bar": 0.05, "grille": 0.02}
    G |= {"back": 0.1}

    def closed(self, made):
        faces = every(made) if isinstance(made, dict) else made
        self.assertEqual(loose(faces), [])
        self.assertGreater(volume(faces), 0)
        return bounds(faces)

    def test_sashes_side_by_side_share_one_casing(self):
        made = fitted.sash_window(self.AT, [(0, 0.8), (0.9, 1.7)], (1.0, 2.2), self.G, (3, 2))
        (a0, a1), (d0, d1), (z0, z1) = self.closed(made)
        self.assertAlmostEqual(a1 - a0, 1.7 + 2 * 0.09)
        self.assertAlmostEqual(d1 - d0, 0.13)
        self.assertAlmostEqual(z1, 2.29)
        self.assertEqual(len({min(p[1] for p in f) for f in made["glass"]}), 1)

    def test_a_fixed_pane_a_door_and_a_shutter_close(self):
        self.closed(fitted.fixed_pane(self.AT, (0, 1.8), (1.0, 2.1), self.G, (4, 3)))
        door = fitted.panelled_door(self.AT, (0, 0.9), (0.0, 2.05), self.G, fitted.SIX_PANELS)
        self.closed(door)
        (a0, a1), (d0, d1), _ = self.closed(
            fitted.louvred_shutter(self.AT, (2.0, 2.35), (1.0, 2.2), 0.02)
        )
        self.assertAlmostEqual(a1 - a0, 0.35)
        self.assertAlmostEqual(d0, -0.06)

    def test_bars_and_plates_close(self):
        self.closed(beams.box(self.AT, (0, 2), (-0.1, 0.1), (0, 0.2)))
        self.closed(beams.slab(self.AT, [(0, 0), (2, 0), (1, 1)], -0.1, 0.1))


class Steelwork(unittest.TestCase):
    def test_a_guard_follows_the_edge_of_its_floor(self):
        rods = steelwork.guard([(0, 0, 5), (3, 0, 5), (3, 2, 5)], (0.5, 1.0), 1.5)
        self.assertEqual(max(z for _, _, a, b in rods for _, _, z in (a, b)), 6.0)
        posts = [r for r in rods if r[2][:2] == r[3][:2]]
        self.assertEqual(len(posts), 5)

    def test_a_ladder_has_a_rung_every_step(self):
        rods = steelwork.ladder((0, 0, 0), 3.0, 0.4, (1, 0), step=0.3, over=1.0)
        self.assertEqual(len(rods), 12)
        self.assertEqual(max(r[3][2] for r in rods), 4.0)

    def test_stairs_and_frames_close(self):
        flight = steelwork.stairs((0, 0, 0), (2, 0, 1), 1.0, 5)
        ring = steelwork.frame((0, 4), (0, 2), (0.8, 1.0), 0.1)
        for faces in (flight, ring):
            self.assertEqual(loose(faces), [])
            for piece in islands(faces):
                self.assertGreater(volume(piece, piece[0][0]), 0)
        self.assertEqual(len(islands(flight)), 6)  # two strings and four treads


class Typed(unittest.TestCase):
    def test_a_word_is_as_long_as_the_plan_says(self):
        faces = typed.word("Montclair State", (10, 5, 100), 180, 0.2, 1.6)
        s, u, z = ([p[i] for ring in faces for p in ring] for i in range(3))
        self.assertAlmostEqual(max(s), 10.8, places=6)
        self.assertAlmostEqual(min(s), 9.2, places=6)
        self.assertLess(max(u) - min(u), 1e-9)
        self.assertAlmostEqual(max(z), 100.2, delta=0.005)
        self.assertAlmostEqual(min(z), 100, delta=0.005)

    def test_every_letter_faces_the_reader(self):
        for c in "ABCDEFGHIJKLMNOPQRSTUWYabcdefghiklmnorstuvwxy23457&'./":
            for ring in typed.word(c, (0, 0, 0), 0, 1, 1):
                turn = sum(
                    a[0] * b[2] - a[2] * b[0]
                    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True)
                )
                with self.subTest(c):
                    self.assertGreater(turn, 1e-4)

    def test_small_letters_are_lower(self):
        for c in "acemnorsuvwx":
            top = max(p[2] for ring in typed.word(c, (0, 0, 0), 0, 1, 1) for p in ring)
            with self.subTest(c):
                self.assertAlmostEqual(top, typed.LOW, delta=0.03)


class Clip(unittest.TestCase):
    """facade/clip.py: a ring kept between straight limits."""

    SQUARE = [(0, 0), (1, 0), (1, 1), (0, 1)]

    def test_a_ring_outside_its_limits_leaves_nothing(self):
        for limits in ({"a": (2, 3)}, {"a": (-3, -2)}, {"z": (2, 3)}, {"a": (0, 1), "z": (-2, -1)}):
            with self.subTest(limits):
                self.assertEqual(clip.between(self.SQUARE, **limits), [])

    def test_a_ring_across_a_limit_keeps_the_part_inside(self):
        got = clip.between(self.SQUARE, a=(0.25, 0.5))
        self.assertEqual({p[0] for p in got}, {0.25, 0.5})
        self.assertEqual({p[1] for p in got}, {0, 1})


class Unseen(unittest.TestCase):
    """facade/unseen.py: what no photograph shows gets an object of its own."""

    LOW = [(0, 0, 0), (1, 0, 0), (1, 0, 1)]
    HIGH = [(0, 0, 2), (1, 0, 2), (1, 0, 3)]
    PARTS = [("", [("wall", [LOW, HIGH]), ("glass", [LOW])], [("steel", 0.1, LOW[0], LOW[2])])]

    def test_faces_and_rods_whole_in_the_zone_move(self):
        made = unseen.apart(self.PARTS, [{"name": "foot", "part": "", "z": [0, 1]}])
        self.assertEqual(made[0], ("", [("wall", [self.HIGH])], []))
        self.assertEqual(made[1][0], "_foot_UNVERIFIED")
        self.assertEqual(made[1][1], [("wall", [self.LOW]), ("glass", [self.LOW])])
        self.assertEqual(made[1][2], self.PARTS[0][2])

    def test_a_key_takes_one_material(self):
        made = unseen.apart(self.PARTS, [{"name": "pane", "part": "", "key": "glass"}])
        self.assertEqual(made[1:], [("_pane_UNVERIFIED", [("glass", [self.LOW])], [])])

    def test_an_empty_zone_is_refused(self):
        with self.assertRaisesRegex(ValueError, "foot"):
            unseen.apart(self.PARTS, [{"name": "foot", "part": "", "z": [5, 6]}])


if __name__ == "__main__":
    unittest.main()


class Surrounds(unittest.TestCase):
    """The stepped stones round an arch: they fill the wall's hole, joints and all."""

    def arch(self, joints):
        return {"at": 5.0, "spring": 3.0, "foot": 0.0, "outer": 2.0, "hole": 1.5, "joints": joints}

    def close(self, joints):
        a = self.arch({"wide": 0.02, "z": [1.0], "turn": [45, 90, 135], **joints})
        pieces = surround.steps(a, [(1.8, 0.0), (1.65, 0.1)], 0.1)
        ring = surround.hoop(a, 2.0)
        wall = [ring[0], (0, 0), (0, 6), (10, 6), (10, 0), *ring[1:]][::-1]
        pieces.append(patchwork.Piece(wall, 0.0, "wall"))
        made = patchwork.skin(Line((0, 0), 0), pieces, 0.5)
        self.assertEqual(loose(every(made)), [])
        self.assertTrue(made["joint"] and made["round stone"])
        return made

    def test_with_a_joint_where_the_round_begins_and_without(self):
        with_, without = self.close({}), self.close({"spring": False})
        self.assertEqual(len(with_["joint"]) - len(without["joint"]), 6)  # both sides, three hoops

    def test_the_hoops_step_back_from_the_wall(self):
        made = self.close({"spring": False})
        depths = {round(p[1], 3) for ring in made["stone"] for p in ring}
        self.assertEqual(depths & {-0.1, 0.0, 0.1}, {-0.1, 0.0, 0.1})


class Eaves(unittest.TestCase):
    """The boxed eave: every part closed, one below the other, all within the gutter's lip."""

    def test_one_board_and_two(self):
        for boards in ([(-0.2, 9.6, 9.85)], [(-0.2, 9.7, 9.85), (-0.45, 9.5, 9.69)]):
            n = {"gutter": [9.82, 9.97], "boards": boards, "wall": [-1.0, 9.4]}
            made = eaves.boxed(n, 9.8)
            self.assertEqual(len(made), 4 + 2 * len(boards) - 1)
            for _, _, ring in made:
                self.assertGreater(patchwork.area(ring), 0)
                self.assertEqual(loose(blocks.loop([(0, 0), (6, 0), (6, 5), (0, 5)], ring)), [])
                self.assertLessEqual(max(o for o, _ in ring), 0.02)
            self.assertAlmostEqual(min(z for _, _, r in made for _, z in r), 9.4)


class Blockwork(unittest.TestCase):
    n = {"course": 0.2, "long": 0.4, "joint": 0.01, "deep": 0.015, "z": 0.0, "a": 0.0}

    def test_the_blocks_lie_in_running_bond_round_an_opening(self):
        hole = (1.0, 2.0, 0.6, 1.4)
        made = islands(blockwork.bond(Line((0, 0), 0), (0, 4), (0, 2), self.n, [hole]))
        for block in made:
            self.assertEqual(loose(block), [])
            self.assertGreater(volume(block, block[0][0]), 0)
            (a0, a1), _, (z0, z1) = bounds(block)
            self.assertTrue(a1 < 1.0 or a0 > 2.0 or z1 < 0.6 or z0 > 1.4)
        first = {round(bounds(b)[0][1], 3) for b in made if bounds(b)[2][1] < 0.2}
        second = {round(bounds(b)[0][1], 3) for b in made if 0.2 < bounds(b)[2][1] < 0.4}
        self.assertIn(0.395, first)
        self.assertIn(0.595, second)

    def test_the_wall_behind_them_closes(self):
        line = Line((0, 0), 0)
        for patches in (
            [blockwork.bed((0, 4), (0, 2), self.n)],
            blockwork.joints((0, 4), (0, 2), self.n),
        ):
            made = relief.skin(line, (0, 4), (0, 2), patches, face="block")
            depths = {round(p[1], 3) for f in made["mortar"] for p in f}
            self.assertIn(0.015, depths)
        self.assertEqual(len(patches), 9)  # nine level joints between ten courses


class Sheeting(unittest.TestCase):
    def test_the_ribs_stand_out_and_follow_the_slope(self):
        made = sheeting.ribs(
            Line((0, 0), 0), (0, 3), lambda a: (0.0, 2 + a), 0.3, 0.05, 0.03, keep=lambda a: a > 1
        )
        found = islands(made)
        self.assertEqual(len(found), 7)
        for rib in found:
            self.assertEqual(loose(rib), [])
            self.assertGreater(volume(rib, rib[0][0]), 0)
            (a0, a1), u, z = bounds(rib)
            self.assertAlmostEqual(u[0], -0.03)
            self.assertAlmostEqual(z[1], 2 + a1)


class Drawn(unittest.TestCase):
    def test_a_shape_with_a_hole_stands_off_its_wall_where_it_was_read(self):
        ring = [(0, 0), (1, 0), (1, 1), (0, 1)]
        hole = [(0.4, 0.4), (0.6, 0.4), (0.6, 0.6), (0.4, 0.6)]
        made = drawn.drawn(Line((5, 0), 0), [[ring, hole]], (0.01, 0.03), (2.0, 3.0))
        self.assertEqual(loose(made), [])
        self.assertAlmostEqual(volume(made, (0, 0, 0)), 0.96 * 0.02)
        s, u, z = bounds(made)
        self.assertEqual([round(v, 3) for v in (*s, *u, *z)], [7, 8, -0.03, -0.01, 3, 4])


class Fanlights(unittest.TestCase):
    def test_bars_and_panes_fill_the_half_circle(self):
        n = {"frame": 0.1, "bar": 0.08, "inner": 1.2, "rays": [45, 90, 135], "deep": 0.05}
        panes = fanlight.lights((0, 0), 2.0, n)
        self.assertEqual(len(panes), 8)
        for ring in panes:
            self.assertGreater(patchwork.area(ring), 0)
            self.assertLessEqual(max(math.hypot(*p) for p in ring), 1.901)
            self.assertGreaterEqual(min(z for _, z in ring), 0.09)
        made = fanlight.pieces((0, 0), 2.0, n, 0.0, "bar", "glass")
        whole = sum(patchwork.area(p.ring) for p in made)
        self.assertAlmostEqual(whole, patchwork.area(fanlight.hole((0, 0), 2.0)), places=6)
        self.assertEqual(loose(every(patchwork.skin(Line((0, 0), 0), made, 0.3))), [])


class LaidTiles(unittest.TestCase):
    """facade/tiled.py: slopes of any outline, and roofs between an eave and a crest."""

    T = {
        "pitch": 0.24, "radius": 0.09, "low": 0.03, "out": 0.02, "reach": 0.4,
        "cap": {"length": 0.42, "radius": 0.12, "high": 0.11},
    }  # fmt: skip
    EAVE = [(0, 0, 1), (6, 0, 1), (6, 4, 1), (0, 4, 1), (0, 0, 1)]
    CREST = [(2, 2, 2), (4, 2, 2), (4, 2, 2), (2, 2, 2), (2, 2, 2)]

    def test_a_hipped_roof_is_the_same_from_its_points_and_from_its_slopes(self):
        tops = tiled.planes(self.EAVE, self.CREST)
        hips = list(zip(self.EAVE, self.CREST, strict=True))[:4]
        plain = tiled.roof(self.EAVE, self.CREST, self.T, range(4))
        self.assertEqual(tiled.laid(tops, hips, self.T), plain)

    def test_slopes_that_meet_in_a_valley_close(self):
        north = [(5, 3, 1), (1, 3, 1), (0, 2, 2), (5, 2, 2)]
        east = [(1, 3, 1), (1, 6, 1), (0, 6, 2), (0, 2, 2)]
        made = tiled.laid([north, east], [], self.T)
        self.assertEqual(loose([f for _, faces in made for f in faces]), [])

    def test_caps_far_up_have_fewer_parts(self):
        plain, far = (
            tiled.crown([(0, 0, 1), (4.2, 0, 1)], {**self.T, "cap": {**self.T["cap"], **more}})
            for more in ({}, {"parts": 4})
        )
        self.assertEqual([len(dict(made)["round tile"]) for made in (plain, far)], [60, 40])
        self.assertEqual(loose([f for _, faces in far for f in faces]), [])


class MetalRoof(unittest.TestCase):
    """The hipped sheet roof: planes that meet, seams, caps, rail and eave as closed bodies."""

    SEAMS = {"pitch": 0.45, "rib": 0.03, "high": 0.04}
    CAPS = {"ridge": (0.35, 0.1), "hip": (0.3, 0.1), "past": 0.2}

    def test_the_planes_rise_at_the_pitch_to_one_ridge(self):
        for rect, high in (((0, 20, 0, 30), 5.0), ((0, 12, 0, 8), 2.0), ((0, 8, 0, 8), 2.0)):
            planes = metalroof.hip(rect, 1.0, 0.5)
            self.assertAlmostEqual(max(p[2] for r in planes for p in r), 1.0 + high)
            for ring in planes:
                self.assertAlmostEqual(seams.fall(ring)[1], 0.5)
            made = metalroof.sheet(planes, self.SEAMS)
            self.assertEqual(loose(every(made)), [])
            self.assertGreater(volume(every(made)), 0)
            lines_ = metalroof.hips(planes)
            self.assertEqual(len(lines_), 4 if rect[1] == rect[3] else 5)
            for body in islands(metalroof.caps(planes, self.CAPS)):
                self.assertEqual(loose(body), [])
                self.assertGreater(volume(body), 0)

    def test_a_plane_is_cut_at_a_line_in_plan(self):
        ring = [(0, 0, 0), (4, 0, 0), (4, 4, 2), (0, 4, 2)]
        kept = metalroof.clipped(ring, 0, 1.0, 1)
        self.assertEqual(bounds([kept])[0], (1.0, 4))
        self.assertEqual(metalroof.clipped(ring, 1, 5.0, 1), [])
        self.assertEqual(metalroof.clipped([], 1, 5.0, 1), [])

    def test_caps_lie_only_on_the_lines_that_are_left(self):
        planes = metalroof.hip((0, 12, 0, 8), 2.0, 0.5)
        some = metalroof.hips(planes)[:2]
        self.assertEqual(len(islands(metalroof.caps(planes, self.CAPS, some))), 2)

    def test_the_rail_stands_on_the_sheet_behind_the_lip(self):
        n = {"back": 0.4, "bars": [0.08, 0.16], "bar": 0.03, "step": 0.9, "top": 0.18}
        made = metalroof.rail((0, 0, 1.0), (6, 0, 1.0), 0.5, n)
        self.assertEqual(loose(made), [])
        (s0, s1), (u0, u1), (_, z1) = bounds(made)
        self.assertTrue(0.3 < s0 < s1 < 5.7 and 0.38 < u0 < u1 < 0.45)
        self.assertAlmostEqual(z1, 1.0 + 0.2 + 0.18)
        for body in islands(made):
            self.assertGreater(volume(body), 0)

    def test_the_eave_closes_and_hangs_under_the_lip(self):
        n = {"gutter": (0.14, 0.13), "drop": 0.24, "inner": 1.2}
        for points, closed in (([(0, 0), (8, 0), (8, 6), (0, 6)], True), ([(0, 0), (8, 0)], False)):
            for faces in metalroof.eave(points, 2.0, n, closed).values():
                self.assertEqual(loose(faces), [])
                for body in islands(faces):
                    self.assertGreater(volume(body), 0)
                self.assertGreaterEqual(bounds(faces)[2][0], 2.0 - 0.24 - 0.031)

    def test_a_bracket_is_deep_at_the_eave_and_narrow_at_its_foot(self):
        made = metalroof.arm(Line((0, 0), 0), (3.0, 2.0), 0.3, 1.2, 0.86)
        self.assertEqual(loose(made), [])
        self.assertGreater(volume(made), 0)
        (s0, s1), (u0, _), (z0, z1) = bounds(made)
        self.assertEqual(
            tuple(round(v, 3) for v in (s0, s1, u0, z0, z1)), (2.85, 3.15, -0.86, 0.8, 2)
        )


class Capitals(unittest.TestCase):
    def test_w_k_and_f_are_closed_plates_as_high_as_the_word(self):
        made = capitals.word(Line((0, 0), 0), "FWK", (1.0, 2.0), (5.0, 5.3), (0.0, 0.02))
        self.assertEqual(loose(made), [])
        self.assertEqual(len(islands(made)), 3)
        for body in islands(made):
            self.assertGreater(volume(body), 0)
        (left, right), _, (low, high) = bounds(made)
        self.assertAlmostEqual(left, 1.0, delta=0.02)
        self.assertAlmostEqual(right, 2.0, delta=0.02)
        self.assertAlmostEqual(low, 5.0, delta=0.01)
        self.assertAlmostEqual(high, 5.3, delta=0.01)


class Panes(unittest.TestCase):
    """The window whose bars stand before one pane."""

    OPENING = {"a": (1.0, 4.0), "foot": 0.0, "head": [(1.0, 3.0), (4.0, 3.0)]}
    BARS = {"bar": 0.1, "d": (0.2, 0.3), "pane": (0.31, 0.32)}

    def test_the_mullions_can_be_stouter_than_the_other_bars(self):
        wall = Line((0, 0), 0)
        for own, wide, front in (({}, 0.1, 0.2), ({"post": (0.25, 0.12)}, 0.25, 0.12)):
            made = panes.window(wall, self.OPENING, {**self.BARS, **own}, (2.5,), (1.5,))
            self.assertEqual(loose(made["frame"]), [])
            faces = [bounds([f]) for f in made["frame"]]
            post = [b for b in faces if b[1] == (front, front) and abs(sum(b[0]) / 2 - 2.5) < 1e-6]
            self.assertAlmostEqual(post[0][0][1] - post[0][0][0], wide)
            rail = [b for b in faces if b[1] == (0.2, 0.2) and abs(sum(b[2]) / 2 - 1.5) < 1e-6]
            rail = min(rail, key=lambda b: b[2][1] - b[2][0])
            self.assertAlmostEqual(rail[0][1], 2.5 - wide / 2)
            self.assertAlmostEqual(rail[2][1] - rail[2][0], 0.1)


class Transoms(unittest.TestCase):
    """The metal window with a transom lite."""

    UNIT = {
        "back": 0.1,
        "bar": 0.055,
        "post": 0.12,
        "rail": 0.1,
        "transom": 0.5,
        "deep": 0.03,
        "sill": (0.08, 0.03, 0.02),
        "surround": (0.17, 0.02),
    }

    def test_every_light_has_its_sash_and_its_transom(self):
        wall = Line((0, 0), 0)
        for lights, wide in ((1, 1.13), (2, 2.05)):
            own = transoms.patches((2, 2 + wide), (1, 2.7), self.UNIT, lights, surround=True)
            made = relief.skin(wall, (0, 6), (0, 4), own)
            self.assertEqual(len([p for p in own if p.what == "glass"]), 2 * lights)
            panes = [p for ring in made["glass"] for p in ring]
            self.assertAlmostEqual(max(p[2] for p in panes), 2.7 - 0.055)
            self.assertAlmostEqual(min(p[1] for ring in made["trim"] for p in ring), -0.02)

    def test_blinds_hang_behind_the_lights_that_have_them(self):
        """`panes` names what shows in the transom and the sash; the places stay the same."""
        plain = transoms.patches((2, 4.05), (1, 2.7), self.UNIT, 2)
        drawn = [("blind", "glass"), ("glass", "screened")]
        own = transoms.patches((2, 4.05), (1, 2.7), self.UNIT, 2, panes=drawn)
        places = [[(p.a, p.z, p.d) for p in patches] for patches in (own, plain)]
        self.assertEqual(*places)
        shown = sorted(p.what for p in own if p.what not in ("bronze", "trim"))
        self.assertEqual(shown, ["blind", "glass", "glass", "screened"])

    def test_a_broader_sash_leaves_the_transom_alone(self):
        plain = transoms.patches((2, 3.13), (1, 2.7), self.UNIT, 1)
        broad = transoms.patches((2, 3.13), (1, 2.7), {**self.UNIT, "sash": 0.105}, 1)
        (low, high), (own, top) = ([p for p in v if p.what == "glass"] for v in (plain, broad))
        self.assertEqual(high.a, top.a)
        self.assertAlmostEqual(own.a[0] - low.a[0], 0.05)
        self.assertAlmostEqual(low.a[1] - own.a[1], 0.05)

    def test_the_corners_of_an_arched_head_close(self):
        made = transoms.arched(Line((0, 0), 0), (1, 2), 3.0, 0.15, 0.1)
        self.assertEqual(loose(made), [])
        for body in islands(made):
            self.assertGreater(volume(body), 0)
        self.assertAlmostEqual(bounds(made)[2][0], 2.85)
