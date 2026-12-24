"""The open stair down to the basement beside the slab's east wall: two walls that stand over the
ground, a flight, a landing, a second flight and the floor before the door. Pure; `parts` as in
slab.py, the numbers are in stairwell.json."""

from facade import blocks

from .stoops import solid


def _steps(t):
    """The outline of the stair seen from the side: from the ground down each flight."""
    (s0, s1), foot = t["s"], t["foot"]
    line = [(s0, t["flights"][0]["z"][0])]
    for f in t["flights"]:
        (high, low), n = f["z"], f["risers"]
        for k in range(n):
            s = f["from"] + k * f["tread"]
            line += [(s, high + (low - high) * k / n), (s, high + (low - high) * (k + 1) / n)]
    return [(s0, foot), (s1, foot), (s1, line[-1][1]), *line[::-1]]


def parts(p):
    walls = [face for w in p["walls"] for face in blocks.box(w["s"], w["u"], w["z"])]
    e, door = p["end"], p["end"]["door"]
    leaf = blocks.box((e["s"][0] - 0.04, e["s"][0] + 0.02), door["u"], door["z"])
    return [
        ("", [("stoop", walls), ("stoop", solid(_steps(p["stair"]), p["stair"]["u"]))], []),
        ("_end_UNVERIFIED", [("stoop", blocks.box(e["s"], e["u"], e["z"])), ("door", leaf)], []),
    ]
