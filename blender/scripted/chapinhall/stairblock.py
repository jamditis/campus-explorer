"""The recital hall's white west block on College Avenue: a flat roof under a broad flared cornice,
two rows of four tall windows with a string between them, louvres and a white door at the ground.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in stairblock.json.
"""

from facade import blocks, lowroof, masonry

from .school import JOINT, Body, flare, gather, metal, outward, swept


def _walls(p):
    body = Body(p["s"], (p["east"], p["wall"]), (p["foot"], p["roof"]))
    out = p["plinth_out"]
    for n in p["plinths"]:
        # what lies in the tower keeps to the wall's own plane
        s = max(n["s"][0], p["s"][0] + 0.1), n["s"][1]
        body.put("west", s, (p["foot"] + 0.1, n["top"]), -out, "base")
    corner = p["plinths"][0]
    body.put("north", (p["east"] + 0.3, p["wall"]), (p["foot"] + 0.1, corner["top"]), -out, "base")
    body.level("west", (p["s"][0], corner["s"][0]), p["groove"])
    for s in p["joints_s"]:
        body.upright("west", s, (_top(p, s), p["top"] + 0.1))
    body.upright("north", p["joint_u"], (p["plinths"][0]["top"] + JOINT, p["top"] + 0.1))
    for places in p["axes"]:
        body.window("west", places, p["upper"]["z"], p["upper"]["transom"], sill=0)
        body.window("west", places, p["lower"]["z"], p["lower"]["transom"])
    for louvre in p["louvres"]:
        body.louvre("west", louvre["s"], louvre["z"], 0.12)
    body.door("west", p["door"]["s"], p["door"]["z"], hinge=p["door"]["s"][1])
    _terrace_door(body, p)
    _things(body, p)
    return body.shell()


def _top(p, s):
    """The top of the stone at a place on the west wall, or the wall's foot."""
    tops = [n["top"] for n in p["plinths"] if n["s"][0] < s < n["s"][1]]
    return (tops[0] if tops else p["foot"]) + JOINT


def _terrace_door(body, p):
    """The dark red door with a pane from the block to the small terrace, and the lamp over it."""
    d, lamp = p["terrace_door"], p["terrace_lamp"]
    (u0, u1), (z0, z1) = sorted(d["u"]), d["z"]
    body.put("north", (u0, u1), (z0, z1), 0.06, "maroon")
    body.put("north", (u0 + 0.06, u1 - 0.06), (z0, z1 - 0.06), 0.085, "maroon")
    body.put("north", (u0 + 0.2, u1 - 0.2), (z0 + 0.95, z1 - 0.2), 0.11, "glass")
    a, line = body.a("north", (lamp["u"],))[0], body.line("north")
    z = lamp["z"]
    body.add("gutter", masonry.block(line, (a - 0.09, a + 0.09), (-0.1, 0.01), (z, z + 0.16)))
    body.add(
        "lens", masonry.block(line, (a - 0.07, a + 0.07), (-0.08, -0.01), (z - 0.05, z + 0.01))
    )


def _things(body, p):
    """What hangs on the wall by the door: twin lamp, lock box and elbow pipe."""
    line = body.line("west")
    lamp, card, vent = p["door_lights"], p["card_reader"], p["vent_pipe"]
    a, z = body.a("west", (lamp["s"],))[0], lamp["z"]
    body.add("zinc", masonry.block(line, (a - 0.1, a + 0.1), (-0.07, 0.01), (z, z + 0.1)))
    for x in (a - 0.16, a + 0.16):
        body.add(
            "zinc",
            masonry.block(line, (x - 0.055, x + 0.055), (-0.16, -0.04), (z + 0.03, z + 0.14)),
        )
        body.add(
            "zinc",
            masonry.block(line, (min(x, a), max(x, a)), (-0.085, -0.06), (z + 0.045, z + 0.075)),
        )
    a = body.a("west", (card["s"],))[0]
    body.add("gutter", masonry.block(line, (a - 0.11, a + 0.11), (-0.05, 0.01), card["z"]))
    a, (z0, z1) = body.a("west", (vent["s"],))[0], vent["z"]
    way = [
        (*line.at(a, 0.05), z1 - 0.05),
        (*line.at(a, -0.12), z1 - 0.05),
        (*line.at(a, -0.12), z0),
    ]
    round_, ends = lowroof.pipe(way, 0.05, 8)
    body.add("round iron", round_)
    body.add("iron", ends)


def _cornice(p):
    """The flared cornice round the west and north sides with its thin dark red metal edge, black
    on top like the roof, and the string between the two rows of windows."""
    c, string = p["cornice"], p["string"]
    (s0, s1), west, z1 = p["s"], p["wall"], c["z"]
    path = [(s1, p["east"] + 0.3), (s1, west), (s0 + 0.1, west)]
    out = c["u"] - west
    top = swept(
        outward(path),
        flare(out, p["top"], z1, 0.08, back=c["rim"] - out),
        ["wall_new"] * 3 + ["roofing"] * 2,
    )
    path[0], path[-1] = (s1, p["east"] + 0.33), (s0 + 0.13, west)
    edge = blocks.strip(path, metal(out, z1 - c["metal"], z1 + 0.02, 0.07))
    path[0] = (s1, string["from_u"])
    band = blocks.strip(path, flare(string["out"], *string["z"], 0.06, back=0.1))
    return gather(top, [("wall_new", band), ("maroon", edge)])


def parts(p):
    return [("_walls", _walls(p), []), ("_cornice", _cornice(p), [])]
