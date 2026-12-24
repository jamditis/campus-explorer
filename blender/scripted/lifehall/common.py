"""What several parts of Life Hall share: which way a wall looks, windows under a lintel, and the
bands that run along the walls: base, string course and coping. Pure."""

from facade import blocks

# facade.mass.Mass names its walls for a building whose s runs north; here s runs south
WEST, SOUTH, EAST, NORTH = "east", "north", "west", "south"


def window(block, side, at, w, g):
    """A window of the block with its middle at `at`: a lintel over it and a sill under it that
    stand out a little, the frame in its reveal, posts and rails. `w` has its numbers, `g` those of
    the frame."""
    half, (z0, z1), top, low = w["half"], w["z"], w["lintel"], w["sill"]
    ends = (at - top["half"], at + top["half"])
    block.patch(side, ends, (z1, top["top"]), -top["out"], top.get("what", "wall"))
    ends = (at - low["half"], at + low["half"])
    block.patch(side, ends, (low["foot"], z0), -low["out"], "stone")
    block.window(side, (at - half, at + half), w["z"], g, [at + p for p in w["posts"]], w["rails"])


def flat(out, z0, z1):
    """The profile of a flat band that stands `out` from its wall."""
    return [(-0.05, z0), (out, z0), (out, z1), (-0.05, z1)]


def base(path, b, foot, upper=None):
    """The stone base along a path on the walls: two courses of grey blocks with a joint between
    them, and the cap over them. `upper` are the paths of the upper course and the cap, where
    windows come down between them."""
    low, c, out, half = b["top"] - b["cap"], b["cap_out"], b["out"], 0.005
    cap = [(-0.05, low), (c, low), (c, b["top"] - 0.02), (c - 0.02, b["top"]), (-0.05, b["top"])]
    second = flat(out, b["seam"] + half, low)
    seam = flat(out - 0.01, b["seam"] - half - 0.005, b["seam"] + half + 0.005)
    first, grey, stone, dark = blocks.strip(path, flat(out, foot, b["seam"] - half)), [], [], []
    for way in upper or [path]:
        grey += blocks.strip(way, second)
        stone += blocks.strip(way, cap)
        dark += blocks.strip(way, seam)
    return [("base", first + grey), ("stone", stone), ("seam", dark)]


def upright(path, out, z):
    """The dark joint between two blocks of a course that stands `out` from its wall."""
    ring = [(out - 0.02, z[0]), (out + 0.003, z[0]), (out + 0.003, z[1]), (out - 0.02, z[1])]
    return ("seam", blocks.strip(path, ring))


def coping_joint(path, c):
    """The joint between two lengths of coping, down its three courses."""
    ring, z = [(-0.01, c["z"][0])], c["z"][0]
    for out, top in zip(c["out"], c["z"][1:], strict=True):
        ring += [(out + 0.003, z), (out + 0.003, top)]
        z = top
    return ("seam", blocks.strip(path, [*ring[:-1], (ring[-1][0], z - 0.018), (-0.01, z - 0.018)]))


def coping(path, c, wide):
    """The top of a parapet `wide` across: three courses of stone, each further out than the one
    under it, and a dark metal cap."""
    low, *marks = c["z"]
    ring, z = [(-0.02, low)], low
    for out, top in zip(c["out"], marks, strict=True):
        ring += [(out, z), (out, top)]
        z = top
    ring += [(-wide - 0.03, z), (-wide - 0.03, z - 0.05), (-0.02, z - 0.05)]
    lip = c["out"][-1] + 0.015
    cap = [
        (-wide - 0.045, z - 0.018),
        (lip, z - 0.018),
        (lip, z + 0.02),
        (-wide - 0.045, z + 0.02),
    ]
    return [("stone", blocks.strip(path, ring)), ("flashing", blocks.strip(path, cap))]
