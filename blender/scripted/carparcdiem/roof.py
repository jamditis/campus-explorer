"""CarParc Diem's top level: the deck with the last ramp, the end wall over the ramp's foot, the
piers, the lamps on the ramp walls and the pavilion over the stair at the north-west corner.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math
from itertools import pairwise

from facade import blocks, hiproof

from . import structure


def deck(d):
    """The roof with the last ramp: [(material key, faces), ...]."""
    n = len(d["levels"]) - 1
    made = [structure.decks(d, n), structure.ramp(d, n)]
    return [
        ("painted", [ring for m in made for ring in m["face"]]),
        ("slab", [ring for m in made for ring in m["rim"]]),
        ("tee", [ring for m in made for ring in m["back"]]),
    ]


def walls(d, plan):
    """The end wall over the ramp's foot, the piers at the ramp walls' ends and beyond them, and
    those on the walls that carry the lamps."""
    e, p, n, top = d["end_wall"], plan["piers"], plan["lamps"], d["ramp_walls"]["top"]
    out = blocks.box(e["s"], e["u"], (d["levels"][-1] - 1.0, top))
    for at in p["at"]:
        out += blocks.box(*at, p["z"])
    long, wide = n["pier"]
    for s in n["s"][1:-1]:
        for u in d["valleys"]:
            ends = (s - long, s + long), (u - wide, u + wide)
            out += blocks.box(*ends, (top - 0.3, p["z"][1]))
    return out


def bollards(d, p):
    """The yellow posts before the south-east tower."""
    r, out = p["radius"], []
    for s, u in p["at"]:
        z = structure.surface(d, len(d["levels"]) - 1, s, u)
        profile = [(r, z - 0.05), (r, z + p["high"]), (0.6 * r, z + p["high"] + 0.05)]
        out += [ring for faces in blocks.turned((s, u), profile, 10) for ring in faces]
    return out


def lamps(d, p):
    """Black poles with two flat heads across the wall, a lens under each."""
    out = {"lamp": [], "lens": []}
    h, (long, wide, high) = p["pole"] / 2, p["head"]
    for s in p["s"]:
        for u in d["valleys"]:
            plate, thick = p["plate"]
            e = plate / 2
            out["lamp"] += blocks.box(
                (s - e, s + e), (u - e, u + e), (p["foot"] - 0.02, p["foot"] + thick)
            )
            out["lamp"] += blocks.box((s - h, s + h), (u - h, u + h), (p["foot"], p["top"]))
            z = p["top"] - high
            for v in (-1, 1):
                ends = sorted((u + v * h, u + v * p["arm"]))
                out["lamp"] += blocks.box((s - 0.04, s + 0.04), ends, (z + 0.02, z + 0.09))
                ends = sorted((u + v * p["arm"], u + v * (p["arm"] + wide)))
                out["lamp"] += blocks.box((s - long / 2, s + long / 2), ends, (z, z + high))
                m, (a, b, deep) = sum(ends) / 2, p["lens"]
                lens = (s - a / 2, s + a / 2), (m - b / 2, m + b / 2)
                out["lens"] += blocks.box(*lens, (z - deep, z + 0.01))
    return list(out.items())


def pavilion(p):
    """The hip roof on thin posts over the head of the stair."""
    posts, h = p["posts"], p["posts"]["half"]
    out = [
        ring
        for s, u, z in posts["at"]
        for ring in blocks.box((s - h, s + h), (u - h, u + h), (z, posts["top"]))
    ]
    return [*hiproof.roof(p["place"], p["roof"]).items(), ("post", out)]


def guard(g):
    """The black rail round the head of the stair."""
    out = []
    for z in g["rails"]:
        e = 0.0225
        out += blocks.strip(g["path"], [(-e, z - 2 * e), (e, z - 2 * e), (e, z), (-e, z)])
    for p, q in pairwise(g["path"]):
        n = max(1, round(math.dist(p, q) / g["post"]))
        for k in range(n + (q == g["path"][-1])):
            s, u = (a + (b - a) * k / n for a, b in zip(p, q, strict=True))
            h = 0.036
            foot = g["foot"], g["rails"][-1] - 0.02
            out += blocks.box((s - h, s + h), (u - h, u + h), foot)
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    d = structure.read()
    return [
        ("_deck", deck(d), []),
        ("_end_wall", [("grey", walls(d, plan))], []),
        ("_bollards", [("bollard", bollards(d, plan["bollards"]))], []),
        ("_lamps", lamps(d, plan["lamps"]), []),
        ("_pavilion", pavilion(plan["pavilion"]), []),
        ("_stair_guard_UNVERIFIED", [("rail", guard(plan["guard"]))], []),
    ]
