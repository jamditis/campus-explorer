"""No board without words over a shop (issue #782, class "blank faces")."""

import pathlib
import sys
import unittest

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
        facade.wall(m, (0, 0), (18, 0), 0, 12, MATS, {"shop": True}, side="street")
        self.assertTrue(words(m))

    def test_a_board_with_no_known_words_gets_a_word(self):
        for sign, there in (({}, True), ({"text": ""}, False)):
            m = Mesh()
            f = facade.Wall(m, (0, 0), (8, 0), MATS)
            fronts.band(f, sign, 0, 3, 4, 0.2, 2)
            self.assertEqual(bool(words(m)), there, sign)

    def test_ink_can_be_read_on_its_board(self):
        self.assertEqual(looks.ink("#f3f3f0"), "#26282b")
        self.assertEqual(looks.ink("#1f2022"), "#f2f0ea")

    def test_the_same_shop_keeps_its_word(self):
        self.assertEqual(letters.shop(10.2, 5.1), letters.shop(10.2, 5.1))
        self.assertGreater(len({letters.shop(9 * k, 3) for k in range(12)}), 6)


if __name__ == "__main__":
    unittest.main()
