"""Chapin Hall, the John J. Cali School of Music and the Leshowitz Recital Hall as meshes. Each part
has a plan file and a module of its own; here the parts get their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import (
    belltower,
    entrance,
    gable,
    halfround,
    hall,
    lowwings,
    middle,
    recital,
    roofs,
    stairblock,
    towers,
)
from .materials import MATERIALS

PARTS = {
    "hall": hall,
    "gable": gable,
    "roofs": roofs,
    "towers": towers,
    "middle": middle,
    "entrance": entrance,
    "halfround": halfround,
    "lowwings": lowwings,
    "recital": recital,
    "stairblock": stairblock,
    "belltower": belltower,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Chapin_Hall_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "chapinhall")
