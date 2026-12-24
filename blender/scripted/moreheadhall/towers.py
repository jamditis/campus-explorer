"""The two belvederes of Morehead Hall: square towers on the east side whose top is open through
two arches a side, over balusters, under a tiled roof.

Pure. A tower is drawn round its middle and set at both places; one wall is drawn as seen from
outside and turned four times. Faces are rings of (s, u, z) that look out.
"""

from facade import blocks, lowroof, patchwork
from facade.lines import Line
from facade.patchwork import Piece, arched, around, box
from facade.relief import merged

from . import forms


def square(at, half):
    """The outline: its sides are the west, the south, the east and the north one."""
    return [(at[0] + s * half, at[1] + u * half) for s, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def shaft(at, plan):
    """The tower up to the belvedere's floor; the hall hides all but its east face."""
    h, z, e = plan["half"], (plan["foot"], plan["floor"]), plan["east"]
    ring = square(at, h)
    line, w, (y, r) = Line(ring[2], 180), e["pair"], e["round"]
    pair = box(h - w["half"], h + w["half"], *w["z"])
    rose, pane = (forms.oval(h, y, q, q, 24) for q in (r, r - 0.07))
    cross = [box(h - 0.02, h + 0.02, y - r + 0.09, y + r - 0.09)]
    pieces = forms.pair(h, w["half"], w["z"], w["meet"], plan["sash"])
    pieces += [Piece(p, 0.12, "frame") for p in around(rose, [pane])]
    pieces += [Piece(p, 0.15, "glass") for p in around(pane, cross)] + [
        Piece(cross[0], 0.12, "frame")
    ]
    pieces += [Piece(p, 0, "wall") for p in around(box(0, 2 * h, *z), [pair, rose])]
    return blocks.shell(ring, *z, {2: patchwork.skin(line, pieces)})


def openwork(at, plan):
    """The four walls of the belvedere, each a closed body, with their arches and balusters."""
    h, t, a, r = plan["half"], plan["thick"], plan["arch"], plan["rail"]
    z = plan["floor"], plan["top"]
    ring, walls, round_, ends = square(at, h), [], [], []
    for k in range(4):
        line, e = Line(ring[k], 90 * k), t * (k % 2)
        holes = []
        for c in a["at"]:
            holes.append(arched(h + c - a["half"], h + c + a["half"], a["foot"], a["crown"], 20))
            holes.append(box(h + c - r["half"], h + c + r["half"], *r["z"]))
            for i in range(r["count"]):
                x = h + c + (2 * i / (r["count"] - 1) - 1) * (r["half"] - 0.1)
                skin, more = blocks.turned(line.at(x, t / 2), r["profile"], r["sides"])
                round_ += skin
                ends += more
        left = around(box(e, 2 * h - e, *z), holes)
        walls.append(patchwork.skin(line, [Piece(p, 0, "wall") for p in left], t))
    return merged(*walls), round_, ends


def roof(at, plan):
    """The pyramid with its tile ends, hip caps and knob, and the boards under it."""
    v, t = plan["roof"], plan["tile"]
    low, top = square(at, v["half"]), (*at, v["apex"])
    faces = [[(*low[k], v["eave"]), (*low[(k + 1) % 4], v["eave"]), top] for k in range(4)]
    sides, under = forms.slab(faces, v["thick"])
    slope, round_, rest = (v["apex"] - v["eave"]) / v["half"], [], []
    for k, way in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        p, q, n = low[k], low[(k + 1) % 4], round(2 * v["half"] / t["pitch"])
        places = [[p[c] + (q[c] - p[c]) * (i + 0.5) / n + t["proud"] * way[c] for c in (0, 1)]
                  for i in range(n)]  # fmt: skip
        points = [(*place, v["eave"] - t["low"]) for place in places]
        for skin, more, face in lowroof.row(points, [way] * n, slope, t["reach"], t["radius"],
                                            t["low"]):  # fmt: skip
            round_ += skin
            rest += [*more, face]
        c = plan["cap"]
        for skin, more, face in lowroof.ridge([(*p, v["eave"]), top], c["length"], c["radius"],
                                              c["high"], parts=c["parts"]):  # fmt: skip
            round_ += skin
            rest += [*more, face]
    skin, ends = blocks.turned(at, plan["knob"], 12)
    return faces, [*sides, *under], round_ + skin, rest + ends


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    walls, white, rest, tile, gutter, clay, plain = [], [], [], [], [], [], []
    for at in plan["at"]:
        at, h = tuple(at), plan["half"]
        body, balusters, ends = openwork(at, plan)
        walls += [shaft(at, plan), body]
        inner = square(at, h - plan["thick"] + 0.02)
        lid = blocks.shell(inner, plan["top"] - 0.15, plan["roof"]["eave"] - 0.08)
        rest += lid["wall"] + lid["dark"] + ends
        for ring in (plan["ledge"], plan["cornice"]):
            rest += blocks.loop(square(at, h), [tuple(p) for p in ring])
        white += balusters
        faces, dark, round_, more = roof(at, plan)
        tile, gutter = tile + faces, gutter + dark
        clay, plain = clay + round_, plain + more
    whole = merged(*walls)
    whole["wall"] += whole.pop("dark")
    return [
        ("_towers", list(whole.items()), []),
        ("_tower_trim", [("trim", rest), ("round trim", white)], []),
        (
            "_tower_roofs",
            [("tile", tile), ("gutter", gutter), ("round clay", clay), ("clay", plain)],
            [],
        ),
    ]
