"""The recital hall's square tower in three storeys on a tan stone base, with the open belvedere,
its dome and lantern.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in belltower.json.
"""

import math

from facade import blocks, lowroof, masonry

from .school import Body, blades, flare, gather, square, stack


def _storey(box, z):
    return Body((box["south"], box["north"]), (box["east"], box["west"]), z)


def _stone(p):
    """The base of tan stone with its joints, the white door and the louvres."""
    b, stone, door = p["base"], p["stone"], p["door"]
    body = _storey(b, (b["foot"], b["top"]))
    first, (even, odd) = stone["levels"][0][0], stone["levels"]
    for side, stops in (("south", stone["south_u"]), ("west", stone["west_s"])):
        ends = (body.u0, body.u1) if side == "south" else (body.s0, body.s1)
        body.level(side, ends, first)
        way = sorted({*ends, *stops}, reverse=True)
        for k, places in enumerate(zip(way, way[1:], strict=False)):
            for z in odd if k in stone["lower_courses"][side] else even[1:]:
                body.level(side, places, z)
        for stop in stops:
            body.upright(side, stop, (b["foot"], first))
    body.door("south", door["u"], door["z"], hinge=door["u"][0])
    body.louvre("south", p["louvres"]["south"]["u"], p["louvres"]["south"]["z"])
    for places in p["louvres"]["west"]["s"]:
        body.louvre("west", places, p["louvres"]["west"]["z"])
    lamp, line = body.a("south", (sum(door["u"]) / 2 + 0.1,))[0], body.line("south")
    z = door["z"][1] + 0.3
    body.add("gutter", masonry.block(line, (lamp - 0.06, lamp + 0.06), (-0.09, 0.01), (z, z + 0.1)))
    for a in (lamp - 0.12, lamp + 0.12):
        body.add(
            "lens",
            masonry.block(line, (a - 0.055, a + 0.055), (-0.17, -0.05), (z + 0.02, z + 0.14)),
        )
    return body.shell(names={"wall": "base"})


def _middle(p):
    """The white storey: three slender windows a side with a small flat one over each."""
    m, tall, foot = p["middle"], p["tall"], p["base"]["top"] - 0.1
    top = p["cornices"][1]["z"][1] - 0.2
    body = _storey(m, (foot, top))
    for side, axes in (("south", p["south_axes"]), ("west", p["west_axes"])):
        for places in axes:
            body.window(side, places, tall["z"], tall["transom"], sill=0)
            body.window(side, places, p["small"])
        for place in _joints(p, side):
            body.upright(side, place, (foot, top))
    return body.shell()


def _joints(p, side):
    return p["joints"]["south_u"] if side == "south" else p["joints"]["west_s"]


def _upper(p):
    """The grey storey: an arched window in a raised band a side and small blocks near the top."""
    up, w, b = p["upper"], p["arched"], p["blocks"]
    foot, top = p["cornices"][1]["z"][0] + 0.05, p["cornices"][2]["z"][1] - 0.04
    body = _storey(up, (foot, top))
    for side, places in (("south", w["south_u"]), ("west", w["west_s"])):
        body.arch(side, places, w["z"], w["transom"], w["band"], w["band_out"])
        for place in _joints(p, side):
            body.upright(side, place, (foot, top))
    half, z = b["size"] / 2, (b["z"] - b["size"] / 2, b["z"] + b["size"] / 2)
    for side, places in (("south", b["south_u"]), ("west", b["west_s"])):
        for v in places:
            body.put(side, (v - half, v + half), z, -b["out"])
    return body.shell(roof=p["deck"], inset=p["parapet"], names={"wall": "wall_grey"})


def _north_blocks(p):
    """The same small blocks on the grey storey's north side, over the west block's roof."""
    b = p["blocks"]
    body, half = _storey(p["upper"], (0, 1)), b["size"] / 2
    line, z, out = body.line("north"), (b["z"] - half, b["z"] + half), []
    for u in b["south_u"]:
        out += masonry.block(line, body.a("north", (u - half, u + half)), (-b["out"], 0.02), z)
    return [("wall_grey", out)]


def _cornices(p):
    """The three flared cornices, the top one with the dark red cap of the parapet round the deck
    on which the belvedere stands."""
    out = []
    for storey, c in zip(("base", "middle"), p["cornices"], strict=False):
        body = _storey(p[storey], (0, 1))
        out += blocks.loop(body.ring, flare(c["out"], *c["z"], back=0.12))
    c, ring = p["cornices"][2], _storey(p["upper"], (0, 1)).ring
    z1, edge, back = c["z"][1], c["out"] + 0.012, p["parapet"] + 0.02
    out += blocks.loop(ring, flare(c["out"], *c["z"], 0.07, back=p["parapet"] / 2))
    foot, top = z1 - c["metal"], z1 + 0.02
    cap = blocks.loop(ring, [(-back, foot), (edge, foot), (edge, top), (-back, top)])
    return [("wall_grey", out), ("maroon", cap)]


