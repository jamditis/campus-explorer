"""The outside of Sinatra Hall as meshes. Each part of the hall has a plan file and a module of its
own with the same name; here the parts get their materials and their place."""

from facade import mesh, unseen
from facade.lines import frame

from . import lowwing, portal, roofs, tower, wings
from .materials import MATERIALS

PARTS = {"wings": wings, "roofs": roofs, "tower": tower, "portal": portal, "lowwing": lowwing}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Sinatra_Hall_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "sinatrahall", join=True)
