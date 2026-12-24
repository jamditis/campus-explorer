"""College Avenue and Lot 33 (blender/scripted/collegeave)."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402


class CollegeAve(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "collegeave")

    def ring(self, name):
        return next(s for s in self.lay["surfaces"] if s["name"] == name)["ring"]

    def test_one_sheet_of_asphalt(self):
        """The old ground had four tones of asphalt side by side (#326)."""
        asphalt = [s["name"] for s in self.lay["surfaces"] if s["kind"] == "asphalt"]
        drop = "ca drop to the passage beside the plant"
        self.assertEqual(asphalt, ["ca road", drop, "ca deck drive"])

    def test_the_drive_meets_the_floor_of_red_hawk_deck(self):
        """At the deck's car openings the asphalt ends on the edge of its floor, at its height."""
        plan = json.loads((SCRIPTED / "redhawkdeck/structure.json").read_text())
        drive = next(s for s in self.lay["surfaces"] if s["name"] == "ca deck drive")
        height = court_steps.Field(drive["field"])
        c, s = math.cos(math.radians(-14.0)), math.sin(math.radians(-14.0))
        foot = plan["structure"]["way_in"]["foot"]
        for a, b in zip(foot, foot[1:], strict=False):
            for k in range(11):
                t = k / 10
                along, z = (a[i] + (b[i] - a[i]) * t for i in (0, 1))
                if along < 2.13:  # the pier beside the first opening
                    continue
                v = 1.9 if along <= 10.24 else 2.28
                x, y = -331 + along * c - v * s, -27 + along * s + v * c
                self.assertAlmostEqual(float(height(x, y)[0]), z, delta=0.02)
                self.assertTrue(layout.meets_neighbour(self.lay, x, y) is False, f"{along:.2f}")

    def test_every_island_stands_in_the_road(self):
        road = self.ring("ca road")
        islands = [s for s in self.lay["surfaces"] if "island" in s["name"]]
        self.assertEqual(len(islands), 6)
        for s in islands:
            for x, y, *_ in s["ring"]:
                self.assertTrue(geom.inside(road, x, y), f"{s['name']} at {x}, {y}")

    def test_no_paint_on_an_island_or_a_walk(self):
        """Paint is baked into the asphalt sheet, so a line under an island would be cut off."""
        raised = [s for s in self.lay["surfaces"] if s["kind"] in ("mulch", "concrete")]
        for m in self.lay["markings"]:
            for x, y, *_ in m.get("line") or m["ring"]:
                on = [s["name"] for s in raised if geom.inside(s["ring"], x, y)]
                self.assertEqual(on, [], f"paint at {x:.2f}, {y:.2f}")

    def test_five_bays_of_one_length_before_the_maintenance_building(self):
        plan = json.loads((SCRIPTED / "collegeave/ca_road.json").read_text())
        bays = [m for m in plan["markings"] if m["name"].startswith("ca maintenance stall ")]
        self.assertEqual(len(bays), 5)
        for m in bays:
            (ax, ay), (bx, by) = m["path"]
            self.assertAlmostEqual(math.hypot(bx - ax, by - ay), 5.4, delta=0.2)

    def test_what_the_ortho_hides_says_so(self):
        beds = [s for s in self.lay["surfaces"] if s["kind"] == "mulch"]
        # three islands, the wood beside Red Hawk Deck, two bare patches at University Police,
        # the shrubs before the Maintenance Building
        self.assertEqual(len(beds), 7)
        self.assertEqual([s["name"] for s in beds if not s.get("unverified")], [])


if __name__ == "__main__":
    unittest.main()
