"""The outside of University Hall as meshes. Each part has a plan file and a module of its own; here
the parts get their materials and their place."""

from facade import mesh, unseen
from facade.lines import frame

from . import belfry, tower
from .materials import MATERIALS

PARTS = {"tower": tower, "belfry": belfry}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_University_Hall_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "universityhallexterior", join=True)
