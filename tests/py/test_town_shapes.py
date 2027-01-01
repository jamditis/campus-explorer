"""The net of faces that the town's ground is drawn from (tools/town/shapes.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))

from shapely.geometry import Polygon  # noqa: E402
from shapes import edges  # noqa: E402

A, B = (-716.54, -162.8), (-705.0, -169.511)


class Edges(unittest.TestCase):
    def test_a_face_has_its_edges_with_the_inside_on_the_left(self):
        self.assertEqual(
            set(edges(Polygon([(0, 0), (0, 1), (1, 1), (1, 0)]))),
            {((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0))},
        )

    def test_a_sliver_that_rounds_to_a_line_has_no_edges(self):
        """Such a sliver of roadway took the lawn's place beside the road, and the kerb was gone."""
        sliver = Polygon([(-705.0, -169.5106), (-705.0, -169.5112), A])
        self.assertEqual(list(edges(sliver)), [])

    def test_the_sliver_leaves_the_kerb_between_road_and_lawn(self):
        faces = [
            (Polygon([A, (-705.0, -169.5106), (-705.0, -160.0)]), True),
            (Polygon([A, (-705.0, -175.0), (-705.0, -169.5112)]), False),
            (Polygon([(-705.0, -169.5106), (-705.0, -169.5112), A]), True),
        ]
        side = {e: low for f, low in faces for e in edges(f)}
        self.assertIs(side[(A, B)], True)
        self.assertIs(side[(B, A)], False)


if __name__ == "__main__":
    unittest.main()
