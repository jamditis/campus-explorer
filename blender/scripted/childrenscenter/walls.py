"""The stucco walls of the Children's Center under their roofs, with every window and door that a
photograph shows, the east gable, the low walls beside the porch, the downpipes and the shed. Pure;
points are (e, n, z) in the building's frame, e out of its east side and n toward its north end."""

from facade import blocks, lowroof
from facade.gables import sheet
from facade.lines import Line
from facade.patchwork import Piece, arc, around, box, skin
from facade.relief import merged

from .openings import face

SIDES = ("south", "east", "north", "west")


def along(side, e, n):
    """What turns a place on a side of a block, e or n, into the `a` of its line."""
    return {
        "south": lambda v: v - e[0],
        "east": lambda v: v - n[0],
        "north": lambda v: e[1] - v,
        "west": lambda v: n[1] - v,
    }[side]


def turned(openings, a):
    return [{**o, "a": tuple(sorted(a(v) for v in o["at"]))} for o in openings]


def block(b, g):
    """A block as one closed shell with the openings of its sides: {what: faces}."""
    (e0, e1), (n0, n1) = b["e"], b["n"]
    ring, z = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)], (g["foot"], b["top"])
    skins, bars = {}, []
    for k, name in enumerate(SIDES):
        line, long = blocks.side(ring, k)
        places = turned(b["openings"].get(name, ()), along(name, b["e"], b["n"]))
        band = b.get("band") and (b["band"], "tan" if name in b.get("banded", SIDES) else "wall")
        pieces, more = face(line, long, z, places, g, band)
        skins[k], bars = skin(line, pieces), bars + more
    made = blocks.shell(ring, *z, skins)
    made["wall"] = made.get("wall", []) + made.pop("dark", [])
    return merged(made, {"frame": bars})


def gable(g):
    """The top of the wing's east wall between its roof's slopes, with a round vent."""
    v, h, (z0, z1, top) = g["gable"], g["gable"]["half"], g["gable"]["z"]
    line, (n, z, r) = Line((v["e"][1], 0.0), 90), v["vent"]
    hole = arc((n, z), r, 0, 330, 11)
    ring = [(-h, z0), (h, z0), (h, z1), (0.0, top), (-h, z1)]
    pieces = [Piece(p, 0.0, "wall") for p in around(ring, [hole])] + [Piece(hole, 0.04, "dark")]
    return skin(line, pieces, v["e"][1] - v["e"][0])


def low_walls(w):
    """The low walls beside the porch, each with its return to the building."""
    (e0, e1, e2), (n0, n1), (z0, z1, z2), o = w["e"], w["n"], w["z"], w["over"]
    wall, cap = [], []
    for k in (1, -1):
        ring = [(e0, n0), (e1, n0), (e1, n1 - (e1 - e0)), (e2, n1 - (e1 - e0)), (e2, n1), (e0, n1)]
        over = [
            (e0 - o, n0), (e1 + o, n0), (e1 + o, n1 - (e1 - e0) - o), (e2, n1 - (e1 - e0) - o),
            (e2, n1 + o), (e0 - o, n1 + o),
        ]  # fmt: skip
        ring, over = ([(e, k * n) for e, n in r][::k] for r in (ring, over))
        wall += _shut(ring, z0, z1 + 0.05)
        cap += _shut(over, z1, z2)
    return {"wall": wall + cap}


def _shut(ring, z0, z1):
    return [f for v in blocks.shell(ring, z0, z1).values() for f in v]


def downpipes(d, foot):
    """Round white pipes on the walls, mirrored to the south half, with a bend at the gutter."""
    out, r = [], d["radius"]
    for e, n, way, z in d["places"]:
        o = -1 if way == "west" else 1
        for k in (1, -1):
            x = e + o * (r + 0.03)
            points = [(x, k * n, foot), (x, k * n, z - 0.35), (x + o * 0.45, k * n, z)]
            skin_, ends = lowroof.pipe(points, r, 6)
            out += [*skin_, *ends]
    return {"white": out}


def shed(s):
    """The small white shed with a gable roof beside the north wall of the wing."""
    (e0, e1), (n0, n1), (mid, top), o = s["e"], s["n"], s["ridge"], s["over"]
    fall = (top - s["eave"]) / (mid - e0)
    line, (d0, d1, z0, z1) = Line((e1, n1), 180), s["door"]
    high = top - s["thick"] + 0.02
    side = high - fall * (mid - e0), high - fall * (e1 - mid)
    ring = [
        (0, s["foot"]),
        (e1 - e0, s["foot"]),
        (e1 - e0, side[0]),
        (e1 - mid, high),
        (0, side[1]),
    ]
    leaf = box(e1 - d1, e1 - d0, z0, z1)
    pieces = [Piece(r, 0.0, "wall") for r in around(ring, [leaf])] + [Piece(leaf, 0.04, "dark")]
    slopes = [
        [(e0 - o, n1 + o, top - fall * (mid - e0 + o)), (e0 - o, n0, top - fall * (mid - e0 + o)),
         (mid, n0, top), (mid, n1 + o, top)],
        [(e1 + o, n0, top - fall * (e1 - mid + o)), (e1 + o, n1 + o, top - fall * (e1 - mid + o)),
         (mid, n1 + o, top), (mid, n0, top)],
    ]  # fmt: skip
    return merged(skin(line, pieces, n1 - n0), {"white": sheet(slopes, s["thick"])})


def south(g):
    """The south wall, a slab of its own in front of the block behind it."""
    w = g["south_wall"]
    line, (n0, n1) = Line((w["e"][0], w["n"][0]), 0), w["n"]
    places = turned(w["openings"], lambda v: v - w["e"][0])
    long = w["e"][1] - w["e"][0]
    pieces, bars = face(line, long, (g["foot"], w["top"]), places, g)
    return merged(skin(line, pieces, n1 - n0), {"frame": bars})


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = {f"_{b['name']}": block(b, plan) for b in plan["blocks"]}
    made["_gable"] = gable(plan)
    made["_low_walls"] = low_walls(plan["low_walls"])
    made["_downpipes"] = downpipes(plan["downpipes"], plan["foot"])
    made["_shed"] = shed(plan["shed"])
    made["_south_wall_UNVERIFIED"] = south(plan)
    return [(label, list(faces.items()), []) for label, faces in made.items()]
