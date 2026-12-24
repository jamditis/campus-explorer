"""The outside of Sam's Place, the dining hall of Machuga Heights, as meshes: the arcade over its
lower storey, the tiled roof round the flat one, and the wall of the terrace before it."""

from facade import mesh
from facade.lines import frame

from . import roof, terrace, walls
from .materials import MATERIALS

PARTS = {"walls": walls, "roof": roof, "terrace": terrace}


def build(plan, _name):
    """The part that the plan entry names."""
    made = [
        ("SW_Sams_Place_outside" + label, pieces, rods)
        for label, pieces, rods in PARTS[plan["name"]].parts(plan)
    ]
    return mesh.objects(made, MATERIALS, frame(plan), "samsplaceexterior", join=True)
