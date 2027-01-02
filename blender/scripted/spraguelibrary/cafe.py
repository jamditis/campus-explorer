"""The entrance court: a low canopy on leaning columns that runs from the south block along the
whole north block, the cafe's glass front under it with its own vestibule, and the library's main
entrance in the recess between the two. South and up as in south.py. Pure.
"""

import math

from facade.carved import shell
from facade.mass import extruded

from .plain import Front, split


def glazed(f, ends, stops, g, floor):
    """A wall of glass between two places: posts at `stops`, rails, and panes behind them."""
    half, d = g["post"] / 2, (0.0, g["deep"])
    z = tuple(g["z"])
    out = [f.box(ends, (g["pane"], g["deep"] + 0.05), z, "glass")]
    for x in stops:
        out.append(f.box((x - half, x + half), d, z, "bronze"))
    for r in g["rails"]:
        out.append(f.box(ends, d if r[0] > floor + 0.1 else (-0.02, g["deep"]), r, "bronze"))
    return out


def front_posts(plan):
    g = plan["glass"]
    n = int((g["s"][1] - g["first"]) / g["pitch"])
    return [g["first"] + k * g["pitch"] for k in range(n + 1)]


def cafe(plan):
    """The glass box with its vestibule; its middle is solid and dark."""
    g, v, floor = plan["glass"], plan["vestibule"], plan["floor"]
    (s0, s1), u, z = g["s"], g["u"], tuple(g["z"])
    wall = plan["canopy"]["u"][1]
    e = g["deep"]
    out = [((s0 + e, s1 - e), (u + e, wall), z, "dark")]
    out.append(((80.36, s1 - e), (wall - 0.3, wall), z, "red"))
    half = g["post"] / 2
    ends = [u + half, *g["end_posts"], wall - half]
    out += glazed(Front("south", s0), (u, wall), ends, g, floor)
    out += glazed(Front("north", s1), (u, wall), ends, g, floor)
    out += glazed(Front("east", u), (s0, s1), [s0 + half, *front_posts(plan), s1 - half], g, floor)
    # the vestibule: glass on three sides and a pair of doors
    (a0, a1), (b0, b1) = v["s"], v["u"]
    z0, z1 = v["z"]
    out.append(((a0 - 0.02, a1 + 0.02), (b0 + 0.3, u + 0.2), (z0, z1), "glass"))
    out.append(((a0, a1), (b0, b1), (z0, z1), "glass"))
    out.append(((a0 + 0.02, a1 - 0.02), (b0 - 0.0, b1), (z0, z1 - 0.02), "glass"))
    for way, at in (("south", a0), ("north", a1)):
        f = Front(way, at)
        for x in (b0 + 0.03, *v["side_posts"]):
            out.append(f.box((x - 0.03, x + 0.03), (-0.04, 0.1), (z0, z1), "bronze"))
        for r in ((z0, floor + 0.09), (138.67, 138.73), (v["strip"][0], z1)):
            out.append(f.box((b0, u), (-0.04, 0.1), r, "bronze"))
    f, (d0, d1) = Front("east", b0), v["door"]
    out.append(f.box((a0 - 0.04, a1 + 0.04), (-0.05, 0.2), (v["head"], z1), "bronze"))
    out.append(f.box((a0 - 0.03, a1 + 0.03), (-0.07, 0.1), v["strip"], "alloy"))
    for x in ((a0 - 0.04, a0 + 0.05), (a1 - 0.05, a1 + 0.04), (d0 - 0.07, d0), (d1, d1 + 0.07)):
        out.append(f.box(x, (-0.05, 0.12), (z0, v["head"]), "alloy"))
    out.append(f.box((a0, d0 - 0.07), (-0.05, 0.12), (z0, floor + 0.09), "alloy"))
    out.append(f.box((d1 + 0.07, a1), (-0.05, 0.12), (z0, floor + 0.09), "alloy"))
    mid, stile, low = (d0 + d1) / 2, v["stile"], floor + 0.015
    for lo, hi in ((d0, mid - 0.004), (mid + 0.004, d1)):
        for x in ((lo, lo + stile), (hi - stile, hi)):
            out.append(f.box(x, (-0.03, 0.1), (low, v["head"]), "alloy"))
        for r in ((low, floor + 0.12), (v["head"] - 0.09, v["head"])):
            out.append(f.box((lo, hi), (-0.03, 0.1), r, "alloy"))
        r = floor + v["rail"]
        out.append(f.box((lo + stile, hi - stile), (-0.06, 0.1), (r - 0.03, r + 0.03), "alloy"))
    return out


