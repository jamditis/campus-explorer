"""College Avenue's bend at the railway bridge and the substation above it
(blender/scripted/collegebend): the lane that had a triangle of lawn in it, the lines through the
bend, the walk's crossings, the halls as the scan has them, closed shapes that face outward."""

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
from collegebend import model  # noqa: E402


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def normal(points, face):
    a, b, c = (points[i] for i in face[:3])
    return cross([b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)])


class Bend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "collegebend")
        cls.area = json.loads((SCRIPTED / "collegebend/footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]
        plan = json.loads((SCRIPTED / "collegebend/avenue.json").read_text())
        cls.lines = {m["name"]: m for m in plan["markings"]}
        cls.plan = plan

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"])

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["supersede"]["claim"], ["webster"])
        self.assertIn("trackbed", self.area["supersede"]["closes_gap_to"])

    def test_the_lane_past_the_lot_is_road_and_not_lawn(self):
        """The older ground had a triangle of lawn in the lane here."""
        for x, y in ((-256, 368), (-253.5, 371.5), (-251, 375), (-249, 378), (-255, 360)):
            self.assertEqual(self.on_top(x, y)["kind"], "asphalt", (x, y))

    def test_the_lines_run_through_the_bend(self):
        """They stopped at y 372 and began again at y 403."""
        for side in ("west", "east"):
            line = geom.expand(self.lines[f"cb centre line, {side}"]["path"], False)
            self.assertLess(line[0][1], 345)
            self.assertGreater(line[-1][1], 415)
            for x, y in line:
                self.assertEqual(self.on_top(x, y)["kind"], "asphalt", (x, y))

    def test_the_guard_rail_stands_beside_the_road(self):
        """The road's west edge lay up to 1.5 m too far out, and the rail stood in the lane."""
        rail = next(f for f in self.plan["fences"] if f["kind"] == "rail_beam")
        line = geom.expand(self.lines["cb edge line, west"]["path"], False)
        for a, b in zip(rail["path"], rail["path"][1:], strict=False):
            for t in range(11):
                x, y = (a[k] + (b[k] - a[k]) * t / 10 for k in (0, 1))
                self.assertNotEqual(self.on_top(x, y)["kind"], "asphalt", (x, y))
        for x, y in line:
            self.assertEqual(self.on_top(x, y)["kind"], "asphalt", (x, y))

    def test_the_wedge_has_three_bars_between_two_lines(self):
        names = [n for n in self.lines if n.startswith("cb wedge")]
        self.assertEqual(len(names), 5)
        for n in names:
            for x, y in geom.expand(self.lines[n]["path"], False):
                self.assertEqual(self.on_top(x, y)["kind"], "asphalt", (n, x, y))

    def test_the_crossings_reach_from_walk_to_walk(self):
        """Asphalt under both ends of each crossing, and the corner's walk within 2 m of them."""
        corners = {
            "cb crossing of the avenue": ((-216.3, 433.5), (-201.6, 419.8)),
            "cb crossing before the bridge": ((-216.5, 435.0), (-211.0, 452.0)),
        }
        for name, walks in corners.items():
            for end, walk in zip(self.lines[name]["line"], walks, strict=True):
                self.assertEqual(self.on_top(*end)["kind"], "asphalt", name)
                self.assertLess(math.dist(end, walk), 2, name)
                self.assertIn(self.on_top(*walk)["kind"], ("concrete", "pavers"), name)

    def test_the_halls_stand_as_the_scan_has_them(self):
        """Corners within 0.1 m, the roofs' rims 144.8 m and 144.6 m above the sea."""
        halls = {b["name"]: b for b in self.lay["buildings"] if b["style"] == "panel_hall"}
        large, small = halls["cb large hall"], halls["cb small hall"]
        for hall, sides, top in ((large, (31.05, 10.84), 144.75), (small, (14.6, 6.55), 144.55)):
            a, b, c, _ = hall["ring"]
            self.assertAlmostEqual(math.dist(a, b), sides[0], delta=0.1)
            self.assertAlmostEqual(math.dist(b, c), sides[1], delta=0.1)
            self.assertEqual(hall["top"], top)
        self.assertEqual(len(large["bays"][0]), 6)

    def test_a_hall_is_closed_and_faces_outward(self):
        for b in self.lay["buildings"]:
            if b["style"] != "panel_hall":
                continue
            cx = sum(p[0] for p in b["ring"]) / 4
            cy = sum(p[1] for p in b["ring"]) / 4
            for key, (points, faces) in model.mesh(model.hall(b)).items():
                for f in faces:
                    n = normal(points, f)
                    self.assertGreater(math.hypot(*n), 1e-9, (b["name"], key, f))
                    if abs(n[2]) > 1e-6 * math.hypot(*n) or key == "dark":
                        continue
                    mid = [sum(points[i][k] for i in f) / len(f) for k in (0, 1)]
                    # the cap's inner side looks at the roof; every wall looks away from it
                    if min(points[i][2] for i in f) < b["frieze"] - 0.01 and len(f) == 4:
                        span = max(math.dist(points[i][:2], points[f[0]][:2]) for i in f)
                        if span > 2:
                            out = n[0] * (mid[0] - cx) + n[1] * (mid[1] - cy)
                            self.assertGreater(out, 0, (b["name"], key, f))

    def test_the_wall_reaches_from_the_ground_to_the_yard(self):
        wall = next(b for b in self.lay["buildings"] if b["style"] == "track_wall")
        for x, y, foot, top in wall["line"]:
            self.assertGreater(top - foot, 2.5, (x, y))
            self.assertLessEqual(top, 138.62)

    def test_nothing_measured_only_by_the_eye_is_told_as_a_fact(self):
        for b in self.lay["buildings"]:
            self.assertTrue(b.get("unverified"), b["name"])


if __name__ == "__main__":
    unittest.main()
