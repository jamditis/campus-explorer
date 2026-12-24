"""The outside of Yogi Berra Stadium as meshes. Each part has a plan file and a module of its own;
here the parts get their materials and their place."""

from facade import mesh, swings, unseen
from facade.lines import frame

from . import (
    boards,
    bullpens,
    dugouts,
    gate,
    houses,
    masts,
    net,
    pressbox,
    pylons,
    seats,
    stair,
    yard,
)
from .materials import MATERIALS

MODULES = {
    gate: ["Gate"],
    pylons: ["Entrance"],
    stair: ["Stair"],
    houses: ["Tickets"],
    pressbox: ["Press_Box"],
    seats: ["Seats_3B", "Seats_Home_3B", "Seats_Home", "Seats_Home_1B", "Seats_1B"],
    dugouts: ["Dugout_3B", "Dugout_1B"],
    boards: ["Scoreboard", "Long_Board", "Batters_Eye"],
    net: ["Backstop"],
    yard: ["Terrace", "Concourse"],
    bullpens: ["Bullpen_LCF", "Bullpen_RCF", "Shed_CF"],
    masts: [f"Mast_{at}" for at in ("Home_3B", "Home_1B", "3B", "LF", "LCF", "RCF", "RF")],
}
PARTS = {name: module for module, names in MODULES.items() for name in names}


def build(plan, _name):
    """The part that the plan entry names. A label ends in `_UNVERIFIED` where it is inferred; one
    that starts with `DOOR_` is the whole name of a leaf that opens."""
    base, at = "SW_Yogi_Stadium_" + plan["name"], frame(plan)
    parts = unseen.apart(PARTS[plan["name"]].parts(plan), plan.get("unseen", []))
    made = [(base + label, pieces, rods) for label, pieces, rods in parts]
    objects = mesh.objects(made, MATERIALS, at, "yogistadium", join=True)
    if plan["name"] == "Entrance":
        for ob in objects:
            if "DOOR_" in ob.name:
                ob.name = ob.name.removeprefix(base)
                ob["door"] = door(plan, ob.name, at)
                for slot in ob.material_slots:  # so that the export leaves the leaf by itself
                    slot.material["door_leaf"] = ob.name
    return objects


def door(plan, name, at):
    """How a leaf of the middle gate opens, into the stadium: the landing before the stair is level
    and wide enough for it."""
    hinge, free = ((*q, 0.0) for q in pylons.doors(plan)[name])
    (x0, y0, _), (x1, y1, _) = at(0.0, 0.0, 0.0), at(0.0, 1.0, 0.0)
    sill, head = plan["gate"]["sill"], plan["gate"]["high"]
    ends = at(*hinge)[:2], at(*free)[:2]
    return swings.swing("yogi_stadium_gate", "yogi_stadium", *ends, (x1 - x0, y1 - y0), sill, head)
