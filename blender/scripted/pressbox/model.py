"""The press box of Sprague Field, the mast beside it and the field house as meshes. Each part has a
plan file and a module of its own with the same name; here they get their materials and place."""

from facade import mesh, unseen
from facade.lines import frame

from . import access, fieldhouse, mast, tower, yard
from .materials import MATERIALS

PARTS = {"tower": tower, "access": access, "mast": mast, "yard": yard, "fieldhouse": fieldhouse}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Press_box_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "pressbox", join=True)
