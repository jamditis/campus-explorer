"""The gymnasium's west wall of long yellow brick between the pillars, with its bands of windows and
the doors of the first bay. Pure; `parts` as in front.py, the numbers are in west.json."""

from facade.masonry import block
from facade.mass import Mass

from .gable import blades


def _ledge(wall, side, places, z, g, sill):
    a = wall.a(side, *places)
    return block(
        wall.line(side), a, (-sill["out"], g["back"] + 0.02), (z - sill["high"], z + 0.017)
    )


def _storey(wall, p):
    """The dark red wall of doors and panels in the first bay."""
    t, g = p["storey"], p["g"]
    wall.patch("west", t["s"], t["z"], g["back"], g["frame"])
    top = t["z"][0] + 0.02
    for name in ("glazed", "solid", "panels"):
        q = t[name]
        size = g | ({"deep": q["deep"], "pane": g["leaf"]} if "deep" in q else {})
        wall.window("west", q["s"], t["z"], size, q["posts"], q["rails"])
        for leaf in q.get("leaves", ()):
            z = top, q["rails"][0] - g["bar"] / 2
            wall.leaf("west", leaf, z, g, q.get("lights", ()))
    z = t["glazed"]["rails"][0] + g["bar"] / 2, t["z"][1] - g["bar"]
    for s in t["tops"]:  # one pane over each pair of doors
        wall.patch("west", s, z, g["back"] + g["deep"], g["pane"])


def parts(p):
    w, g = p["wall"], p["g"]
    wall = Mass(w["s"], w["u"], w["z"])
    line, sills = wall.line("west"), []
    for b in p["bands"]:
        wall.window("west", b["s"], b["z"], g, b["posts"], b["rails"])
        sills += _ledge(wall, "west", b["s"], b["z"][0], g, p["sill"])
    _storey(wall, p)
    vents, size = [], {"d": (0.01, 0.08), "pitch": 0.09, "thick": 0.015}
    for v in p["louvres"]:
        wall.patch("west", v["s"], v["z"], 0.09, "iron")
        a = wall.a("west", *v["s"])
        vents += blades(line, (a[0] + 0.002, a[1] - 0.002), v["z"], size)
    v, deep = p["storey"]["louvre"], g["back"]
    vents += blades(line, wall.a("west", *v["s"]), v["z"], size | {"d": (deep - 0.02, deep + 0.03)})
    n, lamps = p["lamps"], []
    for s in n["at"]:
        a = wall.a("west", s - n["wide"] / 2, s + n["wide"] / 2)
        lamps += block(line, a, (-n["out"], 0.02), n["z"])
    q = p["pulls"]
    u = w["u"][1] - q["out"]
    pulls = [("alu", q["radius"], *((s, u, z) for z in q["z"])) for s in q["s"]]
    return [
        ("_wall", [*wall.faces("brick", "brick").items(), ("precast", sills)], pulls),
        ("_louvres_and_lamps", [("unit", vents), ("white", lamps)], []),
    ]
