"""Panzer Athletic Center as meshes. Each part has a plan file and a module of its own; here the
parts get their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import front, frontroof, gable, gym, link, middle, south, west, westblock, wings
from .materials import MATERIALS

PARTS = {
    "front": front,
    "frontroof": frontroof,
    "wings": wings,
    "gym": gym,
    "gable": gable,
    "west": west,
    "westblock": westblock,
    "middle": middle,
    "link": link,
    "south": south,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Panzer_center_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "panzercenter", join=True)
