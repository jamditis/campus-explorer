"""The outside of Bond House as meshes. Each part has a plan file and a module of its own with the
same name; here the parts get their materials and their place."""

from facade import mesh, unseen
from facade.lines import frame

from . import rear, roof, tower, veranda, walls
from .materials import MATERIALS

PARTS = {"walls": walls, "roof": roof, "tower": tower, "veranda": veranda, "rear": rear}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Bond_House_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "bondhouse", join=True)
