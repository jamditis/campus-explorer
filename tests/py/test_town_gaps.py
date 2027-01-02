"""What stands on a cut in the ground closes it, seen from the walk (tools/town/gaps.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import gaps
    import mesh
    import shut
    from facade import Wall
    from shapely.geometry import Polygon, box

    CUT = box(10, 10, 20, 18)

LAWN = ("grass", "city_lawn", "#7fae5a")
STONE = ("stone", "trim_888888", "#888888")
MATS = {"wall": STONE, "trim": STONE}
RING = [(10, 10), (20, 10), (20, 18), (10, 18)]


def flat(m, x0, y0, x1, y1, z=0.0, mat=LAWN):
    m.poly([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], mat)


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Gaps(unittest.TestCase):
    def town(self, out=0.0, skip=()):
        """A lawn with a block on a cut; its walls stand `out` metres before the cut."""
        m = mesh.Mesh()
        for q in ((0, 0, 30, 10), (0, 18, 30, 30), (0, 10, 10, 18), (20, 10, 30, 18)):
            flat(m, *q)
        for k in range(4):
            if k not in skip:
                w = Wall(m, RING[k], RING[(k + 1) % 4], MATS)
                w.flat(0, w.len, -0.5, 5, "wall", out)
        flat(m, 10, 10, 20, 18, 5, STONE)
        return m

    def seen(self, m, solid=None):
        return gaps.town(m, CUT, lambda x, y: 0.0, solid or Polygon(), (0, 0, 30, 30))

    def test_four_walls_close_their_cut(self):
        self.assertEqual([], self.seen(self.town()))

    def test_walls_before_the_cut_that_do_not_meet_leave_a_slit_at_each_corner(self):
        rows = self.seen(self.town(out=0.05))
        self.assertEqual({(10, 10), (20, 10), (20, 18), (10, 18)}, {r[:2] for r in rows})
        self.assertTrue(all(r[3] - r[2] > 1 for r in rows))

    def test_a_recess_needs_a_floor(self):
        m = self.town(skip=(0,))
        for a, b in ((10, 14), (16, 20)):
            w = Wall(m, (a, 10), (b, 10), MATS)
            w.flat(0, w.len, -0.5, 5, "wall")
        back = Wall(m, (14, 11), (16, 11), MATS)
        back.flat(0, 2, -0.5, 5, "wall")
        sides = ((14, 10), (14, 11)), ((16, 11), (16, 10))
        for a, b in sides:
            Wall(m, a, b, MATS).flat(0, 1, -0.5, 5, "wall")
        ((x, y, low, high, _),) = self.seen(m)
        self.assertTrue(14 < x < 16 and y == 10 and low < 0.1 and high < 1)
        flat(m, 14, 10, 16, 11, 0.02, STONE)
        self.assertEqual([], self.seen(m))

    def test_the_closing_step_shuts_slits_with_wall_and_recesses_with_earth(self):
        for m, mats in ((self.town(out=0.05), {STONE}), (self.town(), {shut.EARTH})):
            if shut.EARTH in mats:  # a low wall whose foot is before its cut's edge
                m = self.town(skip=(0,))
                Wall(m, (10, 10.6), (20, 10.6), MATS).flat(0, 10, -0.5, 5, "wall")
            old = {k: len(v[2]) for k, v in m.parts.items()}
            rows = self.seen(m)
            self.assertTrue(rows)
            shut.town(m, rows, CUT, lambda x, y: 0.0, Polygon(), (0, 0, 30, 30))
            grown = {k[0] for k, v in m.parts.items() if len(v[2]) > old.get(k, 0)}
            self.assertLessEqual(mats, grown)
            self.assertEqual([], self.seen(m))

    def test_a_terrace_over_the_ground_needs_a_face(self):
        m = self.town(skip=(0, 1, 2, 3))
        flat(m, 10, 10, 20, 18, 0.6, STONE)
        ((*_, low, high, many),) = self.seen(m)
        self.assertTrue(low == 0 and 0.4 < high < 0.6 and many > 30)
        for k in range(4):
            Wall(m, RING[k], RING[(k + 1) % 4], MATS).flat(0, (10, 8)[k % 2], -0.5, 0.6, "wall")
        self.assertEqual([], self.seen(m))

    def test_an_eye_does_not_stand_in_a_neighbour_or_under_a_roof(self):
        m = self.town(skip=(0,))
        self.assertEqual(1, len(self.seen(m)))
        self.assertEqual([], self.seen(m, box(8, 5, 22, 9)))
        flat(m, 8, 5, 22, 9, 4, STONE)
        self.assertEqual([], self.seen(m))

    def test_a_known_place_is_not_new(self):
        rows = [(1.0, 2.0, 0.0, 1.0, 5), (9.0, 2.0, 0.0, 1.0, 5)]
        self.assertEqual(rows[1:], gaps.unknown(rows, [[1.5, 2.5, 0, 1]]))


if __name__ == "__main__":
    unittest.main()
