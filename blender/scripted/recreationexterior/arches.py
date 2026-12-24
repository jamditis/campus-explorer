"""Round-headed windows as pieces of a wall (facade/patchwork.py): the hoops of the trim, the sill,
the frame with its bars, and the panes between them, those over the spring cut to the circle. Pure;
places are (a, z) on the wall, depths count from its face and a minus stands out."""

import math

from facade.patchwork import Piece, arc, arched, around, box

PARTS = 32  # of a half circle


def clipped(ring, sides):
    """What is left of a convex `ring` on the inner side of lines (normal angle, limit): of the
    points that lie no further than `limit` along the normal."""
    for turn, limit in sides:
        x, y = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        far, out = [p[0] * x + p[1] * y - limit for p in ring], []
        for p, q, e, f in zip(ring, [*ring[1:], ring[0]], far, [*far[1:], far[0]], strict=True):
            if e <= 1e-9:
                out.append(p)
            if (e < -1e-9 and f > 1e-9) or (e > 1e-9 and f < -1e-9):
                out.append(tuple(v + e / (e - f) * (w - v) for v, w in zip(p, q, strict=True)))
        ring = out
    return [p for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True) if math.dist(p, q) > 1e-4]


def sector(centre, r0, r1, t0, t1, half):
    """The pane between two spokes `half` a bar wide at the angles t0 and t1 and two radii; with
    r0 = 0 it runs to the point where the spokes meet."""

    def curve(r):
        lean = math.degrees(math.asin(half / r))
        n = max(2, round((t1 - t0) / 180 * PARTS))
        return arc(centre, r, t0 + lean, t1 - lean, n)

    if r0:
        return curve(r1) + curve(r0)[::-1]
    m, far = math.radians((t0 + t1) / 2), half / math.sin(math.radians((t1 - t0) / 2))
    return [*curve(r1), (centre[0] + far * math.cos(m), centre[1] + far * math.sin(m))]


def hoop(centre, wide, narrow, foot):
    """The outline of a trim between two radii, down both sides to `foot`."""
    (a, _), r, i = centre, wide, narrow
    return [(a + i, foot), (a + r, foot), *arc(centre, r, 0, 180, PARTS),
            (a - r, foot), (a - i, foot), *arc(centre, i, 180, 0, PARTS)]  # fmt: skip


def trims(centre, w, hole, jamb="trim"):
    """The hoops round an opening of the radius `hole`: `w["trim"]` lists (radius, depth) from the
    outside in. The sides of the opening are of `jamb`."""
    radii = [r for r, _ in w["trim"]] + [hole]
    return [
        Piece(hoop(centre, r, i, w["foot"]), d, "trim", jamb if i == hole else "trim")
        for (r, d), i in zip(w["trim"], radii[1:], strict=True)
    ]


def window(at, w, back):
    """(pieces, outline) of a window about `at` that lies `back` behind the wall: a broad post in
    the middle and a thin bar in each half, a rail at the spring and one below, and a slanted bar
    in each half of the round."""
    centre, r, b = (at, w["spring"]), w["half"], w["bar"]
    hole = arched(at - r, at + r, w["sill"], w["spring"] + r, PARTS)
    inner, p, h, m = r - b, w["post"] / 2, b / 2, w["bar_at"]
    spans = [(p, m - h), (m + h, inner)]
    spans = [(-y, -x) for x, y in reversed(spans)] + spans
    rows = [w["sill"] + b, *(v for z in w["rails"] for v in (z - h, z + h)), w["spring"] - h]
    panes = [
        box(at + x, at + y, z0, z1)
        for x, y in spans
        for z0, z1 in zip(rows[::2], rows[1::2], strict=True)
    ]
    round_ = arc((0, 0), inner, 0, 180, PARTS)
    for sign in (0, 180):  # the right half, the left half
        upright, level = (180 - sign, -p), (270, -h)
        for spoke in ((135, -h), (-45, -h)) if sign == 0 else ((45, -h), (225, -h)):
            ring = clipped(round_, [upright, level, spoke])
            panes.append([(at + x, w["spring"] + y) for x, y in ring])
    jamb = "wall" if back > 0.5 else "trim"  # a deep opening's sides are stucco, as the wall
    pieces, sill = trims(centre, w, r, jamb), box(at - r, at + r, w["foot"], w["sill"])
    pieces.append(Piece(sill, w["trim"][-1][1], "trim", jamb))
    pieces += [Piece(ring, back, "frame") for ring in around(hole, panes)]
    pieces += [Piece(ring, back + w["deep"], "glass", "frame") for ring in panes]
    wide = w["trim"][0][0]
    return pieces, arched(at - wide, at + wide, w["foot"], w["spring"] + wide, PARTS)
