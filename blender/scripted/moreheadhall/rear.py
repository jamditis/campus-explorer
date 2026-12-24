"""The east side of Morehead Hall: the low hall with five arched windows, the lean-to roofs beside
it, and the high windows between the belvederes.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from facade import blocks, lowroof, masonry, patchwork
from facade.lines import Line
from facade.patchwork import Piece, arc, arched, around, box
from facade.relief import merged

from . import forms


def outline(s, u):
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def arch_window(c, v):
    """A round-headed window: panes in rows, and a head parted by the same upright bars."""
    h, e, b, d = v["half"], v["edge"], v["bar"], v["deep"]
    spring, r = v["crown"] - h, h - e
    hole = arched(c - h, c + h, v["foot"], v["crown"], 24)
    panes = forms.grid(c - r, c + r, v["foot"] + e, spring - b, v["cols"], v["rows"], b)
    head = arc((c, spring), r, 0, 90, 8), arc((c, spring), r, 90, 180, 8)
    right = [(c + b / 2, spring), *head[0][:-1], (c + b / 2, spring + r - 0.002)]
    left = [(c - b / 2, spring + r - 0.002), *head[1][1:], (c - b / 2, spring)]
    glass = [*panes, right, left]
    return hole, [*(Piece(p, d, "frame") for p in around(hole, glass)),
                  *(Piece(p, d + 0.03, "glass") for p in glass)]  # fmt: skip


def low_hall(v, foot):
    ring = outline(v["s"], v["u"])
    line, long, w = Line(ring[2], 180), v["s"][1] - v["s"][0], v["windows"]
    held = [arch_window(v["s"][1] - c, w) for c in reversed(w["at"])]
    pieces = [p for _, more in held for p in more]
    cuts = [0, *((a + b) / 2 for a, b in zip(w["at"], w["at"][1:], strict=False))]
    cuts = [0, *(v["s"][1] - c for c in reversed(cuts[1:])), long]
    for (hole, _), a0, a1 in zip(held, cuts, cuts[1:], strict=False):
        pieces += [Piece(p, 0, "wall") for p in around(box(a0, a1, foot, v["top"]), [hole])]
    out = blocks.shell(ring, foot, v["top"], {2: patchwork.skin(line, pieces)},
                       [0, v["inset"], v["inset"], v["inset"]], v["roof"])  # fmt: skip
    out["flat"] = [out["dark"].pop()]
    out["wall"] += out.pop("dark")
    out["wall"] += blocks.loop(ring, [tuple(p) for p in v["coping"]])
    out["wall"] += blocks.loop(ring, [tuple(p) for p in v["base"]])
    return out


def lights(a, z, n, v):
    """A row of upright lights under one head: (its outline, its pieces)."""
    e, p = v["edge"], v["post"]
    glass = forms.grid(a[0] + e, a[1] - e, z[0] + e, z[1] - e, n, 1, p)
    out = []
    for x0, x1 in ((g[0][0], g[1][0]) for g in glass):
        out += forms.grid(x0, x1, z[0] + e, z[1] - e, 1, 3, 0.03)
    hole = box(*a, *z)
    return hole, [*(Piece(r, v["deep"], "frame") for r in around(hole, out)),
                  *(Piece(r, v["deep"] + 0.03, "glass") for r in out)]  # fmt: skip


def high_wall(v, tile, gutter):
    """The wall between the towers and the flatter roof over it."""
    w, ring, long = v["windows"], outline(v["s"], v["u"]), v["s"][1] - v["s"][0]
    line, held = Line(ring[2], 180), []
    for (a0, a1), n in w["groups"]:
        held.append(lights((long / 2 + a0, long / 2 + a1), w["z"], n, w))
    pieces = [p for _, more in held for p in more]
    pieces += [Piece(r, 0, "wall") for r in around(box(0, long, *v["z"]), [h for h, _ in held])]
    body = blocks.shell(ring, *v["z"], {2: patchwork.skin(line, pieces)})
    body["wall"] += body.pop("dark")
    r = v["roof"]
    return [body, *shed(v["s"], r["u"], r["z"], r["thick"], tile, gutter)]


def shed(s, u, z, thick, tile, gutter):
    """A roof that falls one way, with its tile ends and its gutter."""
    top = [(s[0], u[1], z[1]), (s[0], u[0], z[0]), (s[1], u[0], z[0]), (s[1], u[1], z[1])]
    sides, under = forms.slab([top], thick)
    n, slope = round((s[1] - s[0]) / tile["pitch"]), (z[0] - z[1]) / (u[1] - u[0])
    end = u[1] + tile["proud"], z[1] - tile["low"]
    points = [(s[0] + (s[1] - s[0]) * (i + 0.5) / n, *end) for i in range(n)]
    out = {"tile": [top], "wood": [*sides, *under], "round clay": [], "clay": []}
    for skin, more, low in lowroof.row(points, [(0, 1)] * n, slope, tile["reach"], tile["radius"],
                                       tile["low"]):  # fmt: skip
        out["round clay"] += skin
        out["clay"] += [*more, low]
    path = [(s[1], u[1]), (s[0], u[1])]
    return [out, {"gutter": blocks.strip(path, [(o, z[1] + h) for o, h in gutter])}]


def lean(v, plan):
    """A lean-to: walls whose top follows the roof, and the roof. (the bodies, its door)"""
    w, foot, t = plan["lean"], plan["foot"], plan["lean"]["thick"] - 0.02
    far = v["s"][0] if v["open"] > 0 else v["s"][1]
    s0, s1 = sorted((v["wall"], far))
    (u0, u1), (z0, z1), f = w["u"], w["z"], w["face"]
    head = z0 + (z1 - z0) * (f - u0) / (u1 - u0) - t
    ends = [[(s, u0, foot), (s, f, foot), (s, f, head), (s, u0, z0 - t)] for s in (s0, s1)]
    walls = {"wall": forms.outward(lowroof.tube(ends))}
    door = {}
    if "door" in v:
        d = v["door"]
        line, (a0, a1) = Line((d["at"], f), 180), (-d["half"], d["half"])
        leaf = [(0.16, a0 - 0.1, a1 + 0.1, d["z"][0] - 0.9, d["z"][1] + 0.1, "frame"),
                (0.18, a0 + 0.1, a1 - 0.1, d["z"][0] + 0.9, d["z"][1] - 0.12, "glass")]  # fmt: skip
        for out, b0, b1, y0, y1, what in leaf:
            door[what] = masonry.block(line, (b0, b1), (-out + 0.1, 0.02), (y0, y1))
    return [
        walls,
        door,
        *shed(v["s"], (u0, u1), (z0, z1), w["thick"], plan["tile"], plan["gutter"]),
    ]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    v = plan["low"]
    metal = [f for s, u, z in v["machines"] for f in blocks.box(s, u, (v["roof"] - 0.05, z))]
    leans = [body for one in plan["leans"] for body in lean(one, plan)]
    high = high_wall(plan["high"], plan["tile"], plan["gutter"])
    return [
        ("_low_hall", list(low_hall(v, plan["foot"]).items()), []),
        ("_high_wall", list(merged(*high).items()), []),
        ("_lean_tos_UNVERIFIED", list(merged(*leans).items()), []),
        ("_machines", [("vented", metal)], []),
    ]