def entrance(plan):
    """The library's entrance: fixed panes in a pale frame, the way in beside them, and the dark
    strip between them and the soffit. The two leaves that slide in the way (`leaves`) are doors of
    the first level's own plan (blender/scripted/libraryinside/)."""
    e = plan["entrance"]
    f, (z0, z1), back = Front("east", e["u"]), e["z"], e["back"]
    out = [f.box(e["s"], (back + 0.05, e["deep"]), (z0 - 0.1, z1 + 0.02), "glass")]
    for x in e["posts"]:
        out.append(f.box(x, (back - 0.05, back + 0.1), (z0 - 0.1, z1 + 0.02), "alloy"))
    for r in ((e["header"][1], z1 + 0.02), (z0 - 0.1, e["threshold"])):
        out.append(f.box(e["s"], (back - 0.04, back + 0.1), r, "alloy"))
    fixed = (e["posts"][3][1], e["s"][1])
    out.append(f.box(fixed, (back - 0.03, back + 0.1), (e["rail"] - 0.03, e["rail"] + 0.03),
                     "alloy"))  # fmt: skip
    out.append(f.box(e["s"], (0.02, back), (z0 - 0.1, e["threshold"] - 0.02), "coping"))
    way = (e["leaves"][0][0], e["leaves"][-1][1])
    out.append(f.box(way, (back - 0.06, e["deep"] + 0.1), (e["threshold"], e["header"][0]), None))
    out.append(f.box(way, (back + 0.0, back + 0.1), tuple(e["header"]), "alloy"))
    v = plan["over_doors"]
    out.append((tuple(v["s"]), tuple(v["u"]), tuple(v["z"]), "soffit"))
    return out


def notices(plan):
    """Sheets of paper on the glass of the library's doors. The photographs show some at each visit,
    never the same ones: these are blank."""
    e = plan["entrance"]
    f, (wide, high), glass = Front("east", e["u"]), e["sheet"], e["back"] + 0.05
    return [
        f.box((s, s + wide), (glass - 0.02, glass + 0.02), (z, z + high), "fascia")
        for s, z in e["notices"]
    ]


def side_door(plan):
    """The grey door between the court and the south block, in a frame on the wall."""
    d = plan["side_door"]
    f, (a, b), (z0, z1), e = Front("north", d["face"]), d["u"], d["z"], d["frame"]
    out = [f.box((a - e, b + e), (-0.03, 0.05), (z0 - 0.1, z1 + e), "grey_door")]
    out.append(f.box((a, b), (-0.05, -0.016), (z0 + 0.012, z1), None))
    out.append(f.box((b - 0.14, b - 0.06), (-0.06, -0.012), (z0 + 0.95, z0 + 1.1), "alloy"))
    return out


def canopy(plan):
    """The canopy's flat roof with its two-step edge, hollow under it behind the lip, and the
    skylight before the main entrance with its curb. The soffit is a part of its own."""
    c, k = plan["canopy"], plan["skylight"]
    (s0, s1), (u0, u1) = c["s"], c["u"]
    out = []
    for z0, z1, d in c["edge"]:
        out.append(((s0 if d == 0 else c["wall"] - 0.05, s1 - d), (u0 + d, u1), (z0, z1), "canopy"))
    (low, high, d), lip = c["edge"][1], c["lip"]
    under = ((c["wall"] - 1, s1 - d - lip), (u0 + d + lip, u1 + 1))
    out.append((*under, (low - 0.1, high), None))
    top, rim = c["edge"][0][1], c["rim"]
    out.append(((s0, s1 - rim), (u0 + rim, u1), (c["roof"], top), None))
    out.append(((s0, s1 - rim), (u0 + rim, u1), (c["roof"] - 0.05, c["roof"]), "bright_roof"))
    # the membrane goes up the brick of the south block
    out.append(
        ((s0, c["wall"] + 0.045), (4.45, u1), (c["roof"] - 0.05, c["upstand"]), "bright_roof")
    )
    e, w = 0.03, k["wall"]
    hole = [(k[a][0] - e, k[a][1] + e) for a in "su"]
    curb = [(k[a][0] - e - w, k[a][1] + e + w) for a in "su"]
    out.append((*curb, (c["roof"] - 0.05, k["top"]), "canopy"))
    out.append((*hole, (low, k["top"] + 0.1), None))
    out.append((*hole, (k["pane"] - 0.04, k["pane"]), "glass"))
    return out


def falls(plan, u, up=0.0):
    """The level of the soffit's underside at `u`."""
    v = plan["soffit"]
    return v["eave"] - v["fall"] * (u - v["u"][0]) + up


def band(plan, u, s, z):
    """A sheet that falls with the soffit between two u and two s, `z` over its underside."""
    ring = [
        (a, falls(plan, a, up))
        for a, up in zip((*u, *u[::-1]), (z[0],) * 2 + (z[1],) * 2, strict=True)
    ]
    sides, ends = extruded(ring, s)
    return [*sides, *ends]


