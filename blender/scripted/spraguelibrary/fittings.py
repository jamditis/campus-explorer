"""What hangs on the library's walls: the white letters at the north-east corner on both walls, the
dark ones over the south front, the red script on the canopy, the emergency phone with its blue
light, two cameras, a notice board, and the small lights in the canopy's soffit. Pure.
"""

import json
from pathlib import Path

from facade.carved import shell

from .cafe import falls
from .letters import word
from .plain import Front
from .roof import tube
from .script import plates


def names(plan):
    """The library's name on both walls of the corner."""
    v, out = plan["name_sign"], []
    for way, face, start in v["walls"]:
        line = Front(way, face).side.line
        for row in v["rows"]:
            out += word(line, start, row["z"], row["text"], row["at"], (-0.01, v["out"]))
    return out


def front_name(plan):
    """The dark letters between their measured ends, all of one width but the narrow I."""
    v = plan["front_sign"]
    line, x, spans = Front("south", v["face"]).side.line, 0.0, []
    text, narrow = v["text"].replace(" ", ""), v["narrow"]
    room = v["u"][0] - v["u"][1] - v["space"] - (len(text) - 2) * v["gap"]
    wide = (room - narrow * text.count("I")) / (len(text) - text.count("I"))
    for c in v["text"]:
        if c == " ":
            x += v["space"] - v["gap"]
            continue
        spans.append((x, x + (narrow if c == "I" else wide)))
        x = spans[-1][1] + v["gap"]
    return word(line, -v["u"][0], v["z"], text, spans, (-0.01, v["out"]))


def canopy_name(plan):
    """The cafe's name in script, half on the canopy's edge and half under it: its front and back,
    and its sides, which are shaded as one curve along each stroke."""
    v = plan["canopy_sign"]
    line, k = Front("east", v["face"]).side.line, v["size"]
    return plates(line, lambda x, y: (v["s"] + k * x, v["z"] + k * y), v["pen"], v["out"])


def on_the_walls(plan):
    """The square things, as boxes."""
    east, out = Front("east", 0.0), []
    p = plan["phone"]
    out.append(east.box(p["s"], (-p["out"], 0.02), p["z"], "sign_red"))
    s0, s1 = p["s"]
    spine = (s0 - 0.016, s1 + 0.016)
    out.append(east.box(spine, (-p["spine"], 0.03), p["z"], "white"))
    mid = sum(p["z"]) / 2
    handset = ((-0.13, -0.1), (-0.17, 0.17)), ((-0.16, -0.1), (0.1, 0.17))
    handset += (((-0.16, -0.1), (-0.17, -0.1)),)
    words = ((-0.29, -0.19), (0.03, 0.07)), ((-0.29, -0.19), (-0.07, -0.03))
    for wide in ((s0 - 0.016, s0), (s1, s1 + 0.016)):
        for d, z in handset + words:
            out.append(east.box(wide, d, (mid + z[0], mid + z[1]), "white"))
    b = plan["blue_light"]
    out.append(east.box(b["s"], (-b["out"], 0.02), b["z"], "white"))
    upper, c = Front("east", 0.05), plan["camera"]
    out.append(upper.box(c["plate"][0], (-0.03, 0.02), c["plate"][1], "white"))
    out.append(upper.box(c["box"][0], (-0.07, 0.02), c["box"][1], "unit"))
    s, z1, z0 = c["wire"]
    out.append(upper.box((s - 0.012, s + 0.012), (-0.03, 0.02), (z0, z1), "dark"))
    pole = c["pole"][0]
    out.append(((pole[0] - 0.05, pole[0] + 0.05), (pole[1] - 0.05, 0.06), (144.42, 144.52), "unit"))
    out.append(((pole[0] - 0.05, pole[0] + 0.05), (pole[1] - 0.05, 0.06), (144.6, 144.68), "unit"))
    for way, face, at, z, o, key in plan["small_boxes"]:
        out.append(Front(way, face).box(at, (-o, 0.02), z, key))
    d = plan["board"]
    north, e = Front("north", d["face"]), d["frame"]
    out.append(north.box(d["u"], (-d["out"], 0.02), d["z"], "alloy"))
    inner = (d["u"][0] + e, d["u"][1] - e), (d["z"][0] + e, d["z"][1] - e)
    out.append(north.box(inner[0], (-d["out"] - 0.01, -d["out"] + 0.015), inner[1], None))
    out.append(north.box(inner[0], (-d["out"] + 0.015, 0.0), inner[1], "cream"))
    u, z = plan["south_camera"]["plate"]
    out.append(
        Front("south", plan["south_camera"]["pole"][0][0] - 0.03).box(u, (-0.03, 0.05), z, "unit")
    )
    return out


def dome(at):
    """A camera under a white hood: (material key, faces), ..."""
    x, y, z = at
    hood = tube((x, y), [(0.17, z - 0.11), (0.17, z - 0.08), (0.1, z - 0.03), (0.07, z + 0.04)])
    eye = tube((x, y), [(0.04, z - 0.2), (0.1, z - 0.17), (0.125, z - 0.1)])
    return [
        ("round white", hood[0]),
        ("white", hood[1]),
        ("round dark", eye[0]),
        ("dark", eye[1]),
    ]


def lights(plan):
    """Small round lights in the soffit: a pane in each that hangs a little under the sheet."""
    text = (Path(__file__).parent / "cafe.json").read_text(encoding="utf-8")
    court, r, out = json.loads(text)["buildings"][0], plan["lights"]["radius"], []
    for s, u in plan["lights"]["at"]:
        z = falls(court, u)
        out.append(tube((s, u), [(r, z - 0.02), (r, z + 0.05)], 8))
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    b, c = plan["blue_light"], plan["camera"]
    middle = (sum(b["s"]) / 2, -b["out"] / 2)
    r, top = b["globe"]
    foot = b["z"][1] - 0.01
    globe = tube(middle, [(r, foot), (r, top - 0.05), (r * 0.8, top - 0.015), (r * 0.35, top)])
    walls = list(shell(on_the_walls(plan)).items())
    walls += [("round blue_glass", globe[0]), ("blue_glass", globe[1])]
    rods = []
    for v in (c, plan["south_camera"]):
        walls += dome(v["dome"])
        rods += [
            ("unit", v["radius"], p, q) for p, q in zip(v["pole"], v["pole"][1:], strict=False)
        ]
    lamps, d = lights(plan), plan["downpipe"]
    name, sides = canopy_name(plan)
    rods.append(("unit", d["radius"], *((*d["at"], z) for z in d["z"])))
    return [
        ("_name", [("white", names(plan)), ("dark", front_name(plan))], []),
        ("_cafe_sign", [("cafe_sign", name), ("round cafe_sign", sides)], []),
        ("_wall_things", walls, rods),
        (
            "_soffit_lights",
            [("lamp_glass", [f for sides, ends in lamps for f in (*sides, *ends)])],
            [],
        ),
    ]
