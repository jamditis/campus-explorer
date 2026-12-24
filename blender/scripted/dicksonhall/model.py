"""The outside of Dickson Hall as meshes. Each part of the hall has a plan file and a module of its
own with the same name; here the parts get their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import east, ends, entrance, portal, roof, west
from .materials import MATERIALS

PARTS = {
    "west": west,
    "entrance": entrance,
    "ends": ends,
    "east": east,
    "portal": portal,
    "roof": roof,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Dickson_Hall_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "dicksonhall", join=True)
