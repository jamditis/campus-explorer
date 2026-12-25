"""The tile roofs of the Children's Center: a long bar between two hipped pavilions, the east wing,
the block behind the porch and the porch, with their dormers, gutters and the chimney. Every roof is
a body of its own that runs into its neighbours, so the valleys come by themselves. Pure; points are
(e, n, z) in the building's frame."""

from facade import blocks, lowroof, masonry
from facade.gables import pitched
from facade.lines import Line
from facade.patchwork import Piece, arched, around, box, skin
from facade.relief import merged
from russhall import slopes


def placed(axis, at):
    """What gives a point (a, b, z) of a roof whose ridge runs along an axis its place."""
    if axis == "e":
        return lambda a, b, z: (a, at + b, z)
    return lambda a, b, z: (at - b, a, z)


def tops(r, fall):
    """The slopes of a roof over its rectangle, each from its eave, and the hips as (foot, head)."""
    (a0, a1), (r0, r1), h, top = r["a"], r["ridge"], r["half"], r["top"]
    to, z = placed(r["axis"], r["at"]), top - fall * h
    west, east = to(r0, 0.0, top), to(r1, 0.0, top)
    sw, se, ne, nw = to(a0, -h, z), to(a1, -h, z), to(a1, h, z), to(a0, h, z)
    faces, hips = [[sw, se, east, west], [ne, nw, west, east]], []
    if r0 > a0:
        gap = r.get("gap")  # the porch's vault goes through the middle of this slope
        if gap:
            a, high = r0 - gap * (r0 - a0) / h, top - fall * gap
            faces += [
                [nw, to(a0, gap, z), to(a, gap, high)],
                [to(a0, -gap, z), sw, to(a, -gap, high)],
            ]
            faces[0], faces[1] = (
                [sw, se, east, west, to(a, -gap, high)],
                [ne, nw, to(a, gap, high), west, east],
            )
        else:
            faces.append([nw, sw, west])
        ends = (to(a, -gap, high), to(a, gap, high)) if gap else (west, west)
        hips += [(sw, ends[0]), (nw, ends[1])]
    if r1 < a1:
        faces.append([se, ne, east])
        hips += [(se, east), (ne, east)]
    return faces, hips


def mirrored(faces):
    """The same faces north and south exchanged."""
    return [[(e, -n, z) for e, n, z in ring[::-1]] for ring in faces]


def clay(caps):
    """Round tiles on hips, ridges and rakes, their low ends closed with mortar."""
    return dict(_added(slopes.clay(caps, "tile")))


def _added(pairs):
    out = {}
    for key, faces in pairs:
        out.setdefault(key, []).extend(faces)
    return out


def cover(r, g):
    """One roof: its tiles on their board, the white eaves under it, the tiles on hips and ridge."""
    fall, (deep, high, inset), c = g["slope"], g["fascia"], g["caps"]
    faces, hips = tops(r, fall)
    under, edges = slopes.slab(faces, g["thick"])
    to, z = placed(r["axis"], r["at"]), r["top"] - fall * r["half"]
    boards = []
    for a0, a1, b0, b1 in r["plates"]:
        (b0, b1), a0 = (
            (r["half"] * b for b in (b0, b1)),
            a0 + (inset if r["ridge"][0] > r["a"][0] else 0),
        )
        a1 -= inset if r["ridge"][1] < r["a"][1] else 0
        b0, b1 = (b - inset * (1 if b > 0 else -1) if abs(b) == r["half"] else b for b in (b0, b1))
        ring = [to(a, b, 0)[:2] for a, b in ((a0, b0), (a1, b0), (a1, b1), (a0, b1))]
        boards += masonry.prism(ring, z - deep, z - high)
    ridge = [(to(a, 0.0, r["top"])) for a in r["crest"]]
    size = (c["length"], c["radius"], c["high"])
    caps = [t for foot, head in hips for t in lowroof.ridge([foot, head], *size, parts=c["parts"])]
    if ridge and r["crest"][1] - r["crest"][0] > c["length"]:
        caps += lowroof.ridge(ridge, *size, rise=0.0, parts=c["parts"])
    return merged({"tile": faces, "shade": [*under, *edges], "white": boards}, clay(caps))


def rake(k, g):
    """The edge of a gable that stands before its wall: a white board and round tiles along it."""
    way = 270 if k["face"] == "west" else 90
    line, fall, thick = Line((k["at"], 0.0), way), g["slope"], g["thick"]
    back, half, top = abs(k["at"] - k["wall"]) + 0.02, k["half"], k["apex"]
    board = [(-back, -0.23), (-0.03, -0.23), (-0.03, 0.03 - thick), (-back, 0.03 - thick)]
    white = pitched(line, (0.0, top), fall, half - 0.02, board)
    caps, size = [], (k["length"], g["caps"]["radius"], g["caps"]["high"])
    for a in (-half, half):
        ends = [(*line.at(v, 0.03), top - fall * abs(v)) for v in (a, 0.0)]
        caps += lowroof.ridge(ends, *size, rise=0.0, parts=k["parts"])
    return merged({"white": white}, clay(caps))


def eaves(g):
    """The gutters along the eaves of both halves, and the row of tile ends over those that one sees
    from the walks and the drive."""
    white, ends, t = [], [], g["tiles"]
    for run in g["eaves"]:
        for k in (1, -1):
            points = [(e, k * n) for e, n in run["points"]][::k]
            profile = [(o, z + run["z"]) for o, z in g["gutter"]]
            white += blocks.strip(points, profile)
            for p, q in zip(points, points[1:], strict=False) if run.get("tiles") else ():
                line, long = blocks.side([p, q], 0)
                ends += slopes.tile_ends(line, 0, long, run["z"], g["slope"], t)
    return merged({"white": white}, _added(slopes.clay(ends)))


