"""The lot west of Sprague Field's grandstand (blender/scripted/westlot): the way out to Carlisle
Road, the row of evergreens, the practice turf's lines and the yard at the field house, as the 2020
ortho, the aerials of 2023 and 2025 and the laser scan of 2023 have them."""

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

HERE = SCRIPTED / "westlot"
FIELD = math.radians(76.18)  # the football field's direction: field house and practice turf keep it


class WestLot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.plan = json.loads((HERE / "lot.json").read_text())

    def top(self, x, y):
        """The kind of the ground on top there."""
        found = [
            s
            for s in self.lay["surfaces"]
            if geom.inside(s["ring"], x, y) and not any(geom.inside(h, x, y) for h in s["holes"])
        ]
        return found[-1]["kind"] if found else None

    def test_the_lot_has_a_way_out(self):
        """Asphalt from the stalls to the drive between the two noses, 8 m wide, and nothing that
        stands in it: one rolls and drives out."""
        for y in (-160.5, -163.5, -166.5):
            for x in (-401.5, -403.0, -404.5, -406.3):
                self.assertEqual(self.top(x, y), "asphalt", (x, y))
        lines = [c["line"] for c in self.lay["curbs"]]
        lines += [geom.expand(f["path"], False) for f in self.lay["fences"]]
        for line in lines:
            for x, y, *_ in geom.resample([p[:2] for p in line], 0.5, False):
                self.assertFalse(-406.5 < x < -401.5 and -167 < y < -160, (x, y))
        self.assertFalse([p for p in self.lay["points"] if p["kind"] in ("gate", "sign")])

    def test_a_row_of_evergreens_and_a_clipped_hedge(self):
        """Seventeen crowns of 7 to 10.6 m on the strip, then 5 m of hedge of 1.1 m."""
        row = [p for p in self.plan["points"] if p["name"].startswith("wl evergreen")]
        self.assertEqual(len(row), 17)
        self.assertTrue(all(7.0 <= p["height"] <= 10.6 for p in row))
        for a, b in zip(row, row[1:], strict=False):
            self.assertTrue(3.0 < math.dist(a["at"], b["at"]) < 5.6, a["name"])
        for p in row:
            self.assertEqual(self.top(*p["at"]), "mulch", p["name"])
        for a, b in zip(row, row[1:], strict=False):  # one green wall: the crowns meet
            self.assertGreater(0.8 * (a["crown"] + b["crown"]) / 2, math.dist(a["at"], b["at"]))
        hedge = next(f for f in self.plan["fences"] if f["kind"] == "hedge")
        self.assertAlmostEqual(hedge["height"], 1.1)
        self.assertAlmostEqual(math.dist(*hedge["path"]), 5.1, delta=0.2)

    def test_two_campus_lamps_behind_the_drive(self):
        """On the grass between the drive's kerb and the fence, clear of both."""
        lamps = [p for p in self.plan["points"] if p["kind"] == "post_lamp"]
        self.assertEqual(len(lamps), 2)
        fence = next(f for f in self.plan["fences"] if f["name"] == "wl fence behind the drive")
        kerb = next(c for c in self.lay["curbs"] if c["name"] == "wl kerb of the drive")["line"]
        for lamp in lamps:
            self.assertEqual(self.top(*lamp["at"]), "lawn", lamp["name"])
            for line in (fence["path"], kerb):
                near = geom.resample([p[:2] for p in line], 0.05, False)
                self.assertGreater(
                    min(math.dist(p[:2], lamp["at"]) for p in near), 0.3, lamp["name"]
                )

    def test_the_lines_of_the_practice_turf(self):
        """An outline and five lines across it, five yards apart, at right angles to the field."""
        lines = [m for m in self.plan["markings"] if m["name"].startswith("wl practice line")]
        self.assertEqual(len(lines), 5)
        along = (math.cos(FIELD), math.sin(FIELD))
        at = [m["path"][0][0] * along[0] + m["path"][0][1] * along[1] for m in lines]
        for a, b in zip(at, at[1:], strict=False):
            self.assertAlmostEqual(b - a, 4.572, delta=0.02)
        for m in lines:
            (x0, y0), (x1, y1) = m["path"]
            self.assertAlmostEqual((x1 - x0) * along[0] + (y1 - y0) * along[1], 0, delta=0.05)
            self.assertAlmostEqual(math.dist((x0, y0), (x1, y1)), 12.6, delta=0.05)
            for x, y in ((x0, y0), (x1, y1), ((x0 + x1) / 2, (y0 + y1) / 2)):
                self.assertEqual(self.top(x, y), "turf")

    def test_the_yard_has_its_two_large_trees_and_the_pole_in_its_real_place(self):
        points = {p["name"]: p for p in self.plan["points"]}
        for name, x, y, height in (
            ("wl maple at the shelter", -358.0, -88.9, 17.7),
            ("wl tall evergreen in the yard", -369.0, -82.95, 17.6),
        ):
            self.assertLess(math.dist(points[name]["at"], (x, y)), 0.5)
            self.assertAlmostEqual(points[name]["height"], height, delta=0.2)
        pole = points["wl field light pole NW"]
        self.assertLess(math.dist(pole["at"], (-369.0, -97.2)), 0.5)
        self.assertIn("field light pole", pole["name"])  # the viewer finds its lamps by the name

    def test_the_outline_closes_the_gap_and_the_old_things_go(self):
        rules = self.area["supersede"]
        self.assertTrue(self.area["own_tiles"])
        self.assertEqual(rules["claim"], ["southwest"])
        self.assertEqual(rules["closes_gap_to"], ["serviceground"])
        for v in rules["volumes"]:
            self.assertTrue(v["why"] and v["drop"] == "all" and v["keep"], v["name"])
        for v in (v for v in rules["volumes"] if v.get("scripted")):
            self.assertIn("^SW_ground_", v["keep"])  # the claim cuts the ground, exactly

    def test_a_name_is_used_once_and_fits_the_exporter(self):
        names = [o["name"] for k in ("surfaces", "fences", "points") for o in self.lay[k]]
        self.assertEqual(len(names), len(set(names)))
        things = [o["name"] for k in ("fences", "points") for o in self.lay[k]]
        self.assertLessEqual(max(map(len, things)), 63 - len("SW_" + "_UNVERIFIED"))


if __name__ == "__main__":
    unittest.main()
