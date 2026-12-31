"""The east side of Morehead Hall: the low hall with five arched windows, the lean-tos beside it,
and the high windows between the belvederes.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math

from facade import blocks, lowroof, patchwork
from facade.lines import Line
from facade.patchwork import Piece, arc, arched, around, box
from facade.relief import merged

from . import forms, hall


def outline(s, u):
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def fan(c, h, foot, crown, v):
    """The half round light over an arched window: panes between two hoops and spokes that start
    from a boss. (its outline, its panes)"""
    outer = [(c - h, foot), (c + h, foot), *arc((c, crown - h), h, 0, 180, 24)]
    hub, step, e = (c, crown - h), 180 / v["spokes"], v["edge"]
    panes, hoops = [], [v["boss"], v["hoop"], h - e]
    for r0, r1 in zip(hoops, hoops[1:], strict=False):
        r0, r1 = r0 + v["bar"] / 2, r1 - v["bar"] / 2
        for k in range(v["spokes"]):
            gap = math.degrees(v["bar"] / 2 / r1), math.degrees(v["bar"] / 2 / r0)
            top = arc(hub, r1, k * step + gap[0], (k + 1) * step - gap[0], 2)
            low = arc(hub, r0, k * step + gap[1], (k + 1) * step - gap[1], 2)
            panes.append([*top, *low[::-1]])
    return outer, panes


def arch_window(c, v, sash):
    """An arched window: a pair of double-hung sashes, the half round light over them, and the
    raised band round the whole."""
    h, d, more = v["half"], v["deep"], v["band"]
    hole = arched(c - h, c + h, v["foot"], v["crown"], 24)
    outer, panes = fan(c, h, v["transom"], v["crown"], v["fan"])
    pieces = [Piece(p, d, "frame") for p in around(outer, panes)]
    pieces += [Piece(p, d + 0.03, "glass") for p in panes]
    pieces += [Piece(p.ring, p.d + d - 0.03, p.what)
               for p in forms.pair(c, h, (v["foot"], v["transom"]), v["meet"], sash)]  # fmt: skip
    band = arched(c - h - more, c + h + more, v["foot"] - 0.1, v["crown"] + more, 24)
    return band, [*(Piece(p, -v["proud"], "wall") for p in around(band, [hole])), *pieces]


def quoins(line, a, turn, v):
    """The raised stones at a corner, long and short in turn, on the wall from `a` on the way
    `turn` goes."""
    out, step = [], (v["z"][1] - v["z"][0]) / v["count"]
    for k in range(v["count"]):
        b = a + turn * v["wide"][k % 2]
        ring = box(min(a, b), max(a, b), v["z"][0] + k * step, v["z"][0] + (k + 1) * step)
        out += forms.plate(line, ring, v["proud"])
    return out


def door(line, a, z, v):
    """A steel door in a raised surround, with a hood and a lamp over it."""
    (a0, a1), (z0, z1), e = a, z, v["frame"]
    wide, mid = v["surround"], (a0 + a1) / 2
    top = z1 + v["over"]
    ring = [(a0 - wide, z0), (a0, z0), (a0, z1), (a1, z1), (a1, z0), (a1 + wide, z0)]
    trim = forms.plate(line, [*ring, (a1 + wide, top), (a0 - wide, top)], 0.02)
    for out, y0, y1 in v["hood"]:
        trim += forms.plate(line, box(a0 - wide - out, a1 + wide + out, top + y0, top + y1), out)
    a0, a1, z1 = a0 + 0.004, a1 - 0.004, z1 - 0.004
    leaf = forms.plate(line, box(a0 + e + 0.004, a1 - e - 0.004, z0 + 0.004, z1 - e - 0.004), 0.013)
    ring = [(a0, z0), (a0 + e, z0), (a0 + e, z1 - e), (a1 - e, z1 - e), (a1 - e, z0), (a1, z0)]
    leaf += forms.plate(line, [*ring, (a1, z1), (a0, z1)], 0.03)
    lamp = forms.plate(line, box(mid - 0.15, mid + 0.15, z1 + 0.08, z1 + 0.24), 0.16)
    pull = forms.plate(line, box(a0 + 0.12, a0 + 0.2, z0 + 0.95, z0 + 1.1), 0.07)
    light = forms.plate(line, box(mid - 0.12, mid + 0.12, z1 - 0.75, z1 - 0.4), 0.036)
    return {"wall": trim, "steel": leaf, "iron": [*lamp, *pull], "glass": light}


def _span(a, v):
    """From side to side of a door's surround: the base stops there."""
    return a[0] - v["surround"] + 0.01, a[1] + v["surround"] - 0.01


