"""The ground floor of Blanton Hall: walls set back behind the columns, with an open passage to the
south-east, a porch, and an arcade round the west corner. Pure; faces are rings of (s, u, z) that
look out. The solid parts run up into the body of the upper floors, whose underside is the soffit.
"""

import math

from facade import blocks, relief
from facade.carved import shell
from facade.masonry import block, prism

WIDE = 0.325  # the columns in the front
GAP = 0.003  # between an inferred door and the opening it stands in


def places(line, item):
    """An item's two ends and its posts as values of `a` on its wall: given along s, along the
    outer face of that side (`a`), or on the wall itself (`own`)."""
    way = next(k for k in ("s", "a", "own") if k in item)
    values = [*item[way], *item.get("posts", ())]
    if way == "s":
        values = [line.reach((v, line.start[1]))[0] for v in values]
    elif way == "a":
        values = [line.reach(line.outer.at(v))[0] for v in values]
    return sorted(values[:2]), sorted(values[2:])


def glazed(line, item, n):
    """Panes in a grid of flat bars, all sunk into the wall. `doors` counts the panes from the left
    that are leaves in the lowest row: they have broad stiles and a kick rail, a step deeper."""
    p, half, near = relief.Patch, n["bar"] / 2, item.get("back", n["back"])
    (a0, a1), posts = places(line, item)
    z0, z1 = item["z"]
    back = near + item.get("deep", n["deep"])
    out = [p(a0, a1, z0, z1, near, "black")]
    xs, zs = [a0 + half, *posts, a1 - half], [z0 + half, *item.get("rails", ()), z1 - half]
    for i, (x, y) in enumerate(zip(xs, xs[1:], strict=False)):
        for j, (h, k) in enumerate(zip(zs, zs[1:], strict=False)):
            edge = [x + half, y - half, h + half, k - half]
            if j == 0 and i in item.get("doors", ()):
                e = n["stile"]
                out.append(p(*edge, back - 0.02, "black"))
                edge = [edge[0] + e, edge[1] - e, edge[2] + n["kick"], edge[3] - e]
                out.append(p(*edge, back + 0.01, "glass"))
            else:
                out.append(p(*edge, back, item.get("pane", "glass")))
    return out


def outer_line(plan, line):
    """The front along which a side's places are given, or None."""
    turn = tuple(round(v, 3) for v in line.w)
    k = {(1.0, 0.0): 0, (0.707, 0.707): 1, (-0.707, 0.707): 2}.get(turn)
    return None if k is None else blocks.side([tuple(p) for p in plan["outline"]], k)[0]


def openings(plan, line, k, items):
    """The patches of side `k` that the plan's glazed and flat items ask for."""
    flat = [i for i in items["flat"] if i["side"] == k]
    out = [relief.Patch(*places(line, i)[0], *i["z"], i["d"], i["what"]) for i in flat]
    for i in items["glazed"]:
        if i["side"] == k:
            out += glazed(line, i, plan["glazing"])
    return out


def leaves(plan):
    """The doors that no photograph shows clearly: closed leaves of their own in the dark openings
    that the walls leave for them."""
    n, out = plan["inferred"], {}
    for k in sorted({i["side"] for i in n["flat"] + n["glazed"]}):
        line, _ = blocks.side([tuple(p) for p in plan["walls"]["ring"]], k)
        line.outer = outer_line(plan, line)
        boxes = []
        for p in openings(plan, line, k, n):
            a, z = ((v[0] + GAP, v[1] - GAP) for v in (p.a, p.z))
            boxes += [(a, (-1, p.d), z, None), (a, (p.d, n["back"] - GAP), z, p.what)]
        for what, faces in shell(boxes).items():
            out.setdefault(what, []).extend([(*line.at(a, d), z) for a, d, z in f] for f in faces)
    return list(out.items())


def walls(plan, name):
    """A closed block over its outline with the openings of its sides."""
    n, skins = plan[name], {}
    foot = n.get("foot", plan["foot"])
    ring = [tuple(p) for p in n["ring"]]
    left = plan["inferred"]
    dark = [i for i in left["flat"] if i["what"] == "black"] + left["glazed"]
    dark = dark if name == "walls" else []
    for k in sorted({i["side"] for i in n["flat"] + n["glazed"] + dark}):
        line, long = blocks.side(ring, k)
        line.outer = outer_line(plan, line)
        patches = openings(plan, line, k, n)
        for i in dark:
            if i["side"] == k:
                patches.append(relief.Patch(*places(line, i)[0], *i["z"], left["back"], "black"))
        skins[k] = relief.skin(line, (0.0, long), (foot, plan["top"]), patches)
    made = blocks.shell(ring, foot, plan["top"], skins)
    names = {"wall": "block", "dark": "soffit"}
    return list(relief.merged(*({names.get(k, k): f} for k, f in made.items())).items())


