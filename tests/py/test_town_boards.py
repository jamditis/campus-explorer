"""A board over a shop has words that somebody read or the trade on the map, else a worn face."""

import pathlib
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "town"))

try:
    import facade
    import fronts
    import letters
    import looks
    from mesh import Mesh
except ImportError as e:
    raise unittest.SkipTest(f"needs {e.name}") from e

MATS = looks.mats("brick", "#8c4f3f", "#8f9292", "#8a2f2b")


def words(m):
    """The parts of a mesh in a colour that only `ink` gives."""
    return [k for k in m.parts if any("#26282b" in str(q) or "#f2f0ea" in str(q) for q in k)]


class Boards(unittest.TestCase):
    def test_a_row_of_shops_has_words_on_its_band(self):
        m = Mesh()
        with mock.patch.object(letters, "trades", [[4.5, 3, "SHOES"]]):
            facade.wall(m, (0, 0), (18, 0), 0, 12, MATS, {"shop": True}, side="street")
        self.assertTrue(words(m))

    def test_a_board_that_nobody_read_has_a_worn_face_and_no_marks_like_words(self):
        for sign, there in (({}, True), ({"text": ""}, False)):
            m = Mesh()
            f = facade.Wall(m, (0, 0), (8, 0), MATS)
            fronts.band(f, sign, 0, 3, 4, 0.2, 2)
            self.assertFalse(words(m))
            self.assertEqual(f.mats["worn"] in [k[0] for k in m.parts], there, sign)

    def test_ink_can_be_read_on_its_board(self):
        self.assertEqual(looks.ink("#f3f3f0"), "#26282b")
        self.assertEqual(looks.ink("#1f2022"), "#f2f0ea")

    def test_only_a_shop_right_behind_the_board_gives_it_a_word(self):
        wall = facade.Wall(Mesh(), (0, 0), (8, 0), MATS)  # one looks at it from the south
        for east, north, says in ((4.5, 3, "SHOES"), (4.5, -9, None), (12, 3, None), (4, 12, None)):
            with mock.patch.object(letters, "trades", [[east, north, "SHOES"]]):
                self.assertEqual(letters.trade(wall, 1, 7, 3), says, (east, north))

    def test_wear_stays_on_its_board_and_is_marked_as_a_guess(self):
        for wide, high in ((1.2, 0.5), (3.4, 0.38), (12.0, 0.4), (6.0, 2.0)):
            m = Mesh()
            letters.worn(facade.Wall(m, (0, 0), (wide, 0), MATS), 0, wide, 3, 3 + high, 0)
            at = [q for pos, *_ in m.parts.values() for q in pos]
            self.assertTrue(at and all(k[4] for k in m.parts))
            self.assertTrue(all(0 < q[0] < wide and 3 <= q[2] < 3 + high for q in at), (wide, high))

    def doors(self, wide, shop):
        """The width of each door that a front of `wide` metres gets."""
        f = facade.Wall(Mesh(), (0, 0), (wide, 0), MATS)
        with mock.patch.object(fronts, "entry", wraps=fronts.entry) as drawn:
            fronts.storefront(f, 0, wide, 0, 3.4, shop, 2)
        return [round(c.args[2] - c.args[1], 2) for c in drawn.call_args_list]

    def test_a_narrow_front_keeps_its_door(self):
        shop = {"doors": [], "stairs": [0.5], "closed": True}
        for wide, door in ((0.9, 0.86), (1.1, 1.0), (1.48, 1.0), (2.4, 1.0)):
            self.assertEqual(self.doors(wide, shop), [door], wide)

    def test_a_shop_can_have_double_doors(self):
        self.assertEqual(self.doors(5, {"doors": [0.5]}), [1.0])
        self.assertEqual(self.doors(5, {"doors": [0.5], "leaves": 2}), [1.7])

    def test_a_short_wall_far_behind_the_front_has_no_ornament(self):
        ring = [(0, 0), (10, 0), (10, 9), (8.5, 9), (8.5, 12), (0, 12), (0, 0)]
        for front, wide in (((0, -1), 10), ((0, 1), 8.5)):
            b = fronts.Block(Mesh(), ring, 0, 8, {}, MATS, front)
            walls = {w[4] - w[3]: b.aside(w) for w in b.walls if w[2] == "front"}
            self.assertFalse(walls[wide])
            self.assertEqual(walls.get(1.5), None if wide == 10 else False)
        ring[2], ring[3] = (10, 8), (8.5, 8)
        b = fronts.Block(Mesh(), ring, 0, 8, {}, MATS, (0, 1))
        self.assertTrue(next(b.aside(w) for w in b.walls if w[2] == "front" and w[4] - w[3] == 1.5))


if __name__ == "__main__":
    unittest.main()
