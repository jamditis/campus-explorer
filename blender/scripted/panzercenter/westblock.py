"""What stands before the gymnasium's west wall: the link with the double door, the brick stair
tower and the flat-roofed block behind them. Pure; `parts` as in front.py, the numbers are in
westblock.json."""

from facade import blocks
from facade.grilles import net
from facade.lines import steps
from facade.masonry import block
from facade.mass import Mass, extruded

from .flood import flood


def _shells(p):
    """The link with the window and the door in its north wall, and the block behind the tower."""
    b, g, w, d, k = p["block"], p["g"], p["window"], p["door"], p["link"]
    m, n = Mass(k["s"], k["u"], k["z"]), Mass(b["s"], b["u"], b["z"])
    m.window("north", w["u"], w["z"], g, w["posts"], w["rails"])
    m.window("north", d["u"], d["z"], g | {"frame": d["frame"]}, d["posts"])
    size = g | {"stile": d["stile"]}
    for leaf in d["leaves"]:
        m.leaf("north", leaf, (d["z"][0] + 0.02, d["z"][1] - g["bar"]), size, d["lights"])
    v = p["side_window"]
    n.window("west", v["s"], v["z"], g, v["posts"], v["rails"])
    lamp = p["lamp"]
    light = block(m.line("north"), m.a("north", *lamp["u"]), (-lamp["out"], 0.02), lamp["z"])
    (z0, z1), o, wall = p["fascia"]["z"], p["fascia"]["out"], 46.75
    edge = [(-0.06, z0), (o, z0), (o, z1), (-0.06, z1)]
    (_, u1), u2, (s0, s1), s2 = k["u"], b["u"][1], b["s"], k["s"][1]
    corner = p["tower"]["high"]["s"][0] + 0.05
    red = blocks.strip([(s2, wall), (s2, p["tower"]["high"]["u"][0] + 0.05)], edge)
    red += blocks.strip([(corner, u1), (s1, u1), (s1, u2), (s0, u2), (s0, wall)], edge)
    both = [*m.faces("brick", "membrane").items(), *n.faces("brick", "membrane").items()]
    return [*both, ("fascia", red), ("white", light)]


def _tower(p):
    """The stair tower's two bodies: walls that stand a little over their roofs, with aluminium
    copings."""
    t, out = p["tower"], {}
    c = t["coping"]
    for name in ("high", "low"):
        q = t[name]
        body, top, e = Mass(q["s"], q["u"], q["z"]), q["z"][1], c["wide"]
        for key, faces in body.faces("brick", "membrane", e, top - c["over"]).items():
            out.setdefault(key, []).extend(faces)
        edge = [(-e - 0.02, top - 0.02), (c["out"], top - 0.02)]
        edge += [(o, top - 0.02 + c["high"]) for o, _ in edge[::-1]]
        a, b, *far = body.ring
        if name == "high":
            cap = blocks.loop(body.ring, edge)
        else:  # it leans on the high one with its east side, which has no coping
            cap = blocks.strip([(b[0], b[1] - 0.02), *far, (a[0], a[1] - 0.02)], edge)
        out.setdefault("alu", []).extend(cap)
    return [*out.items()]


def _fence(p):
    """Wire netting between posts along the roof's edge."""
    f, sheets, rods = p["fence"], [], []
    z0, z1 = f["z"]
    for q, r in zip(f["at"], f["at"][1:], strict=False):
        line, long = blocks.side([q, r], 0)
        sheets += net(line, 0.0, long, 0.0, (z0, z1))
        rods += [("iron", 0.02, (*q, z), (*r, z)) for z in f["rails"]]
        for a in steps(0.0, long, f["pitch"]):
            rods.append(("iron", 0.03, (*line.at(a), z0 - 0.1), (*line.at(a), z1 + 0.03)))
    return [("wire", sheets)], rods


def _west(p):
    """The glazed front under the sloping glass on the west side."""
    w, g = p["west"], p["g"]
    m = Mass(w["s"], w["u"], w["z"])
    s = w["s"][0] + 0.1, w["s"][1] - 0.1
    posts = [s[0] + (s[1] - s[0]) * k / w["posts"] for k in range(1, w["posts"])]
    m.window("west", s, w["window"], g, posts, w["rails"])
    sides, ends = extruded(w["hood"], (s[0] - 0.05, s[1] + 0.05))
    (u0, z0), (u1, z1) = w["hood"][3], w["hood"][2]
    bars = []
    for v in [s[0], *posts, s[1]]:
        ring = [(u0, z0 - 0.03), (u1 + 0.02, z1 - 0.03), (u1 + 0.02, z1 + 0.03), (u0, z0 + 0.03)]
        a, b = ([(v + e, u, z) for u, z in ring] for e in (-0.035, 0.035))
        bars += [a[::-1], b, *([a[i - 1], a[i], b[i], b[i - 1]] for i in range(4))]
    return [
        *m.faces("brick", "membrane").items(), ("fascia", [sides[0], sides[1], sides[3], *ends]),
        ("glass", [sides[2]]), ("maroon", bars),
    ]  # fmt: skip


def parts(p):
    wire, posts = _fence(p)
    q, f = p["platform"], p["flood"]
    lamp, arm = flood(p["tower"]["high"]["s"][1], f["u"], f["z"], f["foot"])
    units = [
        f
        for b in p["units"]
        for f in blocks.box(b["s"], b["u"], (p["block"]["z"][1] - 0.05, b["top"]))
    ]
    return [
        ("_link_and_block", _shells(p), []),
        ("_stair_tower", [*_tower(p), *lamp], arm),
        ("_roof_fence_UNVERIFIED", wire, posts),
        ("_west_front_UNVERIFIED", _west(p), []),
        ("_platform_UNVERIFIED", [("precast", blocks.box(q["s"], q["u"], q["z"]))], []),
        ("_roof_units_UNVERIFIED", [("unit", units)], []),
    ]