def column(line, a, n, tops=None):
    """The narrow column of the front, which goes on in the storeys above, and the square one behind
    it; `a` is their middle and `tops` the heights where they end. Without a `width` there is only
    the narrow one, with a window at each side."""
    if n["width"] is None:
        z = n["foot"], n["face_top"]
        return block(line, (a - WIDE / 2, a + WIDE / 2), (0, n["d"][1]), z)
    half, wide, (d0, d1) = WIDE / 2, n["width"] / 2, n["d"]
    face, top = tops or (n["face_top"], n["top"])
    front = block(line, (a - half, a + half), (0, d0), (n["foot"], face))
    return front + block(line, (a - wide, a + wide), (d0, d1), (n["foot"] - 0.05, top))


def meet(a, b, c, d):
    """Where the line through a and b meets the one through c and d."""
    x, y, v, w = b[0] - a[0], b[1] - a[1], d[0] - c[0], d[1] - c[1]
    t = ((c[0] - a[0]) * w - (c[1] - a[1]) * v) / (x * w - y * v)
    return a[0] + t * x, a[1] + t * y


def corner(around, k, before, after, n):
    """The column at the corner where side `k` begins: `before` wide on the side before it and
    `after` on its own, also with a front part and one behind it."""
    (p, long), (q, _), out = blocks.side(around, k - 1), blocks.side(around, k), []
    d0, d1 = n["d"]
    for near, far, top in ((0, d0, n["face_top"]), (d0, d1, n["top"])):
        tip, inner = (blocks.drawn_in(around, [d] * len(around))[k] for d in (near, far))
        ring = [p.at(long - before, near), tip, q.at(after, near), q.at(after, far)]
        ring += [*([inner] if far < 0.3 else []), p.at(long - before, far)]
        if len(ring) == 5 and math.dist(tip, ring[3]) > math.dist(
            tip, meet(*ring[2:4], ring[0], ring[4])
        ):
            ring[3:] = [meet(*ring[2:4], ring[0], ring[4])]  # its two sides meet before `far`
        out += prism(ring, n["foot"] - near / 3, top)
    return out


def columns(plan):
    """{label: faces}: the columns that photographs show, and those of the west side."""
    n, around, faces, west = plan["columns"], [tuple(p) for p in plan["outline"]], [], []
    front, seen = blocks.side(around, 0)[0], n["south_east"]
    plain = dict(n, width=None)
    tops = dict.fromkeys(seen["porch"], (n["porch_face_top"], n["porch_top"]))
    for s in seen["s"][1:]:
        a = s - around[0][0]
        one = dict(n, width=WIDE) if s in n["halves"] else plain if s > n["plain"] else n
        faces += column(front, a, one, tops.get(s))
    east, north_east, north_west = (blocks.side(around, k)[0] for k in (1, 2, 3))
    for i in range(10):
        faces += column(east, 3.9295 + 3.872 * i, plain)
        west += column(blocks.side(around, 4)[0], 3.9295 + 3.872 * i, n)
    for i in range(4):
        faces += column(north_east, 2.4025 + 3.872 * i, plain)
        west += column(blocks.side(around, 5)[0], 2.4025 + 3.872 * i, n)
    for i in (*range(5, 11), *range(12, 23)):
        s = 0.1325 + 4.1 * i + (0.016 if i > 11 else -0.016)
        made = column(north_west, around[3][0] - s, n)
        (west if i in n["west_lines"] else faces).extend(made)
    for s in n["halves"]:
        faces += column(north_west, around[3][0] - s, dict(n, width=WIDE))
    faces += corner(around, 0, 0.272, 0.375, n) + corner(around, 1, 0.49, 0.22, n)
    faces += corner(around, 2, 0.49, 0.49, n) + corner(around, 3, 0.288, 0.42, n)
    faces += corner(around, 4, 0.38, 0.22, n)
    west += corner(around, 5, 0.438, 0.49, n)
    return faces, west


def ledge(plan):
    """The concrete ledge on which the last columns of the east front stand, over the lawn."""
    n, around = plan["ledge"], [tuple(p) for p in plan["outline"]]
    (east, long), (north_east, _) = blocks.side(around, 1), blocks.side(around, 2)
    d0, d1 = n["d"]
    tip = blocks.drawn_in(around, [d0] * len(around))[2]
    ring = [east.at(n["a"], d0), tip, north_east.at(0.45, d0), north_east.at(0.45, 0.45)]
    return prism([*ring, east.at(long - 0.45, d1), east.at(n["a"], d1)], *n["z"])


