"""The houses on both sides of Valley Road (blender/scripted/valleyhouses and valleybank): roofs and
street widths as the laser scan of 2023 has them, one ground without the old ledge at y -250, ways
a wheelchair can take, and what the houses may cost and say."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path[:0] = [str(SCRIPTED), str(Path(__file__).resolve().parent)]

import geom  # noqa: E402
import network  # noqa: E402
import plainhouse  # noqa: E402
from solids import faces_of, height  # noqa: E402

# Heights of the main roofs in the airborne scan of 2023: (s, u, z) in the house's own frame, each
# from a plane through the points within 0.9 m.
ROOFS = {
    "vh house b": [(2.5, 8.9, 115.58), (4.9, 3.6, 115.71), (4.9, 8.3, 115.88), (7.4, 8.9, 115.59)],
    "vh house g": [
        (2.5, 4.1, 106.01),
        (2.5, 12.2, 106.02),
        (3.4, 8.2, 106.42),
        (7.4, 12.2, 105.95),
    ],
    "vh house j": [(1.7, 2.0, 115.11), (3.5, 2.4, 115.35), (3.5, 5.5, 115.44), (5.2, 5.9, 115.17)],
    "vh house l": [(4.4, 2.7, 111.12), (8.8, 3.2, 110.96), (8.8, 7.5, 111.0), (13.2, 8.0, 110.76)],
    "vh house o": [(5.5, 2.7, 107.27), (7.2, 4.5, 108.36), (8.2, 2.3, 107.01), (8.2, 6.8, 107.53)],
    "vh house p": [(2.3, 3.0, 120.75), (2.3, 9.1, 120.86), (6.9, 3.0, 119.87), (6.9, 9.1, 120.04)],
    "vh house q": [(2.5, 2.4, 109.38), (2.5, 7.3, 109.22), (4.9, 2.9, 109.66), (4.9, 6.8, 109.51)],
    "vh house r": [(2.9, 2.8, 119.53), (2.9, 8.2, 119.67), (5.8, 3.3, 120.85), (5.8, 7.7, 120.92)],
    "vh house u": [(2.5, 2.6, 109.61), (2.5, 7.7, 109.42), (5.0, 3.1, 109.86), (5.0, 7.2, 109.72)],
    "vh garage ab": [
        (2.7, 7.5, 107.74),
        (5.5, 3.0, 108.09),
        (5.5, 7.0, 107.96),
        (8.2, 2.5, 108.55),
    ],
    "vh shed ag": [(1.4, 5.9, 105.63), (2.0, 4.0, 105.86), (3.7, 4.0, 105.81), (4.3, 5.9, 105.61)],
    "vb house a": [(3.7, 3.1, 123.3), (3.7, 7.9, 123.22), (9.9, 3.1, 123.32), (9.9, 7.9, 123.23)],
    "vb house b": [(3.2, 2.5, 123.73), (3.2, 7.4, 125.51), (9.5, 2.5, 123.74), (9.5, 7.4, 125.41)],
    "vb house c": [(2.5, 2.2, 124.04), (2.5, 6.5, 124.13), (5.0, 6.1, 125.08), (7.5, 6.5, 124.18)],
}


def load(area, name):
    return json.loads((SCRIPTED / area / f"{name}.json").read_text(encoding="utf-8"))


def ribbon(strip):
    return geom.ribbon(geom.expand(strip["centre"], False), strip["width"])


class ValleyRoad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.streets, cls.yards = load("valleyhouses", "streets"), load("valleyhouses", "yards")
        cls.bank = load("valleybank", "yards")
        cls.roads = load("streets", "network")
        cls.houses = {
            h["name"]: h
            for a in ("valleyhouses", "valleybank")
            for h in load(a, "houses")["buildings"]
        }

    def test_the_roofs_lie_where_the_scan_has_them(self):
        for name, spots in ROOFS.items():
            house = self.houses[name]
            faces = [f for made in plainhouse.parts(house) for f in faces_of(made[1])]
            for s, u, z in spots:
                with self.subTest((name, s, u)):
                    self.assertAlmostEqual(height(faces, s, u), z, delta=0.1)

    def test_the_houses_stay_light(self):
        count = [plainhouse.triangles(h) for h in self.houses.values()]
        self.assertEqual(len(count), 42)
        self.assertLess(max(count), 1100)  # the corner house at Woodlawn Avenue
        self.assertLess(sum(count) / len(count), 385)  # 8 of them for each block's masonry foot

    def doors(self):
        """(house, door, wall, sill, ground, foot of its steps in the model) of each front door."""
        for h in self.houses.values():
            blocks = plainhouse.blocks_of(h)
            (x, y), (dx, dy) = h["frame"]["origin"], h["frame"]["toward"]
            for d in h.get("doors", ()):
                if d.get("kind") == "garage" or d.get("steps") == 0:
                    continue
                wall = plainhouse.Wall(blocks[d.get("block", 0)], d["face"])
                sill, ground = d.get("z", h["floor"]), d.get("ground", h["foot"])
                steps = max(1, round((sill - 0.04 - ground) / plainhouse.RISE))
                out = d.get("porch", 0) or plainhouse.LANDING
                s, u = wall.spot(d["at"], out + (steps - 1) * plainhouse.TREAD)
                yield h, d, wall, sill, ground, (x + s * dx - u * dy, y + s * dy + u * dx)

    def test_no_door_lies_under_the_ground_before_it(self):
        """Six houses stand on ground that falls away from the street: their floors, taken from the
        ground all round, lay up to 1.5 m under the lawn at the front door."""
        for h, d, _, sill, ground, _ in self.doors():
            with self.subTest((h["name"], d["face"])):
                self.assertGreater(sill - ground, 0.1)
                self.assertLess(sill - ground, 2.1)

    def test_no_post_stands_before_a_door(self):
        for h, d, wall, *_ in self.doors():
            along = 0 if d["face"] in ("front", "back") else 1
            for b in h["blocks"]:
                for p in b.get("posts", ()):
                    if 0 < (p[1 - along] - wall.off) * wall.out < 6:
                        with self.subTest((h["name"], p)):
                            self.assertGreater(abs(p[along] - d["at"]), 0.8)

    def test_a_way_leads_to_each_door_east_of_the_road(self):
        """The garden walks of the ortho ended 1.5 to 4 m before the steps."""
        paved = [
            geom.expand(s["ring"], True)
            for plan in (self.yards, self.streets)
            for s in plan["surfaces"]
            if s["kind"] not in ("lawn", "mulch")
        ] + [ribbon(s) for plan in (self.yards, self.streets) for s in plan["strips"]]
        for h, d, _, _, _, (x, y) in self.doors():
            if h["name"].startswith("vh "):
                near = min(
                    0 if geom.inside(ring, x, y) else geom.line_distance(ring, x, y, True)
                    for ring in paved
                )
                with self.subTest((h["name"], d["face"])):
                    self.assertLess(near, 0.5)

    def test_no_slit_stands_open_between_two_parts_of_a_house(self):
        """Walls stand back from the edges of their roofs: parts whose roofs only meet leave a slit
        of 0.2 to 0.9 m between them, so the lower one runs on into the higher one."""
        for name, h in self.houses.items():
            parts = [b for b in plainhouse.blocks_of(h) if not {"posts", "foot"} & set(b.plan)]
            walls = [b.walls() for b in parts]
            for i, p in enumerate(walls):
                for q in walls[i + 1 :]:
                    for k in (0, 1):
                        gap = max(p[k][0], q[k][0]) - min(p[k][1], q[k][1])
                        lap = min(p[1 - k][1], q[1 - k][1]) - max(p[1 - k][0], q[1 - k][0])
                        self.assertFalse(0.005 < gap < 0.9 and lap > 0.4, (name, i, k, gap))

    def test_the_terrace_with_the_pool_is_level_inside_its_wall(self):
        """2023 scan: paving at 110.48, water at 110.30, the ground east of the wall at 108.4."""
        plan = load("valleyhouses", "yards")
        terrace, pool = (
            next(s for s in plan["surfaces"] if s["name"] == n)
            for n in ("vh terrace by the pool", "vh pool")
        )
        self.assertEqual((terrace["level"], pool["level"]), (110.48, 110.3))
        for x, y in pool["ring"]:
            self.assertTrue(geom.inside(terrace["ring"], x, y))
        for f in plan["fences"]:
            if f["name"].startswith("vh terrace wall"):
                self.assertGreater(f["top"], terrace["level"] + 1.2)
                self.assertLess(max(f["foot"]), terrace["level"] - 0.3)

    def test_the_second_house_on_the_bank_has_a_timber_frame(self):
        """Photographs of 2017-07-19: dark boards on pale plaster, beams at the eaves and below."""
        h = self.houses["vb house b"]
        self.assertEqual((h["wall"], h["trim"]), ("cream", "roof_brown"))
        north = next(t["boards"] for t in h["timbers"] if t["face"] == "right")
        beams = sorted(b[1] for b in north if b[1] == b[3] and b[2] - b[0] > 8)
        self.assertEqual(beams, [118.5, 121.35])

    def test_nothing_tells_who_lives_there(self):
        """Private houses: a letter each, no names and no numbers."""
        for name in self.houses:
            self.assertRegex(name, r"^v[hb] (house|garage|shed) [a-z]{1,2}$")
        for area, plan in (("valleyhouses", "houses"), ("valleyhouses", "yards")):
            text = (SCRIPTED / area / f"{plan}.json").read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\b\d+ (Valley|Woodlawn|Normal)", text))

    def test_the_five_houses_on_the_bank_stand_clear_of_the_road(self):
        frame = network.Frame(self.roads["frames"]["valley_rd"]["centre"])
        five = [h for n, h in self.houses.items() if n.startswith("vb ")]
        self.assertEqual(len(five), 5)
        for h in five:
            self.assertLess(max(frame.st(*p)[1] for p in h["ring"]), -11)

    def test_the_road_wall_stands_where_the_scan_steps_up(self):
        """Single returns of 2023: (place on Valley Road, the wall's distance from its middle, the
        ground before it, the ground half a metre behind it). A slope lay there."""
        plan = load("valleybank", "roadwall")
        frame = network.Frame(self.roads["frames"]["valley_rd"]["centre"])
        for s, t, low, high in (
            (136.0, 9.5, 113.1, 114.5),
            (206.0, 9.25, 111.25, 112.7),
            (222.0, 9.3, 110.9, 112.7),
            (256.0, 9.65, 110.2, 112.0),
        ):
            x, y = frame.xy(s, -t)[:2]
            wall = min(plan["fences"], key=lambda w: geom.line_distance(w["path"], x, y, False))
            path = [p[:2] for p in geom.resample(wall["path"], 0.2, False)]
            at = min(range(len(path)), key=lambda i: math.dist(path[i], (x, y)))
            with self.subTest(s):
                self.assertLess(math.dist(path[at], (x, y)), 0.2)
                self.assertLess(geom.graded(path, wall["foot"])[at], low)  # goes on in the ground
                self.assertAlmostEqual(geom.graded(path, wall["top"])[at], high, delta=0.25)

    def test_the_stairs_in_the_road_wall_can_be_climbed(self):
        plan = load("valleybank", "roadwall")
        flights = [b for b in plan["buildings"] if b["style"] == "court_steps"]
        self.assertEqual(len(flights), 5)
        for b in flights:
            up = plan["fields"][b["upper"]][0][2] - plan["fields"][b["lower"]][0][2]
            with self.subTest(b["name"]):
                self.assertTrue(0.12 < up / b["risers"] < 0.19)
                self.assertTrue(0.23 < b["run"] / (b["risers"] - 1) < 0.35)

    def test_the_side_streets_are_as_wide_as_the_scan_says(self):
        ring = {s["name"]: geom.expand(s["ring"], True) for s in self.streets["surfaces"]}
        for name, (x, y), (dx, dy), wide in (
            ("vh Woodlawn Avenue", (100.0, -161.0), (0.459, 0.888), 9.1),
            ("vh street behind the first row", (131.0, -272.0), (0.889, -0.457), 7.75),
            ("vh lane by the cemetery", (20.0, -326.4), (0.409, 0.913), 8.5),
        ):
            hit = sum(
                geom.inside(ring[name], x + dx * k * 0.05, y + dy * k * 0.05)
                for k in range(-160, 160)
            )
            with self.subTest(name):
                self.assertAlmostEqual(hit * 0.05, wide, delta=0.35)

    def test_the_kerbs_are_straight_runs_and_true_arcs(self):
        for c in self.streets["curbs"]:
            for p in c["path"][1:-1]:
                if len(p) == 3:
                    self.assertGreater(p[2], 3)

    def test_a_wheelchair_can_cross_at_the_corner(self):
        """No kerb runs where a ramp leads from a walk down to a crossing."""
        ramps = [s for s in self.streets["strips"] if "ramp" in s["name"]]
        self.assertEqual(len(ramps), 4)
        for r in ramps:
            x, y = (sum(p[i] for p in r["centre"]) / 2 for i in (0, 1))
            for c in self.streets["curbs"]:
                path = geom.expand(c["path"], False)
                with self.subTest((r["name"], c["name"])):
                    self.assertGreater(geom.line_distance(path, x, y, False), 0.45)

    def test_the_turn_arrows_stand_in_their_lane(self):
        """Read in the laser's intensity: they lay half under the kerb and twice as long."""
        arrows = [p for p in self.roads["paint"] if p["name"].startswith("valley_turn_arrow")]
        self.assertEqual(len(arrows), 5)
        frame = network.Frame(self.roads["frames"]["valley_rd"]["centre"])
        kerbs = [geom.expand(c["path"], False) for c in load("streets", "sn_roads")["curbs"]]
        for a in arrows:
            x, y = frame.xy(*a["at"][1:])
            self.assertLess(a["length"], 3)
            near = min(geom.line_distance(k, x, y, False) for k in kerbs)
            with self.subTest(a["name"]):
                self.assertGreater(near, 1.0)
                self.assertLess(near, 2.6)

    def test_the_walk_from_freeman_hall_goes_on(self):
        """It broke off in the grass at (-45, -266)."""
        south = next(
            s
            for s in load("avenueground", "corner")["strips"]
            if s["name"] == "av path from the side street to Valley Road"
        )
        north = next(s for s in self.bank["strips"] if s["name"] == "vb walk from Freeman Hall")
        self.assertEqual(south["width"], north["width"])
        end, start = south["centre"][-1][:2], north["centre"][0][:2]
        self.assertTrue(geom.inside(ribbon(north), *end) and geom.inside(ribbon(south), *start))
        porch = self.houses["vb house e"]["ring"]
        self.assertLess(geom.line_distance(porch, *north["centre"][-1][:2], True), 5)

    def test_the_ground_meets_the_streets_at_one_height(self):
        """The two lie 0.1 m apart: a vertex at each sample (`exact`), at the height of the built
        streets, whose own edge has the ground of the 2023 scan there and not the first model's
        ledge at y -250."""
        other = load("streets", "edge_heights")["samples"]
        for area in ("valleyhouses", "valleybank"):
            edge = load(area, "edge_heights")
            self.assertTrue(edge["exact"])
            off = sorted(
                min(abs(s[2] - z) for s in near)
                for x, y, z in edge["samples"]
                if (near := [s for s in other if abs(s[0] - x) < 0.6 and abs(s[1] - y) < 0.6])
            )
            self.assertGreater(len(off), 60)
            self.assertLess(off[len(off) // 2], 0.05)
        ledge = sorted(s for s in other if -8 < s[0] < 0 and -258 < s[1] < -243)
        self.assertGreater(len(ledge), 10)
        for a, b in zip(ledge, ledge[1:], strict=False):
            self.assertLess(abs(a[2] - b[2]), 0.35)
