"""The east wing: four storeys on an outline with cut corners, a wide eave under a skirt of standing
seam metal, a white roof with a sloped screen round the plant. Its walls lie in the shade of the
eave on every photograph, so they are parts of their own. Pure."""

from facade import blocks, ribbons, skirt

from . import tiers


def parts(plan):
    lip = ribbons.corners([tuple(line) for line in plan["lip"]])
    wall = blocks.drawn_in(lip, [plan["inset"]] * 8)
    n = plan["window"] | {"roof": "white"}
    made = [
        (
            "_walls_UNVERIFIED",
            tiers.storeys(wall, list(range(8)), plan["sills"], plan["heights"], n),
            [],
        )
    ]
    roof = skirt.skirt(lip, plan["z"], plan["skirt"], closed=True)
    roof["white"] = roof.pop("rim")
    made.append(("_roof", list(roof.items()), []))
    g = plan["plant"]
    screen = ribbons.corners([tuple(line) for line in g["lip"]])
    sheet = skirt.skirt(screen, g["z"], g["skirt"], closed=True)
    sheet["green"] = sheet.pop("rim") + sheet["green"]
    made.append(("_plant_screen", list(sheet.items()), []))
    foot = plan["heights"][2]
    under = blocks.shell(
        blocks.drawn_in(screen, [g["inset"]] * 4),
        foot - 0.02,
        g["z"] - 0.1,
        inset=0.15,
        roof=foot + 0.03,
    )
    beams, (s0, s1), (u0, u1) = [], g["well"][0], g["well"][1]
    for i in range(1, g["beams"][0]):
        s = s0 + i * (s1 - s0) / g["beams"][0]
        beams += blocks.box((s - 0.1, s + 0.1), (u0, u1), (g["beam_z"] - 0.25, g["beam_z"]))
    for i in range(1, g["beams"][1]):
        u = u0 + i * (u1 - u0) / g["beams"][1]
        beams += blocks.box((s0, s1), (u - 0.1, u + 0.1), (g["beam_z"] - 0.3, g["beam_z"] - 0.02))
    units = [f for s, u, z in g["units"] for f in blocks.box(s, u, (foot - 0.02, z))]
    made.append(
        (
            "_plant_UNVERIFIED",
            [
                ("louvre", under["wall"]),
                ("deck", under["dark"]),
                ("steel", beams),
                ("white", units),
            ],
            [],
        )
    )
    return made
