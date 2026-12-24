"""The outside of the President's House and of its garage as meshes. Each has a plan file and a
module of its own with the same name; here the parts get their materials and their place."""

from facade import mesh, unseen
from facade.lines import frame

from . import garage, house
from .materials import MATERIALS

PARTS = {"house": house, "garage": garage}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Presidents_House_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "presidentshouse", join=True)
