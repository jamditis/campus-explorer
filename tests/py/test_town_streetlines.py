"""The main streets' paint and widths (tools/town/bloomfield/streetlines.py) and the six corners'
walls."""

import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import mesh
    import sixcorners
    import streetlines
    from shapely.geometry import LineString, Point, Polygon, box

PLAN = json.loads((TOWN / "bloomfield/plan.json").read_text())


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Lines(unittest.TestCase):
    def test_a_place_left_of_the_way_north_lies_west_of_it(self):
        w = streetlines.Way("Broad Street")
        (x, _), (left, _) = w.at(200, 0), w.at(200, 5)
        self.assertLess(left, x - 4.5)

    def test_paint_is_apart_and_on_the_asphalt(self):
        w = streetlines.Way("Bloomfield Avenue")
        road = w.strip([(0, 0), (600, 0)], 18)
        old = w.strip([(300, 0), (400, 0)], 0.3)
        none = Polygon()
        d = {"road": road.difference(old), "white": old, "yellow": none, "pave": none}
        out = streetlines.redraw(d)
        for a, b in (("white", "yellow"), ("white", "road"), ("yellow", "road")):
            self.assertLess(out[a].intersection(out[b]).area, 0.01, (a, b))
        whole = out["white"] | out["yellow"] | out["road"] | out["pave"]
        self.assertLess(whole.symmetric_difference(road).area, 0.5)
        self.assertFalse(out["white"].contains(Point(w.at(350, 0))))  # the plan's line is gone
        self.assertTrue(out["white"].contains(Point(w.at(176.8, -4))))  # a stop line

    def test_a_ladder_has_rungs_and_two_sides(self):
        rows = {"clear": [(0, 90, 7)], "rungs": [((50, 6), (50, -6), 3)]}
        _, _, white, _, _ = streetlines.drawn("Broad Street", rows)
        w = streetlines.Way("Broad Street")
        across = LineString([w.at(50, 6), w.at(50, -6)])
        self.assertGreater(len(streetlines.areas(across.buffer(0.01).intersection(white))), 9)

    def test_streets_are_as_wide_as_seen(self):
        d = copy.deepcopy(PLAN)
        w = streetlines.Way("Broad Street")
        at = Point(w.at(560, 5))
        self.assertFalse(streetlines.whole(PLAN["road"]).contains(at))
        streetlines.mend(d)
        road = streetlines.whole(d["road"])
        self.assertTrue(road.contains(at))
        self.assertFalse(road.contains(Point(3, -165)))  # the island before the college
        self.assertTrue(streetlines.whole(d["lawn"]).contains(Point(3.5, -165)))
        self.assertEqual([t for t in d["trees"] if road.contains(Point(t[:2]))][:1], [])


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Corners(unittest.TestCase):
    def test_the_walls_look_outward(self):
        class Flat:
            def z(self, *_):
                return 40.0

        for wall in sixcorners.WALLS:
            m = mesh.Mesh()
            sixcorners.round_wall(m, Flat(), *wall)
            (cx, cy), r = wall[0], wall[1]
            out = 0
            for pos, nrm, _ in m.parts.values():
                for p, n in zip(pos, nrm, strict=True):
                    far = ((p[0] - cx) ** 2 + (p[1] - cy) ** 2) ** 0.5
                    if abs(far - r) < 0.02 and abs(n[2]) < 0.01:
                        out += (p[0] - cx) * n[0] + (p[1] - cy) * n[1] > -0.05 * r
                        self.assertGreater((p[0] - cx) * n[0] + (p[1] - cy) * n[1], -0.06 * r)
            self.assertGreater(out, 10)

    def test_brick_lies_on_the_walks(self):
        none = Polygon()
        d = {k: none for k in ("lawn", "yard", "lot", "white", "yellow")}
        d |= {"road": box(-60, -350, -20, -340), "pave": box(-60, -340, -20, -300)}
        out = sixcorners.redraw(d, box(-100, -400, 100, -200))
        self.assertGreater(out["brick"].area, 10)
        self.assertLess(out["brick"].difference(out["pave"]).area, 0.01)

    def test_masts_and_things_stand_on_the_walks_and_arms_end_over_the_road(self):
        d = {k: streetlines.whole(PLAN[k]) for k in ("road", "white", "yellow", "pave", "lawn",
                                                     "yard", "lot")}  # fmt: skip
        d = sixcorners.redraw(d, box(-300, -500, 200, 0))
        road = d["road"] | d["white"] | d["yellow"]
        houses = streetlines.whole([b["body"][0][0:1] for b in PLAN["buildings"]])
        c = sixcorners
        feet = c.feet() + c.BINS + [c.FLAG, c.POT, c.POT_WEST, c.POT_NORTH, c.POT_SHOP, c.CABINET]
        for q in feet + [k[0] for k in c.LAMPS]:
            with self.subTest(at=q):
                self.assertTrue(d["pave"].contains(Point(q)))
                self.assertGreater(road.distance(Point(q)), 0.4)
                self.assertGreater(houses.distance(Point(q)), 0.6)
        for k, (foot, end, *_) in enumerate(c.ARMS):
            self.assertTrue(road.contains(Point(end)), end)
            for other in c.feet()[k + 1 :]:  # no two masts at one corner
                self.assertGreater(Point(foot).distance(Point(other)), 3)

    def test_the_crossings_are_white_bars(self):
        d = {k: Polygon() for k in ("white", "yellow")}
        d["road"] = box(-70, -430, 40, -300)
        sixcorners.painted(d)
        for a, b, _ in sixcorners.CROSSINGS:
            line = LineString([a, b])
            self.assertGreater(len(streetlines.areas(line.buffer(0.05) & d["white"])), 6)
            self.assertAlmostEqual(line.intersection(d["white"]).length / line.length, 0.45,
                                   delta=0.12)  # fmt: skip


if __name__ == "__main__":
    unittest.main()
