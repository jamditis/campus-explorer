"""CarParc Diem as meshes. Each part of the deck has a plan file and a module of its own; here the
parts get their materials and their place. The closed levels and the roof have the material key
"painted": it shows the stall lines of the plan's `markings`. The closed levels' plan entry is
called `levels`: the export takes what is called a floor out of the far version."""

from facade import mesh, unseen
from facade.lines import frame

from . import entrance, fronts, levels, roof, towers
from .materials import MATERIALS

PARTS = {
    "fronts": fronts,
    "tower_south": towers,
    "tower_north": towers,
    "entrance": entrance,
    "levels": levels,
    "roof": roof,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_CarParc_Diem_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    paint = {"painted": mesh.painted(plan)} if plan.get("sheets") else {}
    return mesh.objects(made, MATERIALS, frame(plan), "carparcdiem", paint, join=True)
