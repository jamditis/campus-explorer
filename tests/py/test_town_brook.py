"""A brook between walls (tools/town/brook.py): found in the scan, and closed when it is built."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

LIBS = all(importlib.util.find_spec(n) for n in ("numpy", "scipy", "shapely"))
sys.path.insert(0, str(Path(__file__).parents[2] / "tools" / "town"))
if LIBS:
    import brook
    import numpy as np
    from mesh import Mesh
    from shapely.geometry import LineString, Point, box


class Flat:
    def z(self, _x, _y):
        return 40.0


@unittest.skipUnless(LIBS, "needs numpy, scipy and shapely")
class Brook(unittest.TestCase):
    def scan(self):
        """A brook 6 m wide and 2 m under its banks, 1 m east of the map's line, under a street."""
        x, y = np.meshgrid(np.arange(-20, 20, 0.4), np.arange(0, 100, 0.4))
        x, y = x.ravel(), y.ravel()
        wet = (x > -2) & (x < 4)
        bridge = wet & (y > 45) & (y < 55)
        z = np.where(wet & ~bridge, 38.0 - (100 - y) * 0.005, 40.0)
        return np.c_[x, y, z, np.where(bridge, 17, 2)]

    def runs(self):
        line = LineString([(0, 100), (0, 0)])
        return brook.measure(self.scan(), line, box(-20, 46, 20, 54))

    def test_the_brook_is_found_and_stops_at_the_bridge(self):
        runs = self.runs()
        self.assertEqual(len(runs), 2)
        shape = brook.footprint(runs)
        self.assertAlmostEqual(shape.area / 84, 6, delta=1)
        self.assertTrue(shape.contains(Point(3, 80)) and shape.contains(Point(3, 20)))
        self.assertFalse(shape.contains(Point(3, 50)) or shape.contains(Point(-3, 80)))

    def test_the_command_reads_the_survey_as_fetch_writes_it(self):
        pts = np.c_[self.scan(), np.zeros((len(self.scan()), 4))] + (0, -7040, 0, 0, 0, 0, 0, 0)
        ways = {"1": ([(0.0, 100.0), (0.0, 0.0)], {"waterway": "stream", "name": "Brook"})}
        with tempfile.TemporaryDirectory() as folder, io.StringIO() as said:
            at = Path(folder)
            (at / "lid").mkdir()
            np.savez(at / "lid" / "lidar.npz", pts=pts)
            place = {"origin": [0, -7040], "box": [-50, 0, 50, 100]}
            (at / "place.json").write_text(json.dumps(place))
            street = [[[-20, 46], [20, 46], [20, 54], [-20, 54]]]
            (at / "plan.json").write_text(json.dumps({"road": [street]}))
            plan = types.SimpleNamespace(read_osm=lambda *_: (ways, {}, {}))
            with mock.patch.dict(sys.modules, plan=plan), contextlib.redirect_stdout(said):
                brook.main(at, at)
            name, runs = said.getvalue().split(" ", 1)
        self.assertEqual((name, len(json.loads(runs))), ("Brook", 2))

    def test_the_water_never_runs_uphill(self):
        level = [r[4] for run in self.runs() for r in run]
        self.assertEqual(level, sorted(level, reverse=True))

    def test_water_looks_up_and_walls_look_at_the_water(self):
        m = Mesh(500.0)
        brook.build(m, Flat(), self.runs())
        walls = 0
        for (mat, *_), (pos, nrm, _) in m.parts.items():
            for p, n in zip(pos, nrm, strict=True):
                if mat == brook.WATER:
                    self.assertGreater(n[2], 0.99)
                elif mat == brook.WALL and abs(n[0]) > 0.9 and -2.5 < p[0] < 4.5 and p[2] < 39:
                    walls += 1
                    self.assertGreater(n[0] * (1 - p[0]), 0)
                elif mat == brook.DARK:  # each mouth looks along its own open stretch
                    self.assertGreater(n[1] * (1 if 50 < p[1] < 70 or p[1] < 30 else -1), 0)
        self.assertEqual(walls, 8)

    def test_a_footbridge_reaches_from_wall_to_wall_and_has_two_rails(self):
        m, runs = Mesh(500.0), self.runs()
        water = brook.footprint(runs)
        x, y = water.geoms[0].centroid.coords[0]
        brook.footbridge(m, Flat(), runs, [x - 20, y, x + 20, y])
        line = LineString([(x - 20, y), (x + 20, y)]).intersection(water)
        for (mat, *_), (pos, _, _) in m.parts.items():
            if mat == brook.PLANKS:
                self.assertLess(min(p[0] for p in pos), line.bounds[0] - brook.COPING)
                self.assertGreater(max(p[0] for p in pos), line.bounds[2] + brook.COPING)
                self.assertAlmostEqual(max(p[2] for p in pos), 40 + brook.RIM + 0.04)
            else:
                self.assertEqual(mat, brook.RAIL)
                self.assertEqual({p[1] > y for p in pos}, {False, True})

    def test_a_pool_that_is_not_convex_is_filled_once(self):
        m = Mesh(500.0)
        brook.basin(m, Flat(), [(0, 0), (10, 0), (10, 4), (4, 4), (4, 10), (0, 10)])
        area = 0
        for (mat, *_), (pos, nrm, idx) in m.parts.items():
            if mat == brook.POOL:
                self.assertTrue(all(n[2] > 0.99 for n in nrm))
                for i in range(0, len(idx), 3):
                    a, b, c = (np.array(pos[k][:2]) for k in idx[i : i + 3])
                    area += np.linalg.det([b - a, c - a]) / 2
        self.assertAlmostEqual(area, 64, places=3)


if __name__ == "__main__":
    unittest.main()
