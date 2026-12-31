"""The stone church on Mount Hebron Road from outside as mesh objects, from its plan file: stone
walls, piers and windows, shingled roofs, the spire, and what stands on, before and beside them. A
plan entry says which builder it needs by the lists it holds."""

from facade import fittings, mesh
from facade.lines import frame

from . import shingles, spire, walls
from .materials import MATERIALS

BUILDERS = {"walls": walls, "roofs": shingles, "spire": spire, "parts": fittings}


def pieces(plan):
    """[(label, [(material key, faces), ...], rods), ...], each label once."""
    out = {}
    for key, builder in BUILDERS.items():
        if key not in plan:
            continue
        for label, faces, rods in builder.parts(plan):
            held = out.setdefault(label, ([], []))
            held[0].extend(faces)
            held[1].extend(rods)
    return [(label, faces, rods) for label, (faces, rods) in out.items()]


def build(plan, _name):
    base = "SW_StoneChurch_" + plan["name"]
    made = [(base + label, faces, rods) for label, faces, rods in pieces(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "stonechurch", join=True)
