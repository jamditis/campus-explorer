"""The south block: a pink-buff brick storey with a grid of tall windows over an orange-brown one
whose windows stand under flared terracotta lintels, on a red-brown base. Its short north side in
the entrance court, the west part and the roof belong to it; front.py stands before its south side.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z).
"""

import math

from facade.mass import upright

from .plain import Front, rooms, split


def grid(f, left, v, plain=None):
    """A tall window in the opening that begins at `left` as seen from outside: two units of six
    panes with a sunk mullion between them, over a row of panels. `plain` is the foot of one that
    has no panels."""
    foot = v["sill"] if plain is None else plain
    hole, face, pane = (0.0, v["wide"]), (v["frame"], v["deep"]), v["pane"]
    out = [f.off(left, hole, (-0.1, v["deep"]), (foot, v["head"]), None)]
    out.append(f.off(left, hole, (pane, v["deep"]), (foot, v["head"]), "glass"))
    half, low = v["bar"] / 2, v["rails"][-1][0]
    outer = (v["stiles"][0], v["stiles"][-1])
    out += [f.off(left, a, face, (foot, v["head"]), "frame") for a in outer]
    out += [f.off(left, a, face, (low, v["head"]), "frame") for a in v["stiles"][1:-1]]
    out += [f.off(left, (b - half, b + half), face, (low, v["head"]), "frame") for b in v["bars"]]
    m = v["mullion"]
    for a in ((0.0, m[0]), (m[1], v["wide"])):
        out += [f.off(left, a, face, z, "frame") for z in v["rails"]]
    sunk = (v["frame"] + 0.025, v["deep"])
    out.append(f.off(left, m, sunk, (low, v["head"]), "taupe"))
    if plain is not None:
        return out
    p = v["spandrel"]
    out.append(f.off(left, hole, (v["frame"] + 0.015, v["deep"]), v["strip"], "taupe"))
    out += [f.off(left, hole, face, z, "frame") for z in p["rails"]]
    z = p["rails"][1][1], p["rails"][0][0]
    out.append(f.off(left, (0.07, v["wide"] - 0.075), (pane, v["deep"]), z, "panel"))
    out += [f.off(left, a, face, z, "frame") for a in p["posts"]]
    out.append(f.off(left, p["square"], (pane - 0.015, v["deep"]), z, "cream"))
    at, high, wide = p["cross"]
    thin = (pane - 0.028, v["deep"])
    out.append(f.off(left, (at - wide / 2, at + wide / 2), thin, z, "frame"))
    out.append(f.off(left, p["square"], thin, (high - wide / 2, high + wide / 2), "frame"))
    return out


def lower(f, left, v):
    """A window of the lower storey: two by three panes in a dark opening with a brick ledge."""
    w, foot, head, e = v["wide"], v["sill"], v["head"], v["stile"]
    face = (v["frame"], v["deep"])
    out = [f.off(left, (0, w), (-0.1, v["deep"]), (foot, head), None)]
    out.append(f.off(left, (0, w), (v["deep"], v["wall"]), (foot, head), None))
    out.append(f.off(left, (0, w), (v["pane"], v["deep"]), (foot, head), "glass"))
    for a in ((0, e), (w - e, w), ((w - v["mullion"]) / 2, (w + v["mullion"]) / 2)):
        out.append(f.off(left, a, face, (foot, head), "frame"))
    half = v["rail"] / 2
    for z in ((foot, foot + e), (head - e, head), *((r - half, r + half) for r in v["rails"])):
        out.append(f.off(left, (0, w), face, z, "frame"))
    g, t = v["ledge"], v["lintel"]
    out.append(f.off(left, (-g["over"], w + g["over"]), (-g["out"], 0.05), g["z"], "soldier"))
    out.append(f.off(left, (0, w), (0, 0.05), (head, head + t["rise"] + 0.05), None))
    out.append(f.off(left, (0, w), (t["sunk"], 0.05), (head, head + t["rise"] + 0.05), "lintel"))
    return out


