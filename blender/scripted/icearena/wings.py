"""The low flat-roofed parts on both sides of the entrance: walls of split-face block with dark
windows, the white band with its half-round moulding and red coping, the open walk of the west side
with two of the four columns, and the bay with the small red roof at the east end.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. What no photograph shows is a part of its own.
"""

import math

from facade import blocks, blockwork, lowroof, relief
from facade.lines import Line
from facade.mass import extruded
from facade.relief import Patch

LOW = 0.02  # m: how far a solid reaches into its neighbour


def glazing(w, a0):
    """The patches of a window in the block wall whose line starts at s = a0."""
    (s0, s1), z, f = w["s"], w["z"], w["frame"]
    out = [Patch(s0 - a0, s1 - a0, *z, w["back"], "plum")]
    stops = [s0 + f / 2, *w.get("posts", []), s1 - f / 2]
    thin = [f / 2, *[w.get("post", 0.0) / 2] * (len(stops) - 2), f / 2]
    if len(stops) > 2:  # thin dark posts between the panes
        out.append(Patch(s0 - a0 + f, s1 - a0 - f, z[0] + f, z[1] - f, w["back"] + 0.03, "black"))
    for i in range(len(stops) - 1):
        p, q = stops[i] + thin[i] - a0, stops[i + 1] - thin[i + 1] - a0
        out.append(Patch(p, q, z[0] + f, z[1] - f, w["back"] + 0.045, "glass"))
    return out


def doors(d, a0):
    """The patches of a pair of red doors with two lights in each leaf."""
    (s0, s1), z, f, back = (d["s"][0] - a0, d["s"][1] - a0), d["z"], d["frame"], d["back"]
    mid = (s0 + s1) / 2
    out = [Patch(s0, s1, *z, back, "maroon")]
    out.append(Patch(s0 + f, s1 - f, z[0], z[1] - f, back + 0.015, "maroon"))
    out.append(Patch(mid - 0.006, mid + 0.006, z[0] + LOW, z[1] - f, back + 0.035, "black"))
    for p, q in ((s0 + f, mid), (mid, s1 - f)):
        out += [
            Patch(p + d["stile"], q - d["stile"], *h, back + 0.05, "glass") for h in d["lights"]
        ]
    return out


def walls(plan, part):
    """The block walls of one wing as a closed body; its front has the full bond."""
    w = plan[part]
    ring, z = [tuple(p) for p in w["ring"]], (plan["foot"], w.get("top", plan["block_top"]))
    skins, stones = {}, []
    for k in w["bonded"]:
        line, long = blocks.side(ring, k)
        if k:
            patches = blockwork.joints((0.0, long), z, plan["bond"])
        else:  # the front: `a` runs with s
            s0 = ring[0][0]
            n = plan["bond"] | {"a": plan["bond"]["a"] - s0}
            cuts = [*w["windows"], *([w["doors"]] if "doors" in w else [])]
            holes = [(*(s - s0 for s in v["s"]), *v["z"]) for v in cuts]
            stones = blockwork.bond(line, (0.0, long), z, n, holes)
            patches = [blockwork.bed((0.0, long), z, n)]
            patches += [p for v in w["windows"] for p in glazing(v, s0)]
            if "doors" in w:
                patches += doors(w["doors"], s0)
        skins[k] = relief.skin(line, (0.0, long), z, patches, face="block")
    made = blocks.shell(ring, *z, skins)
    made["block"] += made.pop("wall") + stones
    made["membrane"] = made.pop("dark")  # hidden under the band
    return made


def band(plan, part):
    """The white band over the walls with the roof on it, its joints, the moulding, the coping."""
    b = plan[part]["band"]
    ring, z = [tuple(p) for p in b["ring"]], (b["z0"], plan["roof"])
    skins, j = {}, plan["joint"]
    for side in b["joints"]:
        k = side["side"]
        line, long = blocks.side(ring, k)
        top = plan["moulding"]["z"][0]
        cuts = [Patch(0.03, long - 0.03, top - 0.09, top - 0.078, j["deep"], "joint")]
        for s in side["s"]:
            a = abs(s - ring[k][0])
            cuts.append(Patch(a - j["wide"] / 2, a + j["wide"] / 2, z[0] + 0.03, top - 0.084,
                              j["deep"], "joint"))  # fmt: skip
        skins[k] = relief.skin(line, (0.0, long), z, cuts, face="white")
    made = blocks.shell(ring, *z, skins)
    made["white"] = made.get("white", []) + made.pop("wall")
    made["membrane"] = made.pop("dark")
    path = [tuple(p) for p in b["path"]]
    (z0, z1), out = plan["moulding"]["z"], plan["moulding"]["out"]
    mid, r = (z0 + z1) / 2, (z1 - z0) / 2
    turn = [math.radians(-90 + 180 * i / 8) for i in range(9)]
    round_ = [(out * math.cos(t), mid + r * math.sin(t)) for t in turn]
    made["round white"] = blocks.strip(path, [(-LOW, z0), *round_, (-LOW, z1)])
    path = [tuple(p) for p in b.get("coping_path", b["path"])]
    made["coping"] = blocks.strip(path, [tuple(p) for p in plan["coping"]])
    return made


