"""Low tiled roofs and what hangs on their eaves. Pure: faces are rings of (s, u, z) that look out.

A *path* is what a gutter, a fascia or a flashing follows: [(point, step, z), ...] from left to
right as seen from outside, where `step` is the way out in plan per metre (a mitre at a corner). A
*profile* is an anticlockwise ring of (o, z): `o` out from the path, `z` over the path's own.
"""

import math

from .lines import mitre, steps


def bend(points, outward, z=None):
    """A path through `points`, with the outward unit vector of each piece between them."""
    z = z or [0.0] * len(points)
    ways = [outward[0], *outward, outward[-1]]
    pairs = zip(ways, ways[1:], strict=False)
    return [(p, mitre(m, n), h) for p, (m, n), h in zip(points, pairs, z, strict=True)]


def out(entry, o, z=0.0):
    (p, m, h) = entry
    return p[0] + o * m[0], p[1] + o * m[1], h + z


def tube(rows):
    """The faces between rings that follow one another, closed at both ends."""
    n = len(rows[0])
    faces = [
        [r[j], t[j], t[(j + 1) % n], r[(j + 1) % n]]
        for r, t in zip(rows, rows[1:], strict=False)
        for j in range(n)
    ]
    return [*faces, rows[0], rows[-1][::-1]]


def sweep(path, profile):
    """The profile drawn along the path."""
    return tube([[out(e, o, z) for o, z in profile] for e in path])


def body(tops, z):
    """The sides and the underside at the level `z` that close a roof under its top faces."""

    def key(p):
        return tuple(round(c, 5) for c in p)

    rim = {}
    for ring in tops:
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            if rim.pop((key(q), key(p)), None) is None:
                rim[key(p), key(q)] = (p, q)
    sides = [[(*p[:2], z), (*q[:2], z), q, p] for p, q in rim.values()]
    return sides, [[(*p[:2], z) for p in reversed(ring)] for ring in tops]


def barrel(p, q, r0, r1, parts=6, tall=1.0):
    """A half-round tile from its low end `p` to `q`, both on its axis, `tall` times as high as it
    is wide: the round of it, what closes it below and behind, and its low end."""
    d = [b - a for a, b in zip(p, q, strict=True)]
    n = math.hypot(*d)
    d = [c / n for c in d]
    flat = math.hypot(d[0], d[1])
    side = (d[1] / flat, -d[0] / flat, 0.0)  # to the right of the way up
    up = (-d[0] * d[2] / flat, -d[1] * d[2] / flat, flat)
    turn = [math.pi * i / parts for i in range(parts + 1)]
    low, high = (
        [
            tuple(e[k] + r * (math.cos(t) * side[k] + tall * math.sin(t) * up[k]) for k in range(3))
            for t in turn
        ]
        for e, r in ((p, r0), (q, r1))
    )
    skin = [[low[i], high[i], high[i + 1], low[i + 1]] for i in range(parts)]
    return skin, [[low[-1], high[-1], high[0], low[0]], high[::-1]], low


def tongue(p, q, radius):
    """A tile end like `barrel` in three facets whose back runs out into the roof: it ends at `q`
    as a level edge as wide as the tile. A third fewer triangles, for long eaves far up."""
    n = math.dist(p[:2], q[:2])
    side = ((q[1] - p[1]) / n, (p[0] - q[0]) / n)  # to the right of the way up
    low = [
        (p[0] + r * side[0], p[1] + r * side[1], p[2] + h)
        for r, h in (
            (radius * math.cos(t), radius * math.sin(t))
            for t in (math.pi * i / 3 for i in range(4))
        )
    ]
    right, left = ((q[0] + r * side[0], q[1] + r * side[1], q[2]) for r in (radius, -radius))
    skin = [[low[0], right, low[1]], [low[1], right, left, low[2]], [low[2], left, low[3]]]
    return skin, [[low[3], left, right, low[0]]], low


