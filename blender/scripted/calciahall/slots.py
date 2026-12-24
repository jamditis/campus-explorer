"""Calcia Hall's windows: slots between brick fins, each with a steep sill of brick that rises to a
black frame deep in the wall. Pure.

A wall is a `carved.Side`, which is told its places by the frame's own s or u. A window gives boxes
that cut its opening into the wall and put its frame and glass there (`carved.shell`), and closed
solids that stand in the opening: the sloped sill, and on some of them a louvre.
"""

import math

from facade import blocks

from . import louvres

SUNK = 0.012  # m that a sill runs into the brick on both sides and behind


def opening(side, w, level, size):
    """The boxes of a window `w` between two levels: air, the frame, the glass and its shade."""
    a, d, e = w["at"], size["reveal"], size["stile"]
    back, foot, head = d + size["frame"], level["foot"], level["head"]
    low, high, pane = level["inner"] + size["rail"], head - size["rail"], d + size["glass"]
    inside = a[0] + e, a[1] - e
    out = [
        side.box(a, (0, d), (foot, head), None),
        side.box(a, (d, back), (level["inner"], head), "frame"),
        side.box(inside, (d, pane), (low, high), None),
        side.box(inside, (pane, back), (low, high), "board" if w.get("board") else "glass"),
    ]
    if w.get("shade"):  # drawn down behind the glass, so it shows as its upper part
        to = high - w["shade"] * (high - low)
        out.append(side.box(inside, (pane, back), (to, high), "shade"))
    return out


def sill(side, w, level, size):
    """The slope as {key: faces}: brick, with a line of white sealant along both fins."""
    a0, a1 = side.a(w["at"])
    line, d, seal = side.line, size["reveal"], size["seal"]
    rise = (level["inner"] - level["foot"]) / d
    front, back = (0.0, level["foot"]), (d + SUNK, level["inner"] + SUNK * rise)
    under = back[0], front[1] - SUNK
    stops = [a0 - SUNK, a0 + seal, a1 - seal, a1 + SUNK]
    rows = [[(*line.at(a, p[0]), p[1]) for a in stops] for p in (front, under, back)]
    f, u, b = rows
    out = {"seal": [], "brick": []}
    for k, key in enumerate(("seal", "brick", "seal")):
        out[key].append([f[k], f[k + 1], b[k + 1], b[k]])
        out["brick"].append([b[k], b[k + 1], u[k + 1], u[k]])
        out["brick"].append([u[k], u[k + 1], f[k + 1], f[k]])
    out["brick"] += [[f[0], b[0], u[0]], [f[3], u[3], b[3]]]
    return out


def louvre(side, w, level, size, v):
    """The louvre that lies in the slope of a sill, between `low` and `high` over its foot."""
    d, up = size["reveal"], level["inner"] - level["foot"]
    long = math.hypot(d, up)
    way = d / long, up / long
    a, wide = side.a(w["at"]), w["at"][1] - w["at"][0]
    edge = min(1.0, wide / 1.6)  # the slim ones leave less brick beside theirs
    a = a[0] + v["left"] * edge, a[1] - v["right"] * edge
    foot = v["low"] * d / up, level["foot"] + v["low"]
    return louvres.grille(side.line, a, foot, way, (v["high"] - v["low"]) / way[1], v)


def door(side, w, v):
    """A pair of tall steel leaves under a black head bar, with white lines beside and between."""
    a, (z0, z1), d, back = w["at"], v["z"], v["deep"], v["deep"] + 0.1
    half, c = v["line"] / 2, (a[0] + a[1]) / 2
    out = [side.box(a, (0, d), (z0, z1), None), side.box(a, (d, back), (z0, z1), "door")]
    out.append(side.box(a, (d - 0.03, back), (v["head"], z1), "door"))
    for x0, x1 in ((a[0], a[0] + 2 * half), (c - half, c + half), (a[1] - 2 * half, a[1])):
        out.append(side.box((x0, x1), (d - 0.016, back), (z0, v["head"]), "seal"))
    out.append(side.box(a, (0, back), (z0 - 0.06, z0), "sill"))
    if "joint" in w:  # an open joint of the brickwork filled with sealant
        j = w["joint"]
        spot = (j - v["joint"] / 2, j + v["joint"] / 2)
        out.append(side.box(spot, (0, 0.02), (z1, v["joint_to"]), "seal"))
    return out


def sash(side, at, v):
    """A wide window in a dark red frame, parted into lights with a pale bar across each."""
    (z0, z1), d, e, back = v["z"], v["deep"], v["edge"], v["deep"] + 0.1
    out = [side.box(at, (0, d), (z0, z1), None), side.box(at, (d, back), (z0, z1), "red")]
    n = max(1, round((at[1] - at[0]) / v["light"]))
    step = (at[1] - at[0] - e) / n
    for k in range(n):
        x = at[0] + e + k * step, at[0] + (k + 1) * step
        out.append(side.box(x, (d, d + 0.04), (z0 + e, z1 - e), None))
        out.append(side.box(x, (d + 0.04, back), (z0 + e, z1 - e), "glass"))
        out.append(side.box(x, (d + 0.02, back), (v["bar"] - 0.03, v["bar"] + 0.03), "white"))
    return out


def fitting(side, v):
    """A box that stands on a wall's face, such as a lamp: a closed solid."""
    line, (a0, a1) = side.line, side.a(v["at"])
    (s0, u0), (s1, u1) = line.at(a0, -v["out"]), line.at(a1, SUNK)
    return blocks.box(sorted((s0, s1)), sorted((u0, u1)), v["z"])
