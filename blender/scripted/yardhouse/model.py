"""The Great Notch Yard House from outside as meshes; its measures are in `house.json`."""

from facade import mesh, unseen
from facade.lines import frame

from . import house
from .materials import MATERIALS


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Yard_House"
    parts = unseen.apart(house.parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "yardhouse", join=True)
