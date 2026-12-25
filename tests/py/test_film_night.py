"""The two cuts of the film "Night": one clock, and a shot list that is what its plan writes."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

NIGHT = Path(__file__).resolve().parents[2] / "tools" / "films" / "night"
WIDE = json.loads((NIGHT / "shots.json").read_text())["shots"]
TALL = json.loads((NIGHT / "shots_tall.json").read_text())["shots"]


def cuts(cut, code):
    env = {**os.environ, "NIGHT_CUT": cut}
    got = subprocess.check_output(
        [sys.executable, "-c", f"import json, cuts; print(json.dumps({code}))"], cwd=NIGHT, env=env
    )
    return json.loads(got)


class NightCuts(unittest.TestCase):
    def test_same_cuts_and_wipes_on_the_music(self):
        def clock(shots):
            return [(s["first"], s["frames"], s["wipes"], s.get("flash")) for s in shots]

        self.assertEqual(clock(TALL), clock(WIDE))
        self.assertEqual(TALL[-1]["first"] + TALL[-1]["frames"], 1216)

    def test_the_plan_writes_the_shot_list(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ("plan_tall.py", "shots.json"):
                shutil.copy(NIGHT / name, d)
            subprocess.check_call(
                [sys.executable, "plan_tall.py"], cwd=d, stdout=subprocess.DEVNULL
            )
            got = (Path(d) / "shots_tall.json").read_text()
        self.assertEqual(json.loads(got)["shots"], TALL)

    def test_sizes(self):
        self.assertEqual(cuts("wide", "[cuts.height(1920), cuts.SHOTS]"), [804, "shots.json"])
        self.assertEqual(cuts("tall", "[cuts.height(1080), cuts.SHOTS]"), [1920, "shots_tall.json"])


if __name__ == "__main__":
    unittest.main()
