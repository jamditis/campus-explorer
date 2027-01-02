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
        plain = rf.ceiling(self.f, dict(ROOM, lights=[]))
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
        plate = next(p for p in self.parts(made, "ceiling_trim") if p[6][2][1:])
        for hole in self.parts(made, "vent_dark"):  # the opening shows round the plate under it
            self.assertGreater(hole[4] - plate[4], HEIGHTS)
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
        bodies = [p[6] for p in made if len(p) > 6 and len(p[6][0]) > 4]
        self.assertGreater(len(bodies), 6)
        for points, curved, flat in bodies:
            edges = Counter(
                (a, b)
                for face in curved + flat
                for a, b in zip(face, face[1:] + face[:1], strict=True)
            )
            self.assertTrue(all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()))
            self.assertGreater(rounded._volume(points, curved + flat), 0)

    def test_flat_parts_look_down(self):
        for p in rf.ceiling(self.f, ROOM):
            points, _, faces = p[6]
            if len(points) == 4:
                (ax, ay, _), (bx, by, _), (cx, cy, _) = (points[i] for i in faces[0][:3])
                self.assertLess((bx - ax) * (cy - by) - (by - ay) * (cx - bx), 0, p[0])

    def test_a_ceiling_without_places_gets_a_layout_in_which_nothing_meets(self):
        for w, deep in ((2.67, 1.55), (2.88, 4.02), (4.98, 4.7), (8.07, 14.52), (11.06, 14.62)):
            made, taken = rf.layout(w, deep), []
            n, m = rf.modules(w), rf.modules(deep)
            for name, places in made.items():
                for i, j in places:
                    taken += [(i, int(j))] + [(i, j + 1)] * (name == "troffers")
            self.assertEqual(len(taken), len(set(taken)), (w, deep, made))
            self.assertTrue(all(0 <= i < n and 0 <= j < m for i, j in taken), (w, deep, made))
            self.assertTrue(made["troffers"] and made["supply"])
            area = w * deep / len(made["troffers"])
            self.assertTrue(4 < area < 12, (w, deep, area))

    def test_tiles_in_a_bond_start_half_a_tile_later_in_each_second_row(self):
        made = self.parts(rf.ceiling(self.f, dict(ROOM, bond=True, lines=[2])), "ceiling_tees")
        joints = {}
        for p in made:
            (s0, s1), (d0, d1) = self.span(p, 0), self.span(p, 1)
            if s1 - s0 < 0.7 and d1 - d0 < 0.03 and s1 - s0 > 0.5:
                joints.setdefault(round((s0 + s1) / 2, 1), set()).add(round(sum((d0, d1)) / 2, 3))
        rows = [joints[s] for s in sorted(joints)]
        self.assertGreater(len(rows), 4)
        for a, b in zip(rows, rows[1:], strict=False):
            self.assertFalse(a & b)

    def test_nothing_crosses_a_line_of_light(self):
        made = rf.ceiling(self.f, dict(ROOM, bond=True, lines=[2, 6]))
        lights = self.parts(made, "light")
        self.assertEqual(len(lights), 2)
        for lens in lights:
            (s0, s1), (d0, d1) = self.span(lens, 0), self.span(lens, 1)
            self.assertGreater(d1 - d0, 4)
            for p in self.parts(made, "ceiling_tees"):
                (a0, a1), (b0, b1) = self.span(p, 0), self.span(p, 1)
                self.assertFalse(
                    a0 < s1 - 1e-6 and s0 < a1 - 1e-6 and b0 < d1 - 1e-6 and d0 < b1 - 1e-6
                )

    def test_a_wall_plate_has_its_standard_size_and_height(self):
        for make, e, middle in ((rf.switch, {}, 1.2), (rf.socket, {}, 0.46)):
            plate = make(self.f, e)[0]
            self.assertAlmostEqual((plate[4] + plate[5]) / 2, middle)
            self.assertAlmostEqual(plate[5] - plate[4], 0.114)
            s0, s1 = self.span(plate, 0)
            self.assertAlmostEqual(s1 - s0, 0.07)

    def test_floor_tiles_fill_their_rectangle_and_look_up(self):
        for ring in (
            [[1, 1], [2.8, 1], [2.8, 3.5], [1, 3.5]],
            [[1, 1], [1, 3.5], [2.8, 3.5], [2.8, 1]],
        ):
            made = rf.tiles(self.f, dict(ring=ring))
            long, deep = (1.8, 2.5) if ring[1][1] == 1 else (2.5, 1.8)
            joints = self.parts(made, "floor_joints")
            count = [-(-round(a / b, 6) // 1) - 1 for a, b in ((long, 0.45), (deep, 0.3))]
            self.assertEqual(len(joints), sum(count))
            for *_, z0, top, (up, _, [face]) in made:
                self.assertGreater(top, z0)
                (ax, ay, _), (bx, by, _), (cx, cy, _) = (up[i] for i in face[:3])
                self.assertGreater((bx - ax) * (cy - by) - (by - ay) * (cx - bx), 0)
                self.assertTrue(all(0.999 <= x <= 2.801 and 0.999 <= y <= 3.501 for x, y, _ in up))


if __name__ == "__main__":
    unittest.main()
