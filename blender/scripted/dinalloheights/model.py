"""Dinallo Heights as meshes: Whitman, Parker, Einstein and Basilone Halls and what joins them.
Each part has a plan file; the halls, the links and the low blocks share one module. Here they get
their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import drivewall, pergola, portal, rooftop, stair, tower, vestibule, wing
from .materials import MATERIALS

PARTS = {
    "whitman": wing,
    "parker": wing,
    "einstein": wing,
    "basilone": wing,
    "eastlink": wing,
    "westlink": wing,
    "lowbuilding": wing,
    "annex": wing,
    "tower": tower,
    "vestibule": vestibule,
    "pergola": pergola,
    "portal": portal,
    "roofeast": rooftop,
    "roofwest": rooftop,
    "roofbasilone": rooftop,
    "drivewall": drivewall,
    "stair": stair,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Dinallo_Heights_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "dinalloheights", join=True)