def row(points, ways, fall, reach, radius, low=None):
    """A row of tile ends: one at each point of the eave, `reach` metres long up a slope of `fall`
    whose way out is given in `ways`. The back end sinks into the roof; with `low`, how far the
    points lie under the roof's face, the tiles are tongues that end just under that face."""
    out = []
    for (s, u, z), (x, y) in zip(points, ways, strict=True):
        sunk = 0.4 * radius if low is None else 0.005 - low
        back = (s - reach * x, u - reach * y, z + reach * fall - sunk)
        if low is None:
            out.append(barrel((s, u, z), back, radius, radius * 0.9))
        else:
            out.append(tongue((s, u, z), back, radius))
    return out


def ends(line, a, b, o, z, fall, tile, reach=0.42, tongues=False):
    """The row of tile ends along the eave of the wall `line` from `a` to `b`, `o` out from it;
    `z` is the roof's height at the eave."""
    n = round((b - a) / tile["pitch"])
    at = [a + (k + 0.5) * (b - a) / n for k in range(n)]
    points = [(*line.at(x, -o), z - tile["low"]) for x in at]
    low = tile["low"] if tongues else None
    return row(points, [line.outward(x) for x in at], fall, reach, tile["radius"], low)


def ridge(points, length, radius, high, slim=0.7, rise=0.04, parts=6):
    """Cap tiles along a hip from its low end, each over the one below, `high` over the hip at its
    low end and `slim` times as wide at the other. Their edges lie in the roof; only the last one
    rises, over the metal at the wall."""
    sunk = 0.3 * radius
    line = [(*p[:2], p[2] - sunk) for p in points]
    legs = [math.dist(p, q) for p, q in zip(line, line[1:], strict=False)]
    whole = sum(legs)
    count = max(1, round(whole / length))

    def at(t):
        for p, q, leg in zip(line, line[1:], legs, strict=False):
            if t <= leg:
                return tuple(a + (b - a) * t / leg for a, b in zip(p, q, strict=True))
            t -= leg
        return line[-1]

    axes = [(at(i * whole / count), at((i + 1.12) * whole / count)) for i in range(count)]
    low, (*top, z) = axes[-1]
    axes[-1] = low, (*top, z + rise)
    tall = (high + sunk) / radius
    return [barrel(p, q, radius, slim * radius, parts, tall) for p, q in axes]


def opened(tile, inner=0.74):
    """A single tile whose low end is open: its round, what else is clay, and the dark inside."""
    skin, (under, *more), end = tile
    middle = [(a + b) / 2 for a, b in zip(end[0], end[-1], strict=True)]
    hole = [tuple(m + inner * (c - m) for c, m in zip(p, middle, strict=True)) for p in end]
    pairs = zip(end, end[1:], hole, hole[1:], strict=False)
    rim = [[p, q, y, x] for p, q, x, y in pairs]
    return skin, [[*under, hole[0], hole[-1]], *more, *rim], hole


def pipe(points, radius, sides=10):
    """A round pipe through the points, with a mitre at each: (its round, both ends)."""
    (x, y, _), turn = _way(*points[:2]), [2 * math.pi * i / sides for i in range(sides)]
    n = math.hypot(x, y)
    across = (1.0, 0.0) if n < 1e-6 else (y / n, -x / n)
    return _tube(points, [(radius * math.cos(t), radius * math.sin(t)) for t in turn], across)


def square_pipe(points, wide, across, deep=None):
    """A square pipe through the points, with a mitre at each and two sides parallel to the
    direction `across` in plan: its faces. It starts upright. With `deep` it is that much the
    other way."""
    h, d = wide / 2, (deep or wide) / 2
    skin, ends = _tube(points, [(-h, -d), (h, -d), (h, d), (-h, d)], across)
    return [*skin, *ends]


def _way(p, q):
    return [(b - a) / math.dist(p, q) for a, b in zip(p, q, strict=True)]


