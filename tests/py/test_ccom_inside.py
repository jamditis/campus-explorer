"""The inside of the College of Communication and Media as Joe's two floor signs show it: one can
walk to every room, the floors stand over each other, and the newsroom's desks and the Presentation
Hall face the way they do in the building (blender/scripted/ccom/interior.json)."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_indoor  # noqa: E402  (puts blender/scripted on the path)
import geom  # noqa: E402
import rooms  # noqa: E402

AREA = ROOT / "blender" / "scripted" / "ccom"
TURN = math.radians(13.66)  # the building's own axes: u along its south wall, v along its west wall
NOT_BUILT = {"1000"}  # the block in Morehead Hall's shell


def uv(p):
    c, s = math.cos(TURN), math.sin(TURN)
    return c * p[0] - s * p[1], s * p[0] + c * p[1]


def middle(ring):
    pts = [uv(p) for p in ring]
    return tuple(sum(p[k] for p in pts) / len(pts) for k in (0, 1))


def door(o):
    """The middle and the width of a door's opening."""
    a, b = uv(o["at"]), uv(o["to"])
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b)


class Inside(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        plan = json.loads((AREA / "interior.json").read_text())
        cls.raw = plan["interiors"]
        cls.floors = sorted(build_indoor.rough.expand(plan), key=lambda f: f["level"])
        cls.grid = build_indoor.Grid([p for f in cls.floors for p in f["outline"]])
        blocks = [b for f in cls.floors for b in f["blocks"]]
        cls.masks = [
            build_indoor.walkable(f, cls.grid, k == 0, blocks) for k, f in enumerate(cls.floors)
        ]

    def parts(self, floor, name):
        return [i for i in self.floors[floor]["items"] if name in i["name"]]

    def test_every_room_can_be_walked_to(self):
        for f, mask in zip(self.floors, self.masks, strict=True):
            lab, sizes = build_indoor._components(self.grid, mask)
            main = max(range(len(sizes)), key=sizes.__getitem__)
            for r in f["rooms"]:
                if r["number"] in NOT_BUILT:
                    continue
                cell = build_indoor.nearest_cell(self.grid, mask, *r["at"], reach=0.3)
                self.assertIsNotNone(cell, f"{r['number']} stands in a wall or on furniture")
                self.assertEqual(lab[cell], main, f"{r['number']} has no way in")

    def test_the_lobby_is_open_to_the_corridor_beside_the_newsroom(self):
        """A wall used to close it, on both floors."""
        for k, mask in enumerate(self.masks):
            for v in (3.4, 0.0, -8.0, -16.0):
                c, s = math.cos(TURN), math.sin(TURN)
                at = (c * -1.9 + s * v, -s * -1.9 + c * v)
                self.assertIsNotNone(
                    build_indoor.nearest_cell(self.grid, mask, *at, reach=0.3), (k + 1, v)
                )

    def test_the_offices_over_the_newsroom_stand_on_the_ones_below(self):
        """Their glass fronts were 1.3 m apart."""
        fronts = []
        for f, name in zip(self.floors, ("stack_front_glazed", "stack_W_glazed"), strict=True):
            (w,) = [w for w in f["walls"] if name in w["name"]]
            fronts.append(uv(w["path"][0])[0])
        self.assertAlmostEqual(*fronts, 2)

    def test_the_desks_open_to_the_anchor_desk(self):
        (desk,) = [s for s in self.raw[0]["fitout"] if s["kind"] == "u_desk"]
        toward = uv([math.cos(math.radians(desk["face"])), math.sin(math.radians(desk["face"]))])
        self.assertAlmostEqual(toward[0], 0, 3)
        self.assertAlmostEqual(toward[1], -1, 3)  # the set stands at the room's south end

    def test_the_hall_looks_north_to_its_stage_and_screen(self):
        (screen,) = self.parts(0, "hall_screen_UNV")
        (seats,) = self.parts(0, "hall_seat_UNV")
        rows = [middle(b[0])[1] for b in seats["boxes"]]
        self.assertGreater(len(rows), 180)
        self.assertGreater(middle(screen["boxes"][0][0])[1], max(rows) + 5)

    def test_routes_go_round_the_lounge_s_furniture(self):
        """It comes from the main model, so only these marks tell the routes that it is there."""
        marks = [b for b in self.floors[1]["blocks"] if b["kind"] == "furniture"]
        self.assertGreater(len(marks), 5)
        for b in marks:
            self.assertTrue(b["open"], "nothing is built from a mark")
            j, i = self.grid.cell(*(sum(p[k] for p in b["ring"]) / len(b["ring"]) for k in (0, 1)))
            self.assertFalse(self.masks[1][j * self.grid.nx + i], b["name"])

    def test_both_floors_have_the_same_stair_and_lift(self):
        cores = ("stair", "lift")
        one, two = ({b["name"] for b in f["blocks"] if b["kind"] in cores} for f in self.floors)
        self.assertLessEqual(two, one)
        self.assertEqual(sum(b["kind"] == "stair" for b in self.floors[1]["blocks"]), 2)
        slab = self.floors[1]["slabs"][0]["ring"]
        (stair,) = [b for b in self.floors[1]["blocks"] if "NE_stair" in b["name"]]
        mid = [sum(p[k] for p in stair["ring"]) / 4 for k in (0, 1)]
        self.assertFalse(geom.inside(slab, *mid), "floor 2 has no opening for the stair")

    def test_the_stair_climbs_a_whole_floor_in_even_steps(self):
        tops = []
        for name in ("NE_stair_low", "NE_stair_high"):
            (flight,) = self.parts(0, name)
            tops += [z1 for _r, _z0, z1 in rooms.copies(flight)]
        tops += [self.parts(0, "NE_stair_landing")[0]["z1"]]
        tops = sorted([137.55, *tops, 141.85])
        steps = [b - a for a, b in zip(tops, tops[1:], strict=False)]
        self.assertLess(max(steps) - min(steps), 0.005)
        self.assertLess(max(steps), 0.18)

    def test_furniture_keeps_clear_of_the_doors(self):
        """No desk or cabinet stands in a door's opening."""
        for f in self.floors:
            for w in f["walls"]:
                for o in w.get("openings", []):
                    if o.get("shut"):
                        continue
                    mid, _width = door(o)
                    for i in f["items"]:
                        if "boxes" not in i or re.search("_(floor|light)_", i["name"]):
                            continue
                        for ring, z0, z1 in rooms.copies(i):
                            if z1 < f["floor"] + 0.1 or z0 > f["floor"] + 2.0:
                                continue
                            near = math.dist(middle(ring), mid)
                            self.assertGreater(near, 0.45, f"{i['name']} in {w['name']}")

    def test_furniture_stands_in_no_wall(self):
        for f in self.floors:
            keep = [k["ring"] for k in f["keep_out"]]
            walls = [
                p
                for w in f["walls"]
                for p in rooms.run_pieces(w, f["floor"], f["ceiling"], keep, f["inside"])
                if p["z0"] < f["floor"] + 0.5
            ]
            for i in f["items"]:
                if "boxes" not in i or re.search("_(floor|light|hall)_", i["name"]):
                    continue
                for ring, z0, _z1 in rooms.copies(i):
                    if z0 > f["floor"] + 2.0:
                        continue
                    for x, y in ring:
                        for w in walls:
                            gap = build_indoor._seg_dist(x, y, w["p"], w["q"]) - w["t"] / 2
                            self.assertGreater(gap, -0.03, (i["name"], uv((x, y))))


if __name__ == "__main__":
    unittest.main()
