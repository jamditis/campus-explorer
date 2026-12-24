"""Openings whose outline is curved, as pieces of a wall (facade/patchwork.py) with their trim,
frame and panes: round-headed arches, round windows, quatrefoils and blind niches. Pure.

A kind has its `shape` and `half`, half its width; an arch also its `foot` and its `spring`, heights
from the ground datum of the whole plan. `trim` lists [width, depth] of the hoops round it from the
outside in, a minus stands out. The frame lies `back` behind the wall, its outer `bar` runs along
the opening, `posts` are [place from the middle, width] and `rails` [height, width], the panes lie
`deep` behind the frame. An opening `blind` has no frame: its floor is made of what `blind` names.
"""

import math

from chapinhall import quatrefoil
from facade.patchwork import Piece, arc, arched, around, box
from recreationexterior.arches import clipped


def outline(k, at, more=0.0, parts=24):
    """The opening's outline about its middle `at` (a, z), `more` metres wider all round; the foot
    of an arch stays."""
    (a, z), r = at, k["half"] + more
    if k["shape"] == "round":
        return arc((a, z), r, 0, 360, 2 * parts)[:-1]
    if k["shape"] == "arch":
        return arched(a - r, a + r, k["foot"], k["spring"] + r, parts)
    q = {n: k[n] + more / 2 for n in ("lobe", "off")} | {"corner": k["corner"] + 0.85 * more}
    return quatrefoil.ring(at, q)


def opening(k, at):
    """(pieces, outline) of an opening of the kind `k` about `at`; an arch takes its heights from
    the kind, so only the first number of `at` counts."""
    parts = k.get("parts", 24)
    wide = sum(w for w, _ in k.get("trim", ()))
    whole, pieces = outline(k, at, wide, parts), []
    before, left = whole, wide
    for w, d in k.get("trim", ()):
        left -= w
        inner = outline(k, at, left, parts)
        pieces += [Piece(r, d, k.get("of", "wall")) for r in _hoop(k, before, inner)]
        before = inner
    if "blind" in k:
        return [*pieces, Piece(before, k["back"], k["blind"], "wall")], whole
    panes = _lites(k, at, parts) if k["shape"] != "foil" else _foil(k, at)
    pieces += [Piece(r, k["back"], "frame", "wall") for r in around(before, panes)]
    pieces += [Piece(r, k["back"] + k["deep"], k.get("pane", "glass"), "frame") for r in panes]
    return pieces, whole


def _hoop(k, outer, inner):
    """What lies between two outlines: an arch's is open at its foot."""
    if k["shape"] != "arch":
        return around(outer, [inner])
    return [[inner[1], outer[1], *outer[2:], outer[0], inner[0], *inner[:1:-1]]]


def _lites(k, at, parts):
    """The panes between the posts and rails, cut to the opening's curve."""
    (a, z), bar = at, k["bar"]
    inner = {**k, "foot": k.get("foot", 0.0) + bar}
    ring = [(x - a, y) for x, y in outline(inner, at, -bar, parts)]
    r = k["half"] - bar
    high = k["spring"] + r if k["shape"] == "arch" else z + r
    low = inner["foot"] if k["shape"] == "arch" else z - r
    columns = _stops(-r, r, k.get("posts", ()))
    rows = _stops(low, high, [(h if k["shape"] == "arch" else z + h, w) for h, w in k["rails"]])
    out = []
    for x0, x1 in columns:
        for z0, z1 in rows:
            cut = clipped(ring, [(180, -x0), (0, x1), (270, -z0), (90, z1)])
            if len(cut) > 2 and _wide(cut) > 0.03:
                out.append([(a + x, y) for x, y in cut])
    return out


def _stops(low, high, bars):
    ends = [low, *(v for m, w in sorted(bars) for v in (m - w / 2, m + w / 2)), high]
    return list(zip(ends[::2], ends[1::2], strict=True))


def _wide(ring):
    return min(max(v) - min(v) for v in zip(*ring, strict=True))


def _foil(k, at):
    """A quatrefoil's square pane and the round one in each lobe."""
    (a, z), bar = at, k["bar"]
    h, r, off = k["corner"] - bar / 2, k["lobe"] - bar, k["off"]
    half = math.degrees(math.acos((h + bar - off) / r))
    panes = [box(a - h, a + h, z - h, z + h)]
    for i, (x, y) in enumerate(quatrefoil.SIDES):
        panes.append(arc((a + off * x, z + off * y), r, 90 * i - half, 90 * i + half, 8))
    return panes
