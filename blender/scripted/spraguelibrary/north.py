"""The north block: red brick between concrete piers and beams on one module, and beside the piers
tall slots of glass between concrete fins and thin white steel posts that carry the screens
(screens.py). Its northern addition, the notch between them and the ribbed metal box belong to it.
South as in south.py. Pure.
"""

from .plain import Front, rooms, split

FACES = {"south": ("s", 0), "north": ("s", 1), "east": ("u", 0), "west": ("u", 1)}


def fronts(plan):
    """The four brick faces of the main block."""
    m = plan["main"]
    return {way: Front(way, m[axis][i]) for way, (axis, i) in FACES.items()}


def slots(plan):
    """Every slot with a screen: (wall, (from, to) between its posts, whether its lower half has a
    rail, whether it is the last one from its pier), all in the frame's own numbers."""
    v, out = plan["slot"], []
    for way, piers in plan["sides"].items():
        for at, down, up, rails in piers:
            for count, sign in ((down, -1), (up, 1)):
                for k in range(count):
                    near, far = v["first"] if k == 0 else v["second"]
                    railed = "ab"[k] in rails and count == 2
                    ends = tuple(sorted((at + sign * near, at + sign * far)))
                    out.append((way, ends, railed, k == count - 1, sign))
    return out


def slot(f, ends, v, low, railed=False, last=True, sign=1, posts=True, top=None):
    """One slot from `low` up: two windows one over the other, sills, fins and posts."""
    e, out = v["post"] / 2, []
    a, b = ends
    for z, name in ((v["upper"], "upper"), (v["lower"], "lower")):
        if z[0] < low:
            continue
        out.append(f.box((a + e, b - e), (-0.02, v["back"]), z, None))
        if name == "lower":  # the first level's rooms begin behind it
            out.append(f.box((a + e, b - e), (v["back"], 0.5), (z[0], 141.25), None))
        out.append(f.box((a + e, b - e), (v["deep"], v["back"] + 0.02), z, "glass"))
        frame = (v["deep"] - 0.05, v["back"])
        for x in ((a + e, a + e + 0.045), (b - e - 0.045, b - e)):
            out.append(f.box(x, frame, z, "dark"))
        if railed and name == "lower":
            out.append(f.box((a + e, b - e), frame, (v["rail"] - 0.03, v["rail"] + 0.03), "steel"))
    for z in v["sills"]:
        if z[0] >= low:
            out.append(f.box((a + e, b - e), (-v["sill_out"], 0.05), z, "fin"))
    outer, inner = (b, a) if sign > 0 else (a, b)
    for z in (v["upper_fin"], v["lower_fin"]):
        if z[1] < low:
            continue
        z = (max(z[0], low), z[1])
        spans = [(inner - sign * 0.07, inner + sign * e)]
        spans.append((outer - sign * e, outer + sign * (v["outer"] if last else 0.06)))
        for x in spans:
            out.append(f.box(sorted(x), (-v["fin_out"], 0.05), z, "fin"))
    if posts:
        z = (max(v["post_z"][0], low), top or v["post_z"][1])
        for x in (a, b):
            near, far = v["post_out"]
            out.append(f.box((x - e, x + e), (-far, -near), z, "steel"))
    return out


def walls(f, ends, plan):
    """The bands of one brick wall between two places."""
    v = plan["levels"]
    out = [f.box(ends, (0, 0.5), v[k], "concrete") for k in ("base", "band", "beam")]
    z, o = v["lip"]
    return [*out, f.box(ends, (-o, 0.3), (z, v["beam"][1]), "concrete")]


def pier(f, at, plan, wide=None):
    p = plan["pier"]
    half = (wide or p["wide"]) / 2
    return f.box((at - half, at + half), (-p["out"], 0.4), p["z"], "concrete")


