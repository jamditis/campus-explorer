"""Bohn Hall as meshes. Each part has a plan file and a module of its own; here the parts get their
materials and their place, and the planters their plants."""

import plants
from facade import mesh
from facade.lines import frame

from . import dining, drive, entrance, northwing, rooftop, southwing, terrace, tower
from .materials import MATERIALS

PARTS = {
    "tower": tower,
    "entrance": entrance,
    "southwing": southwing,
    "northwing": northwing,
    "dining": dining,
    "terrace": terrace,
    "drive": drive,
    "rooftop": rooftop,
}


def planting(plan, base, at):
    """The rows of low plants that fill the planters of a plan, each along its `path`."""
    rows = []
    for k, q in enumerate(plan.get("hedges", ())):
        line = [at(*p, q["z"]) for p in q["path"]]
        row = plants.hedge(f"{base}_plants_{k}", line, lambda *_, z=q["z"]: z, q["high"], q["wide"])
        row["tile"] = "bohnhall"
        rows.append(row)
    return rows


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    base = "SW_Bohn_Hall_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in PARTS[plan["name"]].parts(plan)]
    at = frame(plan)
    return [*mesh.objects(made, MATERIALS, at, "bohnhall", join=True), *planting(plan, base, at)]
