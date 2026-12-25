"""The ground of the Children's Center (scripted/childrensground): the car park's kerb and walls as
the scan has them, a landing at every door, ways without steps from the drive and from Lot 28, one
stair and no more, a loop that closes, closed solids in the garden."""

import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
from childrensground import model  # noqa: E402

HERE = SCRIPTED / "childrensground"
# the foot of the lowest wall: where the scan of 2017 rises past 111.9 m, read over 4 m at a time
WALL = [(-205.0, 761.0), (-203.5, 773.0), (-201.3, 789.0), (-195.9, 809.3), (-193.3, 817.2)]
WALL += [
    (-191.2, 825.1),
    (-188.5, 833.1),
    (-185.8, 841.1),
    (-183.2, 848.9),
    (-181.8, 853.0),
    (-180.1, 857.0),
    (-178.3, 861.0),
]
# places a wheelchair passes: from Lot 28 past the porch to the crossing, from the drop lane into
# the porch, from Lot 28 along the east side, round the wing and the south end
WAYS = {
    "along the front, north": [(-155.9, 880.2), (-162.0, 868.6), (-158.9, 860.2), (-166.0, 826.0)],
    "along the front, south": [(-171.2, 808.5), (-179.2, 783.5), (-194.0, 769.0), (-196.2, 745.0)],
    "from the lane to the walk": [(-161.8, 858.1), (-160.4, 858.0), (-158.6, 858.1)],
    "into the north garden": [(-157.2, 858.4), (-155.0, 858.5), (-153.0, 858.55), (-147.0, 857.0)],
    "to the front doors": [(-171.0, 815.0), (-168.2, 814.05)],
    "from Lot 28 to the east side": [(-122.6, 873.0), (-129.0, 851.8), (-138.8, 823.0)],
    "round the wing": [(-138.0, 818.4), (-133.4, 812.9), (-139.2, 792.3), (-146.8, 788.9)],
}
SILL = 110.7


class ChildrensGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": "none"}

    def named(self, kind, start):
        return [o for o in self.lay[kind] if start in o["name"]]

    def level(self, field, x, y):
        return float(np.ravel(court_steps.Field(self.lay["fields"][field])(x, y))[0])

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        rules = self.area["supersede"]
        self.assertEqual(rules["claim"], ["village"])
        self.assertEqual(rules["closes_gap_to"], ["greenhouseground"])
        for volume in rules["volumes"]:
            self.assertTrue(volume["why"])

    def test_the_kerb_and_the_walls_follow_the_scan(self):
        kerb = geom.expand(self.named("curbs", "west kerb of the car park")[0]["path"])
        for x, y in WALL:
            off = geom.line_distance([p[:2] for p in kerb], x, y)
            self.assertAlmostEqual(off, 0.5, delta=0.3, msg=(x, y))
        # the four walls stand 0.65 to 4.85 m behind it, each higher than the one before
        tops = []
        for i, away in enumerate((0.65, 2.05, 3.5, 4.85), 1):
            wall = self.named("fences", f"retaining wall {i}")[0]
            line = [p[:2] for p in geom.expand(wall["path"])]
            for p in line[1:-1]:
                off = geom.line_distance([q[:2] for q in kerb], *p)
                self.assertAlmostEqual(off, away, delta=0.12)
            tops.append(max(wall["top"]))
        self.assertEqual(tops, sorted(tops))
        self.assertAlmostEqual(tops[0], 112.76, delta=0.05)
        self.assertAlmostEqual(tops[3], 116.75, delta=0.05)

    def test_every_door_has_a_landing_level_with_its_sill(self):
        walls = json.loads((SCRIPTED / "childrenscenter/walls.json").read_text())
        doors = []

        def seek(o):
            if isinstance(o, dict):
                if o.get("door") is True:
                    doors.append(o["z"][0])
                for v in o.values():
                    seek(v)
            elif isinstance(o, list):
                for v in o:
                    seek(v)

        seek(walls)
        self.assertGreaterEqual(len(doors), 9)
        landings = [k for k in self.lay["fields"] if "door " in k]
        self.assertEqual(len(landings), len(doors))
        for z in doors:
            self.assertAlmostEqual(z, SILL, delta=0.001)
        for k in landings:
            points = np.array(self.lay["fields"][k])
            self.assertAlmostEqual(points[:, 2].max(), SILL, delta=0.02)
            fall = points[:, 2].max() - points[:, 2].min()
            run = max(math.dist(points[0, :2], p[:2]) for p in points[2:])
            self.assertLess(fall / run, 0.083, k)  # no steeper than a ramp may be

    def test_the_ways_are_paved_and_no_step_or_fence_stands_in_them(self):
        fences = [[p[:2] for p in geom.expand(f["path"])] for f in self.lay["fences"]]
        stairs = [s for s in self.lay["surfaces"] if s["name"].find("under flight") >= 0]
        self.assertEqual(len(stairs), 6)  # all on the stair from Clove Road
        for s in stairs:
            self.assertLess(max(p[0] for p in s["ring"]), -207.0)
        for name, way in WAYS.items():
            for x, y in way:
                self.assertIn(self.on_top(x, y)["kind"], ("concrete", "asphalt"), (name, x, y))
                self.assertGreater(min(geom.line_distance(f, x, y) for f in fences), 0.55, name)

    def test_no_kerb_where_wheels_roll(self):
        kerbs = [[p[:2] for p in geom.expand(c["path"])] for c in self.lay["curbs"]]
        for x, y in ((-202.4, 739.5), (-197.0, 743.3), (-171.0, 814.9), (-121.4, 875.1)):
            self.assertGreater(min(geom.line_distance(k, x, y) for k in kerbs), 0.8, (x, y))
        # the short way from the lane is 1.6 m wide: nothing within 0.7 m of its middle
        self.assertGreater(min(geom.line_distance(k, -160.35, 857.93) for k in kerbs), 0.7)

    def test_the_gates_of_the_front_fence_stand_open(self):
        front = self.named("fences", "west front fence")
        self.assertEqual(len(front), 4)
        self.assertEqual(len(self.named("fences", "open gate")), 5)
        walks = [
            [p[:2] for p in geom.expand(s["centre"])] for s in self.named("surfaces", "front walk")
        ]
        self.assertEqual(len(walks), 2)
        for fence in front:  # no fence stands on a walk 1.5 m wide
            for x, y, *_ in geom.resample(geom.expand(fence["path"]), 0.1):
                near = min(geom.line_distance(w, x, y) for w in walks)
                self.assertGreater(near, 0.7, (fence["name"], x, y))

    def test_the_front_walk_lies_a_kerb_over_the_lane(self):
        # the scan: 110.53 to 110.6 beside the house; the smoothing of all paving took it to 110.43
        for field in ("walk south", "walk north"):
            points = np.array(self.lay["fields"][field])
            beside = points[(points[:, 1] > 785) & (points[:, 1] < 845)]
            self.assertGreater(len(beside), 8)
            self.assertTrue((np.abs(beside[:, 2] - 110.57) < 0.05).all(), field)
            steps = np.abs(np.diff(points[::2, 2])) / 3.0
            self.assertLess(steps.max(), 0.083, field)

    def test_no_tree_stands_in_paving_or_play_surface(self):
        trees = [p for p in self.lay["points"] if p["kind"] == "tree"]
        self.assertGreater(len(trees), 50)
        for tree in trees:
            top = self.on_top(*tree["at"][:2])
            self.assertNotIn(top["kind"], ("concrete", "asphalt", "concrete_worn"), tree["name"])

    def test_the_fence_beside_clove_road_leaves_the_stair_open(self):
        fence = self.named("fences", "fence beside Clove Road's walk")[0]
        self.assertTrue(fence["unverified"])
        line = [p[:2] for p in geom.expand(fence["path"])]
        for x, y in ((-229.5, 724.6), (-229.6, 723.2), (-229.7, 721.6)):
            self.assertGreater(geom.line_distance(line, x, y), 1.0)

    def test_the_greenhouse_lawn_ends_level_with_this_ground(self):
        # its north side stood up to 0.4 m over the drive's bank: its field had old heights there
        mine = json.loads((HERE / "edge_heights.json").read_text())["samples"]
        green = SCRIPTED / "greenhouseground"
        theirs = json.loads((green / "edge_heights.json").read_text())["samples"]
        field = json.loads((green / "yard.json").read_text())["fields"]["ground"]
        met = 0
        for x, y, z in theirs + field:
            near = sorted((math.dist((x, y), m[:2]), m[2]) for m in mine)[:2]
            if near[0][0] < 0.35 and abs(near[0][1] - near[1][1]) < 0.1:
                met += 1
                self.assertLess(min(abs(z - h) for _, h in near), 0.1, (x, y, z))
        self.assertGreater(met, 40)

    def test_the_stair_goes_from_clove_road_to_the_walk(self):
        flights = sorted(self.named("buildings", "stair from Clove Road"), key=lambda f: f["name"])
        self.assertEqual([f["risers"] for f in flights], [12, 12, 7, 6, 4, 4])
        self.assertAlmostEqual(flights[0]["upper"][0][2], 119.05, delta=0.02)
        self.assertAlmostEqual(flights[-1]["lower"][0][2], 112.1, delta=0.02)
        for above, below in zip(flights, flights[1:], strict=False):
            self.assertAlmostEqual(above["lower"][0][2], below["upper"][0][2], delta=0.04)
        for f in flights:
            rise = (f["upper"][0][2] - f["lower"][0][2]) / f["risers"]
            self.assertTrue(0.13 < rise < 0.17, f["name"])

    def test_the_tricycle_loop_closes(self):
        plan = json.loads((HERE / "garden_east.json").read_text())
        loop = next(s for s in plan["strips"] if s["name"] == "tricycle loop")
        self.assertLess(math.dist(loop["centre"][0][:2], loop["centre"][-1][:2]), 0.3)
        self.assertAlmostEqual(loop["centre"][0][0], loop["centre"][-1][0], delta=0.01)

    def test_the_garden_things_are_closed_solids(self):
        total = 0
        for plan in self.lay["buildings"]:
            if plan["style"] != "play_things":
                continue
            for _, points, faces in model.things(plan):
                edges = Counter(e for f in faces for e in zip(f, f[1:] + f[:1], strict=True))
                for (a, b), n in edges.items():
                    self.assertEqual((n, edges[(b, a)]), (1, 1), plan["name"])
                volume = 0.0
                for f in faces:
                    p = [np.array(points[i], float) for i in f]
                    for i in range(1, len(p) - 1):
                        volume += float(np.dot(p[0], np.cross(p[i], p[i + 1]))) / 6
                    total += len(f) - 2
                self.assertGreater(volume, 0.0, plan["name"])
        self.assertLess(total, 3000)  # few flat faces: phones draw them all


if __name__ == "__main__":
    unittest.main()
