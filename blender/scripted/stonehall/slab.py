"""The long two-storey slab: white brick, windows of two lights in dark red frames, a red roof edge
over a white soffit. Pure; `parts` returns [(label, [(material key, faces)], rods)], the numbers are
in slab.json."""

from facade import blocks
from facade.masonry import block

from . import walls


def _door(m, side, d, g):
    """A dark red leaf beside a light of glass that is as tall as the door and the panel over it."""
    m.patch(side, d["at"], d["z"], g["back"] - 0.015, "frame")
    m.window(side, d["light"], d["z"], g, (), ())
    m.patch(side, d["leaf"], (d["z"][0] + 0.02, d["top"]), g["back"] + 0.02, "door")
    m.patch(side, d["leaf"], (d["top"] + 0.07, d["z"][1] - 0.07), g["back"] + 0.02, "door")


def _stair(m, side, t, g):
    """A strip from the ground to the soffit: the exit door, red panels between the floors and glass
    before the stair."""
    s0, s1 = t["at"]
    z0, z1 = t["z"]
    m.window(side, t["at"], t["z"], g, [t["post"]], t["rails"], {(0, 1): "door", (1, 1): "door"})
    leaf = sorted((t["post"] - t["hand"] * 0.06, s1 - 0.09 if t["hand"] < 0 else s0 + 0.09))
    m.patch(side, leaf, (z0 + 0.02, t["rails"][0] - 0.05), g["back"] + 0.02, "door")
    pane = (leaf[0] + 0.16, leaf[1] - 0.16), (z0 + 1.0, t["rails"][0] - 0.25)
    m.patch(side, *pane, g["back"] + 0.05, "glass")


def _west_things(p, m):
    """What hangs on the west front: the fire alarm box, the vent box and the round light."""
    line, pieces = m.line("west"), []
    for b in p["boxes"]:
        faces = block(line, m.a("west", *b["s"]), (-b["out"], 0.02), b["z"])
        pieces.append((b["what"], faces))
    return [*pieces, *walls.lights(m, p["lights"])]


def parts(p):
    g, out = p["g"], []
    for entry in p["blocks"]:
        m, sills = walls.walls(entry, g)
        for side, things in entry.get("sides", {}).items():
            for d in things.get("doors", ()):
                _door(m, side, d, g)
            for t in things.get("stairs", ()):
                _stair(m, side, t, g)
            for r in things.get("recesses", ()):
                m.patch(side, r["at"], r["z"], r["deep"], "brick")
                m.patch(side, r["door"], (r["sill"], r["head"]), r["deep"] + 0.05, "door")
        pieces = [*m.faces("brick", "membrane").items(), ("white", sills)]
        if entry["label"] == "_west_front":
            out.append(("_west_front_fittings", _west_things(p, m), []))
        out.append((entry["label"], pieces, []))
    r, j = p["roof"], p["roof"]["joint"]
    lid = walls.roof(r["ring"], r)
    cover = blocks.box(j["s"], j["u"], (r["sheet"] - 0.02, r["sheet"] + j["high"]))
    out.append(("_roof", [*lid, ("joint", cover)], []))
    return out
