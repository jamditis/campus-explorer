"""The outside of the Center for Environmental and Life Sciences as meshes. Each part has a plan
file and a module of its own with the same name; the rooftop's is a list of plain things. Here the
parts get their materials and their place."""

from facade import fittings, mesh, unseen
from facade.lines import frame

from . import gables, porches, roof, terrace, walls
from .materials import MATERIALS

PARTS = {
    "walls": walls,
    "gables": gables,
    "roof": roof,
    "rooftop": fittings,
    "terrace": terrace,
    "porches": porches,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_CELS_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "celsexterior", join=True)
