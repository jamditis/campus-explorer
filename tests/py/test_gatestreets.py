"""The streets behind the front row of Normal Avenue (blender/scripted/gatestreets): kerbs, widths
and roofs as the laser scan of 2023 has them, the edge it shares with the avenue's ground, ways a
wheelchair can take on College Avenue, and what the houses may cost and say."""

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
import plainhouse  # noqa: E402
from solids import faces_of, height  # noqa: E402

AREA = SCRIPTED / "gatestreets"

# Heights of the main roofs in the airborne scan of 2023: (s, u, z) in the house's own frame, each
# from a plane through the points within 0.9 m.
ROOFS = {
    "a": [(4.3, 2.5, 117.69), (12.9, 7.4, 117.66), (4.3, 7.4, 117.66), (12.9, 2.5, 117.67)],
    "d": [(2.5, 2.2, 120.76), (7.6, 6.7, 120.75), (2.5, 6.7, 120.72), (7.6, 2.2, 120.76)],
    "f": [(1.8, 2.4, 123.33), (1.8, 7.2, 123.36), (5.4, 2.4, 123.31)],
    "h": [(2.8, 2.2, 125.24), (2.8, 6.5, 125.24), (8.2, 2.2, 125.24)],
    "m": [(3.0, 2.8, 120.53), (9.1, 8.5, 119.78), (3.0, 8.5, 120.52), (9.1, 2.8, 119.77)],
    "p": [(4.1, 2.1, 119.48), (12.2, 6.4, 120.87), (4.1, 6.4, 120.87)],
    "r": [(2.5, 2.1, 125.43), (7.6, 6.4, 125.47), (2.5, 6.4, 126.65), (7.6, 2.1, 125.37)],
    "v": [(2.8, 1.8, 120.58), (8.2, 5.5, 120.55), (2.8, 5.5, 120.63), (8.2, 1.8, 120.64)],
    "aa": [(2.3, 2.5, 123.93), (7.0, 7.4, 123.92), (2.3, 7.4, 123.9), (7.0, 2.5, 123.93)],
    "af": [(2.6, 2.6, 120.81), (7.8, 7.7, 122.07), (2.6, 7.7, 122.11), (7.8, 2.6, 120.81)],
}


def load(name):
    return json.loads((AREA / f"{name}.json").read_text(encoding="utf-8"))


