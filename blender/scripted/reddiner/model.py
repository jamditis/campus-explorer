"""The outside of the Red Hawk Diner as meshes. Each part has a plan file and a module of its own
with the same name; here the parts get their materials and their place. The diner is closed since
the autumn of 2024, so nothing on it says that it is open."""

from facade import mesh, unseen
from facade.lines import frame

from . import band, body, court, entrance, roof, sign, steps
from .materials import MATERIALS

PARTS = {
    "body": body,
    "band": band,
    "entrance": entrance,
    "sign": sign,
    "steps": steps,
    "roof": roof,
    "court": court,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Red_Hawk_Diner_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "reddiner", join=True)