def dormer(d, g):
    """A broad dormer with a gable over three pale panels, on the slope toward +e or +n."""
    v, fall = g["dormers"], g["slope"]
    to, (a0, a1), h, top = placed(d["axis"], d["at"]), d["ridge"], d["half"], d["top"]
    thick = v["thick"]
    low, high = (
        (lambda b: to(a0, b, top - fall * abs(b))),
        (lambda b: to(a1, b, top - fall * abs(b))),
    )
    faces = [[low(-h), high(-h), high(0.0), low(0.0)], [high(h), low(h), low(0.0), high(0.0)]]
    under, edges = slopes.slab(faces, thick)
    wall, front = h - v["body"], a1 - v["over"]
    line = Line(to(front, 0.0, 0)[:2], 90 if d["axis"] == "e" else 180)
    foot, eave = d["sill"] - v["foot"], top - fall * wall - thick + 0.03
    ring = [(-wall, foot), (wall, foot), (wall, eave), (0.0, top - thick + 0.03), (-wall, eave)]
    wide, tall, gap, deep = v["panel"]
    panels = [
        box(b - wide / 2, b + wide / 2, d["sill"], d["sill"] + tall)
        for b in (-wide - gap, 0.0, wide + gap)
    ]
    pieces = [Piece(r, 0.0, "wall") for r in around(ring, panels)]
    pieces += [Piece(r, deep, "white") for r in panels]
    body = skin(line, pieces, front - a0 - 0.1, back="wall")
    return merged(body, {"tile": faces, "shade": [*under, *edges]})


def bay(g):
    """The narrow dormer at the north end with its arched window, and the bay under it down to the
    height that a photograph shows: (what is seen, the foot of the bay)."""
    v, fall, thick = g["bays"], g["slope"], g["dormers"]["thick"]
    (n0, n1), h, top, wall = v["ridge"], v["half"], v["top"], v["wall"]
    to = placed("n", v["at"])

    def at(a, b):
        return to(a, b, top - fall * abs(b))

    faces = [[at(n0, -h), at(n1, -h), at(n1, 0.0), at(n0, 0.0)]]
    faces.append([at(n1, h), at(n0, h), at(n0, 0.0), at(n1, 0.0)])
    under, edges = slopes.slab(faces, thick)
    front, (half, sill, crown) = n1 - v["over"], v["window"]
    line, (pier, z0, z1, out) = Line((v["at"], front), 180), v["pier"]
    eave = top - fall * wall - thick + 0.03
    ring = [(-wall, z1 - 0.05), (wall, z1 - 0.05), (wall, eave)]
    ring += [(0.0, top - thick + 0.03), (-wall, eave)]
    outer, inner = (
        arched(-half, half, sill, crown, 20),
        arched(-half + 0.07, half - 0.07, sill + 0.07, crown - 0.07, 20),
    )
    pieces = [Piece(r, 0.0, "wall") for r in around(ring, [outer])]
    pieces += [Piece(r, 0.06, "frame") for r in around(outer, [inner])] + [
        Piece(inner, 0.09, "glass")
    ]
    body = skin(line, pieces, front - n0 - 0.1, back="wall")
    lip, l0, l1 = v["ledge"]
    c = v["at"]
    stem = [(c - pier, 44.7), (c + pier, 44.7), (c + pier, out), (c - pier, out)]
    ledge = [
        (c - pier - lip, 44.7),
        (c + pier + lip, 44.7),
        (c + pier + lip, out + lip),
        (c - pier - lip, out + lip),
    ]
    seen = merged(
        body,
        {"tile": faces, "shade": [*under, *edges], "white": masonry.prism(ledge, l0, l1)},
        {"wall": masonry.prism(stem, z0, z1)},
    )
    return seen, {"wall": masonry.prism(stem, v["foot"], z0)}


def things(g):
    """The chimney on the wing's ridge and a white vent on the east slope."""
    c, (e, n) = g["chimney"], g["chimney"]["at"]

    def square(h):
        return [(e - h, n - h), (e + h, n - h), (e + h, n + h), (e - h, n + h)]

    half, z0, z1 = c["cap"]
    made = {
        "tile": masonry.prism(square(c["half"]), *c["z"]),
        "shade": masonry.prism(square(half), z0, z1),
    }
    pipes = []
    for x, y, r, z in g["vents"]:
        skin_, ends = blocks.turned((x, y), [(r, z - 1.9), (r, z)], 8)
        pipes += [*skin_, *ends]
    return merged(made, {"white": pipes})


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = {}
    for r in plan["roofs"]:
        faces = cover(r, plan)
        if r.get("mirror"):
            made["_south_" + r["name"]] = {k: mirrored(f) for k, f in faces.items()}
            made["_north_" + r["name"]] = faces
        else:
            made["_" + r["name"]] = faces
    made["_rakes"] = merged(*(rake(k, plan) for k in plan["rakes"]))
    made["_eaves"] = eaves(plan)
    broad = merged(*(dormer(d, plan) for d in plan["dormers"]["list"]))
    made["_dormers"] = merged(broad, {k: mirrored(f) for k, f in broad.items()})
    north, foot = bay(plan)
    made["_north_bay"] = north
    made["_south_bay_UNVERIFIED"] = {k: mirrored(f) for k, f in north.items()}
    made["_feet_of_bays_UNVERIFIED"] = merged(foot, {k: mirrored(f) for k, f in foot.items()})
    made["_things"] = things(plan)
    return [(label, list(faces.items()), []) for label, faces in made.items()]
