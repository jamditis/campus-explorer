"""What the tests of Panzer Athletic Center share: the plan entries and the shapes made of them."""

import importlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted"), str(pathlib.Path(__file__).resolve().parent)]

HERE = ROOT / "blender/scripted/panzercenter"
NAMES = (
    "front", "frontroof", "wings", "gym", "gable", "west", "westblock", "middle", "link", "south",
)  # fmt: skip


def plan(name):
    """The one entry of a part's plan file."""
    (entry,) = json.loads((HERE / f"{name}.json").read_text())["buildings"]
    return entry


def made(name):
    """What the part's module makes of its plan: [(label, pieces, rods)]."""
    return importlib.import_module(f"panzercenter.{name}").parts(plan(name))
