"""The outside of the four halls of the Village at Little Falls and of their clubhouse as meshes."""

from facade import mesh
from facade.lines import frame

from . import clubhouse, hall
from .materials import MATERIALS


def build(plan, _name):
    """The building that the plan entry names; labels end in `_UNVERIFIED` where it is inferred."""
    base = "SW_Village_" + plan["name"]
    module = clubhouse if plan["design"] == "clubhouse" else hall
    made = [(base + label, pieces, rods) for label, pieces, rods in module.parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "villagehalls", join=True)
