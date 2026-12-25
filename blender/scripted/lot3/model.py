"""The open stair at the hall's wall over Lot 3 as meshes, in their materials and place."""

from facade import mesh
from facade.lines import frame

from . import stair

# those of the hall it leads to (panzercenter)
MATERIALS = {
    "tan": ("concrete", "panzer_end_wall", "#aea791", 0.92, 0),
    "white": ("plaster", "panzer_white_stucco", "#dcdad2", 0.92, 0),
    "maroon": ("metal", "panzer_fascia", "#7a2021", 0.5, 0.15),
    "door": ("metal", "panzer_door", "#8a1f22", 0.5, 0.15),
}


def build(plan, _name):
    """A label ends in `_UNVERIFIED` where it is inferred."""
    made = [("SW_Lot3_stair_at_the_hall" + label, *held) for label, *held in stair.parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "lot3", join=True)
