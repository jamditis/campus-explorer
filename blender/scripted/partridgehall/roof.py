"""The tiled hip roof round its white well, with eaves, brackets, gutters, pipes and snow bars.

The roof's outline steps out at each pavilion. Its eave and its crest are two rings with the same
corners, both level, so that each side between them is one plane. Pure; numbers in roof.json."""

import math

from facade import blocks, lowroof
from facade.lines import Line, grown
from facade.patchwork import around
from russhall import slopes

TURNS = {"east": 0, "north": 90, "west": 180, "south": 270, "hidden": 180}
SMALL = 0.3  # m: a side of the outline shorter than this is only a step in it


def parts(plan):
    brackets = {side: arms(plan, side) for side in plan["walls"]}
    seen = plan["bracket"]["seen"]
    return [
        ("_tiles", tiles(plan), []),
        ("_caps", caps(plan), lightning_rods(plan)),
        ("_valleys", [("sheet", valleys(plan))], []),
        ("_well", well(plan), []),
        ("_eaves", eaves(plan), []),
        ("_snow_bars", *guard(plan)),
        ("_brackets", [("gutter", [f for k in seen for f in brackets[k]])], []),
        ("_brackets_UNVERIFIED",
         [("gutter", [f for k in brackets if k not in seen for f in brackets[k]])], []),
        ("_downpipes", pipes(plan, ("south", "east", "west")), []),
        ("_downpipes_UNVERIFIED", pipes(plan, ("north", "hidden")), []),
    ]  # fmt: skip


def rings(plan):
    z = plan["levels"]
    return [[(*p, z[k]) for p in plan[k]] for k in ("eave", "crest")]


def closed(ring):
    return zip(ring, [*ring[1:], ring[0]], strict=True)


def tiles(plan):
    """The planes of tiles on a thin board, and the round ends of the lowest tiles."""
    low, high = rings(plan)
    tops = [[p, q, t, r] for (p, q), (r, t) in zip(closed(low), closed(high), strict=True)]
    under, edges = slopes.slab(tops, 0.06)
    ends = []
    for k, top in enumerate(tops):
        line, long = blocks.side(plan["eave"], k)
        if long < SMALL:
            continue
        ends += slopes.tile_ends(line, 0, long, low[0][2], fall(top), plan["tiles"],
                                 hips=hips(plan["eave"], k))  # fmt: skip
    return [("tile", tops), ("shade", [*under, *edges]), *slopes.clay(ends)]


def fall(top):
    """How steep a side is, from its eave and its crest."""
    p, q, t = top[:3]
    way = blocks.side([p[:2], q[:2]], 0)[0]
    return (t[2] - p[2]) / way.reach(t[:2])[1]


def turns(ring, k):
    """Whether the outline turns left at a corner, where the roof has a hip and not a valley."""
    (a, b), (c, d), (e, f) = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
    return (c - a) * (f - d) - (d - b) * (e - c) > 0


def hips(ring, k):
    return turns(ring, k), turns(ring, (k + 1) % len(ring))


def caps(plan):
    """Round tiles on the hips and along the crest, and a ball where a hip meets it."""
    c, (low, high) = plan["caps"], rings(plan)
    laid, balls = [], []
    for k, (p, q) in enumerate(zip(low, high, strict=True)):
        if not turns(plan["eave"], k):
            continue
        laid += lowroof.ridge([p, q], c["length"], c["radius"], c["high"])
        r = c["radius"]
        rows = [
            (0.9 * r, q[2] - 0.05),
            (r, q[2] + 0.06),
            (0.75 * r, q[2] + 0.15),
            (0.3 * r, q[2] + 0.2),
        ]
        skin, ends = blocks.turned(q, rows, 10)
        balls += [*skin, *ends]
    for p, q in closed(high):
        if math.dist(p, q) > SMALL:
            laid += lowroof.ridge([p, q], c["length"], c["radius"], c["high"], rise=0.0)
    return [*slopes.clay(laid, "tile"), ("tile", balls)]


def lightning_rods(plan):
    """Thin points on the crest."""
    n = plan["rods"]
    return [("steel", n["radius"], (*p, z - 0.05), (*p, z + n["tall"])) for *p, z in n["at"]]


def valleys(plan):
    """Dark sheet on both sides of each valley, where a pavilion's roof meets the long one."""
    n, (low, high), tops = plan["valley"], rings(plan), []
    count = len(low)
    for k, (p, q) in enumerate(zip(low, high, strict=True)):
        beside = k - 1, (k + 1) % count
        if turns(plan["eave"], k) or any(math.dist(p, low[far]) < SMALL for far in beside):
            continue
        for far in beside:
            a, up = blocks.side([p[:2], low[far][:2]], 0)[0].at(n["wide"]), n["over"]
            way = [b - c for b, c in zip(q, p, strict=True)]
            ring = [
                (x + f * way[0], y + f * way[1], p[2] + up + f * way[2])
                for (x, y), f in ((p[:2], 0.01), (a, 0.01), (a, 0.98), (p[:2], 0.98))
            ]
            tops.append(ring[::-1] if far == k - 1 else ring)
    under, edges = slopes.slab(tops, 0.03)
    return [*tops, *under, *edges]


