"""The outer walls of the wings round their great arched windows: a base that stands out under a
plinth band, a string course that runs into the raised rings round the arches, aprons, and the
windows. Pure: `a` runs to the right along the wall as seen from outside, `d` into it.

All of a wall's face is one skin of pieces (facade/patchwork.py), so nothing on it lies in front of
something else and every step has its side.
"""

import json
import math
from pathlib import Path

from facade import corners, patchwork
from facade.patchwork import Piece, arc, arched, around, box

from . import sashes
from .sashes import ROUND

_FILE = Path(__file__).parent / "north.json"
WINGS = json.loads(_FILE.read_text(encoding="utf-8"))["buildings"][0]["wings"]


def layers(a, z, holes, d, what="wall"):
    """The rectangle between two values of `a` and of `z` as level strips round the rectangular
    `holes`, (a0, a1, z0, z1)."""
    cuts = sorted({*z, *(h for hole in holes for h in hole[2:] if z[0] < h < z[1])})
    out = []
    for low, high in zip(cuts, cuts[1:], strict=False):
        start = a[0]
        for a0, a1, z0, z1 in sorted(holes):
            if z0 < high and z1 > low:
                if a0 > start:
                    out.append(Piece(box(start, a0, low, high), d, what))
                start = max(start, a1)
        if a[1] > start:
            out.append(Piece(box(start, a[1], low, high), d, what))
    return out


