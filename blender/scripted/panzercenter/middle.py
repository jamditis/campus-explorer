"""The middle block of grey-beige concrete slabs with the louvred screen along its roof, the dark
red glazing of its ground floor and what stands on its roof. Pure; `parts` as in front.py, the
numbers are in middle.json."""

import math

from facade import blocks
from facade.lines import steps
from facade.masonry import block
from facade.mass import Mass, extruded


def _joints(m, p):
    """The grooves between the slabs of the walls that a photograph shows."""
    j, (s0, s1), (u0, u1) = p["joints"], p["block"]["s"], p["block"]["u"]
    half, top = j["wide"] / 2, p["block"]["z"][1]
    for side, (a, b) in (("east", (s0, s1)), ("south", (u0, u1))):
        for z in j["z"]:
            m.patch(side, (a + 0.03, b - 0.03), (z - half, z + half), j["deep"], "joint")
    for s in j["s"]:
        ends = s - j["filled"] / 2, s + j["filled"] / 2  # upright ones are filled and pale
        m.patch("east", ends, (j["above"], top - 0.1), 0.006, "pale_joint")


def _walls(p):
    b, g, f = p["block"], p["g"], p["ground_floor"]
    m = Mass(b["s"], b["u"], b["z"])
    _joints(m, p)
    for bay in f["bays"]:
        pale = {tuple(c): "frosted" for c in bay["pale"]}
        s, z = bay["s"], f["z"]
        m.window("east", s, z, g, bay["posts"], f["rails"], pale)
        m.patch("east", s, (z[0], f["base"]), g["back"] - 0.02, g["frame"])
        for leaf in bay["leaves"]:
            m.leaf("east", leaf, (z[0] + 0.02, z[1] - g["bar"]), g, p["lights"])
    for q in p["south"].values():
        m.window("south", q["u"], q["z"], g, q["posts"])
    c, ring = p["coping"], m.ring
    edge = [(-b["inset"] - 0.02, c["z"][0]), (c["out"], c["z"][0]), (c["out"], c["z"][1])]
    edge.append((-b["inset"] - 0.02, c["z"][1]))
    line = m.line("east")
    turn = [2 * math.pi * k / 12 for k in range(12)]
    flood = []
    for s, z in p["lamps"]["flood"]:  # a white tube on a short arm
        tube = [(b["u"][0] - 0.3 + 0.12 * math.cos(v), z + 0.12 * math.sin(v)) for v in turn]
        flood += [f for faces in extruded(tube, (s - 0.27, s + 0.27)) for f in faces]
        flood += block(line, m.a("east", s - 0.04, s + 0.04), (-0.3, 0.02), (z - 0.2, z - 0.09))
    small = [
        f
        for s, z in p["lamps"]["wall"]
        for f in block(line, m.a("east", s - 0.165, s + 0.165), (-0.13, 0.02), (z - 0.1, z + 0.1))
    ]
    return [
        *m.faces("precast", "membrane", b["inset"], b["roof"]).items(),
        ("screen", blocks.loop(ring, edge)), ("white", [*flood, *small]),
    ]  # fmt: skip


def _shorter(path, e):
    """A path with both ends drawn in by `e`, so that no two bands end in one plane."""

    def toward(p, q):
        long = math.dist(p, q)
        return tuple(a + (b - a) * e / long for a, b in zip(p, q, strict=True))

    return [toward(path[0], path[1]), *path[1:-1], toward(path[-1], path[-2])]


def _screen(p):
    """Slanted blades before a closed sheet, round the corners of the roof, with a rail on top, a
    trim at every end and corner, and posts behind."""
    v = p["screen"]
    (z0, z1), n = v["z"], round((v["z"][1] - v["z"][0]) / v["pitch"])
    step, thick, posts, out = (z1 - z0) / n, v["thick"], [], []
    deep, half, up = v["deep"], v["trim"] / 2, v["rail"]
    blade = [(-deep, step), (0.0, 0.0), (0.0, thick), (-deep, step + thick)]
    sheet = [(-deep - 0.03, z0 - 0.02), (0.005 - deep, z0 - 0.02), (0.005 - deep, z1 + up - 0.02)]
    sheet.append((-deep - 0.03, z1 + up - 0.02))
    rail = [(-deep - 0.05, z1 - 0.01), (0.02, z1 - 0.01), (0.02, z1 + up), (-deep - 0.05, z1 + up)]
    for path in (v["east"], v["west"]):
        for k in range(n):
            out += blocks.strip(path, [(o, z0 + k * step + h) for o, h in blade])
        out += blocks.strip(_shorter(path, 0.018), sheet) + blocks.strip(
            _shorter(path, 0.036), rail
        )
        for s, u in path:
            out += blocks.box(
                (s - half, s + half), (u - half, u + half), (z0 - 0.03, z1 + up + 0.02)
            )
        for k in range(len(path) - 1):
            line, long = blocks.side(path[k : k + 2], 0)
            for a in steps(0.3, long - 0.3, v["post_pitch"]):
                wide = a - v["post"] / 2, a + v["post"] / 2
                z = p["block"]["roof"] - 0.05, z1
                posts += block(line, wide, (deep + 0.02, deep + 0.03 + v["post"]), z)
    return [("screen", out), ("alu", posts)]


def _units(p):
    out = {}
    for b in p["units"]:
        out.setdefault(b["key"], []).extend(blocks.box(b["s"], b["u"], b["z"]))
    for d in p["ducts"]:
        half = d["high"] / 2
        section = [(-half, d["u"][0]), (half, d["u"][0]), (half, d["u"][1]), (-half, d["u"][1])]
        out.setdefault("duct", []).extend(_duct(d["path"], section))
    return [*out.items()]


def _duct(path, section):
    """A square duct along s that bends down at its end: rings across it at every point."""
    rows, last = [], len(path) - 1
    for k, (s, z) in enumerate(path):
        if 0 < k < last:  # a mitre between a level piece and one that goes down
            rows.append([(s + h, u, z + h) for h, u in section])
        elif k and path[k - 1][0] == s:
            rows.append([(s + h, u, z) for h, u in section])
        else:
            rows.append([(s, u, z + h) for h, u in section])
    skin = [
        [a[i - 1], a[i], b[i], b[i - 1]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(4)
    ]
    return [ring[::-1] for ring in [*skin, rows[0][::-1], rows[-1]]]


def parts(p):
    return [
        ("_walls", _walls(p), []),
        ("_screen", _screen(p), []),
        ("_roof_units_UNVERIFIED", _units(p), []),
    ]
