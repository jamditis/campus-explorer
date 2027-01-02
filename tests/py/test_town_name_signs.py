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


if __name__ == "__main__":
    unittest.main()
