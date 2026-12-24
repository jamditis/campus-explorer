"""The outside of Harry A. Sprague Library as meshes. Each part of the building has a plan file and
a module of its own with the same name; here the parts get their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import cafe, fittings, front, north, roof, screens, south
from .materials import MATERIALS

PARTS = {
    "south": south,
    "front": front,
    "north": north,
    "screens": screens,
    "cafe": cafe,
    "roof": roof,
    "fittings": fittings,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Sprague_Library_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "spraguelibrary", join=True)
