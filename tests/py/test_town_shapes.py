"""One net of faces from several outlines (tools/town/shapes.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = importlib.util.find_spec("shapely") is not None
if HAS_LIBS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
    import shapes
    from shapely.geometry import GeometryCollection, LineString, Polygon, box


@unittest.skipUnless(HAS_LIBS, "needs shapely")
class Faces(unittest.TestCase):
    def areas(self, lawn):
        out = {}
        for face, name in shapes.faces_of({"lawn": lawn}, (0, 0, 30, 30), 15):
            out[name] = out.get(name, 0) + face.area
        return out

    def test_every_outline_divides_the_net(self):
        self.assertEqual(self.areas(box(2, 2, 12, 12)), {"lawn": 100, None: 800})

    def test_a_shape_with_leftover_lines_keeps_its_border(self):
        mixed = GeometryCollection([box(2, 2, 12, 12), LineString([(20, 20), (25, 25)])])
        self.assertEqual(self.areas(mixed), {"lawn": 100, None: 800})


A, B = (-716.54, -162.8), (-705.0, -169.511)


@unittest.skipUnless(HAS_LIBS, "needs shapely")
class Edges(unittest.TestCase):
    def test_a_face_has_its_edges_with_the_inside_on_the_left(self):
        self.assertEqual(
            set(shapes.edges(Polygon([(0, 0), (0, 1), (1, 1), (1, 0)]))),
            {((0, 0), (1, 0)), ((1, 0), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, 0))},
        )

    def test_a_sliver_that_rounds_to_a_line_has_no_edges(self):
        """Such a sliver of roadway took the lawn's place beside the road, and the kerb was gone."""
        sliver = Polygon([(-705.0, -169.5106), (-705.0, -169.5112), A])
        self.assertEqual(list(shapes.edges(sliver)), [])

    def test_the_sliver_leaves_the_kerb_between_road_and_lawn(self):
        faces = [
            (Polygon([A, (-705.0, -169.5106), (-705.0, -160.0)]), True),
            (Polygon([A, (-705.0, -175.0), (-705.0, -169.5112)]), False),
            (Polygon([(-705.0, -169.5106), (-705.0, -169.5112), A]), True),
        ]
        side = {e: low for f, low in faces for e in shapes.edges(f)}
        self.assertIs(side[(A, B)], True)
        self.assertIs(side[(B, A)], False)

@unittest.skipUnless(HAS_LIBS, "needs shapely")
class Sheets(unittest.TestCase):
    """A drive laid 4 cm over the ground: no wide triangle of the ground comes up through it."""

    def test_the_ground_has_the_points_of_the_sheet(self):
        drive = Polygon([(2, 3), (17, 4), (18, 12), (3, 11)])
        net = shapes.faces_of({"drive": drive}, (0, 0, 30, 30), 15, shapes.fine(drive))
        ground = {(round(x, 2), round(y, 2)) for f, _ in net for x, y in f.exterior.coords}
        inside = {(round(x, 2), round(y, 2)) for t in shapes.sheet(drive) for x, y in t
                  if drive.buffer(-0.01).contains(shapes.shapely.Point(x, y))}  # fmt: skip
        self.assertGreater(len(inside), 12)
        self.assertLessEqual(inside, ground)

    def test_a_sheet_covers_its_shape_once(self):
        ring = box(0, 0, 9, 7).difference(box(3, 3, 5, 5))
        area = sum(Polygon(t).area for t in shapes.sheet(ring))
        self.assertAlmostEqual(area, ring.area, places=6)

    def test_nothing_to_lay_gives_no_lines(self):
        self.assertEqual(shapes.fine(Polygon()), [])


if __name__ == "__main__":
    unittest.main()
