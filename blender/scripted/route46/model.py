"""The places on US 46 below Overlook Terrace from outside as mesh objects, from their plan files:
Li's Hot Pot & BBQ, McDonald's, and the Exxon station with its shop. A plan entry says which
builders it needs by the lists it holds."""

from facade import fittings, flathall, mesh
from facade.lines import frame

from . import sheets, signs
from .materials import MATERIALS

BUILDERS = {"blocks": flathall, "parts": fittings, "roofs": sheets, "signs": signs}


def pieces(plan):
    """[(label, [(material key, faces), ...], rods), ...], each label once. `walls_as` in the plan
    names the walls of a house with a side that no photograph shows."""
    out = {}
    for key, builder in BUILDERS.items():
        if key not in plan:
            continue
        for label, faces, rods in builder.parts(plan):
            held = out.setdefault(label or plan.get("walls_as", "_walls"), ([], []))
            held[0].extend(faces)
            held[1].extend(rods)
    return [(label, faces, rods) for label, (faces, rods) in out.items()]


def build(plan, _name):
    base = "SW_Route46_" + plan["name"]
    made = [(base + label, faces, rods) for label, faces, rods in pieces(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "route46", join=True)
