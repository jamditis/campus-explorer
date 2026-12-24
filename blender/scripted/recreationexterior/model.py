"""The outside of the Student Recreation Center as meshes. Each part has a plan file and, but for
the two halls, which share one, a module of its own; here the parts get materials and place."""

from facade import mesh, unseen
from facade.lines import frame

from . import hall, lobby, pergola, sheds, tower
from .materials import MATERIALS

PARTS = {
    "tower": tower,
    "west_hall": hall,
    "east_hall": hall,
    "lobby": lobby,
    "pergola": pergola,
    "sheds": sheds,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Recreation_Center_outside_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "recreationexterior", join=True)
