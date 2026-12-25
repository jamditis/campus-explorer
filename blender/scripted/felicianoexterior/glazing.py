"""The dark red walls of glass and doors in the portals of the Feliciano School of Business, as
patchwork pieces: door leaves with small panes, transoms, posts and the red field with the letters.
Pure; places are (a, z), `a` counted from the wall's middle."""

from facade.patchwork import Piece, around, box


def leaf(a, z, d, n):
    """A door leaf between two places and two heights: its frame, and in it two columns of panes,
    `rows` over the lock rail and one row under it. (pieces, glass)"""
    (a0, a1), (z0, z1) = a, z
    e, thin, mid = n["stile"], n["thin"], (a0 + a1) / 2
    columns = (a0 + e, mid - thin / 2), (mid + thin / 2, a1 - e)
    (low, high), rows = n["upper"], n["rows"]
    step = (high - low + thin) / rows
    levels = [(low + k * step, low + (k + 1) * step - thin) for k in range(rows)]
    panes = [box(*c, z0 + p, z0 + q) for p, q in (n["lower"], *levels) for c in columns]
    made = [Piece(p, d, "door") for p in around(box(a0, a1, z0, z1), panes)]
    return made + [Piece(p, d + n["deep"], "glass") for p in panes]


def lights(a, z, n, columns, rows):
    """A light divided into panes by thin bars; its edge is the opening in the frame. (panes)"""
    (a0, a1), (z0, z1), t = a, z, n["thin"]
    wide, high = (a1 - a0 + t) / columns, (z1 - z0 + t) / rows
    return [
        box(a0 + i * wide, a0 + (i + 1) * wide - t, z0 + k * high, z0 + (k + 1) * high - t)
        for i in range(columns)
        for k in range(rows)
    ]


def screen(outline, d, n, leaves, panes):
    """The whole wall: the frame at the depth `d`, the leaves a little behind it, and glass."""
    doors = [box(*a, *z) for a, z in leaves]
    made = [Piece(p, d, "frame") for p in around(outline, [*doors, *panes])]
    made += [Piece(p, d + n["deep"], "glass") for p in panes]
    return made + [p for a, z in leaves for p in leaf(a, z, d + n["back"], n)]
