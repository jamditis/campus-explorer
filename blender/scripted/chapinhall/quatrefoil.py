"""The quatrefoil windows of the old hall, in the gable and on the two towers over the yard: a round
lobe to each side with a square corner between each two, a hollow moulding round it, and in its
depth a dark frame of four lobes. Pure; a ring is anticlockwise in (a, z)."""

import math

from facade.patchwork import Piece, arc, around, box

PARTS = 10  # of each lobe
SIDES = ((1, 0), (0, 1), (-1, 0), (0, -1))


def ring(at, q, less=0.0):
    """The outline round the point `at`: lobes of the radius `lobe` whose middles lie `off` from
    it, and corners of a square `corner` from it. Drawn in by `less` the shape gets smaller."""
    (a, z), r, off, c = at, q["lobe"] - less / 2, q["off"] - less / 2, q["corner"] - 0.85 * less
    turn, out = math.degrees(math.acos((c - off) / r)), []
    for k, (x, y) in enumerate(SIDES):
        out += arc((a + off * x, z + off * y), r, 90 * k - turn, 90 * k + turn, PARTS)
        out.append((a + c * (x - y), z + c * (y + x)))
    return out


def _meet(f):
    """How far beside the middle two neighbouring lobes of the frame meet."""
    return (f["off"] + math.sqrt(2 * f["lobe"] ** 2 - f["off"] ** 2)) / 2


def _frame(at, f):
    """The dark frame's outline, whose lobes meet without corners, and its five panes: a square
    between the bars and a half round in each lobe."""
    (a, z), r, off, m = at, f["lobe"], f["off"], _meet(f)
    turn, outline, inner = math.degrees(math.acos((m - off) / r)), [], r - f["band"]
    near = m - f["bar"] / 2
    panes = [box(a - near, a + near, z - near, z + near)]
    half = math.degrees(math.acos((m + f["bar"] / 2 - off) / inner))
    for k, (x, y) in enumerate(SIDES):
        centre = a + off * x, z + off * y
        outline += arc(centre, r, 90 * k - turn, 90 * k + turn, PARTS)[:-1]
        panes.append(arc(centre, inner, 90 * k - half, 90 * k + half, PARTS))
    return outline, panes


def window(at, q):
    """A quatrefoil window as (its pieces, its outline): a raised edge, the hole for the hollow
    moulding() and in its depth the frame round five dark panes."""
    whole, before, (outline, panes) = ring(at, q), ring(at, q, q["edge"]), _frame(at, q["frame"])
    n = len(whole)
    edge = [
        [whole[k], whole[(k + 1) % n], before[(k + 1) % n], before[k]] for k in range(n)
    ]  # fmt: skip
    pieces = [Piece(p, -q["out"], "wall") for p in edge]
    pieces += [Piece(p, q["deep"], "wall") for p in around(before, [outline])]
    pieces += [Piece(p, q["deep"] - 0.015, "frame") for p in around(outline, panes)]
    return [*pieces, *(Piece(p, q["deep"] + 0.04, "glass") for p in panes)], whole


def moulding(line, at, q):
    """The white moulding in the window's hole: from the raised edge a hollow to an inner lip, and
    from there straight back to the frame. A closed ring."""
    (first, front), (last, lip), deep = (q["edge"], -q["out"]), q["lip"], q["deep"]
    wide, bed = last - first, max(front, lip) + q["hollow"]
    way = [
        (first, front),
        (first + 0.12 * wide, 0.6 * bed + 0.4 * front),
        (first + 0.35 * wide, bed),
        (first + 0.7 * wide, bed),
        (first + 0.9 * wide, (bed + lip) / 2),
        (last, lip),
        (last, deep + 0.02),
        (first, deep + 0.02),
    ]
    columns = [[(*line.at(a, d), z) for a, z in ring(at, q, less)] for less, d in way]
    out, n = [], len(columns[0])
    for p, r in zip(columns, [*columns[1:], columns[0]], strict=True):
        out += [[p[k], p[(k + 1) % n], r[(k + 1) % n], r[k]] for k in range(n)]
    return out
