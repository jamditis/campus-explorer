"""What is fixed to a room's ceiling and walls (blender/scripted/room_fittings.py)."""

import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender" / "scripted"))

import fitout
import room_fittings as rf
import rounded

ROOM = dict(width=5.035, depth=5.75, height=3.0)
HEIGHTS = 2.0 / 2048  # two steps of the grid that the site rounds positions to (pos_grid.mjs)


class RoomFittings(unittest.TestCase):
    def setUp(self):
        self.f = fitout.Frame((0.0, 0.0), 90.0, 0.0)  # s is east, d is north

    def parts(self, made, name):
        return [p for p in made if p[0] == name]

    def span(self, part, axis):
        v = [p[axis] for p in part[3]]
        return min(v), max(v)

    def test_cut_tiles_at_the_walls_are_a_quarter_to_three_quarters_of_a_module(self):
        for size in (2.0, 3.3, 5.035, 5.75, 6.1, 9.9):
            rest = size - rf.modules(size) * rf.MODULE
            self.assertTrue(rf.MODULE / 2 <= rest < 1.5 * rf.MODULE, size)

    def test_tiles_are_two_by_four_feet(self):
        made = self.parts(rf.ceiling(self.f, ROOM), "ceiling_tees")
        long = [p for p in made if self.span(p, 1)[1] - self.span(p, 1)[0] > 5]
        mains = sorted(sum(self.span(p, 0)) / 2 for p in long)[1:-1]  # without the wall's angles
        self.assertEqual(len(mains), 8)
        for a, b in zip(mains, mains[1:], strict=False):
            self.assertAlmostEqual(b - a, 0.6096)
        wide = [p for p in made if self.span(p, 0)[1] - self.span(p, 0)[0] > 5]
        rows = sorted(sum(self.span(p, 1)) / 2 for p in wide)[1:-1]
        for a, b in zip(rows, rows[1:], strict=False):
            self.assertAlmostEqual(b - a, 1.2192)

    def test_a_light_fills_its_half_of_a_tile_and_a_tee_closes_the_other_half(self):
        plain = rf.ceiling(self.f, ROOM)
        lit = rf.ceiling(self.f, dict(ROOM, lights=[[1, 7], [4, 4]]))
        self.assertEqual(len(self.parts(lit, "light")), 2)
        more = len(self.parts(lit, "ceiling_tees")) - len(self.parts(plain, "ceiling_tees"))
        self.assertEqual(more, 2)
        tees = self.parts(lit, "ceiling_tees")
        for lens in self.parts(lit, "light"):
            (s0, s1), (d0, d1) = self.span(lens, 0), self.span(lens, 1)
            for p in tees:  # no tee runs over a lens
                (a0, a1), (b0, b1) = self.span(p, 0), self.span(p, 1)
                self.assertFalse(a0 < s1 and s0 < a1 and b0 < d1 and d0 < b1)

    def test_everything_hangs_under_the_ceiling_and_over_the_heads(self):
        e = dict(ROOM, lights=[[1, 7]], supply=[[3, 3]], returns=[[6, 2]], sprinklers=[[3, 0.5]])
        made = rf.ceiling(self.f, e)
        for part in made:
            self.assertLessEqual(part[5], 3.0 + 1e-9, part[0])
            self.assertGreater(part[4], 2.9, part[0])
        steps = [p for p in self.parts(made, "ceiling_trim") if len(p) > 6]
        dark = sorted((p[4] for p in self.parts(made, "vent_dark")), reverse=True)[1:]
        self.assertEqual(len(steps), 3)
        for step, gap in zip(steps, dark[1:], strict=False):  # the next gap shows under a step
            self.assertGreater(step[4] - gap, HEIGHTS)
        for name in ("light", "vent_dark", "sprinkler"):
            self.assertTrue(self.parts(made, name), name)

    def test_layers_that_lie_over_each_other_stay_apart_after_the_site_rounds_them(self):
        for made in (
            rf.switch(self.f, {}),
            rf.socket(self.f, {}),
        ):
            fronts = sorted({round(self.span(p, 1)[1], 5) for p in made})
            for a, b in zip(fronts, fronts[1:], strict=False):
                self.assertGreater(b - a, HEIGHTS)

    def test_bodies_are_closed_and_look_outside(self):
        e = dict(ROOM, supply=[[3, 3]], sprinklers=[[3, 0.5]])
        made = rf.ceiling(self.f, e) + rf.switch(self.f, {}) + rf.socket(self.f, {})
        bodies = [p[6] for p in made if len(p) > 6]
        self.assertGreater(len(bodies), 6)
        for points, curved, flat in bodies:
            edges = Counter(
                (a, b)
                for face in curved + flat
                for a, b in zip(face, face[1:] + face[:1], strict=True)
            )
            self.assertTrue(all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()))
            self.assertGreater(rounded._volume(points, curved + flat), 0)

    def test_a_wall_plate_has_its_standard_size_and_height(self):
        for make, e, middle in ((rf.switch, {}, 1.2), (rf.socket, {}, 0.46)):
            plate = make(self.f, e)[0]
            self.assertAlmostEqual((plate[4] + plate[5]) / 2, middle)
            self.assertAlmostEqual(plate[5] - plate[4], 0.114)
            s0, s1 = self.span(plate, 0)
            self.assertAlmostEqual(s1 - s0, 0.07)


if __name__ == "__main__":
    unittest.main()
