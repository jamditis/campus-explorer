"""The outside of the Feliciano School of Business as meshes: its parts get their materials and
their place."""

from facade import mesh
from facade.lines import frame

from .materials import MATERIALS
from .parts import PARTS


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Feliciano_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "felicianoexterior", join=True)
