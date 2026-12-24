"""The four corner towers of Richardson Hall in light concrete: joint lines, a tall blank panel, the
glass corner by the entrance side, louvres and doors over the roof.

The south-east tower is told; the others are it turned about the hall's middle lines. Pure; a part
is (label, [(material key, faces), ...], rods).
"""

from facade.carved import shell


def body(plan):
    v, j = plan["tower"], plan["joints"]
    (s0, s1), (u0, u1) = v["s"], v["u"]
    out = [(v["s"], v["u"], (plan["foot"], v["top"]), "white")]
    e, d = j["wide"] / 2, j["deep"]
    for z in j["z"]:
        layer = (z - e, z + e)
        out.append((v["s"], v["u"], layer, None))
        out.append(((s0 + d, s1 - d), (u0 + d, u1 - d), layer, "white"))
    r = v["rim"]
    inner = (s0 + r, s1 - r), (u0 + r, u1 - r)
    out.append((*inner, (v["roof"] - 0.1, v["roof"]), "membrane"))
    out.append((*inner, (v["roof"], v["top"]), None))
    return out


def outer(plan):
    """The face away from the hall's middle: a blank panel that stands back down to the ground,
    a double joint across it, and beside it a deep recess with the brick of the storeys at its
    back, over a light base."""
    v, g, j = plan["panel"], plan["recess"], plan["joints"]
    s1, foot, back = plan["tower"]["s"][1], plan["foot"], v["deep"]
    out = [((s1 - back, s1), v["u"], (foot, v["top"]), None)]
    for z in j["outer"]:
        layer = (z - j["wide"] / 2, z + j["wide"] / 2)
        out.append(((s1 - j["deep"], s1), plan["tower"]["u"], layer, None))
        out.append(((s1 - back - j["deep"], s1 - back), v["u"], layer, None))
    at = s1 - g["deep"]
    out.append(((at, s1), g["u"], (foot, g["top"]), None))
    out.append(((at - 0.1, at), g["u"], (foot, g["base"]), "white"))
    out.append(((at - 0.1, at), g["u"], (g["base"], g["top"]), "brick"))
    return out


def corner(plan):
    """The glass corner: two tall panes that meet in the corner, with light bars across."""
    v, t = plan["corner"], plan["tower"]
    s0, u0, d, f, z = t["s"][0], t["u"][0], v["deep"], v["frame"], v["z"]
    s_in, u_in = s0 + d, u0 + d  # the panes' faces
    front, inner = (s_in, v["front"]), (u_in, v["inner"])
    out = [
        ((s0, front[1]), (u0, u_in), z, None),
        ((s0, s_in), (u0, inner[1]), z, None),
        (front, (u_in, u_in + 0.1), z, "glass"),
        ((s_in, s_in + 0.1), inner, z, "glass"),
        ((s0 + 0.06, front[1]), (u0 + 0.06, u_in), v["bar"], "white"),
        ((s0 + 0.06, s_in), (u0 + 0.06, inner[1]), v["bar"], "white"),
    ]
    e, half = 0.08, 0.03
    for low, high in ((v["thin"] - half, v["thin"] + half), (z[0], z[0] + f), (z[1] - f, z[1])):
        out.append(((s_in - e, front[1]), (u_in - e, u_in), (low, high), "maroon"))
        out.append(((s_in - e, s_in), (u_in - e, inner[1]), (low, high), "maroon"))
    for a in ((front[1] - f, front[1]), (s_in - f, s_in)):
        out.append((a, (u_in - e, u_in), z, "maroon"))
    out.append(((s_in - e, s_in), (inner[1] - f, inner[1]), z, "maroon"))
    return out


def louvres(plan):
    v, (s0, s1) = plan["louvres"], plan["tower"]["s"]
    d, out = v["deep"], []
    for name, at in (
        ("inner", lambda a, b: (s0 + a, s0 + b)),
        ("outer", lambda a, b: (s1 - b, s1 - a)),
    ):
        u, (z0, z1) = v[name]["u"], v[name]["z"]
        out += [(at(0, d), u, (z0, z1), None), (at(d, d + 0.05), u, (z0, z1), "dark")]
        n = round((z1 - z0) / v["pitch"])
        for i in range(n):
            z = z0 + (i + 0.5) * (z1 - z0) / n
            out.append((at(0.02, d), u, (z - v["slat"] / 2, z + v["slat"] / 2), "louvre"))
    p = plan["panels"]
    return out + [((s0 - p["out"], s0), u, p["z"], "leaf") for u in p["u"]]


def flashing(plan):
    """The roof's skin turned up at the tower's foot, on the three faces that stand in the roof."""
    v, (s0, s1), (_, u1) = plan["flashing"], plan["tower"]["s"], plan["tower"]["u"]
    e, (inner, away) = v["out"], v["from_u"]
    return [
        ((s0 - e, s0), (inner, u1 + e), v["z"], "membrane"),
        ((s0, s1 + e), (u1, u1 + e), v["z"], "membrane"),
        ((s1, s1 + e), (away, u1), v["z"], "membrane"),
    ]


def tower(plan):
    return [*body(plan), *outer(plan), *corner(plan), *louvres(plan), *flashing(plan)]


def turned(boxes, plan, west, north):
    """The boxes of the south-east tower at another corner."""
    m, n = plan["middle"]
    out = []
    for s, u, z, what in boxes:
        s = (2 * m - s[1], 2 * m - s[0]) if west else s
        out.append((s, (2 * n - u[1], 2 * n - u[0]) if north else u, z, what))
    return out


def bare(boxes, plan):
    """The tower with the strip beside its blank panel in bare concrete, as at the south-west."""
    (_, s1), (u0, _), (u, _) = plan["tower"]["s"], plan["tower"]["u"], plan["panel"]["u"]
    e = plan["joints"]["deep"]
    skin = (s1 - 0.3, s1), (u0, u), (plan["foot"], plan["panel"]["top"])
    lines = [b for b in boxes if b[3] is None and b[0][0] >= s1 - e and b[2][1] < skin[2][1]]
    return [*boxes, (*skin, "bare"), *lines]


def parts(plan):
    out = []
    made = tower(plan)
    for label, west, north in (
        ("_south_east", False, False),
        ("_south_west", True, False),
        ("_north_east", False, True),
        ("_north_west_UNVERIFIED", True, True),
    ):
        own = bare(made, plan) if label == "_south_west" else made
        faces = shell(turned(own, plan, west, north))
        out.append((label, list(faces.items()), []))
    return out
