"""What the tests of the Student Center share: the plan entries and the shapes made of them."""

import importlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted"), str(pathlib.Path(__file__).resolve().parent)]

HERE = ROOT / "blender/scripted/studentcenter"
NAMES = "main", "pylons", "wings", "box", "front", "prints", "roof"


def plan(name):
    """The one entry of a part's plan file."""
    (entry,) = json.loads((HERE / f"{name}.json").read_text())["buildings"]
    return entry


def made(name):
    """What the part's module makes of its plan: [(label, pieces, rods)]."""
    return importlib.import_module(f"studentcenter.{name}").parts(plan(name))


def part(name, label, *keys):
    """The faces of one object, or only those of some materials."""
    import solids

    return solids.faces_of(next(q for at, q, _ in made(name) if at == label), *keys)
