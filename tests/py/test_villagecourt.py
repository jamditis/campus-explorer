"""The ground round the halls of the Village at Little Falls (blender/scripted/villagecourt): the
levels that the laser scan of 2017 and the doors of the halls give, the ways a wheelchair can take,
the flights and the walls between two levels, and the shapes of its own parts."""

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
from villagecourt import model  # noqa: E402

DOORS = {  # just outside each door: where, and the level of its sill
    "Williams, front": (-167.4, 1071.97, 114.38),
    "Williams, service": (-169.55, 1069.78, 114.38),
    "Williams, tower": (-164.3, 1077.1, 114.32),
    "Williams, court": (-181.1, 1085.45, 114.25),
    "Alice Paul, front": (-153.35, 1229.68, 111.33),
    "Alice Paul, tower": (-154.55, 1223.8, 111.27),
    "Alice Paul, court": (-135.95, 1221.4, 111.20),
    "Fenwick, front": (-224.5, 1128.2, 116.20),
    "Fenwick, court": (-210.8, 1114.7, 116.07),
    "Count Basie, front": (-81.0, 1195.2, 106.17),
    "Count Basie, court": (-98.4, 1203.45, 106.04),
    "clubhouse, pool side": (-145.9, 1152.7, 112.78),
    "clubhouse, road front": (-128.1, 1140.35, 107.61),
}


