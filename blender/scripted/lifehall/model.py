"""Life Hall as meshes. Each part has a plan file and a module of its own; here the parts get their
materials and their place."""

from facade import mesh
from facade.lines import frame

from . import east, halls, links, machines, memorial, pavilion, roofs, tower
from .materials import MATERIALS

PARTS = {
    "tower": tower,
    "links": links,
    "pavilion": pavilion,
    "tower_roof": roofs,
    "pavilion_roof": roofs,
    "halls": halls,
    "east": east,
    "memorial": memorial,
    "roof_machines": machines,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Life_Hall_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "lifehall", join=True)
