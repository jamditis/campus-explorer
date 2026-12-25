"""Upper Mountain Avenue at Yogi Berra Drive (blender/scripted/uppermountain): one road from south
through the junction to the bridge and to the north, its islands, what stands clear of it, and the
edge it shares with the railway's cut."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402


def read(name):
    return json.loads((SCRIPTED / name).read_text())


def off(line, x, y):
    """How far a point lies from a line of points."""
    best = math.inf
    for (ax, ay), (bx, by) in zip(line, line[1:], strict=False):
        dx, dy = bx - ax, by - ay
        t = min(1, max(0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
        best = min(best, math.hypot(ax + dx * t - x, ay + dy * t - y))
    return best


class Avenue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "uppermountain")
        cls.area = read("uppermountain/footprint.json")
        cls.plan = read("uppermountain/avenue.json")
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]
        cls.lines = {m["name"]: m for m in cls.plan["markings"]}

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"])["kind"]

    def rolls(self, path, kind):
        for a, b in zip(path, path[1:], strict=False):
            n = max(1, round(math.dist(a, b)))
            for t in range(n + 1):
                p = [a[k] + (b[k] - a[k]) * t / n for k in (0, 1)]
                self.assertEqual(self.on_top(*p), kind, p)

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["tvtower"])
        self.assertIn("trackbed", self.area["supersede"]["closes_gap_to"])

    def test_one_road_runs_through_the_junction(self):
        """The older ground ended the avenue at (-330, 440)."""
        south, north = (-353, 392), (-300, 535)
        self.rolls([south, (-333, 447), (-321, 480), (-311, 507), north], "asphalt")
        self.rolls(
            [south, (-340, 426), (-326, 443), (-314, 466), (-309, 480), (-268, 466)], "asphalt"
        )
        self.rolls([(-268, 468), (-303, 484), (-304, 495), (-302, 512), north], "asphalt")

    def test_the_islands_lie_where_the_aerials_have_them(self):
        for x, y in ((-316, 474), (-321, 460), (-326, 449), (-306, 504), (-309.5, 494)):
            self.assertEqual(self.on_top(x, y), "lawn", (x, y))

    def test_a_walk_leads_from_the_bridge_round_both_corners(self):
        self.rolls([(-269.5, 462.6), (-299, 475.4)], "concrete")
        self.rolls([(-265, 471.3), (-295.5, 484.9)], "concrete")
        self.rolls([(-299.6, 498), (-298.4, 511), (-298.8, 523)], "concrete")

    def test_the_lines_stay_on_the_road(self):
        for name, m in self.lines.items():
            for x, y in geom.expand(m["path"], False):
                if geom.inside(self.area["footprint"], x, y):
                    self.assertEqual(self.on_top(x, y), "asphalt", name)

    def test_nothing_stands_in_the_road_or_on_a_walk(self):
        road = next(ring for s, ring in self.rings if s.get("road"))
        walks = [(geom.expand(s["centre"], False), s["width"] / 2) for s in self.plan["strips"]]
        for p in self.plan["points"]:
            x, y = p["at"]
            self.assertFalse(geom.inside(road, x, y), p["name"])
            for line, half in walks:
                self.assertGreater(off(line, x, y), half, p["name"])

    def test_every_tree_stands_on_the_areas_ground(self):
        """A tree whose foot lies outside the outline is left out of the build without a word."""
        trees = [p for p in self.plan["points"] if p["kind"] == "tree"]
        self.assertGreater(len(trees), 30)
        for p in trees:
            self.assertTrue(geom.inside(self.area["footprint"], *p["at"]), p["name"])
        east = [p for p in trees if p["at"][0] > -298 and p["at"][1] > 474]
        self.assertGreater(len(east), 10)

    def test_the_garden_wall_holds_the_terrace(self):
        """1.8 m in the scan: the lawn above it and the lawn below it have heights of their own."""
        top, foot = (self.plan["fields"][k] for k in ("terrace", "below"))
        for x, y in ((-329.5, 487), (-327.5, 492)):
            up, down = (min(f, key=lambda p: math.dist(p[:2], (x, y)))[2] for f in (top, foot))
            self.assertTrue(1.2 < up - down < 2.2, (up, down))

    def test_the_garden_wall_hides_the_step_in_its_tight_corner(self):
        """The builder lays a wall's arc in pieces of up to 3 m, but keeps a corner of more than 12
        degrees. A tight arc left to it cut the corner, and the lawn climbed up the wall's face."""
        wall = next(f for f in self.plan["fences"] if f["name"].startswith("um garden wall"))
        self.assertFalse([p for p in wall["path"] if len(p) > 2 and p[2] < 10])
        at = [p[:2] for p in wall["path"]]
        ways = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(at, at[1:], strict=False)]
        for a, b in zip(ways, ways[1:], strict=False):
            self.assertGreater(math.degrees(b - a), 12.5)
        line, edges = geom.expand(wall["path"], False), {}
        for s, ring in self.rings:
            if s["name"] in ("um terrace in the north-west", "um ground below the terrace"):
                edges[s["name"]] = [p for p in ring if off(line, *p) < 0.3 and p[1] < 485]
        for near in edges.values():
            self.assertGreater(len(near), 4)
            for p in near:  # the lawns' edges end inside the wall
                self.assertLess(off(line, *p), wall["thickness"] / 2 - 0.005, p)

    def test_the_ground_that_the_site_build_raises_stays_the_villages(self):
        """tools/web-export/raise_ground.json lays the walk north of (-294.6, 536.75)."""
        self.assertLess(max(y for x, y in self.area["footprint"] if x > -300), 536.75)

    def test_the_edge_beside_the_railway_is_one_edge(self):
        """The older ground had a slit of up to 0.8 m along it. The railway's edge and this one lie
        0.1 m apart and at one height."""
        rail = read("trackbed/edge_heights.json")["samples"]
        here = read("uppermountain/edge_heights.json")["samples"]
        seen = 0
        for x, y, z in here:
            near = [s for s in rail if math.dist(s[:2], (x, y)) < 1.1]
            if min((math.dist(s[:2], (x, y)) for s in near), default=9) > 0.4 or not 250 < y < 455:
                continue
            seen += 1
            self.assertLessEqual(min(s[2] for s in near) - 0.05, z, (x, y))
            self.assertGreaterEqual(max(s[2] for s in near) + 0.05, z, (x, y))
        self.assertGreater(seen, 100)

    def test_the_houses_have_the_roofs_of_the_scan_and_no_name(self):
        houses = {b["name"]: b for b in read("uppermountain/houses.json")["buildings"]}
        for name, ridge in (("um house a", 130.98), ("um house b", 133.65), ("um house c", 132.83)):
            self.assertAlmostEqual(houses[name]["blocks"][0]["ridge"], ridge, places=2)
        for b in houses.values():
            self.assertTrue(b["unverified"])


if __name__ == "__main__":
    unittest.main()
