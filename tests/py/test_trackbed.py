"""The railway's bed, its overhead line and the drive beside it (blender/scripted/trackbed): the
bed lies under the rails the trains follow, nothing stands in their way, the drive goes through."""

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

AREA = SCRIPTED / "trackbed"
RAILS = {"east": "outMain", "west": "inYard"}  # viewer/tracks.json: the route on each track


def plan(file, style):
    parts = json.loads((AREA / file).read_text())["buildings"]
    return next(b for b in parts if b["style"] == style)


def route(name):
    """The rail tops of a route of the trains, in model metres: [x, y, z]."""
    r = json.loads((ROOT / "viewer/tracks.json").read_text())["routes"][name]
    pts = r["points"]
    if not isinstance(pts[0], list):
        pts = [pts[i : i + 3] for i in range(0, len(pts), 3)]
    return [(x, -z, y) for x, y, z in pts]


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
        cls.plan = plan("bed.json", "track_bed")
        cls.lines = {k: [p for p in route(v) if p[0] > -450] for k, v in RAILS.items()}

    def test_it_follows_the_rails_the_trains_run_on(self):
        for side, line in self.lines.items():
            for x, y, z in self.plan[side]:
                d, top = nearest(line, x, y)
                self.assertLess(d, 0.25, (side, x, y))
                self.assertAlmostEqual(z, top, delta=0.04, msg=(side, x, y))

    def test_the_gravel_is_one_bed_a_hand_under_the_rail_tops(self):
        verts, faces = bed.surface(self.plan)
        n = len(self.plan["east"])
        self.assertEqual(len(verts), 9 * n + 18)  # and the faces that close the two ends
        for row in bed.rows(self.plan):
            across = [math.dist(p[:2], q[:2]) for p, q in zip(row, row[1:], strict=False)]
            self.assertGreater(min(across), 0.05)
            self.assertLess(row[0][2], row[1][2])  # the toes go down under the ground
            self.assertLess(row[-1][2], row[-2][2])
        for drop in self.plan["drop"]:
            self.assertTrue(-0.25 < drop < -0.09)
        for f in (f for f in faces if max(f) < 9 * n):  # wound to face up
            (ax, ay, _), (bx, by, _), (cx, cy, _) = (verts[i] for i in f[:3])
            self.assertGreater((bx - ax) * (cy - ay) - (by - ay) * (cx - ax), 0)

    def test_the_gravel_is_open_only_under_the_platform_not_beside_its_ramp(self):
        verts, faces = bed.surface(self.plan)
        rings = [[verts[i][:2] for i in f] for f in faces]
        # both sides of the ramp at the platform's south end, and a point under the platform
        for (x, y), gravel in (
            ((-40.5, 973.9), True),
            ((-45.0, 975.0), True),
            ((-24.9, 1086.1), False),
        ):
            self.assertEqual(any(geom.inside(r, x, y) for r in rings), gravel, (x, y))

    def test_no_slit_opens_where_a_bank_begins_right_at_the_gravel(self):
        """East of the tracks at y 263 the ground stands over the gravel's shoulder: the bed goes
        up to it there, and no row leaves its foot under the ground's edge."""
        rows = bed.rows(self.plan)
        bank = [r for r in rows if 258 < r[7][1] < 272]
        self.assertGreaterEqual(len(bank), 3)
        self.assertGreater(max(r[7][2] - r[6][2] for r in bank), 0.08)

    def test_the_ties_lie_level_under_the_rails(self):
        got = bed.ties(self.plan)
        self.assertGreater(len(got), 4000)
        for _, corners in got[::7]:
            x = sum(p[0] for p in corners) / 4
            y = sum(p[1] for p in corners) / 4
            z = sum(p[2] for p in corners) / 4
            under = min(
                (d, top - z) for d, top in (nearest(line, x, y) for line in self.lines.values())
            )
            self.assertTrue(0.05 < under[1] < 0.3, (x, y, under))
            self.assertLess(under[0], 2.6)

    def test_it_comes_out_of_the_ground_in_the_south(self):
        """The area before it ends in gravel that covers its ties: the bed rises from under that
        gravel, and the ties come out one by one."""
        first, second = bed.rows(self.plan)[:2]
        for (_, _, low), (_, _, high) in list(zip(first, second, strict=True))[2:-2]:
            self.assertLess(low, high)  # the shoulders and what lies between them
        self.assertLess(max(p[2] for p in first), 116.55)
        south = min(sum(p[1] for p in c) / 4 for _, c in bed.ties(self.plan))
        self.assertGreater(south, -57)
        self.assertLess(south, -48)

    def test_the_older_rails_and_wires_stay(self):
        area = json.loads((AREA / "footprint.json").read_text())
        rule = next(v for v in area["supersede"]["volumes"] if v["name"] == "tb_old_bed_and_masts")
        keep = [re.compile(k) for k in rule["keep"]]

        def stays(name):
            return any(k.search(name) for k in keep)

        for name in ("Rail 0 (Montclair Line)", "Contact wire 0", "NJT_CometV_trailer", "Tree_Oak"):
            self.assertTrue(stays(name), name)
        for name in ("Rail ties (concrete, 0.61 m)", "Ballast 3 (Montclair Line)"):
            self.assertFalse(stays(name), name)
        self.assertFalse(stays("Catenary_Pole_WideFlange_NJT"))


