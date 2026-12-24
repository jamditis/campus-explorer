"""The Student Center's west terrace and north walks (blender/scripted/scterrace)."""

import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402


class Terrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "scterrace")

    def test_the_terrace_is_level_and_rises_to_the_wing(self):
        """The 2017 scan has the terrace at 140.5 m, 0.26 m higher along the west wing's wall."""
        for x, y, z in self.lay["fields"]["terrace"]:
            to_wing = 0.917755 * (x + 43.57) - 0.397148 * (y - 307.02)  # metres, the wall is at 4.2
            if to_wing > -3:
                self.assertTrue(140.44 < z < 140.8, f"{x}, {y}, {z}")
            else:
                self.assertAlmostEqual(z, 140.5, delta=0.06, msg=f"{x}, {y}")

    def test_the_north_door_is_reached_without_a_step(self):
        """The scan has one run of 1 in 14 up to 140.77 m, and level ground before the door."""
        level = court_steps.own_level(self.lay["surfaces"])

        def at(s, u):
            x = -43.57 + 0.917755 * s + 0.397148 * u, 307.02 - 0.397148 * s + 0.917755 * u
            return level(*x)

        for u in (36.2, 37.5, 39, 40.4):
            self.assertAlmostEqual(at(21.0, u), 140.77, delta=0.01)
        for u, z in ((43, 140.61), (47, 140.33), (50, 140.12), (53, 139.91)):
            self.assertAlmostEqual(at(20.8, u), z, delta=0.02)
        z = [at(20.8, 53 - i / 2) for i in range(34)]
        self.assertLess(max(b - a for a, b in zip(z, z[1:], strict=False)) / 0.5, 1 / 13)
        self.assertGreater(min(b - a for a, b in zip(z, z[1:], strict=False)), -0.005)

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
