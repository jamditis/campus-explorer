"""The ground round Bloomfield's campus halls (tools/town/bloomfield/grounds.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import mesh
    import own
    from shapely.geometry import Point, Polygon


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Grounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        d["box"] = [80, -300, 180, -120]
        cls.m, cls.p = mesh.Mesh(), build.Plan(d, own)
        build.ground(cls.m, cls.p, own.holes(), Polygon())

    def kind(self, x, y):
        for key, (pos, _, idx) in self.m.parts.items():
            for i in range(0, len(idx), 3):
                if Polygon([pos[k][:2] for k in idx[i : i + 3]]).contains(Point(x, y)):
                    return key[0]
        return None

    def test_walks_are_paved_and_shadows_are_lawn(self):
        pave, lawn = build.GROUND["pave"], build.GROUND["lawn"]
        for x, y in ((123.41, -150.3), (139.31, -279.7), (131.51, -287.3), (124.2, -289.8)):
            self.assertEqual(self.kind(x, y), pave, f"{x}, {y}")
        for x, y in ((130.1, -200.3), (143.1, -288.1), (136.2, -278.3)):
            self.assertEqual(self.kind(x, y), lawn, f"{x}, {y}")


if __name__ == "__main__":
    unittest.main()
