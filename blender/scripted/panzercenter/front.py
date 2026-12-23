"""The pavilion on the avenue: stucco walls, four pilasters, three round-arched windows, the doors
below them, the names and the lanterns.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in front.json.
"""

import math

from facade import moulding
from facade.lines import Line
from facade.masonry import block
from facade.mass import Mass, extruded
from facade.patchwork import Piece, arc, arched, around

from . import lantern, letters

NORTHWARD = 0.0  # the way of a wall that faces the avenue
LAP = 0.017  # m: so much a sill covers of the opening it lies in


def _arch(wall, line, s, w):
    """One arched window: its frame and pane in the wall, its bars, ring and sill as solids."""
    a0, a1 = wall.a("east", *s)
    (foot, crown), bar, r = w["z"], w["bar"], (a1 - a0) / 2
    hole = arched(a0, a1, foot, crown, w["parts"])
    pane = arched(a0 + bar, a1 - bar, foot + bar, crown - bar, w["parts"])
    pieces = [Piece(ring, w["back"], "maroon", "stucco") for ring in around(hole, [pane])]
    wall.inlay("east", [*pieces, Piece(pane, w["back"] + w["deep"], "glass", "maroon")], hole)

    middle, spring, half = (a0 + a1) / 2, crown - r, bar / 2
    depth = w["back"] + 0.016, w["back"] + w["deep"] + 0.02
    bars = []
    for k in (-1, 0, 1):
        x = k * r / 2
        top = spring + math.sqrt((r - 0.02) ** 2 - (abs(x) + half) ** 2)
        bars += block(line, (middle + x - half, middle + x + half), depth, (foot + 0.02, top))
    for z in w["rails"]:
        reach = math.sqrt((r - 0.02) ** 2 - max(0.0, z + half - spring) ** 2)
        ends = [middle - reach, *(middle + k * r / 2 for k in (-1, 0, 1)), middle + reach]
        for k, (p, q) in enumerate(zip(ends, ends[1:], strict=False)):
            span = p + (half if k else 0), q - (half if k < 3 else 0)
            bars += block(line, span, depth, (z - half, z + half))
    g, sill = w["ring"], w["sill"]
    path = [(x, z) for x, z in arc((middle, spring), r + 0.015, 180, 0, w["parts"])]
    ring = moulding.along(
        line, path, [(0.03, 0), (0.03, g["wide"]), (-g["out"], g["wide"]), (-g["out"], 0)]
    )
    e = sill["wider"]
    ledge = block(
        line, (a0 - e, a1 + e), (-sill["out"], w["back"] + 0.02), (sill["z"][0], foot + LAP)
    )
    return bars, ring, ledge


def _doors(wall, d):
    """The door walls under the arches: (their pale hinge strips, the pull handles)."""
    g, rods = d["glazing"], []
    for bay in d["bays"]:
        frosted = {tuple(c): "frosted" for c in bay["frosted"]}
        rails = bay["rails"]
        wall.window("east", bay["s"], d["z"], g, bay["posts"], rails, frosted)
        foot = d["z"][0] + 0.015
        for k, leaf in enumerate(bay["leaves"]):
            wall.leaf("east", leaf, (foot, d["z"][1] - g["bar"]), g, d["lights"])
            h, u = d["handle"], wall.ring[0][1] + g["back"] + g["step"]
            left = k < len(bay["leaves"]) / 2  # hinged on the left, so the pull is on the right
            s, lean = (leaf[1] - h["in"], -h["lean"]) if left else (leaf[0] + h["in"], h["lean"])
            low, high = ((s + lean, u - h["out"], z) for z in h["z"])
            rods.append(("alu", h["radius"], low, high))
            rods += [("alu", h["radius"], p, (s, u + 0.01, p[2])) for p in (low, high)]
    v, line = d["hinges"], wall.line("east")
    z = foot, d["z"][1] - 0.02
    strips = [
        face
        for s in v["s"]
        for face in block(line, wall.a("east", s - v["wide"] / 2, s + v["wide"] / 2), v["d"], z)
    ]
    return strips, rods


def _pilasters(p):
    """The four pilasters with plinth, band, collar and the piece of string course on them."""
    q, out, line = (
        p["pilasters"],
        {"stucco": [], "plinth": []},
        Line((0.0, p["pilasters"]["face"]), NORTHWARD),
    )
    foot, top = p["walls"]["z"]
    for s in q["s"]:
        deep = (0.0, q["back"] - q["face"])
        out["stucco"] += block(line, s, deep, (foot + 0.05, top - 0.02))
        for name in ("plinth", "band", "string", "collar"):
            m = q[name]
            e = m["out"]
            ledge = block(line, (s[0] - e, s[1] + e), (-e, deep[1] - 0.03), m["z"])
            out["plinth" if name == "plinth" else "stucco"] += ledge
    wall = Line((0.0, p["walls"]["u"][0]), NORTHWARD)
    for name in ("plinth", "band"):  # both run on over the wall beside the pilasters to the doors
        m = q[name]
        z = m["z"][0] + LAP, m["z"][1] - LAP
        for s in q["piers"]:
            out["plinth" if name == "plinth" else "stucco"] += block(wall, s, (-m["out"], 0.03), z)
    return out


def _bands(p, line):
    """The lintel band between the pilasters."""
    ends, b = p["pilasters"]["s"], p["lintel"]
    return [
        ring
        for (_, a), (c, _) in zip(ends, ends[1:], strict=False)
        for ring in block(line, (a - 0.05, c + 0.05), (-b["out"], 0.05), b["z"])
    ]


def parts(p):
    w, n, lamp = p["walls"], p["letters"], p["lamps"]
    wall = Mass(w["s"], w["u"], w["z"])
    line = Line((0.0, w["u"][0]), NORTHWARD)
    bars, rings, sills = [], [], []
    for s in p["windows"]["s"]:
        local = _arch(wall, wall.line("east"), s, p["windows"])
        for faces, more in zip((bars, rings, sills), local, strict=True):
            faces += more
    hinges, handles = _doors(wall, p["door_walls"])
    body = wall.faces("stucco", "stucco")
    names = [
        f for text, a in n["words"] for f in letters.word(line, a, n["z"], n["out"], text, n["gap"])
    ]
    (z0, z1), face, half = lamp["z"], w["u"][0], lamp["wide"] / 2
    out = face - lamp["out"]
    section = [(face + 0.02, z1), (face - 0.05, z1), (out + 0.02, z1 - 0.05)]
    section += [(out, z0 + 0.05), (out + 0.02, z0), (face + 0.02, z0)]
    white = [
        f for s in lamp["s"] for faces in extruded(section, (s - half, s + half)) for f in faces
    ]
    made, rods = [], []
    front = Line((0.0, p["pilasters"]["face"]), NORTHWARD)
    for s in p["lanterns"]["s"]:
        pieces, more = lantern.lantern(front, s, p["lanterns"])
        made += pieces
        rods += more
    trim = [("stucco", [*rings, *sills, *_bands(p, line)]), *_pilasters(p).items()]
    return [
        ("_walls", [*body.items(), ("maroon", bars), ("alu", hinges)], handles),
        ("_pilasters_bands_and_sills", trim, []),
        ("_names", [("letter", names)], []),
        ("_emergency_lamps", [("white", white)], []),
        ("_lanterns", made, rods),
    ]
