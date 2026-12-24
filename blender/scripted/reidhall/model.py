"""Irvin D. Reid Hall from outside as mesh objects, from its plan files."""

from facade import fittings, flathall, mesh, unseen
from facade.lines import frame

from . import entrance
from .materials import MATERIALS

PARTS = {"hall": flathall, "entrance": entrance, "yard": fittings, "roof": fittings}


def build(plan, _name):
    base = "SW_Reid_Hall_" + plan["name"]
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    return mesh.objects(made, MATERIALS, frame(plan), "reidhall", join=True)
