"""The softball stadium from outside as mesh objects: the house with the press box, both sides with
wall, ramp and dugout, the walk before the seats, net, foul poles, scoreboard and light masts. The
seats are stands of the plan (seating.py). Each entry has a frame of its own; the left side is the
right one's mirror image with its own measures."""

from facade import mesh
from facade.lines import frame
from yogistadium import masts
from yogistadium.materials import MATERIALS as BALLPARK

from . import field, house, side
from .shapes import mirrored

# the ball park up the hill has the same materials: what both have costs nothing more to draw
MATERIALS = {
    "wall": ("plaster", "panzer_white_stucco", "#dcdad2", 0.92, 0),
    "roof": BALLPARK["shed"],
    "concrete": BALLPARK["nosing"],
    "ledge": BALLPARK["nosing"],
    "rail": BALLPARK["rail"],
    "door": BALLPARK["timber"],  # nearly black with a little red, as in the photographs
    "eye": BALLPARK["coping"],
    "table": BALLPARK["coping"],
    "shutter": BALLPARK["bench"],
    "bench": BALLPARK["bench"],
    "vent": BALLPARK["vent"],
    "glass": BALLPARK["glass"],
    "dark": BALLPARK["black"],
    "black": BALLPARK["black"],
    "net": BALLPARK["net"],
    "pole": BALLPARK["pole"],
    "lamp_bowl": BALLPARK["vent"],
    "flood": BALLPARK["flood"],
    "board": BALLPARK["sign_blue"],
    "red": BALLPARK["board"],
    "pale": BALLPARK["notice"],
    "digits": BALLPARK["screen"],
}
PARTS = {
    "house": house.parts,
    "side": side.parts,
    "walk": field.walk,
    "net": field.net,
    "foul_poles": field.foul_poles,
    "board": field.board,
    "tables": field.tables,
    "mast": masts.parts,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    parts = PARTS[plan["part"]](plan)
    if plan.get("mirror"):
        parts = mirrored(parts)
    base = "SW_Softball_" + plan["name"].removeprefix("soft ").replace(" ", "_")
    tail = "_UNVERIFIED" if plan.get("inferred") else ""
    made = [(base + label + tail, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "softballground", join=True)
