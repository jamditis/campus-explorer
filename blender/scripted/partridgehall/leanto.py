"""What the arcade and the two west porches are made of: a wall of flat arches on block piers, and a
tiled lean-to with a gutter, a ceiling and bars that hold the snow back.

Pure. All is laid out in (a, d, z) of a wall line, `a` to the right as seen from outside and `d`
into the wall; the line gives every point its place."""

from facade import blocks, lowroof
from facade.lines import Line
from facade.mass import Mass, extruded
from facade.patchwork import Piece, skin
from russhall import slopes

from . import lights

EDGE = [(-0.03, 0), (0.6, 0), (1, 0.33), (1, 0.83), (0.5, 1), (-0.03, 1)]


def placed(line, faces):
    return [[(*line.at(a, d), z) for a, d, z in ring] for ring in faces]


def level(r, d):
    """The height of the tiles over a point `d` behind the wall's face."""
    return r["level"] + r["fall"] * (d - r["eave"])


def wall(line, a, v, held=(False, False)):
    """A wall between two values of `a` with the arches of `v` in it, on piers with a block base
    and a moulding round it. At an end that is `held` another wall takes the moulding on."""
    n, (z0, z1, z2), t = v["arches"], v["z"], v["thick"]
    comb, stops = [(a[0], z1)], [a[0]]
    for m in n["at"]:
        ring = lights.arched(m, n["half"], z1, n["spring"], n["crown"])
        comb += [ring[0], *ring[:1:-1], ring[1]]
        stops += [m - n["half"], m + n["half"]]
    comb += [(a[1], z1), (a[1], z2), (a[0], z2)]
    stops.append(a[1])
    over = skin(Line((0.0, 0.0), 0), [Piece(comb, 0.0, "wall")], t)
    stone, joints, caps = [], [], []
    for a0, a1 in zip(stops[::2], stops[1::2], strict=True):
        made = pier((a0, a1), (0.0, t), (z0, z1), v["courses"])
        stone += made["stone"]
        joints += made["joint"]
        ends = held[0] and a0 == a[0], held[1] and a1 == a[1]
        caps += cap((a0, a1), (0.0, t), v["cap"], ends)
    out = [*over.items(), ("stone", stone), ("joint", joints), ("cap", caps)]
    return [(key, placed(line, faces)) for key, faces in out]


def pier(a, d, z, courses):
    """A pier of blocks with the joints between its courses on all four sides."""
    block, h, e = Mass(a, d, z), courses["joint"] / 2, 0.018
    for level_ in courses["levels"]:
        for side, (v0, v1) in (("east", a), ("west", a), ("north", d), ("south", d)):
            at = (v0 + e, v1 - e), (level_ - h, level_ + h)
            block.patch(side, *at, courses["deep"], "joint")
    return block.faces("stone", "stone")


def edge(v):
    """The section of the moulding round a pier."""
    (z0, z1), o = v["z"], v["out"]
    return [(k * o if k > 0 else k, z0 + f * (z1 - z0)) for k, f in EDGE]


def cap(a, d, v, ends=(False, False)):
    """The moulding round a pier."""
    o, (a0, a1), (d0, d1), profile = v["out"], a, d, edge(v)
    ring, clear = [(a0, d0), (a1, d0), (a1, d1), (a0, d1)], o + 0.02
    if ends[0]:
        return blocks.strip([(a0 + clear, d0), *ring[1:3], (a0 + clear, d1)], profile)
    if ends[1]:
        return blocks.strip([(a1 - clear, d1), ring[3], ring[0], (a1 - clear, d0)], profile)
    return blocks.loop(ring, profile)


