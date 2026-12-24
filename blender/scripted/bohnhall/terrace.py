"""The terrace north of the dining wing, over the slope: its slab, the wall it is drawn on and the
row of planters along its edge between two end walls. Pure; `parts` as in tower.py, the numbers are
in terrace.json."""

from facade import blocks
from facade.mass import Mass


def parts(p):
    d, out = p["deck"], {}
    for key, faces in Mass(d["s"], d["u"], d["z"]).faces("white", "paving").items():
        out.setdefault(key, []).extend(faces)
    boxes, soil = [], p["soil"]
    for q in p["planters"]:
        ring = [(q["s"][0], q["u"][0]), (q["s"][1], q["u"][0]), (q["s"][1], q["u"][1])]
        ring.append((q["s"][0], q["u"][1]))
        made = blocks.shell(ring, *q["z"], None, soil["inset"], q["z"][1] - soil["below"])
        boxes += made["wall"]
        out.setdefault("soil", []).extend(made["dark"])
    for q in (p["west_wall"], p["east_wall"]):
        boxes += blocks.box(q["s"], q["u"], q["z"])
    wall = blocks.box(d["s"], d["u"], (d["foot"], d["z"][0]))
    return [
        ("_deck_and_planters", [*out.items(), ("white", boxes)], []),
        ("_lower_wall_UNVERIFIED", [("white", wall)], []),
    ]