def column(c):
    """A round column: a low plinth, the shaft and the thinner neck under the soffit."""
    p = [tuple(v) for v in c["profile"]]
    skin, ends = blocks.turned(tuple(c["at"]), p, 28)
    return {"round shaft": skin, "shaft": ends}


def bay(plan):
    """The room at the east end whose red roof falls to the front, and the flat box behind it."""
    b = plan["bay"]
    (s0, s1), u, (z0, fall) = b["s"], b["front"], b["roof"]
    back = plan["bay_back"]

    def top(x):
        return z0 + fall * x

    flat, t = b["flat"], b["thick"]
    section = [(u, plan["block_top"] - LOW), (back, plan["block_top"] - LOW)]
    section += [(back, flat["z"] - 0.05), (flat["u"], flat["z"] - 0.05), (u, top(u) - t)]
    sides, ends = extruded(section, (s0, s1))
    white = [*sides, *ends]
    white += blocks.box(flat["s"], (flat["u"], back), (plan["roof"] - LOW, flat["z"] - 0.04))
    o = b["over"]
    sheet = [(u - o, top(u - o) - t), (flat["u"], top(flat["u"]) - t)]
    sheet += [(flat["u"], top(flat["u"])), (u - o, top(u - o))]
    sides, ends = extruded(sheet, (s0 - o, s1 + o))
    tiles = [*sides, *ends]
    line = Line((0.0, u - o), 0)
    rows = lowroof.ends(line, s0 - o, s1 + o, 0.04, top(u - o - 0.04), fall, plan["tile"],
                        tongues=True)  # fmt: skip
    for skin, ends, low in rows:
        tiles += [*skin, *ends, low]
    cap = flat["s"][0] - o, s1 + o + 0.03
    red = blocks.box((s0 - o + 0.01, s1 + o - 0.01), (u - o + 0.03, u + LOW),
                     (top(u) - 0.42, top(u) - t - 0.06))  # fmt: skip
    red += blocks.box(cap, (flat["u"] - 0.06, back), (flat["z"] - 0.12, flat["z"]))
    return {"white": white, "tile": tiles, "coping": red}


def machines(plan):
    """The machines on a roof, as the boxes that the scan shows."""
    out = {"cabinet": [], "black": [], "slats": []}
    for m in plan["machines"]:
        s, u, (z0, z1) = m["s"], m["u"], m["z"]
        out["cabinet"] += blocks.box(s, u, (z0, z1))
        for a, b in m.get("fans", []):
            skin, ends = blocks.turned((a, b), [(0.36, z1 - LOW), (0.36, z1 + 0.05)], 12)
            out["black"] += [*skin, *ends]
        if m.get("grille"):
            g = (s[0] + 0.15, s[1] - 0.15), (u[0] - 0.02, u[0] + LOW), (z0 + 0.2, z1 - 0.15)
            out["slats"] += blocks.box(*g)
    return out


def parts(plan):
    front = [walls(plan, "west"), band(plan, "west"), band(plan, "east"), walls(plan, "east")]
    front += [column(c) for c in plan["columns"]]
    small = {"black": [], "grey": [], "cabinet": []}
    for f in plan["fittings"]:
        small[f["what"]] += blocks.box(f["s"], f["u"], f["z"])
    made = relief.merged(*front, small)
    end = relief.merged(walls(plan, "east_end"), band(plan, "east_end"), bay(plan))
    return [
        ("", list(made.items()), []),
        ("_east_end_UNVERIFIED", list(end.items()), []),
        ("_roof_machines_UNVERIFIED", list(machines(plan).items()), []),
    ]
