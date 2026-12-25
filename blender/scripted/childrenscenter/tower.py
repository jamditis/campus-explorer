"""The tower over the entrance: a plain tan stage, a white one with a tall open arch in every side
between tan corner panels, three small spouts under each arch, and a low gable roof. Pure; points
are (e, n, z) in the building's frame."""

from facade import blocks, lowroof
from facade.gables import pitched
from facade.lines import Line
from facade.masonry import prism
from facade.patchwork import Piece, arched, around, box, skin
from facade.relief import merged
from russhall import slopes

from .roof import _added, clay


def side(line, long, g, top):
    """One wall, `thick` deep, with the open arch and the tan boards round it; `top` is its upper
    edge from right to left."""
    a, (z0, z1), (wide, proud) = g["arch"], g["arch"]["z"], g["arch"]["surround"]
    mid, foot, stage = long / 2, g["foot"], g["stage"]
    hole = arched(mid - a["half"], mid + a["half"], z0, z1, 20)
    edge = arched(mid - a["half"] - wide, mid + a["half"] + wide, z0 - wide, z1 + wide, 20)
    ring = [(0.0, stage), (long, stage), *top]
    pieces = [Piece(box(0.0, long, foot, stage), 0.0, "tan")]
    pieces += [Piece(r, 0.012, "wall") for r in around(ring, [edge])]
    pieces += [Piece(r, -proud, "tan", "tan") for r in around(edge, [hole])]
    return skin(line, pieces, g["thick"])


def spouts(line, long, g):
    """The three short pipes under an arch."""
    s, out = g["spouts"], []
    h, z = s["size"] / 2, s["z"]
    for v in s["at"]:
        a = long / 2 + v
        ring = [
            line.at(*q)
            for q in ((a - h, -s["out"]), (a + h, -s["out"]), (a + h, 0.1), (a - h, 0.1))
        ]
        out += prism(ring, z - h, z + h)
    return {"tan": out}


def corners(g):
    """The tan panels that wrap the four corners of the white stage."""
    (e0, e1), (n0, n1), c = g["e"], g["n"], g["corner"]
    out, w, p, t = [], c["wide"], c["proud"], 0.05
    for e, i in ((e0, 1), (e1, -1)):
        for n, j in ((n0, 1), (n1, -1)):
            ring = [
                (-p, -p), (w, -p), (w, t), (t, t), (t, w), (-p, w),
            ]  # fmt: skip
            ring = [(e + i * x, n + j * y) for x, y in ring][:: i * j]
            out += prism(ring, *c["z"])
    return {"tan": out}


def roof(g):
    """The gable roof whose ridge runs from west to east, with its white boards and gutters."""
    r, fall, c = g["roof"], g["slope"], g["caps"]
    (e0, e1), h, top, thick = r["e"], r["half"], r["top"], r["thick"]
    z = top - fall * h
    faces = [
        [(e0, -h, z), (e1, -h, z), (e1, 0.0, top), (e0, 0.0, top)],
        [(e1, h, z), (e0, h, z), (e0, 0.0, top), (e1, 0.0, top)],
    ]
    under, edges = slopes.slab(faces, thick)
    deep, t = r["board"]
    white, ends = [], []
    size = (c["length"], c["radius"], c["high"])
    caps = lowroof.ridge(
        [(e0 - 0.03, 0.0, top), (e1 + 0.03, 0.0, top)], *size, rise=0.0, parts=c["parts"]
    )
    for e, way in ((e0, 270), (e1, 90)):
        line = Line((e, 0.0), way)
        board = [(-0.1, -deep), (-t, -deep), (-t, 0.03 - thick), (-0.1, 0.03 - thick)]
        white += pitched(line, (0.0, top), fall, h - 0.02, board)
        for a in (-h, h):
            foot, head = ((*line.at(v, 0.03), top - fall * abs(v)) for v in (a, 0.0))
            caps += lowroof.ridge([foot, head], *size, rise=0.0, parts=c["parts"])
    for p, q, s in (((e0, -h), (e1, -h), 0.06), ((e1, h), (e0, h), -0.06)):
        white += blocks.strip(
            [(p[0] + s, p[1]), (q[0] - s, q[1])],
            [(-0.1, z - 0.22), (0.0, z - 0.22), (0.0, z - thick - 0.01), (-0.1, z - thick - 0.01)],
        )
        line, long = blocks.side([p, q], 0)
        ends += slopes.tile_ends(line, 0, long, z, fall, g["tiles"])
    return merged(
        {"tile": faces, "shade": [*under, *edges], "white": white},
        clay(caps),
        _added(slopes.clay(ends)),
    )


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    (e0, e1), (n0, n1), t = plan["e"], plan["n"], plan["thick"]
    eave, wide, long = plan["eave"], n1 - n0, e1 - e0
    peak = eave + plan["slope"] * wide / 2
    gable = [(wide, eave), (wide / 2, peak), (0.0, eave)]
    level = [(long - 2 * t, eave), (0.0, eave)]
    west, east = Line((e0, n1), 270), Line((e1, n0), 90)
    north, south = Line((e1 - t, n1), 180), Line((e0 + t, n0), 0)
    floor = [(e0 + 0.1, n0 + 0.1), (e1 - 0.1, n0 + 0.1), (e1 - 0.1, n1 - 0.1), (e0 + 0.1, n1 - 0.1)]
    made = {
        "": merged(
            side(west, wide, plan, gable), spouts(west, wide, plan),
            side(east, wide, plan, gable), spouts(east, wide, plan),
            side(north, long - 2 * t, plan, level), spouts(north, long - 2 * t, plan),
            corners(plan), roof(plan), {"tan": prism(floor, *plan["floor"])},
        ),
        "_south_side_UNVERIFIED": merged(
            side(south, long - 2 * t, plan, level), spouts(south, long - 2 * t, plan)
        ),
    }  # fmt: skip
    return [(label, list(faces.items()), []) for label, faces in made.items()]
