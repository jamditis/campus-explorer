"""The outside of the College of Communication and Media as meshes. Each part has its numbers in
front.json or roofs.json and a module of its own; here it gets its materials and its place. The
walls to the east that no photograph shows stay with the shell
(ccom_shell.json, building.py)."""

from facade import mesh
from facade.lines import frame

from . import entrance, link, roofs, roofworks, south, tower, west
from .materials import MATERIALS

PARTS = {
    "west": west,
    "south": south,
    "tower": tower,
    "entrance": entrance,
    "roof": roofs,
    "roofworks": roofworks,
    "link": link,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    made = [
        ("SW_CCOM" + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)
    ]
    return mesh.objects(made, MATERIALS, frame(plan), "ccom", join=True)