class Levels(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "villagecourt")
        cls.level = staticmethod(court_steps.own_level(cls.lay["surfaces"]))

    def paved(self, x, y):
        over = [s for s in self.lay["surfaces"] if geom.inside(s["ring"], x, y)]
        return bool(over) and over[-1]["kind"] in ("concrete", "asphalt", "gravel")

    def test_no_step_at_any_door(self):
        for door, (x, y, sill) in DOORS.items():
            with self.subTest(door):
                self.assertTrue(self.paved(x, y))
                self.assertLess(abs(self.level(x, y) - sill), 0.06)

    def test_the_ways_that_wheels_can_take(self):
        """No steeper than 1 in 10 over two metres: the scan's own slopes, without a step."""
        ways = {
            "Williams: from the road to the tower's door": [
                (-172.5, 1059.7),
                (-175.4, 1062.6),
                (-168.0, 1070.3),
                (-165.6, 1073.6),
                (-164.2, 1076.7),
            ],
            "from the crossing to the pool side of the clubhouse": [
                (-193.0, 1158.6),
                (-166.0, 1133.5),
                (-158.5, 1141.5),
                (-146.5, 1153.0),
            ],
            "from the south-west walk to the round pad": [
                (-215.5, 1081.5),
                (-195.75, 1100.0),
                (-166.0, 1133.0),
            ],
            "from the bays to the court door of Count Basie": [
                (-118.4, 1155.4),
                (-119.8, 1158.6),
                (-127.4, 1169.6),
                (-129.5, 1174.0),
                (-128.6, 1178.0),
                (-117.8, 1200.0),
                (-113.7, 1210.3),
                (-99.5, 1203.9),
            ],
            "from the north bays to the lower pad": [
                (-104.0, 1237.6),
                (-113.7, 1217.0),
                (-113.7, 1210.3),
            ],
            "from the round pad to the court door of Alice Paul": [
                (-138.5, 1175.8),
                (-130.9, 1194.2),
                (-126.9, 1203.5),
                (-126.9, 1208.4),
                (-129.8, 1215.6),
                (-135.4, 1221.2),
            ],
        }
        for name, way in ways.items():
            with self.subTest(name):
                walked, z = [], []
                for a, b in zip(way, way[1:], strict=False):
                    n = max(1, round(math.dist(a, b) / 0.5))
                    for i in range(n):
                        x, y = (a[k] + (b[k] - a[k]) * i / n for k in (0, 1))
                        self.assertTrue(self.paved(x, y), f"({x:.1f}, {y:.1f}) is not paved")
                        walked.append((x, y))
                        z.append(self.level(x, y))
                steps = [abs(p - q) for p, q in zip(z, z[1:], strict=False)]
                self.assertLess(max(steps), 0.09)
                rises = [abs(p - q) / 2 for p, q in zip(z, z[4:], strict=False)]
                self.assertLess(max(rises), 0.1)

    def test_the_ramp_climbs_from_the_pad_to_the_pool_side(self):
        """Two lanes in the frame of Alice Paul Hall, 1 in 15 or gentler, level where they turn."""
        at = geom.frame((-141.816, 1252.53), math.degrees(math.atan2(-0.9024, -0.4309)))[1]
        lower = [self.level(*at(71.7, u)) for u in (30.0, 25.4, 20.6)]
        upper = [self.level(*at(74.0, u)) for u in (20.6, 24.4, 28.2)]
        self.assertAlmostEqual(lower[0], 111.36, delta=0.05)
        self.assertAlmostEqual(upper[-1], 112.63, delta=0.05)
        self.assertLess((lower[-1] - lower[0]) / 9.4, 1 / 14)
        self.assertLess((upper[-1] - upper[0]) / 7.6, 1 / 12)
        self.assertLess(abs(self.level(*at(71.7, 19.4)) - self.level(*at(74.0, 19.8))), 0.04)

    def test_the_ground_covers_the_wall_feet(self):
        """The halls' walls end below ground; the scan's own levels in the courts keep them so."""
        for (x, y), foot in {
            (-140.5, 1093.5): 108.50,  # Williams, north-east end
            (-123.6, 1226.0): 106.35,  # Alice Paul, toward the lower court
            (-131.0, 1140.5): 107.06,  # the clubhouse, toward the road
        }.items():
            level = self.level(x, y)
            if level is not None:
                self.assertGreater(level, foot)

    def test_the_flights_have_even_steps_and_an_opening(self):
        flights = [b for b in self.lay["buildings"] if b["style"] == "flight"]
        openings = [s["ring"] for s in self.lay["surfaces"] if s.get("opening")]
        self.assertEqual(len(flights), 5)
        for b in flights:
            with self.subTest(b["name"]):
                up, low = court_steps.Field(b["upper"]), court_steps.Field(b["lower"])
                rows = court_steps.lines(b)
                rise = float(up(*rows[0].T)[0] - low(*rows[-1].T)[0]) / b["risers"]
                self.assertTrue(0.14 < rise < 0.19, rise)
                self.assertTrue(0.25 < b["run"] / (b["risers"] - 1) < 0.4)
                x, y = (sum(v) / 2 for v in zip(b["line"][0], b["line"][1], strict=True))
                self.assertTrue(any(geom.inside(r, x, y) for r in openings))
                verts, quads, ends = court_steps.faces(b, up, low)
                treads = [verts[q[0]][2] for q in quads]
                self.assertGreater(max(treads) - min(treads), 1.0)

    def test_the_pool_and_the_court_lie_where_the_photograph_has_them(self):
        pool = next(b["pool"] for b in self.lay["buildings"] if b.get("pool"))
        self.assertAlmostEqual(abs(geom.area(pool["ring"])), 18.3 * 10.05, delta=8)
        self.assertLess(pool["level"], self.level(-163.0, 1144.0))
        self.assertEqual(len(pool["edges"]), 5)
        for strip in pool["edges"]:
            for x, y in strip:
                self.assertTrue(geom.inside(pool["ring"], x, y))
        court = next(s for s in self.lay["surfaces"] if s["name"].endswith("half basketball court"))
        self.assertAlmostEqual(abs(geom.area(court["ring"])), 17.1 * 11.4, delta=2)

    def test_the_words_of_the_fire_lanes(self):
        words = [m["text"] for m in self.lay["markings"] if "text" in m]
        self.assertEqual({*words}, {"NO PARKING", "FIRE", "LANE"})
        self.assertGreaterEqual(words.count("FIRE"), 5)

    def test_every_word_lies_on_the_asphalt(self):
        for m in self.lay["markings"]:
            for x, y in m["box"] if "text" in m else ():
                over = [s for s in self.lay["surfaces"] if geom.inside(s["ring"], x, y)]
                self.assertTrue(over, f"{m['text']} at ({x:.1f}, {y:.1f}) lies on nothing")
                self.assertEqual(over[-1]["kind"], "asphalt", f"{m['text']} at ({x:.1f}, {y:.1f})")

    def test_the_walks_of_village_go_on_at_the_edge(self):
        """The north crossing's ramp and the walk to the west crossing meet the walks outside."""
        rules = json.loads((SCRIPTED / "villagecourt/footprint.json").read_text())
        ring = [q[:2] for q in rules["footprint"]]
        for name in ("walk behind the north stalls", "walk from the west crossing"):
            walk = next(s for s in self.lay["surfaces"] if s["name"].endswith(name))
            near = [geom.line_distance(ring, x, y, closed=True) for x, y in walk["ring"]]
            self.assertLess(min(near), 0.02, name)

    def test_the_paved_front_of_alice_paul_runs_up_from_the_lane(self):
        """The scan has no curb there: 1 in 6 at the steepest, and no step at the lane's edge."""
        at = geom.frame((-141.816, 1252.53), math.degrees(math.atan2(-0.9024, -0.4309)))[1]
        z = [self.level(*at(25.6, -7.5 + 0.5 * i)) for i in range(16)]
        self.assertLess(max(abs(p - q) for p, q in zip(z, z[1:], strict=False)), 0.09)

    def test_the_curbs_stand_on_the_road_as_it_is_built(self):
        """Not on the smoothed scan (ground.curbs), over which they hung up to 0.25 m in the air."""
        self.assertEqual(self.lay["curbs"], [])
        curbs = [b["curb"] for b in self.lay["buildings"] if b.get("curb")]
        self.assertGreaterEqual(len(curbs), 16)
        far = []
        for c in curbs:
            for x, y, z in c["line"]:
                level = self.level(x, y)
                if level is not None:
                    far.append(abs(level - z))
        self.assertLess(sorted(far)[int(0.9 * len(far))], 0.12)

    def test_a_plant_has_one_leaf_colour(self):
        """A list of colours is dealt out for flowers only; leaves of a list would come out dark."""
        for p in self.lay["points"]:
            if p["kind"] == "clump":
                self.assertNotIsInstance(p.get("colour"), list, p["name"])

    def test_nothing_closes_a_way(self):
        self.assertFalse({p["kind"] for p in self.lay["points"]} & {"gate", "boulder", "barrier"})

    def test_a_visitor_never_reads_a_working_word(self):
        for key in ("surfaces", "fences", "points", "buildings"):
            for item in self.lay[key]:
                self.assertIsNone(re.search(r"TODO|FIXME|\?\?", json.dumps(item, default=str)))