def lintel(f, left, v):
    """The flared lintel: a closed slab whose underside is a flat arc over the window."""
    t, w, head = v["lintel"], v["wide"], v["head"]
    r = (w * w / 4 + t["rise"] ** 2) / (2 * t["rise"])
    span = math.asin(w / 2 / r)
    arc = [
        (w / 2 + r * math.sin(span * k / 6), head + t["rise"] - r + r * math.cos(span * k / 6))
        for k in range(-6, 7)
    ]
    ring = [*arc, (w + t["flare"], t["top"]), (-t["flare"], t["top"])]
    start = f.side.a([left, left])[0]
    return upright(f.side.line, [(start + a, z) for a, z in ring], (-t["out"], 0.06))


def lefts(plan):
    """[(wall, left end of the opening, its plain foot)] of the tall windows, and [(wall, left end)]
    of the lower ones, as seen from outside."""
    v, w = plan["window"], plan["lower"]
    e, s, c = plan["east"], plan["south_side"], plan["court"]
    lead = (v["wide"] - w["wide"]) / 2
    tall, low = [], []
    for k in range(e["count"]):
        at = e["first"] + k * e["pitch"]
        tall.append(("east", at, None))
        low.append(("east", at + lead))
    for k in range(s["count"]):
        at = s["right"] + k * s["pitch"] + v["wide"]
        tall.append(("south", at, None))
        low.append(("south", at - lead))
    tall += [("south", at, s["plain_foot"]) for at in s["plain"]]
    tall += [("south", s["west_left"], None), ("north", c["upper"], None)]
    low += [("south", s["west_lower"]), ("north", c["lower"])]
    return tall, low


