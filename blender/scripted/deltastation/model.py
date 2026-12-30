"""The Delta filling station on Valley Road from outside as mesh objects, from its plan file: shop,
canopy, pumps, signs and what stands in the yard. The builders are those of the places on US 46;
the feather flags have one of their own. A plan entry says which it needs by the lists it holds."""

from facade import fittings, flathall, mesh
from facade.lines import frame
from route46 import sheets, signs

from . import feathers
from .materials import MATERIALS

BUILDERS = {
    "blocks": flathall,
    "parts": fittings,
    "roofs": sheets,
    "signs": signs,
    "feathers": feathers,
}


def pieces(plan):
    """[(label, [(material key, faces), ...], rods), ...], each label once."""
    out = {}
    for key, builder in BUILDERS.items():
        if key not in plan:
            continue
        for label, faces, rods in builder.parts(plan):
            held = out.setdefault(label or "_walls", ([], []))
            held[0].extend(faces)
            held[1].extend(rods)
    return [(label, faces, rods) for label, (faces, rods) in out.items()]


def build(plan, _name):
    base = "SW_DeltaStation_" + plan["name"]
    made = [(base + label, faces, rods) for label, faces, rods in pieces(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "deltastation", join=True)