class Line(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = plan("line.json", "overhead_line")
        cls.lines = [[p for p in route(v) if p[0] > -450] for v in RAILS.values()]

    def test_no_post_or_wall_stands_in_a_trains_way(self):
        for (x, y, _), _, _ in self.plan["posts"]:
            self.assertGreater(min(nearest(line, x, y)[0] for line in self.lines), 2.2, (x, y))
        wall = plan("line.json", "track_wall")["line"]
        for x, y, foot, top in wall:
            self.assertGreater(min(nearest(line, x, y)[0] for line in self.lines), 3.0)
            self.assertGreater(top, foot + 1)
        self.assertGreater(max(top - foot for _, _, foot, top in wall), 4)

    def test_the_beams_and_arms_leave_room_for_the_wire(self):
        """The contact wire hangs 5.56 m over the rails (viewer/trains.js)."""
        for p, q, *_ in self.plan["beams"]:
            for x, y, z in (p, q):
                self.assertGreater(z - min(nearest(ln, x, y) for ln in self.lines)[1], 6.5)
        for p, q, _ in self.plan["rods"]:
            for x, y, z in (p, q):
                self.assertGreater(z - min(nearest(ln, x, y) for ln in self.lines)[1], 5.6)

    def test_the_portals_stand_where_the_scan_has_them(self):
        feet = [foot[:2] for foot, _, _ in self.plan["posts"]]
        self.assertEqual(len(feet), 16 * 2 + 2 * 4 + 24)
        self.assertEqual(len(self.plan["grates"]), 2)  # the two signal gantries' walkways
        for x, y in ((-105, 758), (-85, 810), (-420, -58)):  # photographs from the air, the ortho
            self.assertLess(min(math.dist((x, y), f) for f in feet), 12)


class Drive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(AREA)
        cls.marks = json.loads((AREA / "drive.json").read_text())["markings"]
        cls.curbs = [c["line"] for c in cls.lay["curbs"]]

    def top(self, x, y):
        found = [s for s in self.lay["surfaces"] if geom.inside(s["ring"], x, y)]
        return found[-1]["kind"] if found else None

    def test_it_goes_on_from_the_arena_to_the_stadium(self):
        for x, y in ((-102.5, 728), (-98, 737), (-93, 748), (-88, 760), (-84, 769)):
            self.assertEqual(self.top(x, y), "asphalt", (x, y))

    def test_about_ten_stalls_and_two_hatched_aisles(self):
        lines = [m for m in self.marks if m["name"].startswith("tb stall line")]
        aisles = {m["name"][:10] for m in self.marks if m["name"].startswith("tb aisle")}
        self.assertEqual((len(lines), len(aisles)), (8, 2))

    def test_a_wheelchair_rolls_from_the_hatched_aisles_onto_the_walk(self):
        """No kerb between the aisle and the walk."""
        for n in (1, 2):
            a, b = (
                next(m for m in self.marks if m["name"] == f"tb aisle {n} side {k}")["path"]
                for k in (1, 2)
            )
            foot, head = ([(p[k] + q[k]) / 2 for k in (0, 1)] for p, q in zip(a, b, strict=True))
            on = [head[k] + (head[k] - foot[k]) * 0.2 for k in (0, 1)]
            self.assertEqual(self.top(*foot), "asphalt")
            self.assertEqual(self.top(*on), "concrete")
            for line in self.curbs:
                near = min(math.dist(head, p[:2]) for p in geom.resample(line, 0.1, False))
                self.assertGreater(near, 0.6)


class Area(unittest.TestCase):
    def test_tiles_of_its_own_and_what_it_claims(self):
        area = json.loads((AREA / "footprint.json").read_text())
        self.assertTrue(area["own_tiles"] and area["own_tiles_why"])
        self.assertEqual(area["supersede"]["claim"], ["northeast"])
        self.assertEqual(area["supersede"]["closes_gap_to"], area["build_after"])
        self.assertEqual(layout.load(AREA)["grid"], 4)

    def test_no_older_patch_of_ground_lies_over_the_bed(self):
        """A patch west of the Feliciano building stood up to 1.5 m over the ballast."""
        clip = json.loads((AREA / "footprint.json").read_text())["supersede"]["clip"]
        self.assertIn("PK_Feliciano_west_DTM_fill", clip)

    def test_the_edge_there_meets_the_lawn_and_not_the_ground_under_it(self):
        samples = json.loads((AREA / "edge_heights.json").read_text())["samples"]
        beside = [z for x, y, z in samples if -320.3 < x < -314.3 and 259 < y < 273]
        self.assertGreater(len(beside), 10)
        self.assertGreater(min(beside), 119.5)
        self.assertLess(max(beside) - min(beside), 0.5)

    def test_the_cabinets_on_the_slopes_stand_on_deep_slabs(self):
        boxes = json.loads((AREA / "line.json").read_text())["points"]
        self.assertEqual(len(boxes), 8)
        for p in boxes:
            self.assertGreaterEqual(p["footing"], 0.5, p["name"])

    def test_trees_keep_clear_of_the_tracks_and_of_each_other(self):
        trees = [
            p["at"]
            for p in json.loads((AREA / "planting.json").read_text())["points"]
            if p["kind"] == "tree"
        ]
        lines = [[p for p in route(v) if p[0] > -450] for v in RAILS.values()]
        for x, y in trees:
            self.assertGreater(min(nearest(line, x, y)[0] for line in lines), 4.5, (x, y))
        near = min(math.dist(p, q) for i, p in enumerate(trees) for q in trees[:i])
        self.assertGreater(near, 4.4)

    def test_the_dry_grass_keeps_clear_of_the_tracks_and_the_cabinet(self):
        points = json.loads((AREA / "planting.json").read_text())["points"]
        grass = [p["at"] for p in points if p["kind"] == "clump"]
        boxes = [p["at"] for p in json.loads((AREA / "line.json").read_text())["points"]]
        lines = [[p for p in route(v) if p[0] > -450] for v in RAILS.values()]
        self.assertGreater(len(grass), 38)
        for x, y in grass:
            self.assertGreater(min(nearest(line, x, y)[0] for line in lines), 2.5, (x, y))
            self.assertGreater(min(math.dist((x, y), b) for b in boxes), 2.0, (x, y))


if __name__ == "__main__":
    unittest.main()
