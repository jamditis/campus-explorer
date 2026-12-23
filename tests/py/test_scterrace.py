"""The Student Center's west terrace and north walks (blender/scripted/scterrace)."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402


class Terrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "scterrace")

    def test_the_terrace_is_level(self):
        for x, y, z in self.lay["fields"]["terrace"]:
            self.assertAlmostEqual(z, 140.5, delta=0.06, msg=f"{x}, {y}")

    def test_the_lighter_slab_lies_on_the_old_concrete(self):
        """Both are concrete: the old slab must lose to every light one, and count as paving."""
        layers = layout.LAYER
        self.assertLess(layers["concrete_worn"], layers["concrete"])
        self.assertGreater(layers["concrete_worn"], layers["asphalt"])
        # (ground.py runs inside Blender only, so its list is read, not imported)
        code = (SCRIPTED / "ground.py").read_text()
        paved = re.search(r"^PAVED = \{(.*?)\}", code, re.M | re.S)[1]
        self.assertIn('"concrete_worn"', paved)

    def test_what_the_photo_does_not_show_says_so(self):
        """Brick, beds and tables are read from above only: their names must end in _UNVERIFIED."""
        soft = [s for s in self.lay["surfaces"] if s["kind"] in ("brick_pavers", "mulch")]
        self.assertGreaterEqual(len(soft), 5)
        self.assertEqual([s["name"] for s in soft if not s.get("unverified")], [])

    def test_no_table_stands_in_a_wall_or_off_the_terrace(self):
        terrace = next(s for s in self.lay["surfaces"] if s["name"] == "st terrace")["ring"]
        tables = [p for p in self.lay["points"] if p["kind"] == "cafe_table"]
        self.assertEqual(len(tables), 13)
        for t in tables:
            self.assertTrue(geom.inside(terrace, t["at"][0], t["at"][1]), t["name"])


if __name__ == "__main__":
    unittest.main()
