"""Russ Hall with its west annex as meshes. Each part has a plan file and a module of its own; here
the parts get their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import annex, bay, fronts, roof, south, towers
from .materials import MATERIALS

PARTS = {
    "fronts": fronts,
    "bay": bay,
    "roof": roof,
    "towers": towers,
    "south": south,
    "annex": annex,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Russ_Hall_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "russhall")