class Claim(unittest.TestCase):
    def test_it_claims_village_and_keeps_its_buildings(self):
        rules = json.loads((SCRIPTED / "villagecourt/footprint.json").read_text())
        self.assertTrue(rules["own_tiles"])
        self.assertEqual(rules["supersede"]["claim"], ["village"])
        volume = rules["supersede"]["volumes"][0]
        keep = re.compile(volume["keep"][0])
        self.assertTrue(volume["scripted"])
        self.assertIsNone(keep.search("Tree_PinOak_LOD1_v2Oct SW_bark"))
        self.assertIsNone(keep.search("SW_V_fix_pool_fence_UNVERIFIED SW_metal"))
        self.assertIsNotNone(keep.search("SW_V_lot_45_L1_lamp_UNVERIFIED SW_metal"))
        self.assertIsNotNone(keep.search("SW_Village_williams_tower SW_stucco"))


class Shapes(unittest.TestCase):
    def test_the_guard_rail_is_a_closed_beam_on_either_side(self):
        path = [(0, 0, 1.0), (6, 0, 1.2), (10, 3, 1.1)]
        for side in (1, -1):
            verts, faces = model.sweep(path, model.W_BEAM, side)
            rings = [[verts[i] for i in f] for f in faces]
            self.assertEqual(solids.loose(rings), [])
            self.assertGreater(solids.volume(rings, solids.middle(rings)), 0)
            out = [v[1] for v in verts[: len(model.W_BEAM)]]
            self.assertAlmostEqual(max(out, key=abs), -side * 0.085)

    def test_a_curb_stands_a_hand_over_its_road(self):
        line = [(0, 0, 1.0), (4, 0, 1.1), (6, 2, 1.2)]
        verts, faces = model.curb(line, [0.9, 1.0, 0.8])
        rings = [[verts[i] for i in f] for f in faces]
        self.assertGreater(verts[2][1], 0)  # the body on the left of the line
        up = rings[2]  # the top of its first length
        self.assertAlmostEqual(up[0][2], 1.15)
        a, b, c = up[:3]
        turn = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        self.assertGreater(turn, 0)

    def test_the_posts_stand_evenly_along_the_rail(self):
        posts = model.rail_posts([(0, 0, 1.0), (6, 0, 1.0), (6, 4, 2.0)], 1.9)
        self.assertEqual(len(posts), 7)
        self.assertAlmostEqual(posts[0][3], 0)
        self.assertAlmostEqual(posts[-1][3], 90)
        self.assertAlmostEqual(posts[-1][2], 1.975)

    def test_the_hoop_hangs_as_high_as_the_rules_say(self):
        post, board, (rim, radius, height) = model.hoop()
        self.assertAlmostEqual(height, 3.05)
        self.assertGreater(rim - radius, board[1])
        self.assertLess(post[0][1], 0)

    def test_an_umbrella_s_cloth_faces_the_sky(self):
        verts, faces = model.canopy()
        for f in faces:
            a, b, c = (verts[i] for i in f)
            up = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            self.assertGreater(up, 0)

    def test_a_lounger_is_as_long_as_a_person(self):
        line, wide, _legs = model.lounger()
        self.assertAlmostEqual(line[-1][0] - line[0][0], 1.9)
        self.assertLess(wide, 0.7)


if __name__ == "__main__":
    unittest.main()
