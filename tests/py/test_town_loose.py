"""Parts that hang in the air (tools/town/loose.py), and what a look can call a guess (looks.py)."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
if HAS_LIBS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
    import looks
    import loose
    import mesh

STONE = ("concrete", "stone", "#808080")


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Loose(unittest.TestCase):
    def found(self, *boxes):
        m = mesh.Mesh()
        for z0, z1 in boxes:
            m.box((5, 5), (1, 0), (0.3, 0.3), z0, z1, STONE, bottom=True)
        return loose.parts([(v[0], v[2]) for v in m.parts.values()], lambda x, y: 0.0)

    def test_a_board_without_a_post_is_loose(self):
        [(mid, size)] = self.found((4, 5))
        self.assertAlmostEqual(mid[2], 4.5, 0)
        self.assertLess(size[2], 1.4)

    def test_a_board_on_a_post_and_a_low_part_are_not(self):
        self.assertEqual(self.found((0, 4), (4, 5)), [])
        self.assertEqual(self.found((1, 2)), [])


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Guesses(unittest.TestCase):
    def table(self, told):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "looks.json").write_text(json.dumps({"1": {"unverified": told}}))
            return looks.table(d)

    def test_unverified_names_keys_of_a_look_only(self):
        for told in (True, ["door", "windows.left", "walls.back"]):
            self.assertEqual(self.table(told)["1"]["unverified"], told)
        for told in (["back"], ["the size of the porch"]):
            with self.assertRaises(ValueError):
                self.table(told)


if __name__ == "__main__":
    unittest.main()
