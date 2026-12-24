"""Finley Hall's body: two brick end walls with a high and a low flat roof between them, the low
block at the west end, and every bay, door and panel cut into one closed shell.

What no photograph shows is a part of its own that fills a gap left in the shell. Pure: a part is
(label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks out.
"""

from facade.carved import shell

from . import bays, entrance, westend

FAR = 100.0
SKIN = 0.7  # m: how deep the fronts are laid before the solid body


def edges(v, sides):
    """A flat roof's metal edge and the slab under it: `sides` are the (s, u) spans at the edge's
    own line; each step lies its third value inside that."""
    s, u = sides
    steps = [(*e, "edge") for e in v["edge"]] + [(*v["slab"], "concrete")]
    return [((s[0] + i, s[1] - i), (u[0] + i, u[1] - i), (z0, z1), key) for z0, z1, i, key in steps]


def deck(s, u, roof, top):
    """The roof's sheet, and the air over it down from the rim."""
    return [(s, u, (roof - 0.12, roof), "roof"), (s, u, (roof, top), None)]


def body(plan):
    """The solid middle with its two roofs."""
    e, h, w, c = plan["ends"], plan["high"], plan["low"], plan["clerestory"]
    s, foot, rim = (e["east"][1], e["west"][0]), plan["foot"], h["rim"]
    face = w["u"][1] - plan["south"]["d"]["glass"]
    out = [(s, (SKIN, c["u"]), (foot, h["slab"][0]), "concrete")]
    out.append((s, (c["u"], face), (foot, w["slab"][0]), "concrete"))
    # the low roof, open to the end walls
    for z0, z1, i in (*w["edge"], w["slab"]):
        key = "concrete" if [z0, z1, i] == w["slab"] else "edge"
        out.append((s, (c["u"], w["u"][1] - i), (z0, z1), key))
    top = w["edge"][0][1]
    out += deck(s, (c["u"], w["u"][1] - w["rim"]), w["roof"], top)
    # the end walls
    for side in ("east", "west"):
        u, (s0, s1), (z0, z1, o) = e["u"][side], e[side], w["coping"]
        out.append((e[side], u, (foot, h["slab"][0]), "brick"))
        out.append((e[side], (c["u"], u[1]), (h["slab"][0], z0), "brick"))
        out.append((e[side], (e["concrete"], u[1]), (foot, z0), "concrete"))
        lining = (s1 - 0.03, s1 + 0.06) if side == "east" else (s0 - 0.06, s0 + 0.03)
        out.append((lining, (c["u"], w["u"][1] - w["rim"]), (w["roof"] - 0.05, z0), "roof"))
        out.append(((s0 - o, s1 + o), (c["u"], u[1] + o), (z0, z1), "edge"))
    # the high roof
    high = h["s"], (h["u"][0], 2 * FAR)
    out += [(a, (b[0], c["u"]), z, k) for a, b, z, k in edges(h, high)]
    (s0, s1), (u0, u1) = h["s"], h["u"]
    out.append(((s0, s1), (c["u"], u1), tuple(h["south_edge"]), "pale_edge"))
    top = h["edge"][0][1]
    out.append(((s0, s0 + rim), (u0, u1), tuple(h["white_edge"]), "pale_edge"))
    out += deck((s0 + rim, s1 - rim), (u0 + rim, u1 - rim), h["roof"], top)
    return [*out, *clerestory(plan, s)]


def clerestory(plan, s):
    """The strip of glass in the step between the roofs, a post on every pier's line."""
    c, n = plan["clerestory"], plan["north"]
    z, u, half = tuple(c["z"]), c["u"], c["bar"] / 2
    out = [(s, (u - 0.12, u), z, None), (s, (u - 0.16, u - 0.1), z, "glass")]
    for k in range(-3, n["bays"] + 1):
        middle = sum(n["pier"]) / 2 + n["pitch"] * k
        a = max(s[0], middle - c["post"] / 2), min(s[1], middle + c["post"] / 2)
        if a[1] > a[0]:
            out.append((a, (u - 0.12, u - 0.02), z, "frame"))
        for third in (1, 2):
            x = middle + n["pitch"] * third / 3
            if x < s[1]:
                out.append(((x - half, x + half), (u - 0.12, u - 0.04), z, "frame"))
    for z0, z1 in ((z[0], z[0] + c["bar"]), (z[1] - c["bar"], z[1])):
        out.append((s, (u - 0.12, u - 0.04), (z0, z1), "frame"))
    return out


def zone_box(z):
    return tuple(z["s"]), tuple(z["u"]), tuple(z["z"])


def outside(z):
    """Air round a zone: what is left of any boxes is only what lies in it."""
    out, whole = [], [(-FAR, FAR), (-FAR, 3 * FAR), (0.0, 3 * FAR)]
    for k, (low, high) in enumerate(zone_box(z)):
        for span in ((whole[k][0], low), (high, whole[k][1])):
            out.append((*whole[:k], span, *whole[k + 1 :], None))
    return out


def boxes(plan):
    """Everything; a later box takes the place of an earlier one."""
    return [
        *body(plan),
        *westend.block(plan),
        *westend.wall(plan),
        *entrance.wall(plan),
        *entrance.door(plan),
        *bays.north(plan),
        *bays.south(plan),
    ]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = boxes(plan)
    gaps = [(*zone_box(z), None) for z in plan["zones"]]
    whole = shell([*made, *gaps])
    whole["block"] += entrance.bevels(plan)
    out = [("_walls", list(whole.items()), [])]
    for z in plan["zones"]:
        held = shell([*made, *outside(z)])
        out.append((f"_{z['name']}_UNVERIFIED", list(held.items()), []))
    return out
