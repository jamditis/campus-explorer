"""Montclair State University station as meshes: the footbridge over the tracks with its lantern,
lifts and glazed stairs, and the island platform under its canopy. Each plan entry gets its
materials and its place here."""

from facade import mesh
from facade.lines import frame

from . import assembly, canopy, platform
from .materials import MATERIALS

OWN = {"platform": platform, "canopy": canopy}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    plan = assembly.whole(plan)
    parts = OWN.get(plan["name"], assembly).parts(plan)
    made = [("SW_MSU_Station_" + name, *rest) for name, *rest in assembly.finished(plan, parts)]
    return mesh.objects(made, MATERIALS, frame(plan), "msustation", join=True)
