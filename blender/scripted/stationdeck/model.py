"""The station's parking deck with its clock tower as meshes. Each part has a plan file and a module
of its own; here the parts get their materials and their place. The roof has the material key
"painted", which shows the stall lines of the plan's `markings`. The closed storeys are called
`levels`: the export takes what is called a floor out of the far version."""

from facade import mesh, unseen
from facade.lines import frame

from . import entrance, fronts, roof, structure, towers
from .materials import MATERIALS

PARTS = {
    "fronts": fronts,
    "levels": structure,
    "roof": roof,
    "entrance": entrance,
    "clock_tower": towers,
    "clock_tower_roof_door": towers,
    "stair_tower": towers,
    "stair_tower_roof_door": towers,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Station_Deck_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    paint = {"painted": mesh.painted(plan)} if plan.get("sheets") else {}
    return mesh.objects(made, MATERIALS, frame(plan), "stationdeck", paint, join=True)