def main(plan):
    """The main block with its bands, piers, slots, fascia and roof."""
    m, v, t = plan["main"], plan["levels"], plan["fascia"]
    s, u, foot = m["s"], m["u"], plan["foot"]
    sunk = v["sunk"]
    out = [((s[0] + sunk, s[1]), (u[0], u[1] - sunk), (foot, v["under"]), "red")]
    out.append((tuple(s), tuple(u), (v["under"], v["beam"][1]), "red"))
    sides = fronts(plan)
    for way, f in sides.items():
        out += walls(f, u if way in ("south", "north") else s, plan)
    low, half = plan["pier"], plan["pier"]["corner"] / 2
    o, g = low["out"], plan["module"]
    corners = [g["first_s"], g["first_s"] + 5 * g["pitch"]], [g["first_u"], g["first_u"] + 51.22]
    for a in ((s[0] - o, corners[0][0] + half), (corners[0][1] - half, s[1] + o)):
        for b in ((u[0] - o, corners[1][0] + half), (corners[1][1] - half, u[1] + o)):
            out.append((a, b, tuple(low["z"]), "concrete"))
    for way, piers in plan["sides"].items():
        for at, *_ in piers:
            if min(abs(at - c) for c in corners[0 if way in ("east", "west") else 1]) > 0.5:
                out.append(pier(sides[way], at, plan))
    out.append(pier(sides["east"], g["first_s"] + 2 * g["pitch"], plan))
    for way, ends, railed, last, sign in slots(plan):
        level = plan["east_foot"] if way == "east" else 0.0
        short = plan["short_screen"]
        held = way == short["way"] and short["between"][0] < ends[0] < short["between"][1]
        top = short["top"] if held else None
        out += slot(sides[way], ends, plan["slot"], level, railed, last, sign, top=top)
    e = plan["bare_windows"]["frame"]
    for way, at, z in plan["bare_windows"]["at"]:
        f, inner = sides[way], (at[0] + e, at[1] - e)
        out.append(f.box(at, (-0.03, 0.2), z, "steel"))
        out.append(f.box(inner, (-0.1, 0.2), (z[0] + e, z[1] - e), None))
        out.append(f.box(inner, (0.08, 0.2), (z[0] + e, z[1] - e), "glass"))
    # the white fascia in two tiers round the white roof
    z0, z1, z2 = t["z"]
    for d, z in zip(t["sunk"], ((z0, z1), (z1, z2)), strict=True):
        ring = ((s[0] + d, s[1] - d), (u[0] + d, u[1] - d))
        out.append((*ring, z, "fascia"))
        rim = t["wide"]
        out.append(((s[0] + rim, s[1] - rim), (u[0] + rim, u[1] - rim), z, None))
    rim = t["wide"]
    deck = ((s[0] + rim, s[1] - rim), (u[0] + rim, u[1] - rim))
    out.append((*deck, (z0, m["roof"]), "white_roof"))
    return out


