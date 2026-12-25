"""The films' plans and the machine they run on (tools/films)."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FILMS = Path(__file__).resolve().parents[2] / "tools" / "films"
sys.path.insert(0, str(FILMS))

import machine  # noqa: E402


class Plans(unittest.TestCase):
    def test_a_plan_program_writes_the_plan_that_is_kept(self):
        for film in ("travel", "loud"):
            with tempfile.TemporaryDirectory() as tmp:
                shutil.copy(FILMS / film / "plan.py", tmp)
                subprocess.run(
                    [sys.executable, "plan.py"], cwd=tmp, check=True, capture_output=True
                )
                made = json.loads((Path(tmp) / "shots.json").read_text())
            self.assertEqual(made, json.loads((FILMS / film / "shots.json").read_text()), film)


class Machine(unittest.TestCase):
    def test_root_hands_the_browser_to_an_ordinary_user(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(machine, "WORK", tmp):
            with mock.patch.object(machine, "USER", "someone"), mock.patch("shutil.chown") as own:
                line = machine.node("film.mjs", 1920, "a b")
                self.assertIn((f"{tmp}/home", "someone"), [c.args for c in own.call_args_list])
            self.assertEqual(line[3:7], ["runuser", "-u", "someone", "--"])
            self.assertEqual(line[-3:], ["film.mjs", "1920", "a b"])
            with mock.patch.object(machine, "USER", None):
                self.assertNotIn("runuser", machine.node("film.mjs"))

    def test_the_browser_named_in_the_environment_is_taken(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(machine, "WORK", tmp):
            with mock.patch.object(machine, "USER", None):
                with mock.patch.dict(os.environ, {"CHROME_PATH": "/x/chrome"}):
                    self.assertIn("CHROME_PATH=/x/chrome", machine.node("film.mjs"))


if __name__ == "__main__":
    unittest.main()