def body(plan):
    """The solid block: its two storeys, the base, the bands, the copings and the roof."""
    f, foot, n, w = plan["faces"], plan["foot"], plan["north_block"], plan["west_part"]
    (eu, el), (su, sl), (nu, nl) = f["east"], f["south"], f["north"]
    cap, c, old = plan["cap"], plan["coping"], plan["old_wall"]
    split_at, top = cap["z"][0], c["z"][0]
    # each storey in three pieces: before the north block, beside it, and the west part
    middle = (n["s"] - 1.0, n["s"])

    def storey(e, s, north, z, what, west=None):
        west = f["west"] if west is None else west
        return [
            ((s, middle[1]), (e, west), z, what),
            ((middle[0], north), (e, n["u"]), z, what),
        ]

    out = storey(eu, su, nu, (split_at, top), "buff")
    out.append(((su, w["s"][1]), (f["west"] - 0.5, w["pier"]), (split_at, top), "buff"))
    pier = ((sl, w["s"][1]), (w["pier"], w["u"][1]), (foot, top), "orange")
    out += storey(el, sl, nl, (foot, split_at), "orange")
    out.append(((sl, w["s"][1]), (f["west"] - 0.5, w["pier"]), (foot, split_at), "orange"))
    for what, z0, z1 in plan["bands"]:
        out += storey(el, sl, nl, (z0, z1), what)
        out.append(((sl, w["s"][1]), (f["west"] - 0.5, w["pier"]), (z0, z1), what))
    out.append(pier)
    for what, z0, z1 in plan["bands"][2:]:  # only the bands at the foot run round the corner pier
        out.append((pier[0], pier[1], (z0, z1), what))
    # the brick cap in two steps, the belt and the base, which stand out
    z0, z1 = cap["z"]
    for z, o in (((z0, (z0 + z1) / 2), cap["out"][0]), (((z0 + z1) / 2, z1), cap["out"][1])):
        out += storey(el - o, sl - o, nl + o, z, "soldier")
        out.append(((sl - o, w["s"][1]), (f["west"] - 0.5, w["pier"]), z, "soldier"))
    b, g = plan["belt"], plan["base"]
    for z, o, what in ((b["z"], b["out"], "soldier"), ((foot, g["top"]), g["out"], "base")):
        out += storey(el - o, sl - o, nl + (o if what == "soldier" else 0.0), tuple(z), what)
        west = (f["west"] - 0.5, w["u"][1] + o)
        out.append(((sl - o, w["s"][1]), west, tuple(z), what))
    # the older brick in the court, up to the north block
    out.append(((middle[1], nl + 1), (old["u"][0], n["u"]), (foot, top), None))
    out.append(((middle[1], old["s"]), (old["u"][0], n["u"]), (foot, top), "red"))
    joint = (old["u"][0], old["u"][0] + old["joint"])
    out.append(((old["s"] - 0.1, old["s"] + 0.015), joint, (foot, top), "joint"))
    # the narrow strip at the north-east corner
    t = plan["corner_strip"]
    out.append((tuple(t["s"]), (eu - 1, eu + t["deep"]), (z1, top), None))
    # copings and roof
    o, wide = c["out"], c["wide"]
    rim = [((su - o, nu + o), (eu - o, eu + wide)), ((su - o, su + wide), (eu - o, w["pier"]))]
    rim.append(((sl - o, sl + wide), (w["pier"] - 0.02, w["u"][1] + o)))
    rim.append(((sl - o, w["s"][1] + o), (w["u"][1] - wide, w["u"][1] + o)))
    rim.append(((w["s"][1] - wide, w["s"][1] + o), (f["west"] - wide, w["u"][1] + o)))
    rim.append(((w["s"][1] - wide, n["s"]), (f["west"] - wide, f["west"] + o)))
    rim.append(((nu - wide, nu + o), (eu - o, old["u"][0] + 0.12)))
    rim.append(((old["s"] - wide, old["s"] + o), (old["u"][0] - 0.1, n["u"])))
    deck = [((su, middle[1]), (eu, f["west"])), ((middle[0], old["s"]), (eu, n["u"]))]
    deck.append(((su, w["s"][1]), (f["west"] - 0.5, w["pier"])))
    deck.append(((sl, w["s"][1]), (w["pier"], w["u"][1])))
    out += [(a, b, (top, plan["roof"]), "bright_roof") for a, b in deck]
    out += [(a, b, tuple(c["z"]), "coping") for a, b in rim]
    # the white membrane of 2024 covers the parapets from behind up to a narrow rim
    e = c["bare"]
    inner = [
        ((su + e, nu - e), (eu + e, eu + wide + 0.01)),
        ((su + e, su + wide + 0.01), (eu + e, w["pier"])),
        ((sl + e, sl + wide + 0.01), (w["pier"] + e, w["u"][1] - e)),
        ((sl + e, w["s"][1] - e), (w["u"][1] - wide - 0.01, w["u"][1] - e)),
        ((w["s"][1] - wide - 0.01, w["s"][1] - e), (f["west"] - e, w["u"][1] - e)),
        ((w["s"][1] - wide - 0.01, n["s"]), (f["west"] - wide - 0.01, f["west"] - e)),
        ((nu - wide - 0.01, nu - e), (eu + e, old["u"][0])),
        ((old["s"] - wide - 0.01, old["s"] - e), (old["u"][0], n["u"])),
    ]
    out += [(a, b, (plan["roof"], c["z"][1]), "bright_roof") for a, b in inner]
    lap = (old["u"][0] - 0.13, old["u"][0] + 0.13)  # the wide cover over the joint
    out.append(((nu - wide - 0.02, nu + o + 0.03), lap, (top, c["z"][1] + 0.02), "coping"))
    return out


def boxes(plan):
    f = plan["faces"]
    tall, low = lefts(plan)
    upper = {k: Front(k, f[k][0]) for k in ("east", "south", "north")}
    under = {k: Front(k, f[k][1]) for k in ("east", "south", "north")}
    out = [*body(plan), *rooms(plan)]
    for way, left, plain in tall:
        out += grid(upper[way], left, plan["window"], plain)
    for way, left in low:
        out += lower(under[way], left, plan["lower"])
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    _, low = lefts(plan)
    walls = {k: Front(k, plan["faces"][k][1]) for k in ("east", "south", "north")}
    flared = [f for way, left in low for f in lintel(walls[way], left, plan["lower"])]
    return split(boxes(plan), plan["zones"], "_walls", [("lintel", flared)])
