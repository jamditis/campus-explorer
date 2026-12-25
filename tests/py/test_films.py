"""The films' plans and the machine they run on (tools/films)."""

import ast
import json
import math
import os
import re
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

    def test_a_circle_of_a_match_cut_is_the_same_thing_in_both_cuts(self):
        cuts = json.loads((FILMS / "loud" / "shots.json").read_text())["cuts"]
        tall, wide = ({s["name"]: s for s in cuts[c]["shots"]} for c in ("tall", "wide"))
        lens = {"roll": "summer"}  # laid on the pictures of the lawn

        def half(cut, shots, name):
            """Half the angle under which the camera sees the circle, as a tangent."""
            fov = shots[lens.get(name, name)]["fov"]
            circle = shots[name]["finish"]["match"]["r"] * cut["width"] / (cut["height"] / 2)
            return circle * math.tan(math.radians(fov / 2))

        names = [n for n, s in tall.items() if "match" in s.get("finish", {})]
        self.assertGreater(len(names), 10)
        for name in names:
            a, b = half(cuts["tall"], tall, name), half(cuts["wide"], wide, name)
            self.assertAlmostEqual(a / b, 1, places=2, msg=name)

    def test_pictures_drawn_in_another_way_never_mix_with_new_ones(self):
        code = (
            "import film, machine; q = dict(name='a', frames=[]); a = film.stamp(q);"
            " machine.DRAWN += 1; print(a != film.stamp(q))"
        )
        for name in ("loud", "night"):
            got = subprocess.check_output(
                [sys.executable, "-c", code], cwd=FILMS / name / "cut", text=True
            )
            self.assertEqual(got.strip(), "True", name)


def names(path):
    """What a module of a film defines at its top level, with what it takes over by `import *`."""
    found = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.FunctionDef | ast.ClassDef):
            found.add(node.name)
        elif isinstance(node, ast.Import):
            found |= {(a.asname or a.name).split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            for a in node.names:
                other = module(path, node.module)
                found |= names(other) if a.name == "*" and other else {a.asname or a.name}
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            found.add(node.id)
    return found


def module(path, name):
    """The file of a module that a film's program imports from its own folders, or None."""
    for folder in (path.parent, path.parent.parent, FILMS):
        if (folder / f"{name}.py").exists():
            return folder / f"{name}.py"


class Programs(unittest.TestCase):
    def test_a_shot_that_the_plan_does_not_have_stops_the_program(self):
        plan = ["locals_wide", "train"]
        self.assertEqual(machine.chosen("", plan), plan)
        self.assertEqual(machine.chosen("train", iter(plan)), ["train"])
        with self.assertRaisesRegex(SystemExit, "no shot locals: locals_wide, train"):
            machine.chosen("locals,train", plan)

    def test_a_program_takes_from_another_only_what_that_one_has(self):
        for path in sorted(FILMS.rglob("*.py")):
            tree = ast.parse(path.read_text())
            others = {
                a.asname or a.name: module(path, a.name)
                for node in ast.walk(tree)
                if isinstance(node, ast.Import)
                for a in node.names
            }
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                    other = others.get(node.value.id)
                    if other:
                        self.assertIn(node.attr, names(other), f"{path.name}:{node.lineno}")

    def test_pictures_finished_before_are_not_filmed_again(self):
        code = (
            "import sys; sys.path.insert(0, sys.argv[1]); import film;"
            "left = film.unfinished([{'frame': 7}, {'frame': 8}], sys.argv[2]);"
            "print([f['frame'] for f in left])"
        )
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "0007.jpg").touch()
            run = [sys.executable, "-c", code, str(FILMS / "night" / "cut"), tmp]
            self.assertEqual(subprocess.check_output(run, text=True).strip(), "[8]")

    def test_the_commands_in_the_readme_work_without_the_variables(self):
        for block in re.findall(r"```sh\n(.*?)```", (FILMS / "README.md").read_text(), re.S):
            self.assertNotRegex(block, r"\$\{?FILMS_\w+(?!\w|:-)")


class Machine(unittest.TestCase):
    def test_the_crest_is_made_once_and_not_beside_another_browser(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock = f"{tmp}/film.lock"
            with (
                mock.patch.multiple(machine, WORK=tmp, LOCK=lock, USER=None),
                mock.patch("subprocess.run") as run,
            ):
                free = []

                def draw(line, **more):
                    free.append(subprocess.call(["flock", "-n", lock, "true"]))
                    self.assertTrue(more["check"] and more["timeout"])
                    Path(line[-1]).touch()

                run.side_effect = draw
                self.assertEqual(machine.crest(), machine.crest())
            self.assertEqual(free, [1])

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
