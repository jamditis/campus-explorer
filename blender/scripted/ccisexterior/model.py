"""The outside of the Center for Computing and Information Science as meshes. Each part has a plan
file and a module of its own with the same name; here the parts get their materials and their
place."""

from facade import mesh
from facade.lines import frame

from . import bays, block, fittings, letters, roof, rooftop, walls
from .materials import MATERIALS

PARTS = {
    "walls": walls,
    "bays": bays,
    "roof": roof,
    "fittings": fittings,
    "block": block,
    "rooftop": rooftop,
    "letters": letters,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_CCIS_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "ccisexterior", join=True)
