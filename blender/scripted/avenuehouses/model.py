"""The twelve houses on Normal Avenue as meshes, ten of the university and the two between them: one
plan file for each house, and one set of shapes for all of them."""

from facade import mesh
from facade.lines import frame

from .house import parts
from .materials import MATERIALS


def build(plan, _name):
    base = "SW_Avenue_House_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in parts(plan)]
    used = {key.split()[-1] for _, pieces, _ in made for key, _ in pieces}
    materials = {key: m for key, m in MATERIALS.items() if key in used}
    return mesh.objects(made, materials, frame(plan), "avenuehouses", join=True)