def soffit(plan):
    """Dark planks from the eave to the doors with open joints between them, a dark sheet over the
    joints, and a hole in both under the skylight."""
    v, c, k = plan["soffit"], plan["canopy"], plan["skylight"]
    lip = c["edge"][1][2] + c["lip"]
    s = c["wall"] - 0.03, c["s"][1] - lip + 0.03
    u = c["u"][0] + lip - 0.03, v["u"][1]
    hole = [(k[a][0] + 0.02, k[a][1] - 0.02) for a in "su"]
    first, pitch = v["joint"]
    joints = [first + n * pitch for n in range(int((s[1] - first) / pitch) + 1)]
    stops, half = [s[0], *(x for x in joints if x < s[1] - 0.05), s[1]], v["gap"] / 2
    planks = []
    for n, (a, b) in enumerate(zip(stops, stops[1:], strict=False)):
        a, b = a + (half if n else 0), b - (half if n + 2 < len(stops) else 0)
        cuts = [x for x in hole[0] if a < x < b]
        for lo, hi in zip((a, *cuts), (*cuts, b), strict=True):
            inside = hole[0][0] < (lo + hi) / 2 < hole[0][1]
            for w in ((u[0], hole[1][0]), (hole[1][1], u[1])) if inside else (u,):
                planks += band(plan, w, (lo, hi), (0.0, v["thick"]))
    over = []
    e, z = 0.08, (v["thick"] + 0.002, v["thick"] + 0.02)
    around = [(h[0] - e, h[1] + e) for h in hole]
    for ends in ((s[0], around[0][0]), (around[0][1], s[1])):
        over += band(plan, u, ends, z)
    for w in ((u[0], around[1][0]), (around[1][1], u[1])):
        over += band(plan, w, around[0], z)
    return {"soffit": planks, "dark": over}


def well(plan):
    """The pale sheets round the skylight, from the soffit up to the roof."""
    s, u = plan["skylight"]["s"], plan["skylight"]["u"]
    top, t, out = plan["canopy"]["roof"] - 0.07, 0.03, []
    ring = [(u[0] - t, falls(plan, u[0] - t, 0.017)), (u[1] + t, falls(plan, u[1] + t, 0.017))]
    ring += [(u[1] + t, top), (u[0] - t, top)]
    for a in ((s[0] - t, s[0]), (s[1], s[1] + t)):
        sides, ends = extruded(ring, a)
        out += [*sides, *ends]
    first, pitch = plan["soffit"]["joint"]
    seams = [first + n * pitch for n in range(3, 9)]  # the planks' joints go on in the west wall
    boxes = []
    for a, inner in (((u[0] - 0.05, u[0]), u[0]), ((u[1], u[1] + 0.05), u[1])):
        z = (falls(plan, inner, 0.017), top - 0.02)
        boxes.append(((s[0] - 0.012, s[1] + 0.012), a, z, "panel"))
        for x in seams:
            groove = (inner - 0.012, inner + 0.012)
            boxes.append(((x - 0.006, x + 0.006), groove, (z[0] - 0.1, z[1] + 0.1), None))
    return [*out, *shell(boxes)["panel"]]


def north_end(plan):
    """The sheet that closes the hollow over the falling soffit at the canopy's north end."""
    c, u = plan["canopy"], (plan["canopy"]["u"][0] + 0.1, plan["soffit"]["u"][1] - 0.08)
    ring = [*((a, falls(plan, a, -0.03)) for a in u), *((a, c["roof"] - 0.07) for a in u[::-1])]
    sides, ends = extruded(ring, (c["s"][1] - 0.14, c["s"][1] - 0.08))
    return [*sides, *ends]


def column(at, plan, parts=16):
    """A round column that leans out toward the court."""
    (u0, z0), (u1, z1), r = plan["foot"], plan["head"], plan["radius"]
    turn = [2 * math.pi * k / parts for k in range(parts)]
    low = [(at + r * math.cos(t), u0 + r * math.sin(t), z0) for t in turn]
    high = [(at + r * math.cos(t), u1 + r * math.sin(t), z1) for t in turn]
    near = [*range(1, parts), 0]
    sides = [[low[i], low[j], high[j], high[i]] for i, j in enumerate(near)]
    return sides, [high, low[::-1]]


def blind(plan):
    """A dark sheet behind the south pane beside the entrance: the viewer shows glass within a metre
    of a room with furniture as clear, and nothing is built behind this pane."""
    g, wall = plan["glass"], plan["canopy"]["u"][1]
    s, u = g["s"][0], (g["end_posts"][1], wall - 0.05)
    sheet = ((s + 0.09, s + 0.11), u, (g["z"][0] + 0.1, g["z"][1] - 0.05), "dark")
    return list(shell([sheet]).items())


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    out = split(cafe(plan), plan["zones"], "_glass", blind(plan))
    out.append(("_canopy", list(shell(canopy(plan)).items()), []))
    out.append(("_soffit", [*soffit(plan).items(), ("panel", well(plan))], []))
    out.append(("_canopy_north_end_UNVERIFIED", [("canopy", north_end(plan))], []))
    c, round_, ends = plan["columns"], [], []
    for at in c["at"]:
        sides, caps = column(at, c)
        round_ += sides
        ends += caps
    out.append(("_columns", [("round pole", round_), ("pole", ends)], []))
    made = [*entrance(plan), *side_door(plan)]
    out.append(("_entrance", list(shell(made).items()), []))
    out.append(("_door_notices_UNVERIFIED", list(shell(notices(plan)).items()), []))
    return out
