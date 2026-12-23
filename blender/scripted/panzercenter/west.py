"""The gymnasium's west wall of long yellow brick between the pillars, with its bands of windows and
the doors of the first bay. Pure; `parts` as in front.py, the numbers are in west.json."""

from facade.masonry import block
from facade.mass import Mass, extruded

from .gymroof import blades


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
            wall.leaf("west", leaf, z, g | q.get("leaf", {}), q["lights"])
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
    size["d"] = deep - 0.02, deep + 0.03
    white = blades(line, wall.a("west", *v["s"]), v["z"], size)
    n, lamps, u = p["lamps"], [], w["u"][1]
    for s in n["at"]:
        for section, half in ((n["head"], n["wide"] / 2), (n["foot"], 0.05)):
            sides, ends = extruded([(u + o, z) for o, z in section], (s - half, s + half))
            lamps += [*sides, *ends]
    h, strips = p["hinges"], []
    for s in h["s"]:
        strips += block(line, wall.a("west", s - 0.012, s + 0.012), h["d"], h["z"])
    q = p["pulls"]
    u = w["u"][1] - q["out"]
    pulls = []
    for s in q["s"]:
        ends = [(s, u, z) for z in q["z"]]
        pulls.append(("alu", q["radius"], *ends))
        pulls += [("alu", q["radius"], e, (s, w["u"][1] - g["back"] - 0.02, e[2])) for e in ends]
    return [
        (
            "_wall",
            [*wall.faces("brick", "brick").items(), ("precast", sills), ("alu", strips)],
            pulls,
        ),
        ("_louvres_and_lamps", [("louvre", vents), ("white", white), ("lamp_grey", lamps)], []),
    ]
