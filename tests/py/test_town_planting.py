"""What grows beside Bloomfield's halls, and words that stay on their wall."""

import sys
import types
import unittest
from pathlib import Path

TOWN = Path(__file__).resolve().parents[2] / "tools/town"
sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]

import garden  # noqa: E402


class Sheet:
    def __init__(self):
        self.mats = []

    def tris(self, pts, faces, mat, normals=None):
        self.mats.append(mat[1])

    def poly(self, ring, mat):
        self.mats.append(mat[1])


class Planting(unittest.TestCase):
    def test_a_painted_bush_or_cone_wears_leaves_of_its_colour(self):
        red = ("plaster", "trim_5a2f33", "#5a2f33")
        for draw in (garden.bush, garden.cypress):
            m = Sheet()
            draw(m, (0, 0), 0, 0.5, 1.0, red)
            self.assertEqual({"BF_shrub_mass_own_5a2f33"}, set(m.mats))
            m = Sheet()
            draw(m, (0, 0), 0, 0.5, 1.0, garden.BODY)
            self.assertEqual({garden.BODY[1]}, set(m.mats))

    def test_a_conifer_takes_the_place_of_the_tree_that_stood_there(self):
        p = types.SimpleNamespace(
            d={"kinds": ["RedMaple"], "trees": [[0.4, 0, 9, 3, 0], [8, 0, 9, 3, 0]]}
        )
        garden.conifer(p, (0, 0), 6.4, 1.75)
        self.assertEqual(["RedMaple", "BlueSpruce"], p.d["kinds"])
        self.assertEqual([[8, 0, 9, 3, 0], [0, 0, 6.4, 1.75, 1]], p.d["trees"])


if __name__ == "__main__":
    unittest.main()
