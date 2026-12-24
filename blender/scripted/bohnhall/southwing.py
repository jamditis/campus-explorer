"""The low south wing with its stair house, the glazed vestibule on its roof and the white block at
the foot of the tower. Pure; `parts` as in tower.py, the numbers are in southwing.json."""

from facade import blocks

from . import walls
from .rooftop import railing


def parts(p):
    v, r = p["vestibule_roof"], p["rails"]
    rods = [rod for q in r for path in q["paths"] for rod in railing(path, q["z"], q)]
    d = p["downpipe"]
    pipe = ("white", d["radius"], (*d["at"], d["z"][0]), (*d["at"], d["z"][1]))
    unit = blocks.box(*(p["unit"][k] for k in "suz"))
    return [
        *walls.shells(p),
        ("_vestibule_roof", [("white", blocks.box(v["s"], v["u"], v["z"])), ("unit", unit)], []),
        ("_roof_rail", [], [*rods, pipe]),
    ]
