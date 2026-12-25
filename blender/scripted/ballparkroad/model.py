"""The practice cage and the light mast beside it as mesh objects, in the ball park's materials."""

from facade import mesh
from facade.lines import frame
from yogistadium import masts
from yogistadium.materials import MATERIALS as BALLPARK

from .cage import cage

MATERIALS = {
    "black": BALLPARK["black"],
    "net": BALLPARK["net"],
    "pole": BALLPARK["pole"],
    "concrete": BALLPARK["nosing"],
    "lamp_bowl": BALLPARK["vent"],
    "flood": BALLPARK["flood"],
}
PARTS = {"cage": cage, "mast": masts.parts}


def build(plan, _name):
    base = "SW_" + plan["name"].replace(" ", "_")
    parts = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["part"]](plan)]
    return mesh.objects(parts, MATERIALS, frame(plan), "ballparkroad", join=True)
