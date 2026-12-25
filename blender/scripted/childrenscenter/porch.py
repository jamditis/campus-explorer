"""The west porch of the Children's Center: a gable with a tan band that rises as an arch over the
middle, the vault behind it, four round columns on pedestals, the two walls beside the entrance and
the doors under their half round light. Pure; points are (e, n, z) in the building's frame."""

import math

from facade import blocks
from facade.lines import Line
from facade.masonry import prism
from facade.patchwork import Piece, arc, around, box, skin
from facade.relief import merged
from facade.serifs import word

from .openings import _bars, face


def segment(centre, r, level, parts):
    """The part of a circle over a level, from right to left, and where it meets the level."""
    turn = math.degrees(math.asin((level - centre) / r))
    return arc((0.0, centre), r, turn, 180 - turn, parts)


def front(g):
    """The gable wall over the columns with its band and the arch in it, open under the arch."""
    f, (low, high) = g["front"], g["front"]["z"]
    line, (inner, outer), h = Line((f["e"][0], 0.0), 270), f["arch"], f["half"]
    under, over = segment(f["centre"], inner, low, 24), segment(f["centre"], outer, high, 24)
    band = [(-h, low), under[-1], *under[-2::-1], (h, low), (h, high), *over, (-h, high)]
    wall = [(-h, high), *over[::-1], (h, high), (h, f["eave"]), (0.0, f["top"]), (-h, f["eave"])]
    pieces = [Piece(band, 0.0, "tan"), Piece(wall, 0.012, "wall")]
    return skin(line, pieces, f["e"][1] - f["e"][0], back="tan")


def ceiling(g):
    """The porch's ceiling with the barrel vault over its middle, whose sides show as the band over
    the outer columns, and the vault's end over the doors."""
    f, c, r = g["front"], g["ceiling"], g["recess"]
    under, h, (low, high) = segment(f["centre"], f["arch"][0], c["z"][0], 24), f["half"], c["z"]
    mid, top = c["half"], c["crown"]
    ring = [(-h, low), *under[::-1], (h, low), (h, high), (mid, high), (mid, top), (-mid, top)]
    ring += [(-mid, high), (-h, high)]
    made = skin(
        Line((c["e"][0], 0.0), 270), [Piece(ring, 0.0, "tan")], c["e"][1] - c["e"][0], "tan"
    )
    half, side, z = r["half"], r["side"], f["centre"]
    ring = [(-side, z), *arc((0.0, z), half, 180, 0, 24), (side, z), (side, r["crown"])]
    ring += [(-side, r["crown"])]
    line = Line((r["e"][0], 0.0), 270)
    return merged(made, skin(line, [Piece(ring, 0.0, "tan")], r["e"][1] - r["e"][0], "tan"))


def walls(g):
    """The walls on both sides of the entrance, as deep as the recess, with a window each."""
    w, bars, made = g["walls"], [], []
    (n0, n1), (band, z1) = w["n"], w["band"]
    for north in (True, False):
        start = n1 if north else -n0
        line, long = Line((w["e"][0], start), 270), n1 - n0
        places = [
            {**o, "a": tuple(sorted(start - (v if north else -v) for v in o["at"]))}
            for o in w["openings"]
        ]
        pieces, more = face(line, long, (g["foot"], w["top"]), places, g, (z1, "tan"))
        # the tan strip under the ceiling ends where the ceiling does
        a = start - (band if north else -band)
        pieces = [q for p in pieces for q in _parted(p, a, north, z1)]
        made.append(skin(line, pieces, w["e"][1] - w["e"][0]))
        bars += more
    return merged(*made, {"frame": bars})


def _parted(piece, a, north, z):
    """A piece of the tan strip over `z` cut at `a`: white on the outer side of it."""
    lo, hi = min(p[0] for p in piece.ring), max(p[0] for p in piece.ring)
    if piece.what != "tan" or min(p[1] for p in piece.ring) < z - 1e-6 or not lo < a < hi:
        return [piece]
    top = max(p[1] for p in piece.ring)
    left, right = ("wall", "tan") if north else ("tan", "wall")
    return [Piece(box(lo, a, z, top), 0.0, left), Piece(box(a, hi, z, top), 0.0, right)]


