"""The hall's windows as pieces of a wall's skin (facade/patchwork.py). Pure: `x` runs along the
wall the way the plan counts (s or u), `z` up, `d` into the wall.

Every window has one steel-grey green frame that lies `d` behind the wall's face. In it stand sashes
in two rows, a step further in, whose panes lie one behind the other, or a green panel. The sizes
all windows share stand in west.json (`sash`).
"""

import json
import math
from pathlib import Path

from coleexterior.wingwall import layers
from facade.patchwork import Piece, box

_FILE = Path(__file__).parent / "west.json"
SASH = json.loads(_FILE.read_text(encoding="utf-8"))["buildings"][0]["sash"]


def flip(pieces, long):
    """The pieces of a wall whose `a` runs against `x`: a = long - x."""
    return [
        Piece([(long - x, z) for x, z in reversed(p.ring)], p.d, p.what, p.side) for p in pieces
    ]


def wedge(line, a0, a1, front, back):
    """A closed slope between the sides of an opening, on its level floor: it rises from `front`
    to `back`, both (d, z), and runs a little into the wall on every side but the front."""
    (d0, z0), (d1, z1) = front, back
    fall = (z1 - z0) / (d1 - d0)
    d1, z1, more = d1 + 0.012, z1 + 0.012 * fall, 0.012
    rows = [
        [(*line.at(a, d), z) for d, z in ((d0, z0), (d1, z0 - more), (d1, z1))]
        for a in (a0 - more, a1 + more)
    ]
    sides = [[rows[0][j - 1], rows[0][j], rows[1][j], rows[1][j - 1]] for j in range(3)]
    return [*sides, rows[0][::-1], rows[1]]


def columns(a, edge, posts):
    """The clear widths between the bars of a frame: `edge` wide at both ends of `a`, and `posts`,
    each (left, right)."""
    stops = [a[0] + edge, *(v for p in posts for v in p), a[1] - edge]
    return list(zip(stops[::2], stops[1::2], strict=True))


def pane(a, z, d, grid):
    """A pane; with `grid` the bars between its two sheets of glass part it in four."""
    if not grid:
        return [Piece(box(*a, *z), d, "glass")]
    half = SASH["grid"] / 2
    (x, h), four = ((v[0] + v[1]) / 2 for v in (a, z)), []
    for x0, x1 in ((a[0], x - half), (x + half, a[1])):
        four += [(x0, x1, z0, z1) for z0, z1 in ((z[0], h - half), (h + half, z[1]))]
    return [*layers(a, z, four, d, "grid"), *(Piece(box(*w), d, "glass") for w in four)]


def sashes(a, z, meet, d, grid=False):
    """An upper sash and, further in, a lower one between two values of `a` and of `z`; `meet` is
    the rail between them. Without `meet` it is one fixed pane."""
    b, into = SASH["stile"], d + SASH["step"]
    if meet is None:
        inside = (a[0] + b, a[1] - b, z[0] + b, z[1] - b)
        ring = layers(a, z, [inside], into, "frame")
        return ring + pane(inside[:2], inside[2:], into + SASH["panes"][0], grid)
    low = (a[0] + b, a[1] - b, z[0] + b, meet[0])
    high = (a[0] + b, a[1] - b, meet[1], z[1] - b)
    out = layers(a, z, [low, high], into, "frame")
    for w, deep in ((high, SASH["panes"][0]), (low, SASH["panes"][1])):
        out += pane(w[:2], w[2:], into + deep, grid)
    return out


def rows(a, z, d, wide, stack, ribbed=()):
    """A window between two values of `a` and of `z`: `wide` are the clear widths of its lights and
    `stack` its rows, (kind, z0, z1, meeting rail, grid) with the kinds sash and panel. A post in
    `ribbed`, (left, right), is a green board between two ribs."""
    holes, inner = [], []
    for kind, z0, z1, meet, grid in stack:
        for c in wide:
            holes.append((*c, z0, z1))
            if kind == "panel":
                inner.append(Piece(box(*c, z0, z1), d + SASH["panel"], "panel"))
            else:
                inner += sashes(c, (z0, z1), meet, d, grid)
    for x0, x1 in ribbed:
        board = (x0 + SASH["rib"], x1 - SASH["rib"], stack[0][1], stack[-1][2])
        holes.append(board)
        inner.append(Piece(box(*board), d + SASH["board"], "panel"))
    return layers(a, z, holes, d, "frame") + inner


def curve(c, w, at, e=0.0):
    """Points of a flat arch from its left end to its right one, `e` inside the opening: a true arc
    round the middle that `crown` and `radius` give, with a point at each height in `at`."""
    middle, r, half = w["crown"] - w["radius"], w["radius"] - e, w["half"] - e
    most = math.asin(half / r)
    turn = {most * (2 * i / w["parts"] - 1) for i in range(w["parts"] + 1)}
    for z in at:
        t = math.acos((z - middle) / r)
        near = min(turn, key=lambda v: abs(v - t))
        turn = (turn - {near, -near}) | {t, -t}
    return [(c + r * math.sin(t), middle + r * math.cos(t)) for t in sorted(turn)]


def arched(c, w):
    """The window under a flat arch with its middle at `c`: four lights, the two in the middle with
    sashes, and over the transom a green panel that fills the arch."""
    a, d, (low, high), e = (c - w["half"], c + w["half"]), w["back"], w["transom"], SASH["edge"]
    half = w["post"] / 2 - SASH["stile"]
    wide = columns(a, e, [(c + p - half, c + p + half) for p in w["posts"]])
    z, b = (w["bottom"] + e, low + SASH["stile"]), SASH["stile"]
    lights = [(*x, *z) for x in wide]
    out = layers(a, (w["bottom"], high), lights, d, "frame")
    for i, x in enumerate(wide):
        out += sashes(x, z, w["meeting"] if i in (1, 2) else None, d)
    outer, inner = curve(c, w, [w["joint"]]), curve(c, w, [], b)
    ends = [(a[0] + b, high), *inner, (a[1] - b, high)]
    rim = [(a[1], high), *outer[::-1], (a[0], high), *ends]
    out.append(Piece(rim, d, "frame"))
    out.append(
        Piece([(a[1] - b, high), *inner[::-1], (a[0] + b, high)], d + SASH["panel"], "panel")
    )
    return out
