"""Stone Hall as meshes. Each part has a plan file and a module of its own; here the parts get their
materials and their place."""

from facade import mesh
from facade.lines import frame

from . import eastblock, lounge, northwest, rooftop, slab, stairwell, stoops
from .materials import MATERIALS

PARTS = {
    "eastblock": eastblock,
    "lounge": lounge,
    "northwest": northwest,
    "rooftop": rooftop,
    "slab": slab,
    "stairwell": stairwell,
    "stoops": stoops,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Stone_Hall_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "stonehall", join=True)