def _belvedere(p, corners, sides):
    """Grooved corner piers with a square pier beside each at the `corners`, and the lintels and
    louvres of the `sides`."""
    b = p["belvedere"]["piers"]
    lintel, louvre = p["belvedere"]["lintel"], p["belvedere"]["louvre"]
    head = p["belvedere"]["slab"]["z"][0] + 0.02
    body = Body(b["s"], b["u"], (b["foot"], head))
    piers, bars, frames = [], [], []
    outlines = _piers(body, b)
    for ring in (outlines[k] for k in corners):
        piers += masonry.prism(ring(0.0), b["foot"], b["cap"] - 0.01)
        piers += masonry.prism(ring(b["groove"] + 0.014), b["cap"] - 0.05, b["cap"] + 0.05)
        piers += masonry.prism(ring(0.0), b["cap"] + 0.01, head)
    first = b["corner"] + b["gap"] + b["second"]
    for side in sides:
        line, long = body.line(side), body.long(side)
        d = lintel["back"], lintel["back"] + lintel["thick"]
        cut = b["corner"] - 0.1
        piers += masonry.block(line, (cut, long - cut), d, (lintel["z"], head))
        a, z = (first + louvre["gap"], long - first - louvre["gap"]), louvre["z"]
        d = louvre["back"], louvre["back"] + louvre["thick"]
        frames += [f for bar in masonry.frame(line, (*a, *z), d, 0.07) for f in bar]
        inside = a[0] + 0.07, a[1] - 0.07, z[0] + 0.07, z[1] - 0.07
        bars += blades(line, inside, (d[0] + 0.015, d[1] - 0.03), louvre["blade"])
        # a sheet behind the blades: from below one sees no light between them
        sheet = inside[0] - 0.004, inside[1] + 0.004
        frames += masonry.block(
            line, sheet, (d[1] - 0.028, d[1] - 0.013), (z[0] + 0.066, z[1] - 0.066)
        )
    return [("wall_new", piers), ("maroon", frames + bars)]


def _piers(body, b):
    """The outlines of the piers in plan, each as a function of how far its faces draw in: at each
    corner an angle of the corner pier, the web behind the gap and the pier beside it."""
    corner, gap, second, deep, web = (b[k] for k in ("corner", "gap", "second", "deep", "web"))
    groove, far = b["groove"], b["corner"] + b["gap"] + b["second"]
    n = len(body.ring)

    def outline(k):
        (x, y), (px, py), (qx, qy) = body.ring[k], body.ring[k - 1], body.ring[(k + 1) % n]
        n0, n1 = math.dist((x, y), (px, py)), math.dist((x, y), (qx, qy))
        e, f = ((px - x) / n0, (py - y) / n0), ((qx - x) / n1, (qy - y) / n1)

        def face(e0, start, long):
            """Along one face of a pier, drawn in by e0, with two upright grooves."""
            g, w = groove, groove / 2
            stops = [start + long / 3, start + 2 * long / 3]
            out = [(start + e0, e0)]
            for t in stops if e0 == 0 else ():
                out += [(t - w, 0.0), (t - w, g), (t + w, g), (t + w, 0.0)]
            return [*out, (start + long - e0, e0)]

        def ring(e0):
            # (along, in) measured from the corner; first the side toward the next corner
            one = [*face(e0, 0.0, corner), (corner - e0, web), (corner + gap + e0, web),
                   *face(e0, corner + gap, second), (far - e0, deep - e0)]  # fmt: skip
            two = [(i, a) for a, i in one[:0:-1]]
            loop = [*one, (deep - e0, deep - e0), *two]
            return [(x + a * f[0] + i * e[0], y + a * f[1] + i * e[1]) for a, i in loop]

        return ring

    return [outline(k) for k in range(n)]


def _slab(p):
    q = p["belvedere"]["slab"]
    (z0, z1), dome = q["z"], p["dome"]
    rows = [
        square(q["s"], q["u"], z0), square(q["s"], q["u"], z1),
        square(dome["s"], dome["u"], q["crown"], 0.05),
    ]  # fmt: skip
    sides, under, top = stack(rows)
    return [("wall_grey", [*sides, *top]), ("belvedere_soffit", under)]


def _dome(p):
    """The square dome: its body, a round tile up every row of each side, and the hips' caps."""
    d, tile = p["dome"], p["dome"]["tile"]
    profile = [tuple(v) for v in d["profile"]]
    rows = [square(d["s"], d["u"], z, -inset) for inset, z in profile]
    sides, under, top = stack([square(d["s"], d["u"], profile[0][1] - 0.05), *rows])
    body = Body(d["s"], d["u"], (0, 1))
    ribs, hips = [], []
    for side in ("east", "north", "west", "south"):
        line, long = body.line(side), body.long(side)
        n = round(long / tile["pitch"])
        for k in range(n):
            a = (k + 0.5) * long / n
            ribs += _rib(line, a, _until(profile, min(a, long - a) + 0.04), tile["radius"])
    for k in range(4):
        points = [r[k] for r in rows]
        for skin, more, low in lowroof.ridge(
            points, tile["cap"], tile["radius"] * 1.35, 0.07, parts=4
        ):
            hips += [*skin, *more, low]
    return [("tile", [*sides, *under, *top, *ribs]), ("round tile", hips)]


