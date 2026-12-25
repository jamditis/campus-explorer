"""The railway through Montclair Heights station (blender/scripted/railsouth): one bed with
trackbed's, under the rails the trains follow, and nothing in the trains' way."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402
from trackbed import bed  # noqa: E402

AREA = SCRIPTED / "railsouth"
RAILS = {"east": "outMain", "west": "inYard"}  # viewer/tracks.json: the route on each track


def read(area, name):
    return json.loads((SCRIPTED / area / f"{name}.json").read_text())


def part(area, file, name):
    return next(b for b in read(area, file)["buildings"] if b["name"] == name)


def route(name):
    """The rail tops of a route of the trains along this area, in model metres: [x, y, z]."""
    r = json.loads((ROOT / "viewer/tracks.json").read_text())["routes"][name]["points"]
    pts = [(r[i], -r[i + 2], r[i + 1]) for i in range(0, len(r), 3)]
    return [p for p in pts if p[0] < -380 and -430 < p[1] < 0]


def nearest(line, x, y):
    """(distance, height) of a line at the point nearest to (x, y)."""
    best = (math.inf, 0.0)
    for p, q in zip(line, line[1:], strict=False):
        ex, ey = q[0] - p[0], q[1] - p[1]
        n = ex * ex + ey * ey
        t = min(1.0, max(0.0, ((x - p[0]) * ex + (y - p[1]) * ey) / n)) if n else 0.0
        d = math.hypot(p[0] + t * ex - x, p[1] + t * ey - y)
        best = min(best, (d, p[2] + t * (q[2] - p[2])))
    return best


class Bed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lines = {k: route(v) for k, v in RAILS.items()}
        cls.north = part("railsouth", "bed", "rs ballast and ties north")
        cls.south = part("railsouth", "bed", "rs ballast and ties south")

    def test_it_follows_the_rails_the_trains_run_on(self):
        for plan in (self.north, self.south):
            for side, line in self.lines.items():
                for x, y, z in plan[side]:
                    if y < -404:
                        continue  # past the end of the trains' line
                    d, top = nearest(line, x, y)
                    self.assertLess(d, 0.25, (side, x, y))
                    self.assertAlmostEqual(z, top, delta=0.04, msg=(side, x, y))

    def test_it_is_one_bed_with_the_area_north_of_it(self):
        """The visible change at y -59 is gone: both beds have the same section there."""
        first = bed.rows(part("trackbed", "bed", "tb ballast and ties"))[0]
        last = bed.rows(self.north)[-1]
        for p, q in zip(first, last, strict=True):
            self.assertLess(math.dist(p, q), 0.011)

    def test_the_ties_lie_level_under_the_rails(self):
        for plan in (self.north, self.south):
            for _, corners in bed.ties(plan):
                x, y, z = (sum(p[k] for p in corners) / 4 for k in range(3))
                under = min(
                    (d, t - z) for d, t in (nearest(ln, x, y) for ln in self.lines.values())
                )
                self.assertLess(under[0], 0.3)
                self.assertTrue(0.02 < under[1] < 0.25, (x, y, under))

    def test_no_tie_lies_in_the_crossing(self):
        """Wheels, wheelchairs too, roll over asphalt and panels there."""
        level = [
            geom.expand(s["ring"], True)
            for s in layout.load(AREA)["surfaces"]
            if s["name"].startswith(("rs Normal Avenue", "rs paving", "rs crossing panel"))
        ]
        self.assertEqual(len(level), 6)
        for plan in (self.north, self.south):
            for _, corners in bed.ties(plan):
                for x, y, _ in corners:
                    self.assertFalse(any(geom.inside(r, x, y) for r in level), (x, y))

    def test_the_older_rails_and_wires_stay(self):
        rule = read("railsouth", "footprint")["supersede"]["volumes"][0]
        keep = [re.compile(k) for k in rule["keep"]]

        def stays(name):
            return any(k.search(name) for k in keep)

        for name in ("MH Rail rail_1", "MH Contact wire rail_1", "Rail 0", "Contact wire 0"):
            self.assertTrue(stays(name), name)
        for name in ("NJT_CometV_trailer", "Tree_Oak", "SW_Montclair_Heights_platform_east"):
            self.assertTrue(stays(name), name)
        for name in ("MH Ballast rail_1", "MH Rail ties rail_1 (0.61 m)", "Ballast 0"):
            self.assertFalse(stays(name), name)


class Line(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = part("railsouth", "line", "rs overhead line")
        cls.points = read("railsouth", "line")["points"]
        cls.lines = [route(v) for v in RAILS.values()]

    def off(self, x, y):
        return min(nearest(ln, x, y) for ln in self.lines)

    def test_no_post_stands_in_a_trains_way(self):
        for (x, y, _), _, _ in self.plan["posts"]:
            self.assertGreater(self.off(x, y)[0], 2.5, (x, y))

    def test_the_beams_and_arms_leave_room_for_the_wire(self):
        """The contact wire hangs 5.56 m over the rails (viewer/trains.js)."""
        for p, q, *_ in self.plan["beams"]:
            for x, y, z in (p, q):
                self.assertGreater(z - self.off(x, y)[1], 6.5)
        for p, q, _ in self.plan["rods"]:
            for x, y, z in (p, q):
                self.assertGreater(z - self.off(x, y)[1], 5.6)
        for line in self.plan["wires"]:
            for x, y, z in line:
                self.assertGreater(z - self.off(x, y)[1], 8)

    def test_five_portals_stand_where_the_scan_has_them(self):
        feet = [foot[:2] for foot, _, _ in self.plan["posts"]]
        self.assertEqual(len(feet), 10)
        for y in (-118, -180, -247, -316, -380):
            self.assertEqual(sum(abs(p[1] - y) < 3.5 for p in feet), 2, y)

    def test_the_feeders_go_on_from_the_portal_north_of_them(self):
        ends = [p for w in part("trackbed", "line", "tb overhead line")["wires"] for p in w]
        for line in self.plan["wires"]:
            self.assertLess(min(math.dist(line[0], p) for p in ends), 0.01)

    def test_what_grows_and_the_cabinets_keep_clear_of_the_trains(self):
        room = {"tree": 6.0, "clump": 3.5, "equipment_box": 3.0}
        for p in self.points:
            self.assertGreater(self.off(*p["at"])[0], room[p["kind"]], p["name"])


class Area(unittest.TestCase):
    def test_tiles_of_its_own_and_what_it_claims(self):
        area = read("railsouth", "footprint")
        self.assertTrue(area["own_tiles"] and area["own_tiles_why"])
        self.assertEqual(area["supersede"]["claim"], ["southwest"])
        self.assertEqual(area["supersede"]["closes_gap_to"], ["trackbed", "west"])

    def test_the_crossing_is_level_with_the_rails(self):
        """The paving lies a finger under the rails' tops between the walks and falls gently from
        there to the walks and the platforms' ends."""
        lines = [route(v) for v in RAILS.values()]
        for x, y, z in read("railsouth", "bed")["fields"]["crossing"]:
            off, top = min(nearest(ln, x, y) for ln in lines)
            past = max(0, off - 2.2)
            self.assertTrue(-0.02 * past <= top - z < 0.12 + 0.04 * past, (x, y, top - z))

    def test_no_step_from_the_west_platform_to_the_crossing(self):
        """The platform's end is 115.34 m high; the older asphalt before it lay 7 to 9 cm lower."""
        end = [
            q[2]
            for q in read("railsouth", "edge_heights")["samples"]
            if -450.3 < q[0] < -448 and -232.9 < q[1] < -232.6
        ]
        self.assertGreater(len(end), 3)
        self.assertGreater(min(end), 115.33)

    def test_wheels_roll_over_the_tracks_from_walk_to_walk(self):
        """The crossing ended at the kerbs before: the ways of the people on foot led over ballast
        and ties. The panels reach from the north walk to the platforms' ends."""
        rings = [(s, geom.expand(s["ring"], True)) for s in layout.load(AREA)["surfaces"]]
        for way in (
            [(-451.9, -216.8), (-447, -217.8), (-435.8, -220.8)],
            [(-449, -232), (-446, -233.5), (-441, -234.5), (-438.6, -234.2)],
            [(-438.6, -236.7), (-438.7, -233), (-440, -226)],
            [(-449.5, -232.2), (-451, -230), (-450.5, -229.2)],
        ):
            for p, q in zip(way, way[1:], strict=False):
                n = math.ceil(math.dist(p, q) / 0.5)
                for k in range(n + 1):
                    x, y = (p[i] + (q[i] - p[i]) * k / n for i in (0, 1))
                    top = max(
                        (s for s, r in rings if geom.inside(r, x, y)), key=lambda s: s["layer"]
                    )
                    self.assertIn(top["kind"], ("asphalt", "concrete"), (x, y))


if __name__ == "__main__":
    unittest.main()
