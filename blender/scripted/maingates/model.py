"""The main gates on Normal Avenue and the sign walls at Valley Road as meshes: two tiled pavilions,
the west one's steps, four white sign walls and the electronic message sign."""

from facade import mesh, unseen
from facade.lines import frame

from . import message, pavilions, signs, steps
from .materials import MATERIALS

PARTS = {"pavilions": pavilions, "steps": steps, "signs": signs, "message": message}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred; the
    labels here have no line before them, those of facade/unseen.py have one."""
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [("SW_Main_Gates_" + label.lstrip("_"), pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "maingates", join=True)