def low_hall(v, foot, sash):
    ring = outline(v["s"], v["u"])
    line, long, w = Line(ring[2], 180), v["s"][1] - v["s"][0], v["windows"]
    held = [arch_window(v["s"][1] - c, w, sash) for c in reversed(w["at"])]
    pieces = [p for _, more in held for p in more]
    cuts = [0, *((a + b) / 2 for a, b in zip(w["at"], w["at"][1:], strict=False))]
    cuts = [0, *(v["s"][1] - c for c in reversed(cuts[1:])), long]
    for (hole, _), a0, a1 in zip(held, cuts, cuts[1:], strict=False):
        pieces += [Piece(p, 0, "wall") for p in around(box(a0, a1, foot, v["top"]), [hole])]
    out = blocks.shell(ring, foot, v["top"], {2: patchwork.skin(line, pieces)},
                       [0, v["inset"], v["inset"], v["inset"]], v["roof"])  # fmt: skip
    out["flat"] = [out["dark"].pop()]
    out["wall"] += out.pop("dark")
    out["wall"] += blocks.loop(ring, [tuple(p) for p in v["cornice"]])
    out["deck"] = blocks.loop(ring, [tuple(p) for p in v["coping"]])
    (s0, s1), (u0, u1), q, d = v["s"], v["u"], v["quoins"], v["doors"]
    (n0, n1), (m0, m1) = (_span(d[k]["u"], d) for k in ("north", "south"))
    for path in ([(s1, m1), (s1, u1), (s0, u1), (s0, n1)], [(s0, n0), (s0, u0)],
                 [(s1, u0), (s1, m0)]):  # fmt: skip
        out["wall"] += blocks.strip(path, [tuple(p) for p in v["base"]])
    north, south = Line((s0, 0), 270), Line((s1, 0), 90)
    out["wall"] += quoins(line, 0, 1, q) + quoins(line, long, -1, q)
    out["wall"] += quoins(south, u1, -1, q) + quoins(north, -u1, 1, q)
    for wall, a, z in (
        (south, v["doors"]["south"]["u"], v["doors"]["south"]["z"]),
        (north, [-u for u in reversed(v["doors"]["north"]["u"])], v["doors"]["north"]["z"]),
    ):
        for what, faces in door(wall, a, z, v["doors"]).items():
            out.setdefault(what, []).extend(faces)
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
    return [body, *shed(v["s"], r["u"], r["z"], r["thick"], tile, gutter),
            crown((v["s"][0] + 0.03, v["s"][1] - 0.03), v["u"][1], r)]  # fmt: skip


def shed(s, u, z, thick, tile, gutter):
    """A roof that falls one way, with its tile ends and its gutter."""
    top = [(s[0], u[1], z[1]), (s[0], u[0], z[0]), (s[1], u[0], z[0]), (s[1], u[1], z[1])]
    sides, under = forms.slab([top], thick)
    n, slope = round((s[1] - s[0]) / tile["pitch"]), (z[0] - z[1]) / (u[1] - u[0])
    end = u[1] + tile["proud"], z[1] - tile["low"]
    points = [(s[0] + (s[1] - s[0]) * (i + 0.5) / n, *end) for i in range(n)]
    out = {"tile": [top], "trim": [*sides, *under], "round clay": [], "clay": []}
    for skin, more, low in lowroof.row(points, [(0, 1)] * n, slope, tile["reach"], tile["radius"],
                                       tile["low"]):  # fmt: skip
        out["round clay"] += skin
        out["clay"] += [*more, low]
    path = [(s[1], u[1]), (s[0], u[1])]
    return [out, {"gutter": blocks.strip(path, [(o, z[1] + h) for o, h in gutter])}]


def crown(s, u, r):
    """The stepped white cornice under the eave, on the wall at `u` between the two `s`."""
    (u0, u1), (z0, z1) = r["u"], r["z"]
    top = z1 - r["thick"] - 0.03 + (z0 - z1) / (u1 - u0) * (u1 - u)
    return {"trim": blocks.strip([(s[1], u), (s[0], u)], [(o, top + h) for o, h in r["crown"]])}


def verge(s, r, tile):
    """The clay tiles that lie down the slope along the open end of a roof, each over the next."""
    (u0, u1), (z0, z1), (long, radius) = r["u"], r["z"], tile["verge"]
    n = round((u1 - u0) / long)

    def at(k, up):
        t = k / n
        return s, u1 + (u0 - u1) * t, z1 + (z0 - z1) * t + up

    out = {"round clay": [], "clay": []}
    for k in range(n):
        skin, more, low = lowroof.barrel(at(k, 0.02), at(k + 0.96, 0.0), radius, radius * 0.86, 4)
        out["round clay"] += skin
        out["clay"] += [*more, low]
    return out


