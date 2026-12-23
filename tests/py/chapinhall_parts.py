"""What the tests of the music school's parts share: the plan entry with its shapes, and what holds
for every one of them."""

import importlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted"), str(pathlib.Path(__file__).resolve().parent)]

import solids  # noqa: E402


def made(name):
    """(the plan entry, what `parts` makes of it)."""
    path = ROOT / f"blender/scripted/chapinhall/{name}.json"
    plan = json.loads(path.read_text())["buildings"][0]
    return plan, importlib.import_module(f"chapinhall.{name}").parts(plan)


def checked(case, made, most):
    """What holds for every part of the music school: closed solids that look out, no two faces in
    one plane, a budget of triangles."""
    for label, pieces, _ in made:
        with case.subTest(label):
            faces = solids.faces_of(pieces)
            case.assertEqual(solids.loose(faces), [])
            for body in solids.islands(faces):
                case.assertGreater(solids.volume(body, solids.middle(body)), 0, body[0])
    flat = [
        f for _, pieces, _ in made for key, fs in pieces if not key.startswith("round") for f in fs
    ]
    every = [f for _, pieces, _ in made for _, fs in pieces for f in fs]
    case.assertEqual(solids.shared_planes(flat, every), [])
    case.assertLess(sum(len(f) - 2 for f in every), most)
