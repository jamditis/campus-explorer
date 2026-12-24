"""What the hall's walls share: their lines, a wall as one closed slab, and the double group of
windows that stands over the west entrance and in both ends. Pure."""

from facade import corners, patchwork
from facade.patchwork import Piece, box

from .panes import SASH, columns, flip, rows

THICK = 0.42  # deeper than the deepest window, so a wall is a closed body round it
DEEP = 80.4, 18.056  # the west wing, as in west.json


def line(side):
    """The west wing's outer walls, each from its left end as seen from outside."""
    s, u = DEEP
    start, way, long = {
        "west": ((0.0, 0.0), 0, s),
        "south": ((s, 0.0), 90, u),
        "east": ((s, u), 180, s),
        "north": ((0.0, u), 270, u),
    }[side]
    return corners.Cornered(start, way, long)


def slab(wall, pieces, turned=False, thick=THICK):
    """The pieces as a closed wall: [(material, faces), ...]. `turned` says that the wall's `a` runs
    against the plan's own direction."""
    pieces = flip(pieces, wall.long) if turned else pieces
    return list(patchwork.skin(wall, pieces, thick, "brick").items())


def foot(points, x0, x1):
    """The lowest foot of a wall between two places; `points` are [(x, z), ...] along it."""
    inside = [z for x, z in points if x0 < x < x1]
    for x in (x0, x1):
        for (p, a), (q, b) in zip(points, points[1:], strict=False):
            if p <= x <= q:
                inside.append(a + (b - a) * (x - p) / (q - p))
    return min(inside)


def sill(x0, x1, z):
    """A metal sill's front, a little out of the wall."""
    return Piece(box(x0, x1, *z), -SASH["sill_out"], "sill")


def group(g):
    """Four large windows, two over two, in a cross of brown blocks: the pieces between its outer
    sides, from the lower sill to the upper head."""
    (l0, l1), (r0, r1) = g["openings"]
    third, second, d = g["third"], g["second"], g["back"]
    low, mid, top = second["sill"][0], g["spandrel"], third["head"]
    out = [Piece(box(l1, r0, low, top), 0.0, "brown")]
    for x0, x1 in g["openings"]:
        half, e = SASH["mullion"] / 2 - SASH["stile"], SASH["edge"]
        wide = columns((x0, x1), e, [((x0 + x1) / 2 - half, (x0 + x1) / 2 + half)])
        stack = [
            ("panel", *third["panel"], None, False),
            ("sash", third["panel"][1] + SASH["rail"], top - e, third["meeting"], True),
        ]
        out += rows((x0, x1), (third["sill"][1], top), d, wide, stack)
        z = second["sill"][1] + e, second["panel"][0] - SASH["rail"]
        stack = [("sash", *z, second["meeting"], True), ("panel", *second["panel"], None, False)]
        out += rows((x0, x1), (second["sill"][1], second["head"]), d, wide, stack)
        out += [sill(x0, x1, third["sill"]), sill(x0, x1, second["sill"])]
        out.append(Piece(box(x0, x1, mid[0], mid[1]), 0.0, "brown"))
    return out
