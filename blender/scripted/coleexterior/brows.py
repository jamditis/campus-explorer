"""The top storey's windows under a flat arc, the brow over each, and the label mouldings over the
square windows, as closed bodies on the wall. Pure."""

import math

from facade.lowroof import bend, tube
from facade.patchwork import Piece, arc, around, box

from . import sashes, trim

SUNK = 0.02


def segment(a0, a1, foot, crown, radius, parts=6):
    """An opening whose head is an arc of the given radius with its highest point at `crown`."""
    c, turn = (a0 + a1) / 2, math.degrees(math.asin((a1 - a0) / 2 / radius))
    return [
        (a0, foot),
        (a1, foot),
        *arc((c, crown - radius), radius, 90 - turn, 90 + turn, parts),
    ]


def window(a, z, meet, front, s, radius, blind=None):
    """The pieces of a double-hung window like those of sashes.py, under a flat arc."""
    (a0, a1), (z0, z1), (stop, upper, lower) = a, z, s["steps"]

    def ring(e, foot=z0):
        return segment(a0 + e, a1 - e, foot, z1 - e, radius - e)

    def frame(outer, holes, d):
        return [Piece(r, d, "frame") for r in around(outer, holes)]

    e, f, bar = s["casing"], s["casing"] + s["stop"], s["bar"]
    low, high = meet - s["rail"] / 2, meet + s["rail"] / 2
    out = frame(ring(0), [ring(e, z0 + e)], front)
    front += stop
    if s["stop"]:
        out += frame(ring(e, z0 + e), [ring(f, z0 + f)], front)
    front += upper
    pane = ring(f + bar, high)
    out += frame(ring(f, low), [pane], front)
    if blind and blind >= 1:
        out.append(Piece(pane, front + s["pane"], "blind"))
        pane = None
    elif blind:
        edge = z1 - f - bar - blind * (z1 - f - bar - high)
        out.append(Piece(ring(f + bar, edge), front + s["pane"], "blind"))
        pane = box(a0 + f + bar, a1 - f - bar, high, edge)
    if pane:
        out.append(Piece(pane, front + s["pane"], "glass"))
    front += lower
    glass = box(a0 + f + bar, a1 - f - bar, z0 + f + s["foot"], low - 0.02)
    out += frame(box(a0 + f, a1 - f, z0 + f, low), [glass], front)
    a, z = (glass[0][0], glass[1][0]), (glass[0][1], glass[2][1])
    return out + sashes.lower_pane(a, z, front + s["pane"], blind)


def _along(line, way, ring):
    """A moulding along a way (a, z) on the wall; `ring` holds (away from the way, out)."""
    left = []
    for (a, z), (b, h) in zip(way, way[1:], strict=False):
        n = math.hypot(b - a, h - z)
        left.append(((z - h) / n, (b - a) / n))
    rows = [
        [(*line.at(a + r * x, -o), z + r * y) for r, o in ring]
        for (a, z), (x, y), _ in bend(way, left)
    ]
    made = tube(rows)
    return made[:-2], made[-2:]


def brow(line, c, crown, b, d=0.0):
    """The curved ledge over a top window whose head ends at `crown`: (its round, its ends)."""
    r, half = b["radius"], b["half"]
    turn = math.degrees(math.asin(half / r))
    way = arc((c, crown + b["over"] - r), r, 90 + turn, 90 - turn, 7)
    o, t = b["out"] - d, b["tall"]
    return _along(line, way, [(-t, -d - SUNK), (-0.4 * t, o), (0, o), (0, -d - SUNK)])


def scallops(line, centres, crown, b):
    """The same ledge drawn over a whole group: the arcs over its windows meet between them, and
    `end` is how far the outer ones run past their windows' middles: (its round, its ends)."""
    r, top, way = b["radius"], crown + b["over"], []
    spots = [centres[0] - 2 * b["end"], *centres, centres[-1] + 2 * b["end"]]
    for before, c, after in zip(spots, centres, spots[2:], strict=False):
        first, last = (math.degrees(math.acos((e - c) / 2 / r)) for e in (before, after))
        curve = arc((c, top - r), r, first, last, 6)
        way += curve[1:] if way else curve
    o, t = b["out"], b["tall"]
    return _along(line, way, [(-t, -SUNK), (-0.4 * t, o), (0, o), (0, -SUNK)])


def label(line, a, z, v, d=0.0):
    """A cornice between two values of `a` with its top at z, whose ends turn down to a drop."""
    a0, a1 = a
    foot = z - v["turn"]
    way = [(a0, foot), (a0, z - v["tall"]), (a1, z - v["tall"]), (a1, foot)]
    ring = [(v["tall"] + h, o - d) for o, h in trim.cornice(v["tall"], v["out"])]
    made, ends = _along(line, way, ring)
    out = [*made, *ends]
    for x, turn in ((a0, -1), (a1, 1)):
        m = x + turn * v["tall"] / 2
        out += tube([
            [(*line.at(m - w, d + SUNK), foot + h), (*line.at(m + w, d + SUNK), foot + h),
             (*line.at(m + w, d - o), foot + h), (*line.at(m - w, d - o), foot + h)]
            for w, o, h in v["drop"]
        ])  # fmt: skip
    return out
