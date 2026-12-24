"""A round-headed window in a wall behind an arcade: a dark frame with a broad mullion, a thin bar
across, and in one window a pair of glazed doors. Pure; places are (a, z) on the wall."""

from facade.patchwork import Piece, arched, around, box
from facade.relief import Patch


def clipped(ring, a, z):
    """The part of a convex `ring` between two values of a and two of z."""
    for axis, limit, sign in ((0, a[0], 1), (0, a[1], -1), (1, z[0], 1), (1, z[1], -1)):
        out = []
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            e, f = (sign * (v[axis] - limit) for v in (p, q))
            if e >= 0:
                out.append(p)
            if e * f < 0:
                t = e / (e - f)
                out.append(tuple(x + t * (y - x) for x, y in zip(p, q, strict=True)))
        ring = out
    return [p for p, q in zip(ring, [*ring[1:], ring[0]], strict=True) if _apart(p, q)]


def _apart(p, q):
    return max(abs(x - y) for x, y in zip(p, q, strict=True)) > 1e-4


def window(m, w, door=None):
    """The rectangle that the window about `m` takes out of the wall and the pieces in it."""
    r, bar, half = w["half"], w["bar"], w["mullion"] / 2
    foot = door["foot"] if door else w["foot"]
    hole = arched(m - r, m + r, foot, w["crown"])
    pane = arched(m - r + bar, m + r - bar, foot + bar, w["crown"] - bar)
    a, z, over = (m - r, m + r), (foot, w["crown"]), w["cross"] / 2
    leaves = []
    if door:
        (x, h), e = door["leaf"], door["gap"]
        leaves = [box(m - x, m - e, foot + 0.02, h), box(m + e, m + x, foot + 0.02, h)]
        spans = [((a[0], m - x - bar), (z[0], h)), ((m + x + bar, a[1]), (z[0], h))]
        spans += [((a[0], m - half), (h + bar, z[1])), ((m + half, a[1]), (h + bar, z[1]))]
    else:
        spans = [
            (side, high)
            for side in ((a[0], m - half), (m + half, a[1]))
            for high in ((z[0], w["bar_at"] - over), (w["bar_at"] + over, z[1]))
        ]
    panes = [clipped(pane, *span) for span in spans]
    low, e = min(foot, w["foot"]), 0.12
    frame = (m - r - e, m + r + e, low - w["under"], w["crown"] + e)
    if door:
        frame = (*frame[:2], foot, frame[3])
        outer = [(frame[0], foot), *hole[:1], *hole[1:2], (frame[1], foot),
                 (frame[1], frame[3]), (frame[0], frame[3])]  # fmt: skip
        pieces = _beside(outer, hole)
    else:
        pieces = [Piece(ring, 0.0, "wall") for ring in around(box(*frame), [hole])]
    d = w["back"]
    pieces += [Piece(ring, d, "bronze", "wall") for ring in around(hole, [*panes, *leaves])]
    pieces += [Piece(ring, d + w["deep"], "glass", "bronze") for ring in panes]
    for ring in leaves:
        (x0, z0), (x1, z1) = ring[0], ring[2]
        i = door["rim"]
        light = box(x0 + i, x1 - i, z0 + door["low"], z1 - i)
        pieces += [Piece(p, d + 0.02, "leaf", "bronze") for p in around(ring, [light])]
        pieces.append(Piece(light, d + 0.05, "glass", "leaf"))
    return Patch(*frame, 0.0, None), pieces


def _beside(outer, hole):
    """The wall round an opening that stands on the panel's lower edge."""
    (a0, z0), (a1, z1) = outer[0], outer[4]
    m = (a0 + a1) / 2
    curve = hole[2:]  # from the right spring over the crown to the left one
    k = len(curve) // 2
    right = [hole[1], (a1, z0), (a1, z1), (m, z1), *reversed(curve[: k + 1])]
    left = [(a0, z0), hole[0], *reversed(curve[k:]), (m, z1), (a0, z1)]
    return [Piece(_clean(right), 0.0, "wall"), Piece(_clean(left), 0.0, "wall")]


def _clean(ring):
    return [p for p, q in zip(ring, [*ring[1:], ring[0]], strict=True) if _apart(p, q)]
