"""The Kasser Theater without its two arcades as meshes: every part of parts.py as one object, in
its place and its materials."""

from facade import mesh
from facade.lines import frame

from .parts import MATERIALS, parts


def build(plan, name):
    base = name.removesuffix("_UNVERIFIED")
    made = [
        (base + label, pieces, [("bronze", 0.008, *rod) for rod in rods])
        for label, pieces, rods in parts(plan)
    ]
    return mesh.objects(made, MATERIALS, frame(plan), "kassertheater")