def door(g):
    """Two leaves between side lights and a half round light with four spokes over them."""
    d, half, deep = g["door"], g["recess"]["half"], g["door"]["deep"]
    line, p, s = Line((d["e"], 0.0), 270), d["post"], d["spoke"]
    leaf, (s0, s1), head = d["leaf"], d["side"], d["head"]
    panes = []
    for a0, a1, low in (
        (-s1, -s0, d["side_rail"]), (-leaf + p, -p, d["rail"]), (p, leaf - p, d["rail"]),
        (s0, s1, d["side_rail"]),
    ):  # fmt: skip
        panes.append(((a0, a1), (low, head)))
    inner, outer, z = d["lunette"]
    fans, step = [], 45
    for k in range(4):
        # each pane between two spokes: straight along them, round at both ends
        gap_in, gap_out = (math.degrees(math.asin(s / 2 / r)) for r in (inner, outer))
        a, b = k * step, (k + 1) * step
        rise = [(x, max(y, z)) for x, y in arc((0.0, z), outer, a + gap_out, b - gap_out, 7)]
        fans.append([*rise, *arc((0.0, z), inner, b - gap_in, a + gap_in, 2)])
    low = box(-half, half, d["foot"], d["spring"])
    high = arc((0.0, d["spring"]), half, 0, 180, 24)
    pieces = []
    for whole, holes in ((low, [box(*a, *v) for a, v in panes]), (high, fans)):
        pieces += [Piece(r, 0.0, "frame") for r in around(whole, holes)]
        pieces += [Piece(r, deep, "glass") for r in holes]
    n = {**g, "frame_deep": 0.022, "pane": deep - 0.022}
    bars = [f for a, z in panes for f in _bars(line, a, z, (2, 4), n)]
    return merged(skin(line, pieces, d["thick"], "frame"), {"frame": bars})


def columns(g):
    """Four smooth round columns, each on a square pedestal with a white square on every side."""
    c, out = g["columns"], {"tan": [], "wall": [], "round wall": [], "white": []}
    e, p = c["e"], c["pedestal"]
    h, (z0, z1), (wide, low, proud) = p["half"], p["z"], p["square"]
    side = c["plinth"][0]
    for n in c["n"]:
        ring = [(e - h, n - h), (e + h, n - h), (e + h, n + h), (e - h, n + h)]
        out["tan"] += prism(ring, z0, z1)
        for k in range(4):
            line, long = blocks.side(ring, k)
            a, b = (long - wide) / 2, (long + wide) / 2
            at = [line.at(*q) for q in ((a, -proud), (b, -proud), (b, 0.05), (a, 0.05))]
            out["white"] += prism(at, low, low + wide)
        base = [
            (e - side, n - side),
            (e + side, n - side),
            (e + side, n + side),
            (e - side, n + side),
        ]
        out["wall"] += prism(base, *c["plinth"][1:])
        shaft, ends = blocks.turned((e, n), c["shaft"], c["sides"])
        out["round wall"] += shaft
        out["wall"] += ends
    return out


def name(g):
    """The building's name in raised dark letters in two lines on the gable."""
    line, out = Line((g["front"]["e"][0] + 0.012, 0.0), 270), []
    for row in g["letters"]["lines"]:
        n0, n1 = row["n"]
        out += word(line, row["text"], (-n0, -n1), row["z"], g["letters"]["off"])
    return {"dark": out}


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    r = plan["rod"]
    rods = [("white", r["radius"], (*r["at"], r["z"][0]), (*r["at"], r["z"][1]))]
    made = {
        "_front": front(plan), "_ceiling": ceiling(plan), "_walls": walls(plan),
        "_doors": door(plan), "_columns": columns(plan), "_name": name(plan),
    }  # fmt: skip
    return [
        (label, list(faces.items()), rods if label == "_front" else [])
        for label, faces in made.items()
    ]