def _tube(points, outline, across):
    """What carries `outline`, points in the plane across the first leg, along the points: (the
    sides, both ends). The outline's first axis is level and points `across`."""
    ways, sides = [_way(p, q) for p, q in zip(points, points[1:], strict=False)], len(outline)
    (x, y, z), a = ways[0], (*across, 0.0)
    b = (y * a[2] - z * a[1], z * a[0] - x * a[2], x * a[1] - y * a[0])
    ring = [[c * i + d * j for i, j in zip(a, b, strict=True)] for c, d in outline]
    rings = [ring]
    for d, e in zip(ways, ways[1:], strict=False):
        n = [i + j for i, j in zip(d, e, strict=True)]
        dn, joint = _dot(d, n), []
        for c in ring:
            k = _dot(c, n) / dn
            joint.append([i - k * j for i, j in zip(c, d, strict=True)])
        rings.append(joint)
        ring = [[i - _dot(c, e) * j for i, j in zip(c, e, strict=True)] for c in joint]
    rings.append(ring)
    at = [
        [tuple(i + j for i, j in zip(p, c, strict=True)) for c in r]
        for p, r in zip(points, rings, strict=True)
    ]
    skin = [
        [low[i], low[(i + 1) % sides], high[(i + 1) % sides], high[i]]
        for low, high in zip(at, at[1:], strict=False)
        for i in range(sides)
    ]
    return skin, [at[0][::-1], at[-1]]


def _dot(p, q):
    return sum(a * b for a, b in zip(p, q, strict=True))


def rounded(points, bend=0.06):
    """The points of a pipe with each corner taken in three steps."""
    out = [points[0]]
    for a, p, c in zip(points, points[1:], points[2:], strict=False):
        q, r = (
            tuple(i + (j - i) * bend / math.dist(p, e) for i, j in zip(p, e, strict=True))
            for e in (a, c)
        )
        mid = tuple(0.25 * i + 0.5 * j + 0.25 * k for i, j, k in zip(q, p, r, strict=True))
        out += [q, mid, r]
    return [*out, points[-1]]


def boards(r):
    """The profiles of the soffit, the fascia and the gutter of a roof with the numbers `r`."""
    z, f, (g0, g1), lip = r["soffit"], r["fascia_out"], r["gutter"]["z"], r["gutter"]["out"]
    soffit = [(-0.25, z), (f - 0.04, z), (f - 0.04, z + 0.11), (-0.25, z + 0.11)]
    board = [(f - 0.04, z - 0.01), (f, z - 0.01), (f, g1), (f - 0.04, g1)]
    gutter = [
        (f + 0.004, g1), (f + 0.004, g0 + 0.03), (f + 0.03, g0), (lip - 0.04, g0),
        (lip, g0 + 0.04), (lip, g1), (lip - 0.012, g1), (lip - 0.012, g0 + 0.045),
        (lip - 0.045, g0 + 0.012), (f + 0.035, g0 + 0.012), (f + 0.016, g0 + 0.035),
        (f + 0.016, g1),
    ]  # fmt: skip
    return soffit, board, gutter


def along(runs, level, step):
    """The path on the walls over a roof: `runs` are (line, a, b) one after the other, `level` the
    roof's height at a point, `step` the longest straight piece."""
    points, ways = [runs[0][0].at(runs[0][1])], []
    for line, a, b in runs:
        more = steps(a, b, step)[1:]
        points += [line.at(x) for x in more]
        ways += [line.outward(0)] * len(more)
    return bend(points, ways, [level(q) for q in points])


def flash(runs, level, z0, z1, out, step=0.8):
    """A strip on those walls, from `z0` to `z1` over the tiles, `out` proud of the wall."""
    ring = [(-0.03, z0), (out, z0), (out, z1), (-0.03, z1)]
    return sweep(along(runs, level, step), ring)


def apron(runs, level, reach, step=0.8):
    """The flat metal at the foot of such a strip: it lies on the tiles, `reach` out."""
    ring = [(-0.03, -0.12), (reach, -0.02), (reach, 0.03), (-0.03, 0.03)]

    def lies(entry, o, z):
        p = out(entry, o)[:2]
        return *p, level(p) + z

    return tube([[lies(e, *q) for q in ring] for e in along(runs, level, step)])


def bracket(line, a, wide, profile):
    """An arm under the eave: the ring `profile` of (o, z), `o` out from the wall, `wide` across."""

    def side(x):
        return [(*line.at(x, -o), z) for o, z in profile]

    left, right, n = side(a - wide / 2), side(a + wide / 2), len(profile)
    faces = [[left[j], right[j], right[(j + 1) % n], left[(j + 1) % n]] for j in range(n)]
    return [*faces, left, right[::-1]]
