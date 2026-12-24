"""The outside of Conrad J. Schmitt Hall as meshes. Each part has a plan file and a module of its
own with the same name; here the parts get their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import fittings, link, pavilion, roof, rooftop, southend, walls
from .materials import MATERIALS

PARTS = {
    "walls": walls,
    "pavilion": pavilion,
    "southend": southend,
    "roof": roof,
    "rooftop": rooftop,
    "fittings": fittings,
    "link": link,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Schmitt_Hall_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "schmitthall", join=True)
