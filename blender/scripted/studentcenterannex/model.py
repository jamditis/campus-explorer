"""The Student Center Annex from outside, as meshes: its walls with the roof, the canopy of dark
glass along the lower walk, and the paint on the west wall. Each has a plan file and a module of its
own."""

from facade import mesh
from facade.lines import frame

from . import canopy, mural, walls
from .materials import MATERIALS

PARTS = {"walls": walls, "canopy": canopy, "mural": mural}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Student_Center_Annex_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "studentcenterannex", join=True)
