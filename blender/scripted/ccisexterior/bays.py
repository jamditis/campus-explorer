"""The five glazed bays of the Center for Computing and Information Science: stucco boxes that stand
out from the front, each with one tall window of dark red bars under a flat arch, a moulding round
it, a ledge round its foot and two brackets under it. Pure: a part is (label, [(material key,
faces), ...], rods); a face is a ring of (s, u, z) that looks out."""

import math

from facade import blocks, lowroof, patchwork
from facade.lines import Line
from facade.patchwork import Piece, around, box

from .windows import Arch, cells, opening


def places(plan):
    """[(the line of the bay's front with a = 0 in its middle, its numbers)]"""
    return [(Line(tuple(b["at"]), b["way"]), plan[b["kind"]]) for b in plan["bays"]]


def outline(line, b):
    """The bay in plan: its front, and back into the body."""
    h, d = b["half"], b["deep"]
    return [line.at(-h), line.at(h), line.at(h, d), line.at(-h, d)]


def grown(b, plan, e):
    """The outline of the window, `e` larger all round but at its foot."""
    top = Arch(b["arch"]["crown"] + e, b["arch"]["radius"] + e)
    x = b["glass"] + e
    return opening((-x, x), plan["foot"], top)


def front(plan, b):
    """The pieces of a bay's front, round its middle."""
    z0, z1 = plan["z"]
    h, r, bar = b["half"], plan["roll"], plan["bar"]
    window, edge = grown(b, plan, 0.0), grown(b, plan, r["wide"])
    out = [Piece(p, 0.0, "wall") for p in _over(box(-h, h, z0, z1), edge)]
    out.append(Piece(_band(edge, window), -r["out"], "wall"))
    top = Arch(b["arch"]["crown"], b["arch"]["radius"])
    cols = cells([(-b["glass"], 0), *b["posts"], (b["glass"], 0)], bar)
    rows = [(z, 0.0, "glass") for z in plan["rows"]] + [(z, 0.015, "frame") for z in plan["panels"]]
    level, x = plan["foot"], (-b["glass"], b["glass"])
    for (lo, hi), e, what in sorted(rows, key=lambda r: r[0][0]):
        fields = [opening((p + e, q - e), lo, hi or top, 0.0 if hi else bar) for p, q in cols]
        if hi:  # a level bar right across, then the row with its upright bars
            ends = [x[0], *(v for f in fields for v in (f[0][0], f[1][0])), x[1]]
            bars = [box(*x, level, lo)]
            bars += [box(p, q, lo, hi) for p, q in zip(ends[::2], ends[1::2], strict=True)]
        else:
            bars = around(opening(x, level, top), fields)
        out += [Piece(p, plan["face"], "frame") for p in bars]
        deep = plan["pane"] if what == "glass" else plan["panel"]
        out += [Piece(p, deep, what, "frame") for p in fields]
        level = hi
    return out


def _over(field, edge):
    """The field round the window: the foot is one piece, the rest runs over the arch."""
    (x0, z0), (x1, _), (_, z1), _ = field
    (a0, foot), (a1, _) = edge[:2]
    return [
        [(x0, z0), (x1, z0), (x1, foot), (a1, foot), (a0, foot), (x0, foot)],
        [(x0, foot), (a0, foot), *edge[:1:-1], (a1, foot), (x1, foot), (x1, z1), (x0, z1)],
    ]


def _band(edge, window):
    """The moulding between two outlines that stand on the same foot."""
    return [edge[0], window[0], *window[:1:-1], window[1], *edge[1:]]


def ledge(plan, line, b):
    """The moulded ledge round a bay's foot."""
    v = plan["ledge"]
    (z0, z1), o, h = v["z"], v["out"], b["half"]
    ring = [
        (-0.03, z0),
        (0.05, z0),
        (0.05, z0 + 0.03),
        (0.075, z0 + 0.065),
        (0.1, z0 + 0.08),
        (0.1, z0 + 0.11),
        (0.115, z0 + 0.14),
        (0.15, z0 + 0.175),
        (o, z0 + 0.19),
        (o, z1 - 0.02),
        (o - 0.02, z1),
        (-0.03, z1 + 0.02),
    ]
    path = [line.at(-h, b["proud"] + 0.02), line.at(-h), line.at(h), line.at(h, b["proud"] + 0.02)]
    return blocks.strip(path, ring)


def brackets(plan, line, b):
    """The two curved brackets on the wall under a bay, which reach nearly to its front."""
    v, shape = plan["brackets"], []
    for o, z in v["profile"]:
        shape.append((o * (b["proud"] - 0.03) if o > 0 else o, z))
    wall = Line(line.at(0, b["proud"]), math.degrees(math.atan2(line.w[1], line.w[0])))
    return [
        f
        for e in (-1, 1)
        for f in lowroof.bracket(wall, e * (b["half"] - v["in"]), v["wide"], shape)
    ]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    body, trim = {}, {"wall": [], "red": []}
    for line, b in places(plan):
        made = blocks.shell(outline(line, b), *plan["z"], {0: patchwork.skin(line, front(plan, b))})
        made["wall"] += made.pop("dark")
        for key, faces in made.items():
            body.setdefault(key, []).extend(faces)
        trim["wall"] += ledge(plan, line, b)
        trim["red"] += brackets(plan, line, b)
    return [("", list(body.items()), []), ("_ledges_and_brackets", list(trim.items()), [])]
