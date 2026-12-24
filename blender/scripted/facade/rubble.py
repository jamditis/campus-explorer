"""Fieldstone walls: irregular stones that stand a little out of their mortar, as one closed skin.
Pure.

The stones are the cells round points set in loose rows, so that neighbours share their joints and
no two are alike. `seed` keeps a wall the same in every build.
"""

import math
import random

NEAR = 0.045  # m: corners closer than this are one: no stone has a side as short as that


def _clipped(ring, p, q):
    """The part of a convex ring that lies nearer to p than to q."""
    n = (q[0] - p[0], q[1] - p[1])
    c = (q[0] ** 2 - p[0] ** 2 + q[1] ** 2 - p[1] ** 2) / 2
    side = [v[0] * n[0] + v[1] * n[1] - c for v in ring]
    out = []
    for i, v in enumerate(ring):
        w, a, b = ring[i - 1], side[i - 1], side[i]
        if (a > 0) != (b > 0):
            t = a / (a - b)
            out.append((w[0] + t * (v[0] - w[0]), w[1] + t * (v[1] - w[1])))
        if b <= 0:
            out.append(v)
    return out


def _held(ring, p):
    """Whether a point lies in a convex anticlockwise ring."""
    pairs = zip(ring, [*ring[1:], ring[0]], strict=True)
    return all((b[0] - a[0]) * (p[1] - a[1]) > (b[1] - a[1]) * (p[0] - a[0]) for a, b in pairs)


def cells(ring, size, seed):
    """The stones of a convex anticlockwise ring of points (a, z), each about `size` (long, high):
    rings that share their corners and cover it whole."""
    chance, (long, high) = random.Random(seed), size
    a0, a1 = min(p[0] for p in ring), max(p[0] for p in ring)
    z0, z1 = min(p[1] for p in ring), max(p[1] for p in ring)
    rows, spots = max(1, round((z1 - z0) / high)), []
    step = (z1 - z0) / rows
    for r in range(rows):
        n = max(1, round((a1 - a0) / long))
        for i in range(n + 1):
            a = a0 + (i + (0.5 if r % 2 else 0.0) + chance.uniform(-0.3, 0.3)) * (a1 - a0) / n
            p = a, z0 + (r + 0.5 + chance.uniform(-0.26, 0.26)) * step
            if _held(ring, p):
                spots.append(p)
    known, out = {}, []

    def one(p):
        i, j = (round(c / NEAR) for c in p)
        for k in [(i + x, j + y) for x in (-1, 0, 1) for y in (-1, 0, 1)]:
            for q in known.get(k, ()):
                if math.dist(p, q) < NEAR:
                    return q
        known.setdefault((i, j), []).append(p)
        return p

    for v in ring:
        one(v)
    reach = 3.2 * max(long, step)
    for p in spots:
        cell = list(ring)
        for q in spots:
            if q is not p and math.dist(p, q) < reach:
                cell = _clipped(cell, p, q)
        cell = [one(v) for v in cell]
        cell = [v for i, v in enumerate(cell) if v != cell[i - 1]]
        if len(cell) > 2:
            out.append(cell)
    return out


def _drawn(ring, rim, deep):
    """The points of `rim`, which run along a convex anticlockwise ring, moved `deep` into it, so
    that slabs which meet at a wall's corner meet on a mitre."""
    n, inner = len(ring), []
    for i, p in enumerate(ring):
        (x0, y0), (x1, y1) = ring[i - 1], ring[(i + 1) % n]
        d, e = math.dist((x0, y0), p), math.dist(p, (x1, y1))
        m, w = ((y0 - p[1]) / d, (p[0] - x0) / d), ((p[1] - y1) / e, (x1 - p[0]) / e)
        k = deep / (1 + m[0] * w[0] + m[1] * w[1])
        inner.append((p[0] + k * (m[0] + w[0]), p[1] + k * (m[1] + w[1])))
    out = []
    for p in rim:
        best = None
        for i, a in enumerate(ring):
            b, long = ring[(i + 1) % n], math.dist(a, ring[(i + 1) % n])
            way = (b[0] - a[0]) / long, (b[1] - a[1]) / long
            along = (p[0] - a[0]) * way[0] + (p[1] - a[1]) * way[1]
            off = abs((p[1] - a[1]) * way[0] - (p[0] - a[0]) * way[1])
            if best is None or off < best[0] - 1e-9:
                c, d = inner[i], inner[(i + 1) % n]
                whole = math.dist(c, d)
                k = (p[0] - c[0]) * way[0] + (p[1] - c[1]) * way[1]
                k = 0.0 if along < 1e-6 else min(max(k, 0.0), whole) / whole
                best = off, (c[0] + k * (d[0] - c[0]), c[1] + k * (d[1] - c[1]))
        out.append(best[1])
    return out


def panel(line, ring, size, seed, tones, out=0.015, joint=0.013, mortar="mortar", deep=0.03):
    """A slab of stones on the wall `line` over the convex ring of (a, z): {what: faces}. The joints
    lie on the wall's face and the stones stand `out` of it; the back lies `deep` in the wall and is
    `deep` smaller all round.
    `tones` are the stones' materials."""
    chance, made = random.Random(seed + 1), {mortar: []}
    edges = set()
    for cell in cells(ring, size, seed):
        n = len(cell)
        m = [sum(v[k] for v in cell) / n for k in (0, 1)]
        pairs = list(zip(cell, [*cell[1:], cell[0]], strict=True))
        near = min(
            abs((q[0] - p[0]) * (m[1] - p[1]) - (q[1] - p[1]) * (m[0] - p[0])) / math.dist(p, q)
            for p, q in pairs
        )
        k = min(0.35, joint / max(near, 1e-6))
        top = [(v[0] + k * (m[0] - v[0]), v[1] + k * (m[1] - v[1])) for v in cell]
        low = [(*line.at(a), z) for a, z in cell]
        high = [(*line.at(a, -out), z) for a, z in top]
        made.setdefault(chance.choice(tones), []).append(high)
        made[mortar] += [[low[i - 1], low[i], high[i], high[i - 1]] for i in range(n)]
        for p, q in pairs:
            if (q, p) in edges:
                edges.remove((q, p))
            else:
                edges.add((p, q))
    after = dict(edges)  # what no neighbour shares runs round the panel, corner to corner
    first = min(after)
    rim = [first]
    while after[rim[-1]] != first:
        rim.append(after[rim[-1]])
    back = [(*line.at(a, deep), z) for a, z in _drawn(ring, rim, deep)]
    front = [(*line.at(a), z) for a, z in rim]
    n = len(rim)
    made[mortar] += [[front[i], front[i - 1], back[i - 1], back[i]] for i in range(n)]
    made[mortar].append(back[::-1])
    return made
