"""The flat-roofed block between the old hall and the recital hall: the dark glass box on its flared
ledge, the walls under it, and the link behind the entrance with its skylight.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in middle.json.
"""

from facade import blocks
from facade.masonry import block

from .school import BACK, Body, along, flare, gather, metal, outward, swept


def _walls(p):
    """The white walls under the ledge, with three windows on the avenue."""
    w, ledge, door = p["walls"], p["ledge"], p["yard_door"]
    body = Body(
        (w["south"], w["north"]), (w["east"], w["west"]), (w["foot"], ledge["cornice_foot"] + 0.2)
    )
    for places in p["windows_west"]["s"]:
        body.window("west", places, p["windows_west"]["z"], p["windows_west"]["transom"])
    for s in p["joints_west_s"]:
        body.upright("west", s, (w["foot"] + 0.1, ledge["cornice_foot"] + 0.1))
    body.put("north", door["u"], (door["sill"], door["head"]), BACK + 0.08)
    return body.shell()


def _yard_door(p):
    """The double door to the yard, which stands in a niche of the wall."""
    w, door = p["walls"], p["yard_door"]
    (u0, u1), z, face = door["u"], (door["sill"], door["head"]), w["north"] - BACK
    body = Body((face - 0.1, face), (u0 - 0.03, u1 + 0.03), (z[0] - 0.03, z[1] + 0.03))
    body.put("north", (u0, u1), (z[0] - 0.02, z[1]), 0.0, "maroon")
    middle = (u0 + u1) / 2
    for a, b in ((u0 + 0.07, middle - 0.01), (middle + 0.01, u1 - 0.07)):
        # the leaves go down behind the sill: their lower edge would lie in its plane
        body.put("north", (a, b), (z[0] - 0.02, z[1] - 0.07), 0.03, "maroon")
        body.put("north", (a + 0.14, b - 0.14), (z[0] + 0.3, z[1] - 0.2), 0.05, "glass")
    return body.shell()


def _ledge(p):
    """The flared ledge under the glass box and on over the entrance, with its thin metal edge."""
    w, e = p["walls"], p["ledge"]
    path = [(w["north"], w["east"] + 0.03), (w["north"], w["west"]), (e["south"], w["west"])]
    out, z1 = e["west"] - w["west"], e["z"]
    body = blocks.strip(path, flare(out, e["cornice_foot"], z1, e["metal"], back=1.15))
    path = [(w["north"], w["east"] + 0.06), path[1], (e["south"] + 0.02, w["west"])]
    edge = blocks.strip(path, metal(out, z1 - e["metal"], z1 + 0.02, 0.06))
    return [("wall_new", body), ("maroon", edge)]


def _glass(p):
    """The glass box: dark panes behind a grid of dark red posts and bars, a flat roof within."""
    g, c = p["glass_box"], p["coping"]
    top = p["rim"] - c["high"] + 0.02
    body = Body((g["south"], g["north"]), (g["east"], g["west"]), (g["z"][0] - 0.1, top))
    link = p["link"]["u"][1]
    sides = {
        "west": [*(s + 0.02 for s in g["posts_west_s"]), g["north"] - 0.05],
        "north": [g["east"] + 0.05, *g["posts_north_u"], g["west"] - 0.05],
        "south": [link + 0.05, (link + g["west"]) / 2, g["west"] - 0.05],
    }
    half, bar, pane = g["post"] / 2, g["bar"], g["pane"]
    low, high = g["z"]
    for side, posts in sides.items():
        body.put(side, (posts[0], posts[-1]), (low, high - 0.03), 0.0, "maroon")
        stops = [low, *g["transoms"], high - 0.03]
        for a, b in zip(posts, posts[1:], strict=False):
            for z0, z1 in zip(stops, stops[1:], strict=False):
                z = z0 + bar / 2, z1 - bar / 2
                body.put(side, (a + half, b - half), z, pane, "glass")
    return body.shell(roof=p["roof"], inset=[0.3, 0.3, 0.3, p["coping"]["south_wide"]])


def _coping(p):
    """The broad metal coping on the box's flat roof with a raised seam every 3.1 m, and on the
    white wall in the south a thin dark red one."""
    c, g, z = p["coping"], p["glass_box"], p["rim"]
    path = [
        (c["north"], g["east"] + 0.03), (c["north"], c["west"]), (c["south"], c["west"]),
    ]  # fmt: skip
    profile = [(-c["wide"], z - c["high"]), (0.0, z - c["high"]), (0.0, z), (-c["wide"], z)]
    made = swept(outward(path), profile, ["coping", "maroon", "coping", "coping"])
    low, wide = z - c["high"] + 0.016, c["south_wide"] + 0.06
    path = [(g["south"], c["west"] - 0.1), (g["south"], g["east"] + 0.03)]
    thin = blocks.strip(path, [(-wide, low), (0.03, low), (0.03, z - 0.02), (-wide, z - 0.02)])
    out = []
    north = c["north"] - c["wide"] - 0.015, c["north"] + 0.015
    for u in (16.5, 19.6, 22.7, 25.8):
        out += blocks.box(north, (u - 0.02, u + 0.02), (z - c["high"] + 0.02, z + 0.02))
    west = c["west"] - c["wide"] - 0.015, c["west"] + 0.015
    for s in (4.3, 7.4, 10.5):
        out += blocks.box((s - 0.02, s + 0.02), west, (z - c["high"] + 0.02, z + 0.02))
    return gather(made, [("coping", out), ("maroon", thin)])


