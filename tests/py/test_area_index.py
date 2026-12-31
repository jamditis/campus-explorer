"""The table in the scripted builds' README names every folder of blender/scripted/ that holds an
area, and no folder that is gone."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender" / "scripted"


def areas():
    plans = [*SCRIPTED.glob("*/footprint.json"), *SCRIPTED.glob("*/interior.json")]
    return {p.parent.name for p in plans}


class AreaIndex(unittest.TestCase):
    def test_the_readme_has_a_row_for_every_area(self):
        rows = (SCRIPTED / "README.md").read_text(encoding="utf-8").splitlines()
        rows = {m[1] for t in rows if (m := re.match(r"\| `([a-z0-9]+)/`", t))}
        self.assertEqual(rows, areas())


if __name__ == "__main__":
    unittest.main()
