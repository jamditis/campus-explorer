"""The way from the College of Communication and Media into Life Hall and the rooms behind it: the
offices, control rooms and studios of Broadcast and Media Operations
(blender/scripted/lifehallinside/interior.json) in the hollow blocks of lifehall/halls.json."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "places"), str(ROOT / "blender" / "scripted")]

import build_indoor  # noqa: E402
import geom  # noqa: E402
import massing  # noqa: E402
import rooms  # noqa: E402
from facade import blocks  # noqa: E402
from facade.lines import frame  # noqa: E402
from indoors import AREAS, bodies, floors, over, uv, walk, xy  # noqa: E402
from lifehall import halls  # noqa: E402

FLOOR = 137.55
HALLS = json.loads((AREAS / "lifehall" / "halls.json").read_text())["buildings"][0]
HOLLOW = [b for b in HALLS["blocks"] if "hollow" in b]


def shell_walls():
    """The walls that stay of Life Hall and of the College where the two meet, as bodies."""
    at, out = frame(HALLS), []
    for b in HOLLOW:
        for key, faces in halls.hollow(b, HALLS["windows"]):
            if len(faces) == 6 and key in ("wall", "white"):  # a box: its lid and its foot
                lid, foot = faces[-2], faces[-1]
                ring = [at(*p)[:2] for p in lid]
                out.append((b["label"], ring, foot[0][2], lid[0][2]))
    main = json.loads((AREAS / "ccom" / "ccom_shell.json").read_text())["buildings"]
    main = next(b for b in main if b["name"] == "CCOM_main")
    ring, opened = main["ring"], massing.edge_openings(main["ring"], main["openings"])
    for k in (8, 9):  # the College's north wall beside Life Hall, and its east side there
        (x0, y0), (x1, y1) = ring[k], ring[k + 1]
        long = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        ends = [0.0, *(s for o in sorted(opened[k]) for s in o[:2]), long]
        parts = [(a, b, 133.0, 147.0) for a, b in zip(ends[::2], ends[1::2], strict=True)]
        parts += [(a, b, z1, 147.0) for a, b, _z0, z1 in opened[k]]
        for a, b, z0, z1 in parts:
            piece = dict(
                p=(x0 + (x1 - x0) * a / long, y0 + (y1 - y0) * a / long),
                q=(x0 + (x1 - x0) * b / long, y0 + (y1 - y0) * b / long),
                t=0.02, z0=z0, z1=z1,
            )  # fmt: skip
            out.append(("CCOM_main", [c[:2] for c in rooms.box(piece)[:4]], z0, z1))
    return out


class Inside(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.floors = floors("lifehallinside")
        cls.own = bodies(cls.floors)
        cls.bodies = cls.own + bodies(floors("ccom")[:1]) + shell_walls()

    def go(self, *points):
        self.assertAlmostEqual(walk(self.bodies, FLOOR, *points), FLOOR, 1)

    def test_the_corridor_leads_from_the_college_to_the_studios(self):
        """Past the restrooms, by the pair of doors, east, and north between the studios."""
        self.go((1.5, 28.3), (21.2, 28.3), (21.2, 57.4))

    def test_every_studio_and_control_room_is_open_to_the_corridor(self):
        for v, west, east in ((36.9, 17.0, 26.0), (48.25, 17.5, 26.0), (34.7, 18.6, 23.6)):
            self.go((21.2, v), (west, v))
            self.go((21.2, v), (east, v))

    def test_no_way_leads_past_the_floor(self):
        """From the corridor into every room at knee to shoulder height: wherever one gets, there is
        a floor. (The end of control room A was open to the storey beside it.)"""
        cell, solid = 0.1, set()
        for _name, ring, z0, z1 in self.bodies:
            if z0 > FLOOR + 1.4 or z1 < FLOOR + 0.5:
                continue
            us, vs = zip(*(uv(p) for p in ring), strict=True)
            for i in range(math.floor(min(us) / cell) - 1, math.ceil(max(us) / cell) + 2):
                for j in range(math.floor(min(vs) / cell) - 1, math.ceil(max(vs) / cell) + 2):
                    at = xy(i * cell, j * cell)
                    if geom.inside(ring, *at) or (
                        min(build_indoor._seg_dist(*at, *e) for e in rooms._edges(ring)) < 0.08
                    ):
                        solid.add((i, j))
        ground = [b[1] for b in self.bodies if re.search("_floor_|_slab", b[0]) and b[3] < 137.6]
        todo, seen = [(212, 283)], {(212, 283)}
        while todo:
            i, j = todo.pop()
            at = xy(i * cell, j * cell)
            self.assertTrue(any(over(r, *at) for r in ground), (i * cell, j * cell))
            for next_ in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                own = next_[0] > 92 and next_[1] > 133 or next_[1] > 354  # not the College's
                if own and next_ not in seen and next_ not in solid:
                    seen.add(next_)
                    todo.append(next_)
        for u, v in ((34.0, 34.8), (10.2, 34.8), (38.5, 41.0), (6.0, 55.0), (33.0, 16.0)):
            self.assertTrue((round(u / cell), round(v / cell)) in seen, (u, v))

    def test_the_offices_open_to_the_corridor(self):
        self.go((13.25, 28.3), (13.25, 26.2), (11.6, 26.2))
        self.go((13.25, 28.3), (13.25, 22.6), (15.2, 22.6))
        self.go((20.2, 28.3), (20.2, 26.3), (21.9, 26.3))
        self.go((24.85, 28.3), (24.85, 25.9))
        self.go((25.5, 29.0), (28.8, 29.0), (31.0, 28.6))

    def test_five_doors_lead_from_the_lounge_into_the_south_rooms(self):
        """Each with free floor before it: no sofa stands in the way."""
        for u in (11.0, 12.35, 17.85, 21.15, 28.7):
            self.go((u, 11.5), (u, 15.0))

    def test_the_south_rooms_end_at_a_wall_from_end_to_end(self):
        """At the east end the room was open to the hollow behind it."""
        south = [b for b in self.own if "row_S" in b[0] and b[2] < 140.0 < b[3]]
        for k in range(249):
            at = xy(9.95 + k * 0.1, 13.79)
            self.assertTrue(any(geom.inside(b[1], *at) for b in south), k)

    def test_the_lounge_shows_no_wall_of_life_hall(self):
        """Life Hall's wall stands in the plane of the lounge's east wall: outside the College's
        ring, so it took the light of the open air, a grey strip in the room."""
        labels = {b["label"] for b in HALLS["blocks"]}
        for k in range(11):
            for step in range(100):
                at = xy(30.6 + step * 0.01, 12.4 + k * 0.1)
                here = {b[0] for b in self.bodies if b[2] < 139.5 < b[3] and geom.inside(b[1], *at)}
                if here:
                    break
            self.assertTrue(here, k)
            self.assertFalse(here & labels, (k, step, here))

    def test_every_room_is_on_the_college_s_graph(self):
        """A route to a studio leads through the College's own doors."""
        plan = json.loads((AREAS / "ccom" / "interior.json").read_text())
        part = json.loads((AREAS / "lifehallinside" / "interior.json").read_text())
        self.assertEqual(part["part_of"], "ccom")
        doors = [dict(id="lobby", building="ccom", at=(-20.6, 7.0), z=137.55)]
        places = json.loads((ROOT / "viewer" / "places.json").read_text())["places"]
        graph = build_indoor.building("ccom", plan, doors, places, self.floors)
        found = {r["name"]: r["door"] for r in graph["rooms"]}
        for r in [r for f in self.floors for r in f["rooms"]]:
            self.assertTrue(found[r["number"]], r["number"])

    def test_the_rooms_stand_inside_the_shell_and_under_its_lids(self):
        """Nothing of the inside shows on the outside, or in the storey over it."""
        at = frame(HALLS)
        hollow = [([at(*p, 0)[:2] for p in halls.outline(b)], *b["hollow"]["z"]) for b in HOLLOW]
        for name, ring, z0, z1 in self.own:
            if re.search("floor|jamb|head", name):
                continue
            for x, y in ring:
                room = [h for h in hollow if geom.inside(h[0], x, y)]
                self.assertTrue(room, (name, uv((x, y))))
                self.assertGreaterEqual(z0, room[0][1], name)
                self.assertLessEqual(z1, room[0][2] + 0.001, (name, uv((x, y))))

    def test_furniture_stands_in_no_wall_and_in_no_door(self):
        for f in self.floors:
            walls = [
                p
                for w in f["walls"]
                for p in rooms.run_pieces(w, f["floor"], f["ceiling"], [], f["inside"])
                if p["z0"] < f["floor"] + 0.5
            ]
            doors = [(o["at"], o["to"]) for w in f["walls"] for o in w.get("openings", [])]
            for i in f["items"]:
                if "boxes" not in i or re.search("_(floor|light)_", i["name"]):
                    continue
                for ring, z0, _z1 in rooms.copies(i):
                    if z0 > f["floor"] + 2.0:
                        continue
                    for x, y in ring:
                        for w in walls:
                            gap = build_indoor._seg_dist(x, y, w["p"], w["q"]) - w["t"] / 2
                            self.assertGreater(gap, -0.03, (i["name"], uv((x, y))))
                        for a, b in doors:
                            gap = build_indoor._seg_dist(x, y, a, b)
                            self.assertGreater(gap, 0.45, (i["name"], uv((x, y))))

    def test_no_tree_grows_into_the_rooms(self):
        """The crown of a tree beside the block ends at its wall: leaves hung in the film studio."""
        at, near = frame(HALLS), 0
        rings = [[at(*p, 0)[:2] for p in halls.outline(b)] for b in HOLLOW]
        for plan in AREAS.glob("*/*.json"):
            points = json.loads(plan.read_text())
            points = points.get("points", []) if isinstance(points, dict) else []
            for p in points:
                if p.get("kind") != "tree" or "crown" not in p or p.get("skip"):
                    continue
                room = min(geom.line_distance(r, *p["at"], True) for r in rings)
                near += room < 10
                self.assertLess(p["crown"] / 2, room + 0.05, (plan.name, p["name"]))
        self.assertTrue(near)

    def test_no_other_area_s_rule_takes_the_rooms_out_of_their_tiles(self):
        names = [i["name"] for f in self.floors for i in f["items"] + f["walls"] + f["slabs"]]
        checked = 0
        for plan in AREAS.glob("*/footprint.json"):
            for rule in json.loads(plan.read_text()).get("supersede", {}).get("volumes", []):
                if not rule.get("scripted") or "ring" not in rule:
                    continue
                ring = [tuple(p[:2]) for p in rule["ring"]]
                if any(geom.inside(ring, *r["at"]) for f in self.floors for r in f["rooms"]):
                    checked += 1
                    for name in names:
                        kept = any(re.search(k, name) for k in rule.get("keep", ()))
                        self.assertTrue(kept, (plan.parent.name, rule["name"], name))
        self.assertTrue(checked)

    def test_the_hollow_has_walls_all_round(self):
        """Where a side of a hollow block has no wall, another block stands on its other side."""
        rings = {b["label"]: halls.outline(b) for b in HALLS["blocks"]}
        for b in HOLLOW:
            ring, (z0, z1), walls = rings[b["label"]], b["hollow"]["z"], {}
            for s in b["hollow"]["sides"]:
                s = s if isinstance(s, dict) else {"side": s}
                line, long = blocks.side(ring, s["side"])
                a = sorted(line.reach(p)[0] for p in s["at"]) if "at" in s else (0.0, long)
                walls.setdefault(s["side"], []).append((*a, *s.get("z", (z0, z1))))
            for k in range(len(ring)):
                line, long = blocks.side(ring, k)
                n = max(2, round(long / 0.5))
                for a in (0.05 + (long - 0.1) * i / n for i in range(n + 1)):
                    for z in (z0 + 0.05, (z0 + z1) / 2, z1 - 1.2, z1 - 0.05):
                        if any(w[0] <= a <= w[1] and w[2] <= z <= w[3] for w in walls.get(k, ())):
                            continue
                        there = [
                            o["label"]
                            for o in HALLS["blocks"]
                            if o["label"] != b["label"]
                            and o["z"][0] < z < o.get("roof", o["z"][1])
                            and geom.inside(rings[o["label"]], *line.at(a, -0.05))
                        ]
                        self.assertTrue(there, (b["label"], k, round(a, 1), round(z, 1)))


if __name__ == "__main__":
    unittest.main()
