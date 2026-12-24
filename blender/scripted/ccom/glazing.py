"""The windows of the west front: openings under a half round or a level head whose reveal steps
back in orders, a raised band round them, and a dark red frame with flat fins that stand out under
each row of panes. Pure. Places are (a, z) on a wall's `Line`, `d` goes into the wall.

An opening is a dict with its middle `at`, the `half` width, the `spring` where its half round
begins (or `head` for a level one) and the `foot`.
"""

import math

from facade.masonry import block
from facade.patchwork import Piece, arc, around, box, skin

PARTS = 32  # of a half round
SEEN = 0.02  # m: a pane reaches this far into its frame


def outline(o, more=0.0):
    """The opening's outline, anticlockwise, `more` metres wider all round but at its foot."""
    r = o["half"] + more
    if "head" in o:
        return box(o["at"] - r, o["at"] + r, o["foot"], o["head"] + more)
    ends = [(o["at"] - r, o["foot"]), (o["at"] + r, o["foot"])]
    return ends + arc((o["at"], o["spring"]), r, 0, 180, PARTS)


def hoop(o, wide, narrow):
    """What lies between two outlines of the opening that share the line of its foot."""
    (left, right, *outer), (inleft, inright, *inner) = outline(o, wide), outline(o, narrow)
    return [inleft, left, *outer[::-1], right, inright, *inner][::-1]


def reveal(o, orders, band, stone="wall"):
    """The pieces of a wall skin round the opening and the outline that they fill: the raised band
    and one step for each of the `orders`, (radius, depth of its face). The last radius bounds the
    hole that stays open."""
    pieces = [Piece(hoop(o, band["wide"], 0.0), -band["out"], stone)]
    half = o["half"]
    for (r, _), (s, _), (_, d) in zip(orders, orders[1:], orders[1:], strict=False):
        pieces.append(Piece(hoop(o, r - half, s - half), d, stone))
    return pieces, outline(o, band["wide"])


def _under_round(o, half, a, z):
    """The part of a pane between the places `a` and the heights `z` that lies under the opening's
    half round, `half` being the frame's inner half width: an anticlockwise ring, or None."""
    (a0, a1), (z0, z1), at, spring = a, z, o["at"], o["spring"]
    if z1 <= spring:
        return box(a0, a1, z0, z1)

    def beside(h):
        return math.sqrt(max(half**2 - max(h - spring, 0.0) ** 2, 0.0))

    a0, a1 = max(a0, at - beside(z0)), min(a1, at + beside(z0))
    if a1 - a0 < 0.02:
        return None
    wide = beside(z1) if z1 < spring + half else 0.0
    left, right = at - wide, at + wide  # where the row's head meets the round

    def bend(x, y):
        """The round from the place x to the place y on its left."""
        turn = [math.degrees(math.acos(max(-1.0, min(1.0, (v - at) / half)))) for v in (x, y)]
        return arc((at, spring), half, *turn, max(1, round((turn[1] - turn[0]) / 180 * PARTS)))

    ring = [(a0, z0), (a1, z0)]
    if a1 > right:
        ring += bend(a1, max(right, a0))
    elif a1 >= left:
        ring.append((a1, z1))
    if a0 < left:
        ring += bend(min(left, a1), a0)
    elif a0 <= right:
        ring.append((a0, z1))
    return [p for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True) if math.dist(p, q) > 1e-3]


def lights(o, f, mullions, transoms):
    """The panes' outlines: columns between the mullions, rows between the transoms, those at the
    top under the round."""
    half, bar, at = o["half"] - f["edge"], f["bar"] / 2, o["at"]
    ups = [at - half, *(at + m for m in mullions), at + half]
    head = o["head"] - f["edge"] + bar if "head" in o else o["spring"] + half + 1.0
    rows = [f["foot"] + f["edge"] - bar, *(z - 0.022 for z in transoms), head]
    out = []
    for i, a in enumerate(zip(ups, ups[1:], strict=False)):
        a = a[0] + bar * (i > 0), a[1] - bar * (i < len(ups) - 2)
        for low, high in zip(rows, rows[1:], strict=False):
            z = low + bar, high - bar
            ring = box(*a, *z) if "head" in o else _under_round(o, half, a, z)
            if ring:
                out.append(ring)
    return out


def sash(line, o, f, mullions, transoms, fin):
    """The frame, its panes and its fins: [(key, faces)]. `o` is the hole the frame fills."""
    o = dict(o, foot=f["foot"])
    holes = lights(o, f, mullions, transoms)
    whole = outline(o)
    made = skin(
        line, [Piece(r, f["front"], "frame") for r in around(whole, holes)], f["back"], "frame"
    )
    out = list(made.items())
    pane = outline(dict(o, foot=f["foot"] + SEEN), -SEEN)
    out.append(("glass", [[(*line.at(a, f["pane"]), z) for a, z in pane]]))
    fins = []
    for z in transoms:
        r = o["half"]
        if "spring" in o and z > o["spring"]:
            r = math.sqrt(r**2 - (z - o["spring"]) ** 2)
        r += fin["over"]
        d = (f["front"] - fin["out"], f["front"] + 0.02)
        fins += block(line, (o["at"] - r, o["at"] + r), d, (z - fin["thick"], z))
    return [*out, ("frame", fins)]


def blinds(line, o, f, mullions, b):
    """Blinds that hang in the room behind each column of panes."""
    o = dict(o, foot=b["foot"])
    columns = lights(o, dict(f, foot=b["foot"], edge=b["gap"], bar=2 * b["gap"]), mullions, [])
    faces = []
    for ring in columns:
        for made in skin(line, [Piece(ring, b["d"][0], "blind")], b["d"][1], "blind").values():
            faces += made
    return [("blind", faces)]
