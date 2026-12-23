"""A louvre: a dark frame round slats that slope outward, one over the other. Pure."""

from facade.patchwork import Piece, around, box


def louvre(a, z, front, v):
    """The pieces of a louvre between a[0] and a[1], z[0] and z[1], its frame `front` behind the
    wall's face. The slats are steps in depth, which read as slats and stay one closed skin."""
    e, tall = v["frame"], v["slat"]
    inner = (a[0] + e, a[1] - e, z[0] + e, z[1] - e)
    pieces = [Piece(r, front, "frame") for r in around(box(*a, *z), [box(*inner)])]
    n = max(1, round((inner[3] - inner[2]) / tall))
    step = (inner[3] - inner[2]) / n
    for i in range(n):
        low, mid = inner[2] + i * step, inner[2] + (i + 0.55) * step
        pieces.append(Piece(box(*inner[:2], low, mid), front + 0.02, "louvre"))
        pieces.append(Piece(box(*inner[:2], mid, low + step), front + v["deep"], "shade"))
    return pieces
