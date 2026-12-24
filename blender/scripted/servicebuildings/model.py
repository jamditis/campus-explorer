"""The service buildings from outside as mesh objects: University Police, Maintenance, the
Cogeneration plant, the Field House at Lot 28 and the small greenhouse. Each has a plan file with a
frame of its own (s along its main front, u square to it on the left)."""

from facade import mesh, unseen
from facade.lines import frame

from . import cogeneration, flat, greenhouse
from .materials import MATERIALS

PARTS = {
    "Police": flat,
    "Maintenance": flat,
    "Cogeneration": cogeneration,
    "Field_House": flat,
    "Greenhouse": greenhouse,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Service_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "servicebuildings", join=True)