def casement(a, z, n, panes, sash):
    """A row of `n` double-hung lights in one frame: (its outline, its pieces)."""
    e, post, meet = 0.07, 0.16, (z[0] + z[1]) / 2
    wide = (a[1] - a[0] - 2 * e - (n - 1) * post) / n
    spots = [a[0] + e + k * (wide + post) for k in range(n)]
    held = [box(x, x + wide, z[0] + e, z[1] - e) for x in spots]
    out = [Piece(r, 0.03, "frame") for r in around(box(*a, *z), held)]
    for x in spots:
        out += forms.double_hung((x, x + wide), (z[0] + e, z[1] - e), meet, 0.1, sash, panes)
    return box(*a, *z), out


def lean(v, plan, sash):
    """A lean-to: walls whose top follows the roof, with their windows, and the roof."""
    w, foot, t = plan["lean"], plan["foot"], plan["lean"]["thick"] - 0.02
    far = v["s"][0] if v["open"] > 0 else v["s"][1]
    s0, s1 = sorted((v["wall"], far))
    (u0, u1), (z0, z1), f = w["u"], w["z"], w["face"]
    head = z0 + (z1 - z0) * (f - u0) / (u1 - u0) - t
    front = Line((s1, f), 180)
    n = v["window"]
    hole, made = casement([s1 - s for s in reversed(n["s"])], n["z"], 3, n["panes"], sash)
    made += [Piece(r, 0, "wall") for r in around(box(0, s1 - s0, foot, head), [hole])]
    walls = patchwork.skin(front, made)
    side = [(u0, foot), (f, foot), (f, head), (u0, z0 - t)]
    south, held = Line((s1, 0), 90), []
    if "end" in v:
        clay = v["end"]["lattice"]
        held = [casement(v["end"]["u"], v["end"]["z"], 2, v["end"]["panes"], sash),
                hall.lattice(clay["at"], clay["z"], plan["lattice"])]  # fmt: skip
    ends = [Piece(r, 0, "wall") for r in around(side, [ring for ring, _ in held])]
    bodies = [walls, patchwork.skin(south, ends + [p for _, more in held for p in more])]
    bodies.append({"wall": [
        [(s0, f, foot), (s0, u0, foot), (s0, u0, z0 - t), (s0, f, head)],
        [(s0, u0, foot), (s1, u0, foot), (s1, u0, z0 - t), (s0, u0, z0 - t)],
        [(s0, u0, foot), (s0, f, foot), (s1, f, foot), (s1, u0, foot)],
        [(s0, u0, z0 - t), (s1, u0, z0 - t), (s1, f, head), (s0, f, head)],
    ]})  # fmt: skip
    paths = [[(far, f), (v["wall"], f), (v["wall"], u0)]]
    if "door" in v:
        d0, d1 = _span(v["door"]["s"], plan["low"]["doors"])
        paths = [[(v["wall"], u0), (v["wall"], f), (d1, f)], [(d0, f), (far, f)]]
    for path in paths:
        bodies.append({"wall": blocks.strip(path, [tuple(p) for p in w["base"]])})
    if "door" in v:
        d = v["door"]
        bodies.append(door(front, [s1 - s for s in reversed(d["s"])], d["z"], plan["low"]["doors"]))
        bodies.append({"box": [f for b in v["boxes"] for f in blocks.box(*b)]})
    end = v["s"][1] if v["open"] > 0 else v["s"][0]
    bodies.append(verge(end - 0.05 * v["open"], w, plan["tile"]))
    a, b = (0.03, 0.1) if v["open"] > 0 else (-0.1, -0.03)
    bodies.append(crown((s0 + a, s1 + b), f, w))
    return [*bodies, *shed(v["s"], (u0, u1), (z0, z1), w["thick"], plan["tile"], plan["gutter"])]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    v = plan["low"]
    metal = [f for s, u, z in v["machines"] for f in blocks.box(s, u, (v["roof"] - 0.05, z))]
    leans = [body for one in plan["leans"] for body in lean(one, plan, plan["sash"])]
    high = high_wall(plan["high"], plan["tile"], plan["gutter"])
    return [
        ("_low_hall", list(low_hall(v, plan["foot"], plan["sash"]).items()), []),
        ("_high_wall", list(merged(*high).items()), []),
        ("_lean_tos", list(merged(*leans).items()), []),
        ("_machines", [("vented", metal)], []),
    ]
