"""The outside of Hawk Crossings as meshes: the three rows Buteo, Accipiter and Falco. They are one
design with different steps, so they share these modules and the numbers of design.json; each row's
own file has its frame, its sections and what stands where."""

import json
from pathlib import Path

from facade import mesh
from facade.lines import frame
from facade.relief import merged

from . import fittings, pipes, portal, rooftop, walls
from .materials import MATERIALS

DESIGN = json.loads((Path(__file__).parent / "design.json").read_text())["design"]


def parts(plan):
    """[(label, [(material, faces), ...], rods)]. A label ends in `_UNVERIFIED` where no photograph
    shows the thing itself."""
    plan = dict(plan, design=DESIGN)
    seen = {True: "", False: "_UNVERIFIED"}
    out = [
        ("_walls", walls.walls(plan)),
        ("_mouldings", walls.mouldings(plan)),
        ("_front_windows", walls.glazing(plan, "front")),
        ("_rear_windows_UNVERIFIED", walls.glazing(plan, "rear")),
        ("_roof", merged(rooftop.vents(plan), rooftop.ridges(plan), rooftop.machines(plan))),
        ("_fittings", merged(fittings.name(plan), fittings.boxes(plan))),
    ]
    if "wing" in plan:
        out.append(("_wing_UNVERIFIED", fittings.wing(plan)))
    for key, make in (("portals", portal.portal), ("hoods", portal.hood), ("spouts", pipes.spout)):
        for known, end in seen.items():
            chosen = [make(plan, p) for p in plan[key] if p.get("seen", True) is known]
            if chosen:
                out.append((f"_{key}{end}", merged(*chosen)))
    for known, end in seen.items():
        lamps = [
            portal.lantern(plan, p, side)
            for p in plan["portals"]
            for side in p.get("lanterns", [])
            if p.get("seen", True) is known
        ]
        if lamps:
            out.append((f"_lamps{end}", merged(*lamps)))
    return [(label, list(made.items()), []) for label, made in out]


def build(plan, _name):
    base = "SW_Hawk_Crossings_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "hawkcrossings", join=True)
