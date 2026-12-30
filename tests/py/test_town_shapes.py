"""One net of faces from several outlines (tools/town/shapes.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = importlib.util.find_spec("shapely") is not None
if HAS_LIBS:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
    import shapes
    from shapely.geometry import GeometryCollection, LineString, box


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


if __name__ == "__main__":
    unittest.main()
