"""What the tests of Bohn Hall share: the plan entries and the shapes made of them."""

import importlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted"), str(pathlib.Path(__file__).resolve().parent)]

HERE = ROOT / "blender/scripted/bohnhall"
NAMES = (
    "tower", "entrance", "southwing", "northwing", "dining", "terrace", "drive", "rooftop",
)  # fmt: skip


def plan(name):
    """The one entry of a part's plan file."""
    (entry,) = json.loads((HERE / f"{name}.json").read_text())["buildings"]
    return entry


def made(name):
    """What the part's module makes of its plan: [(label, pieces, rods)]."""
    return importlib.import_module(f"bohnhall.{name}").parts(plan(name))
