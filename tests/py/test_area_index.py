"""The index of the areas in CLAUDE.md, and the table in the scripted builds' README, name every
folder of blender/scripted/ that holds an area, and no folder that is gone."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender" / "scripted"


def areas():
    plans = [*SCRIPTED.glob("*/footprint.json"), *SCRIPTED.glob("*/interior.json")]
    return {p.parent.name for p in plans}


def named(text):
    return set(re.findall(r"`([a-z0-9]+)/`", text))


class AreaIndex(unittest.TestCase):
    def test_claude_md_names_every_area_and_no_other(self):
        lines = (ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
        index = next(t for t in lines if t.startswith("`blender/scripted/` builds whole areas"))
        self.assertEqual(named(index), areas())

    def test_the_readme_has_a_row_for_every_area(self):
        rows = (SCRIPTED / "README.md").read_text(encoding="utf-8").splitlines()
        rows = {m[1] for t in rows if (m := re.match(r"\| `([a-z0-9]+)/`", t))}
        self.assertEqual(rows, areas())


if __name__ == "__main__":
    unittest.main()