def roof(line, a, over, r, free=(False, False)):
    """The lean-to over the wall between two values of `a`. Its front runs on to the values `over`,
    before a wall that stands `face` behind this one's. At an end that is `free` its board and its
    tiles run on alone, past a wall that is flush under them.

    (The roof, its bars as rods, the round tiles along its two ends.)"""
    eave = [(r["eave"], r["level"]), (r["eave"] + 0.04, r["soffit"])]
    inside, back = r["inside"], r["back"]
    middle = [*eave, (inside, r["soffit"]), (inside, r["ceiling"]), (back, r["ceiling"]),
              (back, level(r, back))]  # fmt: skip
    flush = 0.03  # the wall under a free end covers the roof's own end
    sides, ends = extruded(middle, (a[0] + flush * free[0], a[1] - flush * free[1]))
    keys = ["gutter", "soffit", "wall", "wall", "wall", "tile"]
    out = [*zip(keys, ([f] for f in sides), strict=True), ("wall", ends)]
    rakes, stop = [], {False: r["face"], True: back}
    runs = (over[0], a[0] + flush * free[0]), (a[1] - flush * free[1], over[1])
    for alone, ends_at, rake in zip(free, runs, over, strict=True):
        d = stop[alone]
        section = [*eave, (d, r["soffit"]), (d, level(r, d))]
        if alone:
            under = [
                (0.0, r["soffit"]),
                (0.0, level(r, 0.0) - r["verge"]),
                (d, level(r, d) - r["verge"]),
            ]
            section = [*eave, *under, (d, level(r, d))]
        sides, ends = extruded(section, ends_at)
        keys = ["gutter", *["soffit"] * (len(section) - 3), "wall", "tile"]
        out += zip(keys, ([f] for f in sides), strict=True)
        out.append(("gutter", ends))
        n = r["rake"]
        at = rake + (n["in"] if rake == over[0] else -n["in"])
        rakes.append([(at, v, level(r, v) - n["low"]) for v in (r["eave"] - 0.08, d - 0.05)])
    (e0, e1), edge = over, Line((0.0, r["eave"]), 0)
    tiles = slopes.tile_ends(edge, e0 + 0.18, e1 - 0.18, r["level"], r["fall"], r["tiles"])
    out += slopes.clay(tiles)
    gutter = blocks.strip([edge.at(e0 - 0.02), edge.at(e1 + 0.02)], r["gutter"])
    out.append(("gutter", gutter))
    out.append(("sheet", flashing(a, r)))
    feet, bars = snow_bars((e0, e1), r)
    out.append(("iron", feet))
    rods = [("iron", r["guard"]["bar"], *placed(line, [ends])[0]) for ends in bars]
    laid = [
        t
        for ends in rakes
        for t in lowroof.ridge(ends, n["length"], n["radius"], n["high"], rise=0.0)
    ]
    made, rakes = ([(k, placed(line, faces)) for k, faces in p] for p in (out, slopes.clay(laid)))
    return made, rods, rakes


def flashing(a, r):
    """The dark sheet that closes the joint between the tiles and the wall above them."""
    d = r["wall"]
    ring = [(d - 0.06, level(r, d - 0.06) - 0.02), (d + 0.03, level(r, d) - 0.02),
            (d + 0.03, level(r, d) + 0.05), (d - 0.02, level(r, d) + 0.05),
            (d - 0.03, level(r, d) + 0.035), (d - 0.06, level(r, d - 0.06) + 0.035)]  # fmt: skip
    sides, ends = extruded(ring, a)
    return [*sides, *ends]


def snow_bars(a, r):
    n, (a0, a1) = r["guard"], a
    bars = [
        [(v, d, level(r, d) + high) for v in (a0 + 0.15, a1 - 0.15)]
        for d, high in zip(n["at"], n["over"], strict=True)
    ]
    feet, count = [], round((a1 - a0) / n["clamps"])
    d0, d1 = n["at"][0] - 0.03, n["at"][1] + 0.02
    foot = [(d0, level(r, d0) - 0.03), (d1, level(r, d1) - 0.03), (d1, level(r, d1) + n["over"][1]),
            (d0, level(r, d0) + n["over"][0])]  # fmt: skip
    for k in range(count + 1):
        at = a0 + 0.36 + k * (a1 - a0 - 0.72) / count
        sides, ends = extruded(foot, (at - 0.012, at + 0.012))
        feet += [*sides, *ends]
    return feet, bars


def gutter_pipe(line, a, way, r, v):
    """The square pipe of the gutter on the roof `r`: from its outlet, `from` beside `a` in the
    direction `way`, slanting back to the wall that stands `wall` behind the line, and down it."""
    d, start, z = v["wall"] - v["out"], (a + way * v["from"], r["eave"]), r["soffit"]
    path = [(*start, z + 0.03), (*start, z - 0.07), (a, d, v["bend"]), (a, d, v["foot"])]
    out = lowroof.square_pipe(placed(line, [path])[0], v["wide"], line.w)
    for z in v["clips"]:
        out += box_on(line, a, z, (v["wide"] / 2 + 0.025, 0.015), v["out"] + 0.08, v["wall"])
    return out


def box_on(line, a, z, half, out, wall=0.0):
    """A small box on a wall `wall` behind the line, `half` its width and height each way."""
    spots = line.at(a - half[0], wall - out), line.at(a + half[0], wall + 0.02)
    s, u = (sorted(c) for c in zip(*spots, strict=True))
    return blocks.box(s, u, (z - half[1], z + half[1]))
