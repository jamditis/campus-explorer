"""Montclair Heights station as meshes: two low platforms with their raised ends, the brick house,
three canopies, fences, signs, lamps and the ticket machine. Each plan entry gets its materials and
its place here."""

from facade import mesh
from facade.lines import frame
from msustation.assembly import finished

from . import fittings, house, platforms
from .materials import MATERIALS

OWN = {"house": house, "platform_west": platforms, "platform_east": platforms}


def raised(plan):
    """The plan's place in the model: its heights are the scan's, and the modelled railway lies
    `lift` higher than the real one."""
    at, lift = frame(plan), plan["lift"]
    return lambda s, u, z: at(s, u, z + lift)


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred."""
    parts = OWN.get(plan["name"], fittings).parts(plan)
    made = [("SW_Montclair_Heights_" + name, *rest) for name, *rest in finished(plan, parts)]
    return mesh.objects(made, MATERIALS, raised(plan), "heightsstation", join=True)
