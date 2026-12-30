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
    import grounds
    import mesh
    import own
    from shapely.geometry import Point, Polygon


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Grounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        d["box"] = [60, -300, 180, -120]
        cls.m, cls.p = mesh.Mesh(), build.Plan(d, own)
        build.ground(cls.m, cls.p, own.holes(), Polygon())

    def kind(self, x, y):
        for key, (pos, _, idx) in self.m.parts.items():
            for i in range(0, len(idx), 3):
                if Polygon([pos[k][:2] for k in idx[i : i + 3]]).contains(Point(x, y)):
                    return key[0]
        return None

    def test_brick_lies_flat_on_the_walk_before_talbott_hall(self):
        m = mesh.Mesh()
        grounds.build(m, self.p)
        ((pos, _, _),) = m.parts.values()
        up = [z - self.p.z(x, y) for x, y, z in pos]
        self.assertLess(max(up), 0.03)
        for x0, y0, x1, y1 in grounds.BRICKS:
            for x, y in ((x0, y0), (x1, y1)):
                self.assertTrue(any(abs(a - x) + abs(b - y) < 0.01 for a, b, _ in pos))

    def test_walks_are_paved_and_shadows_are_lawn(self):
        pave, lawn = build.GROUND["pave"], build.GROUND["lawn"]
        for x, y in ((123.41, -150.3), (139.31, -279.7), (131.51, -287.3), (124.2, -289.8)):
            self.assertEqual(self.kind(x, y), pave, f"{x}, {y}")
        for x, y in ((130.1, -200.3), (143.1, -288.1), (136.2, -278.3)):
            self.assertEqual(self.kind(x, y), lawn, f"{x}, {y}")

    def test_drives_and_verges_come_from_the_survey(self):
        """The drives between the halls on the scan (dark and even), the lawn under the tree south
        of Talbott Hall, and Beach Street's walk behind its strip of lawn."""
        drives, lawns = (
            ((81.3, -140.2), (149.3, -162.2), (150.2, -193.3)),
            ((121.4, -204.2), (133.0, -205.0), (162.5, -215.3)),
        )
        for x, y in drives + lawns:
            want = "asphalt" if (x, y) in drives else "grass"
            self.assertEqual(self.kind(x, y)[0], want, f"{x}, {y}")


if __name__ == "__main__":
    unittest.main()
