"""Red Hawk Deck as meshes. Each part of the deck has a plan file and a module of its own; here the
parts get their materials and their place. The closed levels and the roof have the material key
"painted": it shows the stall lines of the plan's `markings`. The plan entry of floors.json is
called `levels`: the export takes what is called a floor out of the far version."""

from facade import mesh
from facade.lines import frame

from . import cage, entrance, floors, fronts, gallery, roof, towers, way_in
from .materials import MATERIALS

PARTS = {
    "fronts": fronts,
    "gallery": gallery,
    "levels": floors,
    "roof": roof,
    "towers": towers,
    "way_in": way_in,
    "cage": cage,
    "entrance": entrance,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Red_Hawk_Deck_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    paint = {"painted": mesh.painted(plan)} if plan.get("sheets") else {}
    return mesh.objects(made, MATERIALS, frame(plan), "redhawkdeck", paint)
