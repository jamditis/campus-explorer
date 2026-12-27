"""The glazed link between the College of Communication and Media and Morehead Hall: one walks in
from the terrace and on to both floors of the College (blender/scripted/ccomlink/interior.json, its
shell in ccom/roofs.json)."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "places"), str(ROOT / "blender" / "scripted")]

import build_indoor  # noqa: E402  (puts blender/scripted on the path)
import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
import rooms  # noqa: E402
import terrain  # noqa: E402
from ccom import link  # noqa: E402
from facade.lines import frame  # noqa: E402
from indoors import bodies, floors, uv, walk, xy  # noqa: E402

AREAS = ROOT / "blender" / "scripted"
TERRACE, FLOOR_1, FLOOR_2, UPPER = 136.03, 137.55, 141.85, 140.2
SHELL = next(
    b
    for b in json.loads((AREAS / "ccom" / "roofs.json").read_text())["buildings"]
    if b["name"] == "link"
)


class Link(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.floors = floors("ccomlink")
        cls.bodies = bodies(cls.floors) + bodies(floors("ccom"))

    def test_the_hallway_leads_from_the_terrace_to_both_floors_of_the_college(self):
        """In by the pair of doors, along the hallway, up the steps at its east end."""
        end = walk(
            self.bodies, TERRACE, (-18.0, -23.8), (-8.4, -23.8), (-8.4, -19.6), (-5.2, -19.6)
        )
        self.assertAlmostEqual(end, FLOOR_1, 2)
        self.assertAlmostEqual(walk(self.bodies, end, (-5.2, -19.6), (1.0, -19.0)), FLOOR_1, 2)
        end = walk(self.bodies, UPPER, (-17.0, -23.8), (-8.4, -23.8), (-8.4, -19.6), (-5.2, -19.6))
        self.assertAlmostEqual(end, FLOOR_2, 2)

    def test_the_stair_hall_leads_from_the_terrace_to_both_floors(self):
        """In by the single door, up to floor 1, and from there two flights to floor 2."""
        up = walk(
            self.bodies, TERRACE, (-18.0, -18.6), (-16.4, -18.6), (-16.4, -20.0), (-12.3, -20.0)
        )
        self.assertAlmostEqual(up, FLOOR_1, 2)
        on = [(-12.3, -20.0), (-10.0, -20.0), (-10.0, -18.6), (-5.2, -18.6)]
        self.assertAlmostEqual(walk(self.bodies, up, *on), FLOOR_1, 2)
        flights = [(-12.3, -20.0), (-12.3, -18.7), (-16.8, -18.7), (-16.8, -20.0), (-10.0, -20.0)]
        top = walk(self.bodies, up, *flights)
        self.assertAlmostEqual(top, FLOOR_2, 2)
        self.assertAlmostEqual(walk(self.bodies, top, (-10.0, -20.0), *on[2:]), FLOOR_2, 2)

    def test_every_step_is_an_even_one(self):
        for name, height in (
            ("stair_up_", 0.1654), ("stair_on_", 0.1654), ("stair_down_", 0.1689),
            ("F1_well_steps", 0.152), ("F2_well_steps", 0.165),
        ):  # fmt: skip
            made = [i for f in self.floors for i in f["items"] if name in i["name"]]
            self.assertTrue(made, name)
            for i in made:
                tops = [c[2] for c in rooms.copies(i)]
                for a, b in zip(tops, tops[1:], strict=False):
                    self.assertAlmostEqual(abs(b - a), height, 3, i["name"])

    def test_morehead_hall_is_on_the_right_and_the_lifts_on_the_left(self):
        lifts = [i for f in self.floors for i in f["items"] if "_steel_" in i["name"]]
        self.assertEqual(len(lifts), 2)  # one object a floor
        for f, z in zip(self.floors, (TERRACE, UPPER), strict=True):
            wood = [
                c for i in f["items"] if i["kind"] == "wood" for c in rooms.copies(i)
                if abs(c[1] - z) < 0.05
            ]  # fmt: skip
            mids = [uv([sum(p[k] for p in r) / 4 for k in (0, 1)]) for r, *_ in wood]
            self.assertEqual(len([m for m in mids if m[1] < -25.0]), 2)  # its pair of doors
            self.assertEqual(len([m for m in mids if -23.0 < m[1] < -22.0]), 1)  # room 1000

    def test_the_doors_on_the_terrace_swing(self):
        (swing,) = self.floors[0]["swing_doors"]
        self.assertIs(swing["inner"], False)  # they are entrances
        doors, at = swing["doors"], frame(SHELL)
        self.assertEqual(doors["plan"], "ccomlink")
        self.assertEqual([d["pair"] for d in doors["leaves"]], ["A", "B", "B"])
        g, bar = SHELL["glass"], SHELL["glass"]["bar"] / 2
        gaps = [(g["s"][0] + 2 * bar, g["posts"][0] - bar)]
        gaps.append((g["posts"][4] + bar, g["posts"][-1] - bar))
        for d in doors["leaves"]:
            a, b = (math.dist(d[k], at(0.0, SHELL["u"][0], 0)[:2]) for k in ("at", "to"))
            low, high = gaps[d["pair"] == "B"]
            self.assertGreater(min(a, b), low)
            self.assertLess(max(a, b), high)
        self.assertAlmostEqual(doors["z0"], TERRACE, delta=0.03)
        self.assertLess(doors["z1"] - 0.1, g["head"] - bar)

    def test_nothing_of_the_shell_stands_in_the_rooms(self):
        """The block behind the glass was a solid mass."""
        made = {lab: p for lab, p, _ in link.parts(SHELL)}
        rings = [r for p in made.values() for key, rs in p if key != "glass" for r in rs]
        (s0, s1), (u0, u1) = SHELL["s"], SHELL["u"]
        for s in (s0 + 0.9, 26.5, 28.0, 30.0, s1 - 0.5):
            for z in (136.5, 138.0, 139.0, 141.0, 142.5):
                hits = [
                    r[0][1]
                    for r in rings
                    if max(p[1] for p in r) - min(p[1] for p in r) < 1e-6
                    and geom.inside([(p[0], p[2]) for p in r], s, z)
                ]
                self.assertEqual([h for h in hits if u0 + 0.4 < h < u1 - 0.35], [], (s, z))

    def test_the_roof_is_closed(self):
        made = {lab: p for lab, p, _ in link.parts(SHELL)}
        flat = [
            r
            for p in made.values()
            for key, rs in p
            if key == "wall"
            for r in rs
            if max(q[2] for q in r) - min(q[2] for q in r) < 1e-6 and r[0][2] > 143.0
        ]
        for i in range(37):
            for j in range(50):
                s, u = 24.95 + 0.2 * i, 3.6 + 0.217 * j
                self.assertTrue(any(geom.inside([q[:2] for q in r], s, u) for r in flat), (s, u))

    def test_the_college_s_rules_leave_the_link_in_its_own_tile(self):
        """The rule that takes the College's rooms out of the tiles of other areas emptied the
        link's tile too: its names begin like the College's."""
        rules = json.loads((AREAS / "ccom" / "footprint.json").read_text())["supersede"]["volumes"]
        rules = [r for r in rules if r.get("scripted")]
        self.assertTrue(rules)
        names = [i["name"] for f in self.floors for i in f["items"] + f["walls"] + f["slabs"]]
        for rule in rules:
            for name in [*names, "DOOR_ccomlink_A1", "SW_DOOR_ccomlink_A1"]:
                self.assertTrue(any(re.search(k, name) for k in rule["keep"]), (rule["name"], name))
            for name in ("SW_CCOM_F1_floor", "SW_CCOM_link", "SW_adopt_x", "DOOR_ccom_A1"):
                self.assertFalse(any(re.search(k, name) for k in rule["keep"]), name)

    def test_no_table_stands_at_the_head_of_the_steps(self):
        """The main model's first table in the south corridor stood over the steps to floor 1."""
        taken = json.loads((AREAS / "ccom" / "adopt.json").read_text())["adopt"]["groups"]
        names = [n for g in taken for n in g["objects"]]
        self.assertEqual([n for n in names if re.match(r"dd_SOUTH0_[a-z]+_0_", n)], [])
        self.assertTrue([n for n in names if re.match(r"dd_SOUTH0_[a-z]+_6_", n)])

    def test_the_rooms_stand_inside_the_shell(self):
        at = frame(SHELL)
        (s0, s1), (u0, u1) = SHELL["s"], SHELL["u"]
        ring = [at(s, u, 0)[:2] for s, u in ((s0, u0), (s1, u0), (s1, u1), (s0, u1))]
        for f in self.floors:
            for name, r, _low, _high in bodies([f]):
                if "_well_" in name:  # the steps go on into the College's corridor
                    continue
                for p in r:
                    near = min(build_indoor._seg_dist(*p, *e) for e in rooms._edges(ring))
                    self.assertTrue(geom.inside(ring, *p) or near < 0.05, (name, uv(p)))

    def test_a_route_leads_to_room_1000(self):
        grid = build_indoor.Grid([p for f in self.floors for p in f["outline"]])
        blocks = [b for f in self.floors for b in f["blocks"]]
        mask = build_indoor.walkable(self.floors[0], grid, True, blocks)
        lab, _sizes = build_indoor._components(grid, mask)
        cells = [
            build_indoor.nearest_cell(grid, mask, *xy(*p), reach=0.6)
            for p in ((-17.6, -23.8), uv(self.floors[0]["rooms"][0]["at"]), (-8.4, -23.5))
        ]
        self.assertNotIn(None, cells)
        self.assertEqual(len({lab[c] for c in cells}), 1)

    def test_no_old_ground_inside_a_building_pulls_on_the_terrace(self):
        """The paving meets a neighbour's ground at the footprint's edge. Before the link's doors
        that edge runs along walls: the old terrain behind them is no neighbour."""
        lay = {"free_edges": []}
        area = json.loads((AREAS / "quads" / "footprint.json").read_text())
        for e in area["free_edges"]:
            lay["free_edges"].append(geom.expand(e["ring"], True))
        edge = json.loads((AREAS / "quads" / "edge_heights.json").read_text())
        for v in (-18.5, -21, -23.8, -25.2):
            x, y = xy(-19, v)
            pull = [
                s
                for s in edge["samples"]
                if math.dist((x, y), s[:2]) < terrain.REACH and layout.meets_neighbour(lay, *s[:2])
            ]
            self.assertEqual(pull, [], f"v {v}")

    def test_the_terrace_comes_up_to_the_doors_without_a_bump(self):
        """Level along the doors, just under their sill; behind that an even fall to the plaza."""
        ground = json.loads((AREAS / "quads" / "college_front.json").read_text())
        paving = next(s for s in ground["surfaces"] if s["name"] == "cf paving before the link")
        self.assertIn("field", paving, "the raw scan stands higher than the sill, then dips")
        level = court_steps.Field(ground["fields"][paving["field"]])

        def at(u, v):
            return float(level(*xy(u, v))[0])

        for v in (-17.9, -19, -20, -21, -22, -23, -24, -25, -25.4):
            line = [at(-18.3 - 0.5 * i, v) for i in range(21)]
            for z in line[:3]:
                self.assertTrue(TERRACE - 0.02 <= z <= TERRACE + 0.02, (v, round(z, 3)))
            for a, b, c in zip(line, line[1:], line[2:], strict=False):
                self.assertLess(abs(a - 2 * b + c), 0.006, (v, "a bump"))
                self.assertLess(abs(a - b) / 0.5, 0.04, (v, "too steep"))


if __name__ == "__main__":
    unittest.main()
