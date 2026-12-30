"""The churches and libraries round Bloomfield's green (tools/town/bloomfield): closed walls, and
the heights of their sources."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import byhand
    import churchgreen
    import cityhall
    import civic
    import garden
    import looks
    import mesh
    import monument
    import oldlibrary
    import openings
    import own
    import parkchurch
    import sacredheart
    import towngreen
    from shapely.geometry import LineString, Point, Polygon
    from shapely.strtree import STRtree
    from town_rays import seen_into, slits, top_at


def built(module):
    d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
    m = mesh.Mesh()
    module.build(m, build.Plan(d, own))
    return m


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Green(unittest.TestCase):
    def test_openings_are_as_wide_and_high_as_asked(self):
        for hole in (openings.arch(5, 0.8, 1, 4), openings.pointed(5, 0.8, 1, 2.5, 4),
                     openings.pointed(5, 0.8, 1, 3.6, 4), openings.pane(5, 0.8, 1, 4)):  # fmt: skip
            shape = Polygon(hole)
            self.assertTrue(shape.is_valid and shape.exterior.is_ccw)
            for a, b in zip(shape.bounds, (4.2, 1, 5.8, 4), strict=True):
                self.assertAlmostEqual(a, b, places=6)

    def test_the_church_on_the_green_is_as_high_as_its_drawings(self):
        m, c = built(churchgreen), churchgreen
        self.assertEqual(seen_into(m, (44.5, 48.0, 52.5, 57.0, 62.0, 69.0)), [])
        ridge = c.FLOOR + 49.0 * c.FT  # sheet 5: 29'-8" to the eaves, 19'-4" to the ridge
        self.assertAlmostEqual(top_at(m, *c.at(0.02, 15)), ridge, delta=0.4)
        self.assertAlmostEqual(top_at(m, *c.at(0.2, c.MIDDLE + 0.1)), c.z(121), delta=0.6)

    def test_the_library_of_1927_is_closed_and_as_high_as_the_scan(self):
        with mock.patch.object(garden, "conifer"):  # the boughs of its firs are open
            m, c = built(oldlibrary), oldlibrary
        self.assertEqual(seen_into(m, (42.0, 43.5, 45.0, 46.5, 48.0, 50.0, 51.5)), [])
        self.assertAlmostEqual(top_at(m, *c.at(c.RIDGE + 0.02, 5)), 52.62, delta=0.2)
        self.assertAlmostEqual(top_at(m, *c.at(c.EAST - 0.1, 3)), c.EAVE, delta=0.2)
        porch = c.at(c.EAST + c.PORCH, c.MID)
        self.assertTrue(
            c.footprint().covers(
                Polygon(
                    [(porch[0] + a, porch[1] + b) for a, b in ((-0.5, 0), (-0.4, 0), (-0.4, 0.1))]
                )
            )
        )

    def test_the_walks_of_the_green_are_smooth_and_no_tree_stands_on_them(self):
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        p = build.Plan(d, own)
        keys = ("white", "yellow", "road", "lawn", "pave", "stall", "lot", "yard")
        ground = towngreen.redraw(p, {k: p.shape(k) for k in keys})
        walks = towngreen.walks()
        self.assertTrue(walks.is_valid)
        on = [t[:2] for t in p.d["trees"] if walks.contains(Point(t[0], t[1]))]
        self.assertEqual(on, [])
        for x, y in ((41.0, 100.0), (48.0, 24.9), (27.2, -74.0), (85.0, 247.0)):
            self.assertTrue(ground["pave"].contains(Point(x, y)))
        self.assertTrue(ground["yard"].contains(Point(66.8, 270)))  # the church's drive
        self.assertTrue(ground["lawn"].contains(Point(*monument.AT)))
        self.assertLess(ground["lawn"].intersection(ground["pave"]).area, 60)

    def test_the_masts_at_the_monument_stand_on_grass_or_walk(self):
        p = build.Plan(json.loads((TOWN / "bloomfield" / "plan.json").read_text()), own)
        keys = ("white", "yellow", "road", "lawn", "pave", "stall", "lot", "yard")
        d = own.redraw(p, {k: p.shape(k) for k in keys})
        street, dry = d["road"] | d["white"] | d["yellow"], d["lawn"] | d["pave"]
        for q in [*monument.feet(), monument.BOARD, monument.NOTICE,
                  *(q for _, q, _ in monument.LIGHTS)]:  # fmt: skip
            self.assertTrue(dry.contains(Point(q).buffer(0.3)), q)
            self.assertGreater(street.distance(Point(q)), 0.5, q)

    def closed(self, m, heights):
        """No opening in the walls, by some 5,000 rays."""
        self.assertEqual(slits(m, heights), 0)

    def test_park_church_is_closed_and_as_high_as_the_scan(self):
        with mock.patch.object(parkchurch, "board"):  # its shrubs move the grid of rays
            m, c = built(parkchurch), parkchurch
        heights = (0.4, 2.3, 4.1, 5.6, 7.6, 11.3, 13.2)
        self.closed(m, [c.z(h) for h in heights])
        self.assertAlmostEqual(top_at(m, *c.at(45, c.mid(45))), c.z(15.75), delta=0.2)
        self.assertAlmostEqual(top_at(m, *c.at(10.0, 3.0)), c.z(8.0), delta=0.4)

    def test_sacred_heart_is_closed_and_as_high_as_the_scan(self):
        m, c = built(sacredheart), sacredheart
        heights = (0.4, 2.3, 4.1, 6.0, 9.7, 13.4, 25.5, 33.0)
        self.closed(m, [c.z(h) for h in heights])
        self.assertAlmostEqual(top_at(m, *c.at(c.TALL[0], c.TALL[1])), c.z(46.9), delta=0.4)
        self.assertAlmostEqual(top_at(m, *c.at(45, c.MID)), c.z(17.9), delta=0.3)

    def test_the_buildings_of_municipal_plaza_are_closed_and_as_high_as_the_scan(self):
        for part, site, heights, tops in (
            (cityhall.hall, cityhall.site_of, (2.4, 7.2, 15.5, 22.0), [(16.0, 9.0, 13.4)]),
            (civic.post, civic.post_site, (2.0, 5.3, 7.3), [(5.0, 14.0, 7.95)]),
            (civic.fire, civic.fire_site, (1.6, 7.4, 9.7), ((16.0, 4.0, 9.25), (26.5, 10.6, 18.7))),
        ):  # fmt: skip
            m = mesh.Mesh()
            at = site(m)
            level = SimpleNamespace(z=lambda x, y, low=at.low: low)
            # a cloth is open on purpose, and a spruce goes into the list of the trees
            with mock.patch.object(civic, "flag"), mock.patch.object(garden, "conifer"):
                part(m, *([level] if part is not civic.fire else []))
            self.closed(m, [at.z(h) for h in heights])
            for s, d, h in tops:
                self.assertAlmostEqual(top_at(m, *at.at(s, d)), at.z(h), delta=0.3)

    def test_no_tree_stands_in_a_porch(self):
        """The trees of the scan and the porches of every house in all squares."""
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        table = looks.table(TOWN / "bloomfield")
        years = json.loads((TOWN / "bloomfield" / "years.json").read_text())
        d["buildings"] = [looks.shaped(b, table.get(b["id"]), years.get(b["id"]))
                          for b in d["buildings"] if b.get("parts")]  # fmt: skip
        p = build.Plan(d, own)
        p.taken = own.OWN | set(byhand.owned(byhand.modules(TOWN / "bloomfield")))
        with mock.patch.object(own, "detail", lambda shape: 0):  # the least that a house can have
            m = mesh.Mesh()
            build.buildings(m, p, table, p.shape("road"), LineString(own.ROUTE))
            build.enter(p, m.houses)
        old = len(d["trees"])
        build.off_the_porches(p)
        self.assertGreater(len(p.fronts), 200)
        self.assertGreater(old, len(p.d["trees"]))
        porches = STRtree([Polygon(q).buffer(0) for q in p.fronts])
        for t in p.d["trees"]:
            q = Point(t[0], t[1])
            self.assertFalse([i for i in porches.query(q) if porches.geometries[i].contains(q)], t)


if __name__ == "__main__":
    unittest.main()
