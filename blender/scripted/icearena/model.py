"""The outside of the Ice Arena as meshes. Each part has a plan file and a module of its own with
the same name; here the parts get their materials and their place."""

from facade import mesh, unseen
from facade.lines import frame

from . import hall, plant, porch, wings
from .materials import MATERIALS

PARTS = {"hall": hall, "wings": wings, "porch": porch, "plant": plant}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Ice_Arena_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "icearena", join=True)
