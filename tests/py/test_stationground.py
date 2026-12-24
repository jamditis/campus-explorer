"""The ground round Montclair State University station (blender/scripted/stationground west of the
tracks, blender/scripted/stationeast east of them): the levels that the doors and the laser scan of
2017 give, the ways a wheelchair can take, and the shapes of its own parts."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path[:0] = [str(SCRIPTED), str(Path(__file__).resolve().parent)]

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
import solids  # noqa: E402
from stationground import model  # noqa: E402

AREAS = "stationground", "stationeast"
DOORS = {  # just outside each door: the area, where, and the level of its sill
    "clock tower, east pair": ("stationground", -45.8, 1068.7, 107.10),
    "clock tower, west pair": ("stationground", -48.0, 1069.05, 107.10),
    "west hall": ("stationground", -39.9, 1078.8, 107.29),
    "south-west stair tower": ("stationground", -124.75, 973.6, 110.62),
    "deck, north lane west": ("stationground", -70.6, 1066.2, 107.05),
    "deck, north lane east": ("stationground", -58.0, 1064.3, 107.05),
    "deck, south lane west": ("stationground", -120.2, 972.6, 110.50),
    "deck, south lane east": ("stationground", -103.4, 970.0, 110.48),
    "east hall": ("stationeast", -16.6, 1045.5, 107.29),
    "lift tower": ("stationeast", -15.6, 1061.7, 107.95),
}
WAYS = {
    "from the bus shelter to the west hall": (
        "stationground",
        [(-34.6, 1101.5), (-36.6, 1093.6), (-42.2, 1083.0), (-41.6, 1079.0), (-39.8, 1078.8)],
    ),
    "from the clock tower to the west hall": (
        "stationground",
        [(-45.8, 1068.8), (-45.0, 1071.5), (-41.6, 1076.5), (-39.9, 1078.7)],
    ),
    "from Clove Road round the basin and over the crossing to the clock tower": (
        "stationground",
        [
            (-87.6, 1113.6),
            (-86.2, 1109.6),
            (-75.8, 1101.6),
            (-60.6, 1087.6),
            (-53.4, 1088.3),
            (-51.1, 1079.9),
            (-47.0, 1069.3),
        ],
    ),
    "from the north walk over the round island to the west walk": (
        "stationground",
        [(-31.0, 1125.0), (-32.4, 1116.2), (-39.6, 1116.6)],
    ),
    "from Lot 32 to the stair tower": (
        "stationground",
        [(-141.0, 961.0), (-127.0, 959.2), (-126.2, 963.0), (-124.75, 973.5)],
    ),
    "from Lot 32 toward the platform's ramp, up to the west track": (
        "stationground",
        [(-66.0, 951.6), (-63.0, 951.6), (-55.0, 951.6)],
    ),
    "from the running track to the east hall": (
        "stationeast",
        [
            (-13.4, 1004.4),
            (-9.7, 1010.2),
            (-6.9, 1017.6),
            (-5.8, 1025.0),
            (-7.2, 1033.0),
            (-9.0, 1037.3),
            (-12.6, 1042.4),
            (-14.5, 1045.2),
            (-16.6, 1045.5),
        ],
    ),
    "from the east hall to the lift tower": (
        "stationeast",
        [(-16.0, 1045.4), (-13.2, 1048.5), (-12.4, 1053.0), (-13.0, 1056.5), (-15.5, 1061.6)],
    ),
}


class Levels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = {a: layout.load(SCRIPTED / a) for a in AREAS}
        cls.own = {a: court_steps.own_level(cls.lay[a]["surfaces"]) for a in AREAS}
        cls.curbs = [
            row
            for b in cls.lay["stationground"]["buildings"]
            if b.get("style") == "ground_strip" and "curb" in b["name"]
            for row in b["rows"]
        ]

    def top(self, area, x, y):
        over = [s for s in self.lay[area]["surfaces"] if geom.inside(s["ring"], x, y)]
        over = [s for s in over if not any(geom.inside(h, x, y) for h in s["holes"])]
        return over[-1] if over else None

    def level(self, area, x, y):
        """The ground's height, or the curb's where a curb stands."""
        if self.top(area, x, y).get("opening"):
            row = min(self.curbs, key=lambda r: math.dist(r[:2], (x, y)))
            self.assertLess(math.dist(row[:2], (x, y)), 1.7, f"nothing at ({x:.1f}, {y:.1f})")
            return row[2]
        return self.own[area](x, y)

    def test_no_step_at_any_door(self):
        for door, (area, x, y, sill) in DOORS.items():
            with self.subTest(door):
                self.assertIn(self.top(area, x, y)["kind"], ("concrete", "asphalt", "pavers"))
                self.assertLess(abs(self.level(area, x, y) - sill), 0.05)

    def test_the_ways_that_wheels_can_take(self):
        """Paved all along, no step, and no steeper than 1 in 10 over two metres: the scan has 1 in
        12 where the walk comes down to the east hall."""
        for name, (area, way) in WAYS.items():
            with self.subTest(name):
                z = []
                for a, b in zip(way, way[1:], strict=False):
                    n = max(1, round(math.dist(a, b) / 0.25))
                    for i in range(n):
                        x, y = (a[k] + (b[k] - a[k]) * i / n for k in (0, 1))
                        self.assertNotIn(self.top(area, x, y)["kind"], ("lawn", "mulch"), (x, y))
                        z.append(self.level(area, x, y))
                self.assertLess(max(abs(p - q) for p, q in zip(z, z[1:], strict=False)), 0.055)
                self.assertLess(max(abs(p - q) / 2 for p, q in zip(z, z[8:], strict=False)), 0.1)

    def test_the_curbs_stand_on_the_road(self):
        """From 1 cm at a crossing to 15 cm; the islands under the gates are level on top."""
        reveal = []
        for b in self.lay["stationground"]["buildings"]:
            if b.get("style") != "ground_strip" or "curb" not in b["name"]:
                continue
            for r in b["rows"]:
                self.assertLess(r[6], r[2] - 0.2)
                if "gate" not in b["name"]:
                    reveal.append(min(r[2], r[5]) - r[6] - 0.3)
        self.assertGreater(len(reveal), 200)
        self.assertLess(max(reveal), 0.16)
        self.assertLess(min(reveal), 0.02)

    def test_the_basin_steps_down(self):
        own = self.own["stationground"]
        rim, upper, lower, floor = (own(-68.0, y) for y in (1095.5, 1101.0, 1104.5, 1112.0))
        self.assertGreater(rim - upper, 0.4)
        self.assertGreater(upper - lower, 0.4)
        self.assertGreater(lower - floor, 0.3)

    def test_the_stone_rings_of_the_outlet_are_low(self):
        """The scan of 2017 has their top at 103.76, 0.3 m over the floor round them."""
        for b in self.lay["stationground"]["buildings"]:
            for x, y, _, steps in b.get("rings", []):
                self.assertLess(abs(steps[-1][1] - 103.76), 0.05)
                self.assertLess(abs(self.own["stationground"](x + 1.6, y) - 103.45), 0.12)
                self.assertGreater(steps[0][1], self.own["stationground"](x, y))

    def test_nothing_lies_on_the_tracks(self):
        """The middles of the two tracks run at x = -34 and -24 where y = 1064, 0.16 m east a metre
        north."""
        for area in AREAS:
            ring = json.loads((SCRIPTED / area / "footprint.json").read_text())["footprint"]
            for x, y, *_ in geom.resample([q[:2] for q in ring], 1.0, True):
                for middle in (-34.0, -24.0):
                    self.assertGreater(abs(x - middle - 0.1589 * (y - 1064)), 1.6, (area, x, y))

    def test_a_visitor_never_reads_a_working_word(self):
        for area in AREAS:
            for key in ("surfaces", "fences", "points", "buildings"):
                for item in self.lay[area][key]:
                    text = json.dumps(item, default=str)
                    self.assertIsNone(re.search(r"TODO|FIXME|\?\?", text))

    def test_the_shelter_stands_as_high_as_in_the_scan(self):
        """3DEP 2017: its roof rises from 110.29 over the back to 110.9 over the curb."""
        (plan,) = [b for b in self.lay["stationground"]["buildings"] if "shelter" in b["name"]]
        self.assertAlmostEqual(plan["at"][2] + plan["roof"][0], 110.16, delta=0.08)
        self.assertAlmostEqual(plan["at"][2] + plan["roof"][1], 110.88, delta=0.08)

    def test_nothing_closes_a_way(self):
        kinds = {p["kind"] for a in AREAS for p in self.lay[a]["points"]}
        self.assertFalse(kinds & {"gate", "boulder", "barrier"})
        names = " ".join(b["name"] for a in AREAS for b in self.lay[a]["buildings"])
        self.assertNotRegex(names, "swing gate|stone post|rail at the west door")
        fence = [f for f in self.lay["stationground"]["fences"] if f["name"].startswith("fence")]
        self.assertTrue(all(y < 950 for f in fence for _, y, *_ in f["path"]))  # the way is open


class Rules(unittest.TestCase):
    def test_what_the_two_areas_claim(self):
        for area, claim in (
            ("stationground", ["village"]),
            ("stationeast", ["stadium"]),
        ):
            rules = json.loads((SCRIPTED / area / "footprint.json").read_text())
            self.assertTrue(rules["own_tiles"])
            self.assertEqual(rules["supersede"]["claim"], claim)

    def test_the_poles_between_the_tracks_go_and_the_others_stay(self):
        rules = json.loads((SCRIPTED / "stationground/footprint.json").read_text())
        rings = [v for v in rules["supersede"]["volumes"] if v["name"].startswith("old_catenary")]
        self.assertEqual(len(rings), 5)
        for v in rings:
            keep = re.compile(v["keep"][0])
            self.assertIsNone(keep.search("Catenary_Pole_WideFlange_NJT Rail_Galvanized"))
            self.assertIsNotNone(keep.search("Station platform North_platform_concrete"))
            for x, y in v["ring"]:  # both tracks lie 5 m from the platform's middle
                self.assertLess(abs(x + 29.0 - 0.1589 * (y - 1064)), 8.0)
        # three of the poles are instances, taken by their origin: the middle of the crossarm
        for i, at in enumerate(((-41.03, 960.69), (-31.84, 1020.0), (-22.23, 1079.23))):
            self.assertTrue(geom.inside(rings[i]["ring"], *at), rings[i]["name"])


class Shapes(unittest.TestCase):
    def test_a_strip_is_closed_but_for_its_foot_on_either_side(self):
        for side in (1, -1):
            row = [(0, 0.0), (4, 0.2), (8, 0.1)]
            rows = [[x, 0, z + 0.15, x, side * 0.15, z + 0.15, z - 0.3] for x, z in row]
            verts, faces = model.strip(rows)
            rings = [[verts[i] for i in f] for f in faces]
            foot = [z - 0.3 for _, z in row]
            for a, b in solids.loose(rings):  # it is open at its foot, in the ground, only
                self.assertTrue(any(abs(a[2] - z) < 1e-6 for z in foot), (a, b))
                self.assertTrue(any(abs(b[2] - z) < 1e-6 for z in foot), (a, b))
            self.assertGreater(solids.volume(rings, (4, side * 0.07, -0.2)), 0.4)

    def test_a_closed_strip_leaves_its_foot_open_only(self):
        square = [(0, 0), (4, 0), (4, 4), (0, 4)]
        inner = [(1, 1), (3, 1), (3, 3), (1, 3)]
        rows = [[*a, 1.0, *b, 1.0, 0.0] for a, b in zip(square, inner, strict=True)]
        verts, faces = model.strip(rows, closed=True)
        edges = solids.loose([[verts[i] for i in f] for f in faces])
        self.assertEqual(len(edges), 8)
        self.assertTrue(all(a[2] == b[2] == 0.0 for a, b in edges))

    def test_the_arched_panels_meet_at_their_posts(self):
        posts, rails, pickets = model.arches(13.5)
        self.assertEqual(len(posts), len(rails) + 1)
        for u, v, rail in zip(posts, posts[1:], rails, strict=False):
            self.assertAlmostEqual(rail[0][0], u)
            self.assertAlmostEqual(rail[-1][0], v)
            self.assertGreater(rail[4][1], rail[0][1] + 0.25)
        self.assertTrue(all(b[0] - a[0] < 0.26 for a, b in zip(pickets, pickets[1:], strict=False)))

    def test_the_shelter_opens_to_the_road_under_a_rising_roof(self):
        walls, top = model.shelter(5.6, 2.6, 3.3, 4.02)
        self.assertAlmostEqual(top[0][2], 3.3)
        self.assertAlmostEqual(top[2][2], 4.02)
        self.assertFalse([w for w in walls if w["at"][0][1] == w["at"][1][1] == 2.6])  # open front
        for wall in walls:
            for _, arch, roof in wall["head"]:
                self.assertLess(2.25, arch)
                self.assertLess(arch, roof)

    def test_a_piece_of_wall_is_a_closed_solid(self):
        verts, faces = model.sheet([(0, 0, 1), (1, 0, 2), (3, 0, 1)], 0.1)
        edges = [(f[i], f[(i + 1) % 4]) for f in faces for i in range(4)]
        self.assertEqual(len(edges), len(set(edges)))
        self.assertEqual(set(edges), {(q, p) for p, q in edges})
        volume = 0.0
        for f in faces:
            for i in (1, 2):
                (a, b, c), (d, e, g), (h, k, m) = verts[f[0]], verts[f[i]], verts[f[i + 1]]
                volume += (a * (e * m - g * k) - b * (d * m - g * h) + c * (d * k - e * h)) / 6
        self.assertAlmostEqual(volume, 0.1 * (1.5 + 3.0))


if __name__ == "__main__":
    unittest.main()