def addition(plan):
    """The narrow northern part and the link behind the notch."""
    a, k, v = plan["addition"], plan["link"], plan["levels"]
    s, u, foot, top = a["s"], a["u"], plan["foot"], v["beam"][1]
    out = [(tuple(k["s"]), tuple(k["u"]), (foot, top), "red")]
    out.append(((k["s"][0], k["s"][1] + 0.4), (k["u"][0] + 0.4, k["u"][1] - 0.4), (top, k["roof"]),
                "bright_roof"))  # fmt: skip
    out.append((tuple(s), tuple(u), (foot, top), "red"))
    west, north, east = Front("west", u[1]), Front("north", s[1]), Front("east", u[0])
    for f, ends in ((west, s), (north, u), (east, (k["s"][0], s[1]))):
        out += walls(f, ends, plan)
    o, p = plan["pier"]["out"], plan["pier"]
    out.append(((s[1] - 0.5, s[1] + o), (u[1] - 0.5, u[1] + o), tuple(p["z"]), "concrete"))
    out.append(((s[1] - 0.5, s[1] + o), (u[0] - o, u[0] + 0.5), tuple(p["z"]), "concrete"))
    out.append(west.box((s[0], s[0] + 0.3), (-o, 0.4), p["z"], "concrete"))
    for at, down, up in a["north"]:
        if at < 60:
            out.append(pier(north, at, plan))
        near, far = plan["slot"]["first"]
        for n, sign in ((down, 1), (up, -1)):
            if n:
                ends = tuple(sorted((at + sign * near, at + sign * far)))
                out += slot(north, ends, plan["slot"], 0.0, False, True, sign, posts=False)
    (z0, z1), rim = a["coping"], 0.35
    out.append(((s[0], s[1] + 0.03), (u[0] - 0.03, u[1] + 0.03), (z0, z1), "concrete"))
    out.append(((s[0] - 0.1, s[1] - rim), (u[0] + rim, u[1] - rim), (z0, z1 + 0.2), None))
    out.append(((s[0] - 0.1, s[1] - rim), (u[0] + rim, u[1] - rim), (z0, a["roof"]), "bright_roof"))
    ends = plan["notch_window"]["u"]
    f, w = Front("north", plan["main"]["s"][1]), plan["slot"]
    out.append(f.box(ends, (-0.05, 0.12), (137.9, 145.42), None))
    out.append(f.box(ends, (0.06, 0.2), (137.9, 145.42), "glass"))
    out.append(f.box(ends, (0.03, 0.2), (w["lower"][1], w["upper"][0]), "fin"))
    return out


def north_doors(plan):
    """The two double doors at the ends of the walks from the north: steel leaves in a frame."""
    v, out = plan["north_doors"], []
    f, d, e = Front("north", plan["addition"]["s"][1]), v["sunk"], v["frame"]
    for u, foot in v["at"]:
        a, b, z = u - v["half"], u + v["half"], (foot, v["head"])
        out.append(f.box((a, b), (-0.03, d + 0.1), z, "steel"))
        out.append(f.box((a + e, b - e), (-0.1, d), (z[0], z[1] - e), None))
        out.append(f.box((a + e, b - e), (d, d + 0.1), (z[0], z[1] - e), "grey_door"))
        out.append(f.box((u - 0.012, u + 0.012), (d - 0.01, d + 0.02), (z[0], z[1] - e), "dark"))
        near, far, low, high = v["pane"]
        for w in ((u - far, u - near), (u + near, u + far)):
            out.append(f.box(w, (d - 0.02, d + 0.03), (low, high), None))
            out.append(f.box(w, (d + 0.015, d + 0.06), (low, high), "glass"))
    return out


def metal_box(plan):
    """The tall box of ribbed sheet at the east end of the link."""
    b = plan["metal_box"]
    (s0, s1), (u0, u1), foot, top = b["s"], b["u"], b["foot"], b["top"]
    out = [((s0, s1), (u0, u1), (foot, top), "ribbed")]
    n = round((s1 - s0) / b["pitch"])
    for way, face, ends in (("east", u0, (s0, s1)), ("south", s0, (u0, u1)),
                            ("north", s1, (u0, u1))):  # fmt: skip
        f = Front(way, face)
        n = round((ends[1] - ends[0]) / b["pitch"])
        for k in range(1, n):
            a = ends[0] + (ends[1] - ends[0]) * k / n
            z = (foot if way == "east" else 145.9, top)
            out.append(f.box((a - 0.02, a + 0.02), (-b["rib"], 0.1), z, "ribbed"))
    o = 0.045
    out.append(((s0 - o, s1 + o), (u0 - o, u1 + o), (top - b["trim"], top + 0.03), "coping"))
    return out


def boxes(plan):
    out = [*main(plan), *addition(plan), *north_doors(plan), *metal_box(plan), *rooms(plan)]
    sides = fronts(plan)
    for o in plan["openings"]:
        out.append(sides[o["way"]].box(o["at"], (-0.2, o["deep"]), o["z"], None))
    c = [(tuple(c["s"]), tuple(c["u"]), tuple(c["z"]), "fascia") for c in plan["curbs"]]
    return [*out, *c]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    return split(boxes(plan), plan["zones"], "_walls")