def _over(c, r, z, top, more):
    """Both halves of the wall round a ring of the radius `r` that stands on the level `z`."""
    left = [(c - r - more, z), *arc((c, z), r, 180, 90, ROUND // 2), (c, top), (c - r - more, top)]
    right = [*arc((c, z), r, 90, 0, ROUND // 2), (c + r + more, z), (c + r + more, top), (c, top)]
    return [left, right]


def ring(c, g, z, out):
    """The raised ring round an arch, from the top of the string course up and over."""
    r = g["half"]
    outline = [*arc((c, z), r + g["ring"], 0, 180, ROUND), *arc((c, z), r, 180, 0, ROUND)]
    return Piece(outline, -out, "wall")


def _lights(c, g, foot, half, bar, z):
    """The three panes under a round arch, from left to right: its middle at (c, z)."""
    at, r = g["at"], half
    edges = [-r, -at - bar / 2, -at + bar / 2, at - bar / 2, at + bar / 2, r]
    out = []
    for x0, x1 in zip(edges[::2], edges[1::2], strict=True):
        a0, a1 = (math.degrees(math.acos(x / r)) for x in (x1, x0))
        out.append([(c + x0, foot), (c + x1, foot), *arc((c, z), r, a0, a1, 8)])
    return out


def great(c, g, z, blind=None):
    """The pieces of a great window whose arch has its middle at (c, z): three lights below with
    blinds down to `blind`, a metal panel between two ledges at the floor behind it, three lights
    in the arch."""
    h, e, front, foot = g["half"], g["casing"], g["front"], g["foot"]
    whole, inner = (arched(c - h + v, c + h - v, foot + v, z + h - v, ROUND) for v in (0, e))
    out = [Piece(r, front, "frame") for r in around(whole, [inner])]
    left, right, lights = c - h + e, c + h - e, g["lights"]
    panel, sash, pane = g["panel"], front + g["sash"], front + g["sash"] + g["pane"]
    half, at, bar = h - g["stile"], g["at"], g["mullion"] / 2
    holes = [(-half, -at - bar), (-at + bar, at - bar), (at + bar, half)]
    low = box(left, right, foot + e, panel["ledges"][0][0])
    panes = [box(c + a0, c + a1, *lights) for a0, a1 in holes]
    out += [Piece(r, sash, "frame") for r in around(low, panes)]
    top = lights[1] if blind is None else blind
    for a0, a1 in holes:
        out.append(Piece(box(c + a0, c + a1, lights[0], top), pane, "glass"))
        if blind is not None:
            out.append(Piece(box(c + a0, c + a1, blind, lights[1]), pane, "blind"))
    (z0, z1), (z2, z3) = panel["ledges"]
    for low, high, o in ((z0, z1, panel["out"][0]), (z2, z3, panel["out"][1])):
        out.append(Piece(box(left, right, low, high), front - o, "frame"))
    out.append(Piece(box(left, right, z1, z2), front + panel["back"], "panel"))
    fan = [(left, z3), (right, z3), *arc((c, z), h - e, 0, 180, ROUND)]
    lights = _lights(c, g, g["fan"]["foot"], h - g["fan"]["rim"], g["fan"]["bar"], z)
    out += [Piece(r, sash, "frame") for r in around(fan, lights)]
    return out + [Piece(r, pane, "glass") for r in lights]


def small(c, w, foot, meet, blind=0):
    """The pieces of a window in the base and of its apron, and the holes they need in the wall."""
    a0, a1, (tall, more), d = c - w["half"], c + w["half"], w["apron"], -WINGS["wall"]["out"]
    out = sashes.window(
        (a0, a1), (foot, w["head"]), meet, d + w["front"], WINGS["sash"], blind=blind
    )
    holes = [(a0, a1, foot, w["head"])]
    if tall:
        holes.append((a0 - more, a1 + more, foot - tall, foot))
        out.append(Piece(box(a0 - more, a1 + more, foot - tall, foot), d - w["out"], "wall"))
    return out, holes


def base(long, windows, foot, more=()):
    """The wall under the plinth band: `windows` are (middle, foot, meeting rail or None and, if one
    hangs, how far down the blind), `more` the holes for what others fill."""
    w, wall = WINGS["small"], WINGS["wall"]
    pieces, holes = [], []
    for c, z, meet, *blind in windows:
        apron = w["apron"] if z == w["foot"] else [0, 0]
        made, cut = small(c, {**w, "apron": apron}, z, meet, *blind)
        pieces, holes = pieces + made, holes + cut
    return pieces + layers((0, long), (foot, wall["join"]), [*holes, *more], -wall["out"])


def hall(long, windows, blinds, more=(), holes=()):
    """The wall over the plinth band round great windows with their middles at `windows`; `more`
    are the pieces of other windows, which fill the `holes`."""
    g, s, wall = WINGS["great"], WINGS["string"], WINGS["wall"]
    (z0, z1), out, h = s["z"], s["out"], g["half"]
    low, over, r = g["apron"], z1 + h + g["ring"] + 0.06, h + g["ring"]
    pieces, bays, slabs = list(more), [], []
    for c, blind in zip(windows, blinds, strict=True):
        pieces += [*great(c, g, z1, blind), ring(c, g, z1, out)]
        pieces += [Piece(p, 0.0, "wall") for p in _over(c, r, z1, over, 0.06)]
        slabs.append((c - h - low["more"], c + h + low["more"], *low["z"]))
        bays += [(c - h, c + h, low["z"][1], z1), (c - r - 0.06, c + r + 0.06, z1, over)]
    pieces += [Piece(box(*s), -out, "wall") for s in slabs]
    pieces += layers((0, long), (wall["join"], z0), [*bays, *slabs, *holes], 0.0)
    pieces += layers((0, long), (z0, z1), [*bays, *holes], -out)
    return pieces + layers((0, long), (z1, wall["top"]), [*bays, *holes], 0.0)


def plinth(line, a0, a1):
    """The band over the base, with the slope that sheds the rain back to the wall."""
    p, sunk = WINGS["plinth"], 0.03
    z0, z1 = p["z"]
    ring_ = [(-sunk, z0), (p["out"], z0), (p["out"], z1), (0.0, p["slope"]), (-sunk, p["slope"])]
    return corners.strip(line, a0, a1, ring_)


def skin(line, pieces):
    return patchwork.skin(line, pieces, WINGS["wall"]["thick"])
