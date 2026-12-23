"""Glass walls in dark metal: a frame with upright and level bars round panes, square or under a
round arch, and fine glazing bars that stand on the glass. Pure; pieces as in facade/patchwork.py.
"""

import math

from facade import masonry
from facade.patchwork import Piece, around, box


def spans(low, high, bars, wide):
    """The clear pieces between two ends when bars, `wide` across, stand at the places `bars`."""
    at = [low, *(v for b in sorted(bars) for v in (b - wide / 2, b + wide / 2)), high]
    return list(zip(at[::2], at[1::2], strict=True))


def under(cell, centre, r, parts=64):
    """What a circle leaves of the box `cell` (a0, a1, z0, z1) over its middle's height."""
    a0, a1, z0, z1 = cell
    ring = box(a0, a1, z0, z1)
    if z1 <= centre[1]:
        return ring
    turn = [math.pi * i / parts for i in range(parts + 1)]
    way = [(centre[0] + r * math.cos(t), centre[1] + r * math.sin(t)) for t in turn]
    for (ax, az), (bx, bz) in zip(way, way[1:], strict=False):

        def side(p, ax=ax, az=az, bx=bx, bz=bz):
            return (bx - ax) * (p[1] - az) - (bz - az) * (p[0] - ax)

        out = []
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            v, w = side(p), side(q)
            if v >= 0:
                out.append(p)
            if v * w < 0:
                t = v / (v - w)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        ring = out
        if len(ring) < 3:
            return []
    clean = [p for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True) if math.dist(p, q) > 1e-3]
    return clean if len(clean) > 2 else []


def fill(outline, cells, d, back, dark=(), what="frame"):
    """The frame round the panes `cells`, whose glass lies `back` behind it; those that `dark`
    counts are metal."""
    cells = [c for c in cells if c]
    frame = [Piece(r, d, what) for r in around(outline, cells)]
    kinds = ["panel" if i in dark else "glass" for i in range(len(cells))]
    return frame + [Piece(c, d + back, k) for c, k in zip(cells, kinds, strict=True)]


def square(c, w, d, dark=()):
    """A square window with its middle at `c`: upright bars at `w["bars"]`, level ones at
    `w["levels"]`; `dark` are the panes that are metal, counted from the lower left, row by row."""
    h, e, (z0, z1), wide = w["half"], w["case"], w["z"], w["wide"]
    across = spans(c - h + e, c + h - e, [c + b for b in w["bars"]], wide)
    up = spans(z0 + e, z1 - e, w["levels"], wide)
    cells = [box(*a, *z) for z in up for a in across]
    return fill(box(c - h, c + h, z0, z1), cells, d, w["pane"], dark)


def arched(arch, foot, w, d):
    """The window under a great arch, over the level `foot`."""
    c, r, wide = arch.c, arch.half - w["case"], w["wide"]
    across = spans(c - r, c + r, [c + b for b in w["bars"]], wide[0])
    up = spans(foot + w["foot"], arch.spring + r, w["levels"], wide[1])
    cells = [under((*a, *z), (c, arch.spring), r) for z in up for a in across]
    outline = [(c - arch.half, foot), (c + arch.half, foot), *arch.over(arch.half, arch.spring)]
    return fill(outline, cells, d, w["pane"])


def grid(line, arch, foot, w, d):
    """The fine bars on the panes of the arched window: closed bars from edge to edge, the upright
    ones a little prouder than the level ones."""
    c, r, z, out = arch.c, arch.half - w["case"], arch.spring, []
    half, glass = w["fine"] / 2, d + w["pane"]
    for x, n in zip(spans(-r, r, w["bars"], w["wide"][0]), w["panes"], strict=True):
        for k in range(1, n):
            a = x[0] + (x[1] - x[0]) * k / n
            top = z + math.sqrt(r * r - a * a) + 0.02
            at = (c + a - half, c + a + half)
            out += masonry.block(
                line, at, (glass - w["proud"][0], glass + 0.025), (foot + 0.02, top)
            )
    rows = spans(foot + w["foot"], z + r, w["levels"], w["wide"][1])
    for (z0, z1), n in zip(rows, w["rows"], strict=True):
        more = w["step"] if n is None else (z1 - z0) / n
        for k in range(1, 9 if n is None else n):
            h = z0 + more * k
            if h > z1 - 0.12:
                break
            a = r if h <= z else math.sqrt(r * r - (h - z) ** 2)
            at = (c - a - 0.02, c + a + 0.02)
            out += masonry.block(
                line, at, (glass - w["proud"][1], glass + 0.01), (h - half, h + half)
            )
    return out