def dock(plan):
    """The loading dock before the north-west front, and the rail along its west edge as rods."""
    n, r = plan["dock"], plan["dock"]["rail"]
    top, rods, stands = n["z"][1], [], []
    for p, q in zip(r["ends"], r["ends"][1:], strict=False):
        many = max(1, round(math.dist(p, q) / r["post"]))
        stands += [[a + (b - a) * i / many for a, b in zip(p, q, strict=True)] for i in range(many)]
        rods += [("steel", r["r"], (*p, top + h), (*q, top + h)) for h in r["high"]]
    for x, y in [*stands, r["ends"][-1]]:
        rods.append(("steel", r["r"], (x, y, top - 0.05), (x, y, top + r["high"][-1])))
    return prism(n["ring"], *n["z"]), rods


def small(plan):
    """The blue light and the red alarm box beside the open joint with their white conduits, the
    small white box on the plain band, the floodlight to the east, and the round vents and globe
    lamps to the north-west."""
    n, front = plan["small"], blocks.side(plan["outline"], 0)[0]
    s0 = plan["outline"][0][0]
    c, w, alarm = n["conduit"], n["lamp"], n["alarm"]
    pipes, ends = [], []
    for one in n["conduits"]:
        skin, caps = blocks.turned(
            front.at(c["s"] - s0, c["d"]), [(c["r"], z) for z in one["z"]], 6
        )
        pipes += skin
        ends += caps

    def box(b):
        return block(front, [s - s0 for s in b["s"]], b["d"], b["z"])

    east = blocks.side(plan["outline"], 1)[0]
    flood = [f for b in n["floodlight"].values() for f in block(east, *b)]
    s, d = w["dome"]["at"]
    dome, caps = blocks.turned(front.at(s - s0, d), w["dome"]["profile"], 12)
    ball, side = n["globes"], blocks.side(plan["outline"], 3)[0]
    for s, z, d in ball["at"]:
        turns = [math.pi * i / 8 for i in range(9)]
        shape = [(max(ball["r"] * math.sin(t), 0.004), z - ball["r"] * math.cos(t)) for t in turns]
        skin, closed = blocks.turned(side.at(plan["outline"][3][0] - s, d), shape, 12)
        pipes += skin
        ends += closed
    back, holes = blocks.side(plan["outline"], 3)[0], []
    for s, z, r in n["vents"]:
        holes += disc(back, plan["outline"][3][0] - s, z, r, 0.104, 0.2)
    return [
        ("round white", pipes),
        ("white", ends + box(w["box"]) + box(n["sensor"]) + flood),
        ("round blue", dome),
        ("blue", caps),
        ("red", box(alarm)),
        ("black", holes),
    ]


def disc(line, a, z, r, d0, d1, sides=16):
    """A round body whose axis runs into the wall."""
    turn = [2 * math.pi * i / sides for i in range(sides)]
    front, back = (
        [(*line.at(a + r * math.cos(t), d), z + r * math.sin(t)) for t in turn] for d in (d0, d1)
    )
    rim = [[front[i - 1], back[i - 1], back[i], front[i]] for i in range(sides)]
    return [front, back[::-1], *rim]


def parts(plan):
    """[(label, [(material key, faces)], rods)]."""
    seen, west = columns(plan)
    n = plan["walks"]
    platform, rail = dock(plan)
    walk, arcade = (prism(n[k], n["foot"][k], n["top"]) for k in ("passage", "arcade"))
    return [
        ("_walls", walls(plan, "walls"), []),
        ("_doors_UNVERIFIED", leaves(plan), []),
        ("_west_walls_UNVERIFIED", walls(plan, "west"), []),
        ("_columns", [("concrete", seen)], []),
        ("_west_columns_UNVERIFIED", [("concrete", west)], []),
        ("_passage_walk", [("walk", walk)], []),
        ("_arcade_walk_UNVERIFIED", [("walk", arcade)], []),
        ("_dock", [("concrete", platform)], []),
        ("_dock_rail_UNVERIFIED", [], rail),
        ("_east_ledge", [("concrete", ledge(plan))], []),
        ("_steps", [("walk", prism(n["steps"], n["foot"]["steps"], n["step_z"]))], []),
        ("_fittings", small(plan), []),
    ]
