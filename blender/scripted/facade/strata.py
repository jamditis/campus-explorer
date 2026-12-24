"""A front made of bays that stand on each other in rows: recesses with their own bands and openings
in a wall that strings and tiles cross. It lays the front out as pieces for patchwork.py. Pure;
places are the line's own `a`, heights are z.

A recess is a dict: `ring`, its convex outline in (a, z), and `fill`, [(ring, d, what), ...] inside
it; what nothing fills is open. `flat` says that the outline is a rectangle.
"""

import math

from . import clip
from .patchwork import Piece, around, box

NEAR = 1e-6


def arch(a, foot, crown, radius=None, parts=32):
    """An arch between two places: a half circle, or with a smaller `radius` two quarters and a
    level piece between them. Anticlockwise from its left foot."""
    (a0, a1), r = a, radius or (a[1] - a[0]) / 2
    turn = [math.pi / 2 * k / (parts // 2) for k in range(parts // 2 + 1)]
    right = [(a1 - r + r * math.cos(t), crown - r + r * math.sin(t)) for t in turn]
    left = [(a0 + a1 - x, z) for x, z in reversed(right)]
    return [(a0, foot), (a1, foot), *right, *(left[1:] if a1 - a0 - 2 * r < NEAR else left)]


def recess(ring, bands, solids=(), what="wall"):
    """A recess over the outline `ring`. `bands` are (z0, z1, d) across all of it, `solids` are
    (a0, a1, z0, z1, d) in a part of it."""
    zs, xs = [z for _, z in ring], [a for a, _ in ring]
    fill = [(clip.between(ring, z=(z0, z1)), d, what) for z0, z1, d in bands]
    fill += [(clip.between(ring, (a0, a1), (z0, z1)), d, what) for a0, a1, z0, z1, d in solids]
    area = (max(xs) - min(xs)) * (max(zs) - min(zs))
    return {
        "ring": ring, "fill": [f for f in fill if f[0]],
        "flat": len(ring) == 4 and abs(_area(ring) - area) < 1e-6,
        "a": (min(xs), max(xs)), "z": (min(zs), max(zs)),
    }  # fmt: skip


def _area(ring):
    pairs = zip(ring, [*ring[1:], ring[0]], strict=True)
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in pairs) / 2


def _without(spans, gaps):
    """What is left of spans along the wall when others are taken out."""
    for g0, g1 in sorted(gaps):
        spans = [
            s
            for a0, a1 in spans
            for s in ((a0, min(a1, g0)), (max(a0, g1), a1))
            if s[1] - s[0] > NEAR
        ]
    return spans


def layout(walls, recesses, strings=(), tiles=(), gaps=()):
    """The pieces of a front. `walls` are (a0, a1, z0, z1), one over the other or side by side;
    `strings` are bands (z0, z1, d, [(a0, a1, d, what), ...]) across the whole front with what is
    set into them; `tiles` are (a0, a1, z0, z1, d, what) in the plain wall; `gaps` are open
    rectangles (a0, a1, z0, z1)."""
    cuts = {z for w in walls for z in w[2:]} | {z for s in strings for z in s[:2]}
    cuts |= {z for g in gaps for z in g[2:]}
    cuts |= {z for r in recesses if r["flat"] for z in r["z"]}
    top = max(w[3] for w in walls)
    out = [Piece(ring, d, what) for r in recesses for ring, d, what in r["fill"]]
    out += [Piece(box(*t[:4]), t[4], t[5]) for t in tiles]
    rows = sorted(cuts)
    rows = [z for z, y in zip(rows, [None, *rows], strict=False) if y is None or z - y > NEAR]
    for z0, z1 in zip(rows, rows[1:], strict=False):
        if z0 > top - NEAR:
            break
        middle = (z0 + z1) / 2

        def through(ends, m=middle):
            return ends[0] < m < ends[1]

        spans = _joined([w[:2] for w in walls if through(w[2:])])
        own = [r["a"] for r in recesses if r["flat"] and through(r["z"])]
        own += [g[:2] for g in gaps if through(g[2:])]
        string = next((s for s in strings if through(s[:2])), None)
        depth = string[2] if string else 0.0
        if string:
            free = _without(spans, own)
            for a0, a1, d, what in string[3]:
                if any(s0 < (a0 + a1) / 2 < s1 for s0, s1 in free):
                    out.append(Piece(box(a0, a1, z0, z1), d, what))
                    own.append((a0, a1))
        holes = [r["ring"] for r in recesses if not r["flat"]] + [box(*t[:4]) for t in tiles]
        holes = [h for h in holes if z0 - NEAR < h[0][1] and max(z for _, z in h) < z1 + NEAR]
        for a0, a1 in _without(spans, own):
            inside = [h for h in holes if a0 < min(a for a, _ in h) and max(a for a, _ in h) < a1]
            out += [Piece(r, depth, "wall") for r in around(box(a0, a1, z0, z1), inside)]
    return out


def _joined(spans):
    """Spans that touch made one."""
    out = []
    for a0, a1 in sorted(spans):
        if out and a0 - out[-1][1] < NEAR:
            out[-1] = (out[-1][0], max(a1, out[-1][1]))
        else:
            out.append((a0, a1))
    return out