def _until(profile, inset):
    """The profile up to the hip, which lies `inset` in from the side's foot."""
    out = [profile[0]]
    for (x0, z0), (x1, z1) in zip(profile, profile[1:], strict=False):
        if x1 >= inset:
            return [*out, (inset, z0 + (z1 - z0) * (inset - x0) / (x1 - x0))]
        out.append((x1, z1))
    return out


def _rib(line, a, way, r):
    """A row of round tiles as one closed bar that follows the profile."""
    rings = []
    for k, (x, z) in enumerate(way):
        (x0, z0), (x1, z1) = way[max(k - 1, 0)], way[min(k + 1, len(way) - 1)]
        n = math.hypot(x1 - x0, z1 - z0)
        out, up = (z1 - z0) / n, (x1 - x0) / n  # square to the profile, outward
        ring = []
        for along_, high in ((r, -0.03), (0.6 * r, 0.75 * r), (-0.6 * r, 0.75 * r), (-r, -0.03)):
            ring.append((*line.at(a + along_, x - high * out), z + high * up))
        rings.append(ring)
    n = len(rings[0])
    faces = [
        [p[j], q[j], q[(j + 1) % n], p[(j + 1) % n]]
        for p, q in zip(rings, rings[1:], strict=False)
        for j in range(n)
    ]
    return [*faces, rings[0], rings[-1][::-1]]


def _lantern(p):
    """The grey lantern with an open arch a side, its slab, its small round cap and the rod."""
    q, d = p["lantern"], p["dome"]
    s, u = sum(d["s"]) / 2, sum(d["u"]) / 2
    h, w, arch, strip = q["half"], q["wall"], q["arch"], q["strip"]
    body = Body((s - h, s + h), (u - h, u + h), (q["foot"] - 0.1, q["head"] + 0.03))
    walls, rounds = [], []
    for side in ("east", "north", "west", "south"):
        hole = masonry.arch(
            h - arch["wide"] / 2, h + arch["wide"] / 2, arch["crown"], q["foot"] + 0.23
        )
        walls += masonry.wall(
            body.line(side), (0, 2 * h), body.z, w, [hole], 0.16, (w, -w), rounds=rounds
        )
    for x, y in body.ring:
        a, b = (1 if x < s else -1), (1 if y < u else -1)
        at = (
            (x - a * strip["out"], x + a * strip["wide"]),
            (y - b * strip["out"], y + b * strip["wide"]),
        )
        walls += blocks.box(sorted(at[0]), sorted(at[1]), body.z)
    slab, (z0, z1) = q["slab"], q["slab"]["z"]
    sides, under, top = stack([
        square(slab["s"], slab["u"], z0 - 0.07, -0.28), square(slab["s"], slab["u"], z0),
        square(slab["s"], slab["u"], z1), square(slab["s"], slab["u"], z1 + 0.03, -0.35),
    ])  # fmt: skip
    r, rise = q["cap_radius"], q["cap"] - z1
    turns = [math.radians(v) for v in (0, 0, 22, 45, 65, 82)]
    shape = [(r * math.cos(t), z1 + rise * math.sin(t)) for t in turns]
    shape[0] = (r, z1 - 0.02)
    round_, ends = blocks.turned((s, u), shape, q["cap_sides"])
    rod = [("iron", 0.012, (s, u, q["cap"] - 0.05), (s, u, q["rod"]))]
    return (
        gather(
            [("wall_grey", [*walls, *sides, *under, *top, *round_, *ends])],
            [("round wall_grey", rounds)],
        ),
        rod,
    )


def parts(p):
    lantern, rod = _lantern(p)
    b = p["belvedere"]["piers"]
    ring = Body(b["s"], b["u"], (0, 1)).ring
    # only the corner in the north-east shows in no photograph
    far = [k for k, (s, u) in enumerate(ring) if (s, u) == (b["s"][1], b["u"][0])]
    near = [k for k in range(4) if k not in far]
    return [
        ("_stone_base", _stone(p), []),
        ("_middle_storey", _middle(p), []),
        ("_upper_storey", _upper(p), []),
        ("_north_blocks_UNVERIFIED", _north_blocks(p), []),
        ("_cornices", _cornices(p), []),
        ("_belvedere", _belvedere(p, near, ("south", "west")), []),
        ("_belvedere_far_sides_UNVERIFIED", _belvedere(p, far, ("east", "north")), []),
        ("_slab", _slab(p), []),
        ("_dome", _dome(p), []),
        ("_lantern", lantern, rod),
    ]