def _equipment(p):
    """Three round fans on their curbs, each a flared pan under a cap, and the white guard rail at
    the ladder's head."""
    curbs, hoods, rods, z0 = [], [], [], p["roof"]
    for s, u, top in p["fans"]:
        tall = top - z0
        half = 0.27 * tall
        curbs += blocks.box(
            (s - half, s + half), (u - half, u + half), (z0 - 0.02, z0 + 0.3 * tall)
        )
        pan = [(0.27, 0.26), (0.32, 0.36), (0.2, 0.5), (0.2, 0.6)]
        cap = [(0.17, 0.57), (0.26, 0.58), (0.26, 0.9), (0.2, 1.0)]
        for shape in (pan, cap):
            round_, ends = blocks.turned((s, u), [(r * tall, z0 + h * tall) for r, h in shape], 16)
            hoods += round_ + ends
    g = p["ladder_guard"]
    (s0, s1), (u0, u1), top = g["s"], g["u"], g["top"]
    for u in (u0, u1):
        for s, foot in ((s0, p["roof"] - 0.02), (s1, p["rim"] - 0.02)):
            rods.append(("rail", 0.024, (s, u, foot), (s, u, top)))
        rods.append(("rail", 0.024, (s0, u, top), (s1, u, top)))
    rods.append(("rail", 0.024, (s0, u0, top), (s0, u1, top)))
    return [("roofing", curbs), ("zinc", hoods)], rods


def _link(p):
    """The white link behind the terrace: its walls and window, the flat roof with a metal edge."""
    k = p["link"]
    body = Body(k["s"], (k["east_end"], k["u"][1]), (k["foot"], k["roof"]))
    body.window("west", k["window"]["s"], k["window"]["z"], sill=0)
    lamp, line = k["lamp"], body.line("west")
    body.add("lens", block(line, body.a("west", lamp["s"]), (-0.1, 0.01), lamp["z"]))
    (s0, _), west, (z0, z1) = k["s"], k["u"][1], k["coping"]
    north = p["glass_box"]["south"] - 0.03
    rim = [(-0.25, z0), (0.04, z0), (0.04, z1), (-0.25, z1 - 0.05)]
    edge = blocks.strip([(north, west), (s0 + 0.25, west)], rim)
    return gather(body.shell(), [("maroon", edge)])


def _link_end(p):
    """The link's end between the stair tower and the recital hall, a little wider than the rest."""
    k = p["link"]
    body = Body((k["stub_south"], k["s"][1]), (k["u"][0], k["east_end"]), (k["foot"], k["roof"]))
    return body.shell()


def _service(p):
    """The low block at the end of the drive, between the stair tower and the recital hall: a flat
    roof within a rim, and a canopy over a double door."""
    k = p["service"]
    body = Body(k["s"], k["u"], (k["foot"], k["rim"]))
    (u0, u1), z, middle = k["door"]["u"], k["door"]["z"], sum(k["door"]["u"]) / 2
    body.put("south", (u0, u1), z, 0.05, "maroon")
    for a, b in ((u0 + 0.06, middle - 0.008), (middle + 0.008, u1 - 0.06)):
        body.put("south", (a, b), (z[0], z[1] - 0.06), 0.08, "maroon")
    c = k["canopy"]
    roof = blocks.box((c["s"], k["s"][0] + 0.05), c["u"], c["z"])
    return gather(body.shell(roof=k["roof"], inset=0.2), [("wall_new", roof)])


def _skylight(p):
    """The sloping skylight on the link's roof: panes between raised white bars."""
    k = p["link"]
    sky, z0 = k["skylight"], k["roof"] - 0.02
    (u0, u1), (sh, zh), (sl, zl), n = sky["u"], sky["high"], sky["low"], sky["panes"]
    # the slope is a wall that looks up: `d` goes north, away from its low edge
    line = Body((sl, sh), (u0, u1), (0, 1)).line("south")
    long, deep = u1 - u0, sh - sl

    def rise(d):
        return zl + (zh - zl) * d / deep

    cut = 0.12
    body = along(line, (0, long), [
        (0.0, z0), (0.0, zl), (deep - 0.3, rise(deep - 0.3)), (deep - 0.1, zh - 0.035),
        (deep, zh - 0.12), (deep, z0),
    ])  # fmt: skip
    slope = body.pop(1)
    glass, bars = [slope], []
    width, h = 0.06, 0.035
    for i in range(n + 1):
        a = min(max(i * long / n, width / 2 - 0.014), long - width / 2 + 0.014)
        bars += along(line, (a - width / 2, a + width / 2), [
            (-0.014, zl - 0.1), (-0.014, zl + h), (deep - 0.28, rise(deep - 0.28) + h),
            (deep - 0.28, rise(deep - 0.28) - 0.05),
        ])  # fmt: skip
    for d in (-0.03, deep - 0.38):
        z = rise(max(d, 0))
        bars += along(line, (-0.03, long + 0.03), [
            (d, z - 0.08), (d, z + h + 0.016), (d + cut, rise(d + cut) + h + 0.016),
            (d + cut, rise(d + cut) - 0.05),
        ])  # fmt: skip
    return [("white", body + bars), ("glass", glass)]


def parts(p):
    things, rods = _equipment(p)
    return [
        ("_walls", _walls(p), []),
        ("_yard_door_UNVERIFIED", _yard_door(p), []),
        ("_ledge", _ledge(p), []),
        ("_glass_box", _glass(p), []),
        ("_coping", _coping(p), []),
        ("_roof_things", things, rods),
        ("_link", _link(p), []),
        ("_link_east_end_UNVERIFIED", _link_end(p), []),
        ("_skylight", _skylight(p), []),
        ("_service_block_UNVERIFIED", _service(p), []),
    ]
