"""The frame of one building (tools/town/frame.py): a wall with an arch, bars, sheets."""

import importlib.util
import math
import unittest

from test_town_houses import mesh

HAS_SHAPELY = importlib.util.find_spec("shapely") is not None

MAT = ("concrete", "x", "#808080")


def frame():
    import importlib
    import sys

    from test_town_houses import ROOT

    old = {n: sys.modules.pop(n, None) for n in ("facade", "mesh", "shapes", "frame")}
    sys.path.insert(0, str(ROOT / "tools/town"))
    try:
        return importlib.import_module("frame")
    finally:
        sys.path.pop(0)
        for n, m in old.items():
            sys.modules.pop(n, None)
            if m:
                sys.modules[n] = m


Frame = frame().Frame if HAS_SHAPELY else None


def area(m, wanted):
    """The area of the faces whose normal is `wanted`."""
    out = 0.0
    for pos, nrm, idx in m.parts.values():
        for i in range(0, len(idx), 3):
            a, b, c = (pos[k] for k in idx[i : i + 3])
            if math.dist(nrm[idx[i]], wanted) < 1e-3:
                u, v = ([q[k] - a[k] for k in range(3)] for q in (b, c))
                n = [
                    u[1] * v[2] - u[2] * v[1],
                    u[2] * v[0] - u[0] * v[2],
                    u[0] * v[1] - u[1] * v[0],
                ]
                out += math.hypot(*n) / 2
    return out


@unittest.skipUnless(HAS_SHAPELY, "needs shapely")
class TheFrame(unittest.TestCase):
    def test_an_arch_leaves_its_opening_free_on_both_faces(self):
        m = mesh.Mesh()
        f = Frame(m, (0, 0), (1.0, 0.0))
        f.pierced((0, 0), (10, 0), 0.0, [(0, 6.0), (10, 6.0)], (5, 2, 2.0), 0.4, MAT)
        half = 2 * 2 * math.sin(math.pi / 16) * 16 / 2  # the half circle of sixteen sides
        for way in ((0, -1, 0), (0, 1, 0)):
            self.assertAlmostEqual(area(m, way), 60 - 8 - half, places=2)
        self.assertAlmostEqual(area(m, (1, 0, 0)), 0.8, places=3)  # the jambs look into the way
        self.assertAlmostEqual(area(m, (-1, 0, 0)), 0.8, places=3)

    def test_the_frame_leads_there_and_back(self):
        f = Frame(None, (-212.0, -425.0), (0.2726, -0.9621))
        s, v = f.back(*f.xy(12.5, -7.0))
        self.assertAlmostEqual(s, 12.5, places=2)
        self.assertAlmostEqual(v, -7.0, places=2)


if __name__ == "__main__":
    unittest.main()
