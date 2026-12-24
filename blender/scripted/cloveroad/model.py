"""The university's buildings on Clove Road from outside as meshes: the Center for Clinical Services
with its head building, Vehicle Maintenance and University Facilities. Each has a plan file with a
frame of its own (s along its front, u square to it on the left); one module builds all three."""

from facade import mesh
from facade.lines import frame

from . import shed
from .materials import MATERIALS


def build(plan, _name):
    base = "SW_Clove_Road_" + plan["name"]
    made = [(base + label, pieces, rods) for label, pieces, rods in shed.parts(plan)]
    return mesh.objects(made, MATERIALS, frame(plan), "cloveroad", join=True)