class Gatestreets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.streets, cls.yards = load("streets"), load("yards")
        cls.houses = load("houses")["buildings"]
        cls.by_name = {x["name"]: x for x in cls.streets["surfaces"] + cls.streets["strips"]}

    def test_the_roofs_lie_where_the_scan_has_them(self):
        for key, spots in ROOFS.items():
            house = next(h for h in self.houses if h["name"] == f"gs house {key}")
            faces = [f for made in plainhouse.parts(house) for f in faces_of(made[1])]
            for s, u, z in spots:
                with self.subTest((key, s, u)):
                    self.assertAlmostEqual(height(faces, s, u), z, delta=0.08)

    def test_the_houses_stay_light(self):
        count = [plainhouse.triangles(h) for h in self.houses]
        self.assertLess(max(count), 500)
        self.assertLess(sum(count) / len(count), 260)

    def test_nothing_tells_who_lives_there(self):
        """Private houses: a letter each, no names and no numbers."""
        for h in self.houses:
            self.assertRegex(h["name"], r"^gs (house|garage|shed) [a-z]{1,2}$")
        text = "".join((AREA / f"{n}.json").read_text() for n in ("houses", "yards"))
        self.assertIsNone(re.search(r"\b\d+ (Carlisle|Hamilton|Amherst|College)", text))

    def test_the_streets_are_as_wide_as_the_scan_says(self):
        for name, at, along, wide in (
            ("gs Carlisle Road and Hamilton Terrace", (-354.0, -334.2), -13.3, 8.1),
            ("gs Amherst Place", (-370.0, -414.8), -13.7, 7.0),
            ("gs College Avenue", (-296.0, -365.0), 68.0, 8.2),
        ):
            ring = geom.expand(self.by_name[name]["ring"], True)
            a = math.radians(along + 90)
            hit = [
                sum(
                    geom.inside(ring, at[0] + d * k * 0.05 * math.cos(a),
                                at[1] + d * k * 0.05 * math.sin(a))
                    for k in range(1, 160)
                )
                for d in (1, -1)
            ]  # fmt: skip
            with self.subTest(name):
                self.assertAlmostEqual(sum(hit) * 0.05, wide, delta=0.4)

    def test_kerbs_are_straight_runs_and_true_arcs(self):
        for c in self.streets["curbs"]:
            path = c["path"]
            with self.subTest(c["name"]):
                turned = [p for p in path[1:-1] if len(p) == 3]
                self.assertEqual(len(turned), len(path) - 2, "a corner without an arc")
                self.assertTrue(all(3.9 <= p[2] <= 7.5 for p in turned))

    def test_a_wheelchair_can_cross_both_side_streets(self):
        """The walk on the west side of College Avenue meets each crosswalk with a ramp on either
        side: no kerb runs there."""
        ramps = [s for s in self.streets["strips"] if "ramp" in s["name"]]
        self.assertEqual(len(ramps), 5)
        for r in ramps:
            x, y = (sum(p[i] for p in r["centre"]) / len(r["centre"]) for i in (0, 1))
            for c in self.streets["curbs"]:
                for p, q in zip(c["path"], c["path"][1:], strict=False):
                    with self.subTest((r["name"], c["name"])):
                        self.assertGreater(away((x, y), p, q), 0.3)

    def test_every_drive_and_ramp_reaches_its_street(self):
        """One end lies on the street or on the apron at its kerb: no strip of lawn between them."""
        streets = [geom.expand(s["ring"], True) for s in self.streets["surfaces"]]
        aprons = [s["ring"] for s in self.yards["surfaces"] if "apron" in s["name"]]
        self.assertEqual(len(aprons), 8)
        walks = [s for s in self.streets["strips"] if "walk" in s["name"]]
        walks = [geom.ribbon(geom.expand(w["centre"], False), w["width"]) for w in walks]
        for ring in aprons:  # from the street's edge to the middle of the walk behind it
            for p in ring[:2]:
                self.assertTrue(any(geom.inside(s, *p[:2]) for s in streets), ring)
            for p in ring[2:]:
                self.assertTrue(any(geom.inside(w, *p[:2]) for w in walks), ring)
        rings = streets + aprons + walks
        for s in self.streets["strips"] + self.yards["strips"]:
            if "drive" not in s["name"] and "ramp" not in s["name"]:
                continue
            met = streets if "ramp" in s["name"] else rings
            ends = [s["centre"][0][:2], s["centre"][-1][:2]]
            with self.subTest(s["name"]):
                self.assertTrue(any(geom.inside(r, *e) for r in met for e in ends))

    def test_the_edge_shared_with_the_avenue_has_one_height(self):
        """The two areas lie 0.1 m apart: these streets have a vertex at each of their samples along
        that edge (`exact`), read from the avenue's built ground."""
        self.assertTrue(load("edge_heights")["exact"])
        own = load("edge_heights")["samples"]
        other = json.loads((SCRIPTED / "avenueground/edge_heights.json").read_text())["samples"]
        met = 0
        for x, y, z in own:
            near = [(math.dist((x, y), s[:2]), s[2]) for s in other]
            d, h = min(near)
            if d < 0.35 and -390 < x < -245:
                met += 1
                self.assertAlmostEqual(z, h, delta=0.12, msg=str((x, y)))
        self.assertGreater(met, 50)

    def test_the_walks_of_college_avenue_go_on_across_the_seam(self):
        avenue = json.loads((SCRIPTED / "avenueground/avenue.json").read_text(encoding="utf-8"))
        ring = json.loads((SCRIPTED / "avenueground/footprint.json").read_text(encoding="utf-8"))
        theirs = {s["name"]: s["centre"] for s in avenue["strips"]}
        ours = {s["name"]: s["centre"] for s in load("streets")["strips"]}
        for a, b in (
            ("av College Avenue south, west walk", "gs College Avenue west walk, north"),
            ("av College Avenue south, east walk", "gs College Avenue east walk"),
        ):
            start = ours[b][0]
            self.assertTrue(geom.inside(ring["footprint"], *start), b)  # it reaches over the seam
            line = theirs[a]
            self.assertLess(
                min(away(start, p[:2], q[:2]) for p, q in zip(line[:-1], line[1:], strict=True)),
                0.1,
            )

    def test_the_trees_stand_clear_of_roofs_and_streets(self):
        roofs = [h["ring"] for h in self.houses]
        roads = [geom.expand(s["ring"], True) for s in self.streets["surfaces"]]
        trees = load("trees")["points"]
        self.assertGreater(len(trees), 150)
        for t in trees:
            with self.subTest(t["name"]):
                self.assertFalse(any(geom.inside(r, *t["at"]) for r in roofs + roads))

    def test_the_crowns_close_over_the_yards_as_in_the_scan(self):
        """Tree cover over 4 m high lies on 48 % of the ground in the scan of 2023, over 2.6 m on
        54 %. A crown counts to four fifths of its reach, where nearly all of its leaves are."""
        ring = json.loads((AREA / "footprint.json").read_text(encoding="utf-8"))["footprint"]
        roofs = [h["ring"] for h in self.houses]
        crowns = []
        for t in load("trees")["points"]:
            room, _ = geom.tree_room(*t["at"], roofs, [])
            crowns.append((*t["at"], 0.8 * geom.tree_reach(t, 0.0, room)))
        x0, y0, x1, y1 = geom.bounds(ring)
        spots = [(x0 + 3 * i, y0 + 3 * j) for i in range(80) for j in range(80)]
        spots = [p for p in spots if p[0] < x1 and p[1] < y1 and geom.inside(ring, *p)]
        under = sum(any(math.dist(p, c[:2]) < c[2] for c in crowns) for p in spots)
        self.assertGreater(under / len(spots), 0.38)
        self.assertLess(under / len(spots), 0.55)

    def test_only_a_tall_tree_reaches_over_a_roof(self):
        """Its leaves must clear the eaves (tree_walls.mjs: at most 2 % of a tree under a roof)."""
        over = [t for t in load("trees")["points"] if t.get("over_roofs")]
        self.assertGreater(len(over), 20)
        for t in over:
            with self.subTest(t["name"]):
                self.assertGreater(t["height"], 13.0)


def away(at, p, q):
    dx, dy = q[0] - p[0], q[1] - p[1]
    k = ((at[0] - p[0]) * dx + (at[1] - p[1]) * dy) / (dx * dx + dy * dy)
    k = max(0.0, min(1.0, k))
    return math.dist(at, (p[0] + k * dx, p[1] + k * dy))


if __name__ == "__main__":
    unittest.main()
