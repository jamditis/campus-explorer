"""Bloomfield's street names: short on the sheet, brown in the town and green in the borough beside
it, and on the arms of the signals where a photograph has them."""

import json
import sys
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / "tools"
PLACE = TOOLS / "town" / "bloomfield"
sys.path[:0] = [str(PLACE), str(TOOLS / "town")]
import armnames  # noqa: E402

sys.path.append(str(TOOLS / "kit"))
try:  # the CI for this folder has no matplotlib
    import words
except ImportError:
    words = None


class Names(unittest.TestCase):
    @unittest.skipUnless(words, "needs matplotlib")
    def test_a_name_is_shortened_as_on_the_sign(self):
        self.assertEqual(words.short("Fremont Street"), "Fremont St")
        self.assertEqual(words.short("John F. Kennedy Drive North"), "J F Kennedy Dr N")

    def test_the_line_between_the_towns(self):
        for at, glen in (
            ((99.8, -283.9), False),  # the theatre
            ((-212, -425), False),  # Bloomfield station
            ((-606, 422), True),  # Glen Ridge station
            ((-371, 283), True),  # Park Avenue and Hillside Avenue
        ):
            self.assertEqual(armnames.in_glen_ridge(at), glen, at)

    def test_every_named_arm_has_its_signal_on_the_map(self):
        signals = json.loads((PLACE / "plan.json").read_text())["signals"]
        for x, y in armnames.NAMES:
            near = min((x - a) ** 2 + (y - b) ** 2 for a, b in signals)
            self.assertLess(near, 1, (x, y))

    def test_a_name_hangs_between_the_lights_and_is_known_to_hang(self):
        made = []

        class Plan:
            hung = []

            def z(self, x, y):
                return 40.0

        p = Plan()
        was, armnames.name_plate = armnames.name_plate, lambda *a: made.append(a)
        try:
            armnames.hang(None, p, (80.6, -555.8), (80.6, -545.8))
            armnames.hang(None, p, (0, 0), (0, 10))  # a signal without a name
        finally:
            armnames.name_plate = was
        self.assertEqual([a[4] for a in made], ["Municipal Plaza", "Bloomfield Ave"])
        self.assertEqual(p.hung, [a[1] for a in made])
        self.assertTrue(all(45 < a[3] < 46.2 for a in made))  # over the road, under the arm


if __name__ == "__main__":
    unittest.main()