def well(plan):
    """The white deck in the roof with its parapet up to the crest."""
    z, w = plan["levels"], plan["well"]
    (s0, s1), (u0, u1) = w["s"], w["u"]
    hole = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    crest = [(float(s), float(u)) for s, u in plan["crest"]]
    ring = grown(crest, -0.004)
    foot = z["deck"] - 0.3
    faces = [[(*p, z["top"]) for p in r] for r in around(ring, [hole])]
    faces.append([(*p, z["deck"]) for p in hole])
    faces += [[(*p, z["top"]), (*q, z["top"]), (*q, z["deck"]), (*p, z["deck"])]
              for p, q in closed(hole)]  # fmt: skip
    # the outer side leans with the slope of the tiles, under them
    outer = [(*p, foot) for p in ring]
    faces += [[a, b, (*b[:2], z["top"]), (*a[:2], z["top"])] for a, b in closed(outer)]
    faces.append(outer[::-1])
    return [("deck", _joined(faces))]


def _joined(faces):
    """The faces with every corner that lies on another's edge put into that edge."""
    points = {tuple(round(c, 5) for c in p) for ring in faces for p in ring}
    out = []
    for ring in faces:
        made = []
        for p, q in closed(ring):
            long = math.dist(p, q)
            on = [v for v in points
                  if abs(math.dist(p, v) + math.dist(v, q) - long) < 1e-7
                  and min(math.dist(p, v), math.dist(v, q)) > 1e-4]  # fmt: skip
            made += [p, *sorted(on, key=lambda v, p=p: math.dist(p, v))]
        out.append(made)
    return out


def eaves(plan):
    """The flat soffit under the whole overhang, whose edge is the lower board, and the gutter."""
    z, eave = plan["levels"], plan["eave"]
    ring = grown(eave, -plan["board"])
    box = blocks.shell(ring, z["soffit"], z["eave"] - 0.09)
    faces = [f for some in box.values() for f in some]
    return [("soffit", faces), ("gutter", blocks.loop(eave, plan["gutter"]))]


def guard(plan):
    """Two bars above the eave of every side, on small feet: they hold the snow back."""
    n, (low, high), out, rods = plan["guard"], rings(plan), [], []
    clear = {True: n["hip"], False: 0.1}  # how far the bars stop before a hip and a valley
    for k, ((p, q), (r, t)) in enumerate(zip(closed(low), closed(high), strict=True)):
        line, long = blocks.side(plan["eave"], k)
        if long < SMALL:
            continue
        slope = fall([p, q, t, r])
        run = line.reach(r[:2])[1]
        a0, a1 = (line.reach(v[:2])[0] for v in (r, t))
        c0, c1 = (clear[hip] for hip in hips(plan["eave"], k))

        def at(d, over, a0=a0, a1=a1, run=run, slope=slope, long=long):
            """The two ends of a level line on the slope, `d` in from the eave."""
            f = d / run
            return a0 * f, long + (a1 - long) * f, plan["levels"]["eave"] + slope * d + over

        for d, over in zip(n["up"], n["over"], strict=True):
            x0, x1, z = at(d, over)
            x0, x1 = x0 + c0, x1 - c1
            if x1 - x0 > 0.4:
                rods.append(("iron", n["bar"], (*line.at(x0, d), z), (*line.at(x1, d), z)))
        x0, x1, _ = at(n["up"][0], 0)
        x0, x1 = x0 + c0 + 0.1, x1 - c1 - 0.1
        count = max(1, round((x1 - x0) / n["clamps"]))
        for i in range(count + 1) if x1 - x0 > 0.2 else ():
            a = x0 + i * (x1 - x0) / count
            d0, d1 = n["up"][0] - 0.05, n["up"][1] + 0.03
            _, _, z0 = at(d0, 0)
            _, _, z1 = at(d1, 0)
            foot = [
                (-d0, z0 - 0.03),
                (-d0, z0 + n["over"][0]),
                (-d1, z1 + n["over"][1]),
                (-d1, z1 - 0.03),
            ]
            out += lowroof.bracket(line, a, 0.022, foot)
    return [("iron", out)], rods


def arms(plan, side):
    """The scrolled brackets under the eave, in pairs at the pavilions' corners."""
    b, face, out = plan["bracket"], plan["walls"][side], []
    at = {"south": [(face, u) for u in b["u"]], "north": [(face, u) for u in b["u"]],
          "east": [(s, face) for s in b["s"]], "west": [(s, face) for s in b["s"]]}  # fmt: skip
    for p in at[side]:
        out += lowroof.bracket(Line(p, TURNS[side]), 0.0, b["wide"], b["profile"])
    return out


def pipes(plan, sides):
    """The square downpipes: each leaves the gutter on its outer face, goes down past the eave's
    board and slants under the soffit to the wall. Those to the east and the west stand behind a
    pavilion's corner and turn out at the foot, on the roof of the arcade or of a porch."""
    n, out = plan["pipes"], []
    for side in sides:
        v = n["long"] if side in ("south", "north") else n[side]
        places = [(v[side], u) for u in v["u"]] if "south" in v else [(s, v["u"]) for s in v["s"]]
        for p in places:
            line, o, z, far = Line(p, TURNS[side]), n["out"], n["soffit"], v["reach"]
            path = [(-far, 154.4), (-far, z), (-o, z - n["drop"]), (-o, v["foot"])]
            if "toe" in v:
                path.append(tuple(v["toe"]))
            out += lowroof.square_pipe([(*line.at(0, d), h) for d, h in path], n["wide"], line.w)
            for h in n["clips"]:
                if h > v["foot"] + 0.2:
                    a, b = line.at(-n["strap"], -o - 0.08), line.at(n["strap"], -o + 0.12)
                    s, u = (sorted(c) for c in zip(a, b, strict=True))
                    out += blocks.box(s, u, (h - 0.015, h + 0.015))
    return [("gutter", out)]
