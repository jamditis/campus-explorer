"""College Avenue and Lot 33 (blender/scripted/collegeave)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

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
        self.assertEqual(asphalt, ["ca road"])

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

    def test_what_the_ortho_hides_says_so(self):
        beds = [s for s in self.lay["surfaces"] if s["kind"] == "mulch"]
        self.assertEqual(len(beds), 3)
        self.assertEqual([s["name"] for s in beds if not s.get("unverified")], [])


if __name__ == "__main__":
    unittest.main()
