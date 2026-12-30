"""St. John's Lutheran Church beside Bloomfield's campus (tools/town/bloomfield/stjohns.py)."""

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
    import numpy as np
    import own
    import stjohns as church
    from shapely.geometry import LineString, Point


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Church(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        cls.m, cls.p = mesh.Mesh(), build.Plan(d, own)
        church.build(cls.m, cls.p)
        cls.at = staticmethod(church.frame().at)

    def top(self, e, n, *only):
        """The highest face over a place in the church's own frame."""
        x, y = self.at(e, n)
        found = []
        for key, (pos, _, idx) in self.m.parts.items():
            if only and key[0] not in only:
                continue
            p = np.array(pos).reshape(-1, 3)[np.array(idx).reshape(-1, 3)]
            a, u, v = p[:, 0], p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
            det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
            flat = abs(det) > 1e-3
            a, u, v, det = a[flat], u[flat], v[flat], det[flat]
            dx, dy = x - a[:, 0], y - a[:, 1]
            s = (dx * v[:, 1] - dy * v[:, 0]) / det
            t = (u[:, 0] * dy - u[:, 1] * dx) / det
            here = (s >= 0) & (t >= 0) & (s + t <= 1)
            found += list((a[:, 2] + s * u[:, 2] + t * v[:, 2])[here])
        return max(found, default=None)

    def test_the_roofs_stand_as_high_as_in_the_scan(self):
        for e, n, z in ((9, 25, 50.7), (6, 25, 48.6), (12, 25, 48.6), (3, 28, 44.7),
                        (15, 28, 44.75), (6, 35, 44.5), (13, 35, 43.8), (5, 11.5, 48.0),
                        (12, 4, 48.5), (17, 15, 44.7), (26, 6, 45.2)):  # fmt: skip
            self.assertAlmostEqual(self.top(e, n), z, delta=0.4, msg=f"{e}, {n}")

    def test_the_steps_lead_from_the_walk_to_the_door(self):
        n = church.FRONT
        self.assertAlmostEqual(self.top(9, n + 1.5, church.TREAD), 39.9, delta=0.7)
        heights = [self.top(9, n + 0.3 + 0.28 * k, church.TREAD) for k in range(1, 7)]
        self.assertEqual(heights, sorted(heights, reverse=True))
        self.assertLess(max(a - b for a, b in zip(heights, heights[1:], strict=False)), 0.4)

    def test_the_ramp_is_no_steeper_than_one_in_eight(self):
        e = (church.SLOPE[0] + church.SLOPE[1]) / 2
        z = [self.top(e, n, church.RAMP) for n in range(20, 38)]
        self.assertLess(max(abs(a - b) for a, b in zip(z, z[1:], strict=False)), 0.125)

    def test_nothing_is_built_outside_the_hole_in_the_ground(self):
        hole = church.footprint()
        for a, b in (((1, 20), (1, 38)), ((9, 1), (9, 37)), ((3, 6), (28, 6))):
            self.assertTrue(hole.buffer(0.05).covers(LineString([self.at(*a), self.at(*b)])))
        self.assertFalse(hole.contains(Point(self.at(9, 42))))


if __name__ == "__main__":
    unittest.main()
