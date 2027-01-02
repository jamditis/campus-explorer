"""The names of companies on Bloomfield's shops stand in plain letters, without mark or colour."""

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
NAMES = {"AT&T", "METRO", "CRICKET", "BOOST", "MOBILE", "CARVEL", "TOTAL WIRELESS", "IHOP"}


def grey(colour):
    r, g, b = (int(colour[k : k + 2], 16) for k in (1, 3, 5))
    return max(r, g, b) - min(r, g, b) < 0x24


class Signs(unittest.TestCase):
    def test_a_company_has_no_colour_of_its_own(self):
        found = []

        def walk(o):
            if isinstance(o, dict):
                if o.get("text") in NAMES:
                    found.append(o["text"])
                    self.assertTrue(grey(o["ink"]) and grey(o["color"]), o)
                o = o.values()
            if not isinstance(o, str | int | float | None):
                for q in o:
                    walk(q)

        for f in sorted((TOWN / "bloomfield" / "looks").glob("*.json")):
            walk(json.loads(f.read_text()))
        self.assertEqual({"AT&T", "METRO", "CRICKET"}, set(found))

    def test_the_names_over_the_avenue(self):
        sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
        spec = importlib.util.spec_from_file_location(
            "avenuesigns", TOWN / "bloomfield" / "avenuesigns.py"
        )
        kit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kit)
        rows = [q for t in (kit.WORDS, kit.CLOTH) for v in t.values() for q in v]
        for text, *rest in rows:
            if text.upper() in NAMES:
                colour = next(c for c in rest if re.match(r"#[0-9a-f]{6}$", str(c)))
                self.assertTrue(text.isupper() and grey(colour), text)


if __name__ == "__main__":
    unittest.main()
