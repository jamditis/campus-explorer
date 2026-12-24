"""The low block on the slab's east side between two walls that stand over its roof, with a
terrace before it: seen only from the air. Pure; `parts` as in slab.py, the numbers are in
eastblock.json."""

from facade import blocks

from . import walls
from .stoops import guard


def parts(p):
    g = p["g"]
    m = walls.Outline(p["ring"], p["z"], p["names"])
    f = p["front"]
    m.window("east", f["s"], f["z"], g, f["posts"], f["rails"])
    sill = walls.sill(m, "east", f["s"], f["z"][0], g)
    fins = [face for s in p["fins"]["s"] for face in blocks.box(s, p["fins"]["u"], p["fins"]["z"])]
    caps = [
        face
        for s0, s1 in p["fins"]["s"]
        for face in blocks.box(
            (s0 - 0.03, s1 + 0.03),
            (p["fins"]["u"][0], p["fins"]["u"][1] + 0.03),
            (p["fins"]["z"][1] - 0.02, p["fins"]["z"][1] + 0.05),
        )
    ]
    t = p["terrace"]
    rods = [rod for rail in p["guard"]["rails"] for rod in guard(rail, p["guard"]["rail"])]
    return [
        ("_front_UNVERIFIED", [*m.faces("brick", "membrane").items(), ("white", sill)], []),
        ("_roof", walls.roof(p["roof"]["ring"], p["roof"]), []),
        ("_end_walls", [("brick", fins), ("fascia", caps)], []),
        ("_terrace", [("deck", blocks.box(t["s"], t["u"], t["z"]))], []),
        ("_terrace_guard_UNVERIFIED", [], rods),
    ]
