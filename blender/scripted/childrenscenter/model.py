"""The outside of the Children's Center as meshes. Each part has a plan file and a module of its own
with the same name; here the parts get their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import porch, roof, tower, walls
from .materials import MATERIALS

PARTS = {"walls": walls, "roof": roof, "porch": porch, "tower": tower}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Childrens_Center_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "childrenscenter", join=True)
