"""Walls with their windows and doors: a base of tan stucco, white above, tan boards round every
opening and red-brown frames with small panes. Pure; `a` runs along a wall's line as seen from
outside, a ring anticlockwise in (a, z) looks out."""

from itertools import pairwise

from facade.patchwork import Piece, around, box


def _bars(line, a, z, grid, g):
    """The thin bars that part a pane into `grid` fields, across and up, as closed strips."""
    deep, half, out = g["frame_deep"] + g["pane"], g["muntin"] / 2, []

    def strip(a0, a1, z0, z1, d):
        near, far = ([(*line.at(x, e), h) for x, h in box(a0, a1, z0, z1)] for e in (d, deep))
        sides = [[near[k], far[k], far[k - 3], near[k - 3]] for k in range(4)]
        return [near, far[::-1], *sides]

    for k in range(1, grid[0]):
        v = a[0] + k * (a[1] - a[0]) / grid[0]
        out += strip(v - half, v + half, *z, deep - 0.028)
    for k in range(1, grid[1]):
        v = z[0] + k * (z[1] - z[0]) / grid[1]
        out += strip(*a, v - half, v + half, deep - 0.014)
    return out


def window(line, a, z, o, g):
    """What fills one opening: (its outer edge (a0, a1, z0, z1), its pieces, its thin bars). A door
    is one leaf with a tall pane whose surround begins at the ground."""
    wide, proud = g["surround"]
    deep, bar, door = g["frame_deep"], g["bar"], o.get("door", False)
    if door:  # it goes on into the ground, whatever height that has
        z = (g["foot"] + 0.3, z[1])
    outer = (a[0] - wide, a[1] + wide, z[0] - (0 if door else 0.6 * wide), z[1] + wide)
    lights, n = [], o.get("lights", 1)
    for k in range(n):
        a0, a1 = (a[0] + (a[1] - a[0]) * j / n for j in (k, k + 1))
        low = o["z"][0] + 0.75 if door else z[0] + bar
        side = 0.12 if door else (bar if n == 1 else 0.7 * bar)
        lights.append(((a0 + side, a1 - side), (low, z[1] - (0.12 if door else bar))))
    panes = [box(*u, *v) for u, v in lights]
    frame = [Piece(r, deep, "frame") for r in around(box(*a, *z), panes)]
    glass = [Piece(r, deep + g["pane"], "glass") for r in panes]
    if door:
        edge = [
            (outer[0], z[0]), (a[0], z[0]), (a[0], z[1]), (a[1], z[1]), (a[1], z[0]),
            (outer[1], z[0]), (outer[1], outer[3]), (outer[0], outer[3]),
        ]  # fmt: skip
        boards = [Piece(edge, -proud, "tan")]
    else:
        boards = [Piece(r, -proud, "tan") for r in around(box(*outer), [box(*a, *z)])]
    grid = o.get("grid", (2, 3) if door else (1, 1))
    bars = [f for u, v in lights for f in _bars(line, u, v, grid, g)]
    return outer, [*boards, *frame, *glass], bars


def face(line, long, z, places, g, band=None):
    """A wall `long` metres wide between the two values of `z` with the openings `places`, each with
    `a` instead of `at`: (its pieces, its thin bars). `band` is (height, material): what the wall is
    made of from there up to the eave."""
    marks = [(z[0], "tan"), (g["base"], "wall"), *([band] if band else [])]
    levels = [(low, high, what) for (low, what), (high, _) in pairwise([*marks, (z[1], "")])]
    pieces, bars, at = [], [], 0.0

    def fill(a0, a1, z0, z1):
        for low, high, what in levels:
            if a1 - a0 > 1e-6 and min(high, z1) - max(low, z0) > 1e-6:
                pieces.append(Piece(box(a0, a1, max(low, z0), min(high, z1)), 0.0, what))

    for o in sorted(places, key=lambda o: o["a"]):
        (a0, a1, z0, z1), made, more = window(line, o["a"], o["z"], o, g)
        fill(at, a0, *z)
        fill(a0, a1, z[0], z0)
        fill(a0, a1, z1, z[1])
        pieces, bars, at = [*pieces, *made], [*bars, *more], a1
    fill(at, long, *z)
    return pieces, bars
