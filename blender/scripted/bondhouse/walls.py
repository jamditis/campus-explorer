"""The main block of Bond House: walls of lapped boards on a stone foot, with the windows of the
front as the photograph of 1978 shows them, their shutters, and the other sides after the same
pattern. Pure; faces are rings of (s, u, z) that look out.
"""

from facade import blocks
from facade.blocks import side
from facade.mass import upright
from facade.outline import Outline

from . import joinery

SOUTH, NORTH, WEST = 3, 1, 2  # places of the sides in a ring that starts at the south front corner


def rows(spec, places):
    """The windows of one storey: its heights and sashes at several places."""
    return [{**{k: spec[k] for k in spec if k != "a"}, "a": a} for a in places]


def about(places, wide):
    return [(m - wide / 2, m + wide / 2) for m in places]


def gable(line, middle, top, fall, foot, deep=0.28):
    """The wall under a gable roof from the height `foot`, and its outline for the boards."""
    half = (top - foot) / fall
    ring = [(middle - half, foot), (middle + half, foot), (middle, top)]
    under = [(middle - half + 0.05, foot), (middle + half - 0.05, foot), (middle, top - 0.03)]
    return upright(line, ring, (0.0, deep)), under


def front(plan):
    n, m, g = plan["front"], plan["main"], plan["gables"]
    (s0, s1), (u0, _) = m["s"], m["u"]
    ring = [(s0, u0), (s1, u0), (s1, m["split"]), (s0, m["split"])]
    block, line = Outline(ring, (plan["sill"], plan["top"]), {"front": 0}), side(ring, 0)[0]
    windows = [w for k in ("upper", "floor") for w in rows(n[k], n[k]["a"])]
    for w in windows:
        joinery.pane(block, "front", w["a"], w["z"])
    made = joinery.merge(block.faces("wall", "wall"), *(joinery.window(line, w) for w in windows))
    z = plan["stone"], plan["frieze"][0]
    made["wall"] += joinery.boards(
        line, [(0.03, z[0]), (s1 - 0.03, z[0]), (s1 - 0.03, z[1]), (0.03, z[1])], windows
    )
    made["trim"] += joinery.corner(line, s1, (z[0], plan["frieze"][0]))
    middle, top = g["front"]
    slab, tri = gable(line, middle, top - g["under"], g["front_fall"], plan["top"])
    made["wall"] += slab
    # the boards of the gable run down between the two short cornices
    made["wall"] += joinery.boards(line, tri)
    made["wall"] += joinery.boards(
        line, [(2.0, z[1]), (9.85, z[1]), (9.85, plan["top"]), (2.0, plan["top"])]
    )
    return made


def others(plan):
    n, m, g = plan["sides"], plan["main"], plan["gables"]
    (s0, s1), (u0, u1), split = m["s"], m["u"], m["split"]
    whole = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    names = {"north": NORTH, "west": WEST, "south": SOUTH}
    # the solid behind the front's own; its walls are the rest of the three sides
    ring = [(s0, split), (s1, split), (s1, u1), (s0, u1)]
    block, made = Outline(ring, (plan["sill"], plan["top"]), names), []
    low, (z0, z1) = plan["stone"], plan["frieze"]
    for name, k in names.items():
        line, long = side(whole, k)
        shift = split if name == "north" else 0.0
        # places are the frame's own: u on the south and north walls, s on the west wall
        start, sign = {"north": (0.0, 1), "south": (u1, -1), "west": (s1, -1)}[name]
        spots = []
        for key in ("upper", "floor"):
            spots += rows(n[key], about([sign * (p - start) for p in n[name][key]], n["wide"]))
        for w in spots:
            joinery.pane(block, name, tuple(a - shift for a in w["a"]), w["z"])
            made.append(joinery.window(line, w))
        a0, a1 = 0.03, long - 0.03
        outline = [(a0, low), (a1, low), (a1, z0), (a0, z0)]
        over = name == "west"
        both = ("near", "far")
        trim = joinery.corner(line, long, (low, z0), both, over)
        trim += joinery.girdle(line, long, (z0, z1), 0.045, both, over)
        made.append({"wall": joinery.boards(line, outline, spots), "trim": trim})
        if name != "west":
            middle = sign * (g["ridge"][0] - start)
            slab, tri = gable(line, middle, g["ridge"][1] - g["under"], g["fall"], plan["top"])
            tri = [(tri[0][0], z1), (tri[1][0], z1), tri[1], tri[2], tri[0]]
            made.append({"wall": [*slab, *joinery.boards(line, tri)]})
    return joinery.merge(block.faces("wall", "wall"), *made)


def footing(plan):
    """The stone foot under the boards, a little proud of the wall, and the sloped board on it."""
    m = plan["main"]
    ring = [(m["s"][0], 0.0), (m["s"][1], 0.0), (m["s"][1], m["u"][1]), (m["s"][0], m["u"][1])]
    z = plan["stone"]
    stone = [(-0.1, plan["foot"]), (0.045, plan["foot"]), (0.045, z - 0.03), (-0.1, z - 0.03)]
    shed = [(-0.02, z - 0.03), (0.06, z - 0.03), (0.06, z), (0.035, z + 0.03), (-0.02, z + 0.03)]
    return {"stone": blocks.loop(ring, stone), "trim": blocks.loop(ring, shed)}


def frieze(plan):
    """The board under the cornice of the front, between the corners and the gable's field."""
    m, (z0, z1) = plan["main"], plan["frieze"]
    line = blocks.side([(0, 0), (m["s"][1], 0), (0, 1)], 0)[0]
    bar = joinery.timbersash.bar
    return {
        "trim": [
            *bar(line, (-0.045, 2.16), (z0, z1), (-0.045, 0.0)),
            *bar(line, (9.70, m["s"][1] + 0.045), (z0, z1), (-0.045, 0.0)),
        ]
    }


def parts(plan):
    line = blocks.side([(0, 0), (1, 0), (0, 1)], 0)[0]
    n = plan["front"]["shutters"]
    shutters = [f for a in n["a"] for f in joinery.shutter(line, a, n["z"])]
    shown = joinery.merge(front(plan), frieze(plan))
    return [
        ("_front", list(shown.items()), []),
        ("_foot_UNVERIFIED", list(footing(plan).items()), []),
        ("_shutters_UNVERIFIED", [("shutter", shutters)], []),
        ("_other_sides_UNVERIFIED", list(others(plan).items()), []),
    ]
