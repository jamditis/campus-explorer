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

    def test_drives_and_verges_come_from_the_survey(self):
        """The drives between the halls on the scan (dark and even), the lawn under the tree south
        of Talbott Hall, and Beach Street's walk behind its strip of lawn."""
        kinds = {build.GROUND[k]: k for k in ("pave", "lawn", "yard", "road")}
        for x, y, want in ((81.3, -140.2, "yard"), (149.3, -162.2, "yard"), (150.2, -193.3, "yard"),
                           (121.4, -204.2, "lawn"), (112.3, -210.1, "lawn")):  # fmt: skip
            self.assertEqual(kinds.get(self.kind(x, y)), want, f"{x}, {y}")


if __name__ == "__main__":
    unittest.main()
