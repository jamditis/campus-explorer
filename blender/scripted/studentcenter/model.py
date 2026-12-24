"""The Student Center from outside, as meshes. Each part has a plan file and a module of its own;
here the parts get their materials and their place."""

from facade import mesh
from facade.lines import frame

from . import box, front, main, prints, pylons, roof, wings
from .materials import MATERIALS

PARTS = {
    "main": main,
    "pylons": pylons,
    "wings": wings,
    "box": box,
    "front": front,
    "prints": prints,
    "roof": roof,
}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Student_Center_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "studentcenter", join=True)
