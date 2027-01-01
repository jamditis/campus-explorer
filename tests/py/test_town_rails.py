"""The tracks of Bloomfield for the viewer's trains (tools/town/bloomfield/rails.py)."""

import importlib.util
import json
import math
import pathlib
import sys
import unittest

HAS_SHAPELY = importlib.util.find_spec("shapely") is not None
if HAS_SHAPELY:
    from shapely.geometry import LineString, Point
TOWN = pathlib.Path(__file__).resolve().parents[2] / "tools" / "town"


@unittest.skipUnless(HAS_SHAPELY, "needs shapely")
class TheTracks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
        import rails

        cls.plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        cls.curves = rails.curves(cls.plan["rails"])
        cls.routes = rails.routes(cls.curves, lambda _x, _y: 40.0, (0.0, 0.0))

    def test_each_way_passes_both_stations_in_its_order(self):
        out, back = (self.routes[k]["stops"] for k in ("outBloomfield", "inBloomfield"))
        self.assertLess(out["bloomfield"]["at"], out["glenridge"]["at"])
        self.assertLess(back["glenridge"]["at"], back["bloomfield"]["at"])
        self.assertAlmostEqual(out["glenridge"]["at"] - out["bloomfield"]["at"], 930, delta=25)

    def test_trains_keep_right(self):
        """Side by side, the way out lies east of the way in, as the line runs north."""
        out, back = (self.routes[k]["points"] for k in ("outBloomfield", "inBloomfield"))
        for i in range(3, len(out) - 3, 30):
            x, z = out[i], out[i + 2]
            near = min((abs(back[j + 2] - z), back[j]) for j in range(3, len(back) - 3, 3))
            self.assertGreater(x, near[1] + 1)

    def test_the_way_has_no_jump(self):
        for r in self.routes.values():
            p = r["points"]
            for i in range(6, len(p) - 6, 3):
                step = ((p[i] - p[i - 3]) ** 2 + (p[i + 2] - p[i - 1]) ** 2) ** 0.5
                self.assertLess(step, 10)
                self.assertGreater(step, 5)

    def test_no_corner_and_no_bend_under_300_m_radius(self):
        for line in self.curves:
            for a, b, c in zip(line, line[1:], line[2:], strict=False):
                turn = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
                turn = abs((turn + math.pi) % (2 * math.pi) - math.pi)
                self.assertLess(turn, math.dist(b, c) / 300, b)
        for r in self.routes.values():  # as the trains have it, a point each 8 m
            p = list(zip(r["points"][::3], r["points"][2::3], strict=True))
            for a, b, c in zip(p, p[1:], p[2:], strict=False):
                turn = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
                turn = abs((turn + math.pi) % (2 * math.pi) - math.pi)
                self.assertLess(math.degrees(turn), 1.6, b)

    def test_the_tracks_stay_apart_and_near_the_map(self):
        east, west = (LineString(c) for c in self.curves)
        for q in east.coords:
            self.assertTrue(3.7 < west.distance(Point(q)) < 5.3, q)
        import glenridge
        import rails

        f = glenridge.frame()
        for line, mapped in zip((east, west), rails.lines(self.plan["rails"]), strict=True):
            for q in mapped.segmentize(4).coords:
                s, v = f.back(*q)
                shifted = -150 < s < 150 and abs(v) < 60  # there the scan has them elsewhere
                self.assertLess(line.distance(Point(q)), 3.6 if shifted else 0.6, q)

    def test_the_tracks_run_along_the_platforms(self):
        import glenridge
        import rails
        import station
        from frame import Frame

        f, g = Frame(None, station.ORIGIN, station.TURN), glenridge.frame()
        for way, line in zip((1, -1), self.curves, strict=True):
            for q in line:
                s, v = f.back(*q)
                if -82 < s < 100:
                    gap = (station.edge(way, s) - v) * way
                    self.assertAlmostEqual(rails.GAP[way], gap, delta=0.1)
                s, v = g.back(*q)
                if -57 < s < 60 and abs(v) < 40:
                    self.assertAlmostEqual(2.0, (v - glenridge.middle(s)) * way, delta=0.25)

    def test_no_lawn_shows_between_glen_ridges_platforms(self):
        import glenridge

        f, ground = glenridge.frame(), glenridge.raised()
        for s in [*range(-50, -6), *range(22, 59)]:  # the bridge is between them
            for k in range(-35, 36, 5):
                at = Point(*f.xy(s, glenridge.middle(s) + k / 10))
                self.assertLess(ground.distance(at), 0.01, (s, k))


if __name__ == "__main__":
    unittest.main()
