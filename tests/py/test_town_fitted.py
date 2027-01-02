"""The furniture of Montclair's interiors in a town's rooms (tools/town/fitted.py)."""

import ast
import importlib.util
import math
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
ROOT = Path(__file__).resolve().parents[2]
TOWN = ROOT / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import fitted
    import mesh
    import outward
    import rooms


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Fitted(unittest.TestCase):
    def test_the_modules_of_the_town_stay_as_they_were(self):
        self.assertIs(sys.modules["rooms"], rooms)
        self.assertTrue(hasattr(rooms, "facts"))
        self.assertNotIn("bpy", sys.modules)
        self.assertNotIn(str(fitted.SCRIPTED), [str(Path(p)) for p in sys.path[:1]])

    def test_each_kind_of_a_finish_has_a_material(self):
        tree = ast.parse((fitted.SCRIPTED / "kit.py").read_text())
        kinds = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                     and getattr(n.targets[0], "id", "") == "KINDS")  # fmt: skip
        for kind in kinds:
            cat, name, colour = fitted.finish(kind, "#123456")
            self.assertEqual(colour, "#123456")
            self.assertTrue(name)
            if kind in ("wood", "metal", "glass", "plaster"):
                self.assertEqual(cat, kind)
        for kind in ("books", "carpet", "terrazzo"):  # viewer/surfaces.js NAMES
            self.assertIn(kind, fitted.finish(kind, "#123456")[1])
        self.assertIn("_interior_f6f7fb", fitted.finish("paint", fitted.LAMP)[1])

    def test_a_table_stands_where_the_frame_says(self):
        m = mesh.Mesh()
        fitted.parts(m, lambda e, n: (100 + n, 50 - e), 7.0,
                     [{"kind": "trestle_table", "at": [2.0, 3.0]}])  # fmt: skip
        points = [p for pos, _, _ in m.parts.values() for p in pos]
        middle = [(min(v) + max(v)) / 2 for v in zip(*points, strict=True)]
        self.assertLess(math.dist(middle[:2], (103, 48)), 0.05)
        self.assertAlmostEqual(min(p[2] for p in points), 7.0, places=3)
        self.assertEqual(outward.town(m), [])

    def test_a_wall_has_its_opening_and_its_colour(self):
        m = mesh.Mesh()
        fitted.floor(m, lambda e, n: (e, n), {
            "name": "x", "floor": 0.0, "ceiling": 3.0, "outline": [], "wall_paint": "#abcdef",
            "walls": [{"path": [[0, 0], [4, 0]], "openings": [{"at": [1, 0], "to": [2, 0]}]}],
        })  # fmt: skip
        self.assertEqual({k[0][2] for k in m.parts}, {"#abcdef"})
        low = [p for pos, _, _ in m.parts.values() for p in pos if p[2] < 1]
        self.assertFalse([p for p in low if 1.01 < p[0] < 1.99])


if __name__ == "__main__":
    unittest.main()
