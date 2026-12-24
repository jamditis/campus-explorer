"""The diner's flat white roof behind the barrel, with the black ducts, the grey units and the
vents on it, and the cold store and machines behind the north wall.

Pure: a face is a ring of (s, u, z) that looks out.
"""

import math

from facade import blocks
from facade.steelwork import solid

from . import shapes


def parts(p):
    out = [("roof", solid([tuple(v) for v in p["deck"]["ring"]], *p["deck"]["z"]))]
    out.append(("roof", blocks.box(*p["passage"])))
    for s, u, z in p["parapets"]:
        out.append(("panel", blocks.box(s, u, z)))
        cap = [(s[0] - 0.02, s[1] + 0.07), (u[0] - 0.02, u[1] + 0.07), (z[1] - 0.03, z[1] + 0.02)]
        out.append(("chrome", blocks.box(*cap)))
    for d in p["ducts"]:
        w = d["wide"] / 2
        ring = [(-w, d["z"][0]), (w, d["z"][0]), (w, d["z"][1]), (-w, d["z"][1])]
        out.append(("duct", blocks.strip([tuple(v) for v in d["path"]], ring)))
    for key, group in p["units"].items():
        out += [(key, blocks.box(*b)) for b in group]
    for s, u, r, z0, z1 in p["vents"]:
        skin, lids = blocks.turned(
            (s, u), [(r, z0), (r, z1 - 0.12), (1.5 * r, z1 - 0.1), (1.5 * r, z1)], 12
        )
        out += [("round vent", skin), ("vent", lids)]
    return [("", out, _camera(p["camera"])), ("_machines_behind", _behind(p["behind"]), [])]


def _camera(c):
    """The watching camera on its bent pole at the west end."""
    s, u, z = c["at"]
    turn = [math.pi * i / 6 for i in range(7)]
    r = c["reach"] / 2
    bow = [(s - r + r * math.cos(t), u, z + c["high"] + r * math.sin(t)) for t in turn]
    way = [(s, u, z), *bow]
    rods = [("unit", 0.02, a, b) for a, b in zip(way, way[1:], strict=False)]
    x, y, h = way[-1]
    return [
        *rods,
        ("vent", 0.1, (x, y, h - 0.12), (x, y, h + 0.02)),
        ("glass", 0.075, (x, y, h - 0.2), (x, y, h - 0.1)),
    ]


def _behind(b):
    out = []
    for s, u, z in b["store"]:
        out.append(("panel", blocks.box(s, u, (z[0], z[1] - 0.06))))
        out.append(
            (
                "roof",
                blocks.box((s[0] - 0.05, s[1] + 0.05), (u[0], u[1] + 0.05), (z[1] - 0.08, z[1])),
            )
        )
    out.append(("duct", blocks.box(*b["store_end"])))
    for s, u, z in b["machines"]:
        out.append(("unit", blocks.box(s, u, z)))
        grille = [((s[0] + 0.1, s[1] - 0.1)), (u[1] - 0.05, u[1] + 0.02), (z[0] + 0.75, z[1] - 0.1)]
        out.append(("joint", blocks.box(*grille)))
        fan = [
            ((s[0] + s[1]) / 2 + 0.35 * math.cos(t), (u[0] + u[1]) / 2 + 0.35 * math.sin(t))
            for t in shapes.around(14)
        ]
        out.append(("duct", solid(fan, z[1] - 0.02, z[1] + 0.03)))
    out += [("duct", blocks.box(*d)) for d in b["risers"]]
    return out
