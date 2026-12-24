"""The transmitter building beside the TV tower: one storey under a flat roof with its machines.

Pure. No photograph shows a wall, so the walls and the door are parts that end in `_UNVERIFIED`.
"""

from facade import blocks
from facade.lines import Line
from facade.mass import upright

from .shapes import post, solid


def parts(p):
    ring = [tuple(v) for v in p["outline"]]
    s = ring[1][0]
    return [
        ("_roof", _roof(p, ring), []),
        ("_walls_UNVERIFIED", [("wall", solid(ring, p["foot"], p["roof"] - 0.06))], []),
        ("_door_UNVERIFIED", _door(p["door"], s), []),
    ]


def _roof(p, ring):
    (s, u), z, e = ring[2], p["roof"], p["edge"]
    band = [
        (-e["wide"], z - e["deep"]),
        (0.06, z - e["deep"]),
        (0.06, z + e["high"]),
        (-e["wide"], z + e["high"]),
    ]
    slab = blocks.box((0.05, s - 0.05), (0.05, u - 0.05), (z - 0.2, z))
    joint = blocks.box((0.1, s - 0.1), (p["joint"] - 0.1, p["joint"] + 0.1), (z - 0.1, z + 0.09))
    units = []
    for a, b, top in p["units"]:
        units += blocks.box(a, b, (z - 0.05, top))
    dome = p["dome"]
    skin, lids = blocks.turned(dome["at"], [(r, z + h) for r, h in dome["profile"]], 12)
    return [
        ("roof", slab),
        ("trim", blocks.loop(ring, band) + joint),
        ("unit", units + lids),
        ("round unit", skin),
    ]


def _door(d, s):
    """A steel door in its frame on the east wall, over a low step."""
    wall = Line((s, d["at"][0]), 90)
    w, h, z, f = d["at"][1] - d["at"][0], d["high"], d["sill"], d["frame"]
    frame = [
        (-f, z),
        (0, z),
        (0, z + h),
        (w, z + h),
        (w, z),
        (w + f, z),
        (w + f, z + h + f),
        (-f, z + h + f),
    ]
    leaf = [(0, z), (w, z), (w, z + h), (0, z + h)]
    step = d["step"]
    return [
        ("trim", upright(wall, frame, (-0.09, 0.05))),
        ("door", upright(wall, leaf, (-0.03, 0.05))),
        (
            "footing",
            blocks.box((s - 0.05, s + step[0]), (d["at"][0] - 0.3, d["at"][1] + 0.3), (step[1], z)),
        ),
        ("grey", post((s + 0.07, d["at"][1] - 0.12), (z + 0.95, z + 1.1), 0.05)),
    ]
