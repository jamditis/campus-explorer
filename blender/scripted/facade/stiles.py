"""Clay S tiles as real tiles, course over course, for roofs and copings that one walks up to. Pure;
faces are rings of (s, u, z) that look out.

A slope counts `a` along its eave to the right as seen from outside, `d` up the slope and `h` square
to it. A *limit* is a line of (a, d) points that cuts the tiles: a hip, a valley or a gable's edge.
"""

import math
from itertools import pairwise

LAP = 0.035  # m a course reaches under the next one
NONE = 1e-6


class Slope:
    """The plane that rises from the line of an eave at the height z by `fall` metres a metre."""

    def __init__(self, line, z, fall):
        self.line, self.z = line, z
        n = math.hypot(1, fall)
        self.level, self.rise = 1 / n, fall / n

    def at(self, a, d, h=0.0):
        into = d * self.level - h * self.rise
        return (*self.line.at(a, into), self.z + d * self.rise + h * self.level)


def profile(tile, a0, a1):
    """The upper side of a row of tiles from a0 to a1 as points (a, h). `tile` holds the `pitch`,
    the `shape` of one tile as such points from its left edge, which starts and ends low, and where
    the `first` tile begins. An S tile rises steeply at its left edge, where it laps over the pan of
    its neighbour, and runs out into its own pan on the right."""
    pitch, one, start = tile["pitch"], tile["shape"], tile["first"]
    k = math.floor((a0 - start) / pitch) - 1
    points = []
    while start + k * pitch < a1 + pitch:
        points += [(start + k * pitch + a, h) for a, h in one]
        k += 1

    def height(x):
        for (a, h), (b, g) in pairwise(points):
            if a <= x <= b:
                return h + (g - h) * (x - a) / (b - a)
        raise ValueError(x)

    inside = [(a, h) for a, h in points if a0 + 1e-3 < a < a1 - 1e-3]
    return [(a0, height(a0)), *inside, (a1, height(a1))]


def _on(limit, x):
    for (a, d), (b, e) in pairwise(limit):
        if a <= x <= b:
            return d + (e - d) * (x - a) / (b - a)
    return limit[0][1] if x < limit[0][0] else limit[-1][1]


def _stations(points, lines):
    """The points with those added where two of the lines, functions of a, cross."""
    out = [points[0]]
    for (a, h), (b, g) in pairwise(points):
        cuts = set()
        for i, f in enumerate(lines):
            for k in lines[i + 1 :]:
                x, y = f(a) - k(a), f(b) - k(b)
                if x * y < 0:
                    cuts.add(round(x / (x - y), 9))
        out += [(a + t * (b - a), h + t * (g - h)) for t in sorted(cuts) if NONE < t < 1 - NONE]
        out.append((b, g))
    return out


def course(slope, points, span, lift, foot, limits=(None, None)):
    """One course of tiles as a closed solid between two distances `span` up the slope, `lift`
    higher at its low end than at its top. `foot` is the height of its flat underside, or
    ("open", t) for tiles t thick that show their hollows. Returns (upper side, the rest)."""
    lo, hi = span
    low = (lambda x: max(lo, _on(limits[0], x))) if limits[0] else lambda _: lo
    top = (lambda x: min(hi, _on(limits[1], x))) if limits[1] else lambda _: hi
    lines = [lambda _: lo, lambda _: hi]
    for limit in limits:
        if limit:
            inside = [a for a, _ in limit if points[0][0] < a < points[-1][0]]
            points = sorted({*points, *((a, _at(points, a)) for a in inside)})
            lines.append(lambda x, limit=limit: _on(limit, x))
    rows = []
    for a, h in _stations(points, lines):
        d0, d1 = low(a), top(a)
        d1 = max(d0, d1)

        def over(d, h=h):
            return h + lift * (hi - d) / (hi - lo)

        def under(d, over=over):
            return over(d) - foot[1] if isinstance(foot, tuple) else foot

        ends = [(d0, under(d0)), (d1, under(d1)), (d1, over(d1)), (d0, over(d0))]
        rows.append((d1 - d0 > 1e-4, [slope.at(a, d, g) for d, g in ends]))
    skin, rest = [], []

    def add(into, *ring):
        ring = [
            p for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True) if math.dist(p, q) > NONE
        ]
        if len(ring) > 2:
            into.append(ring)

    for k, ((full, p), (more, q)) in enumerate(pairwise(rows)):
        if not full and not more:
            continue
        add(skin, p[3], q[3], q[2], p[2])
        add(rest, p[1], q[1], q[0], p[0])
        add(rest, p[0], q[0], q[3], p[3])
        add(rest, q[1], p[1], p[2], q[2])
        if full and k == 0:
            add(rest, p[1], p[0], p[3], p[2])
        if more and k == len(rows) - 2:
            add(rest, q[0], q[1], q[2], q[3])
    return skin, rest


def _at(points, x):
    for (a, h), (b, g) in pairwise(points):
        if a <= x <= b:
            return h + (g - h) * (x - a) / (b - a)
    return points[0][1] if x < points[0][0] else points[-1][1]


def field(slope, tile, a, up, limits=(None, None)):
    """All courses of a slope from its eave to `up` along it, between two values of `a`. The lowest
    shows its hollows. Returns (upper sides, the rest)."""
    points, d, skin, rest = profile(tile, *a), 0.0, [], []
    while d < up - 0.05:
        end = min(up, d + tile["show"] + LAP)
        foot = -0.004 if d else ("open", tile["thick"])
        made = course(slope, points, (d, end), tile["step"], foot, limits)
        skin, rest, d = skin + made[0], rest + made[1], d + tile["show"]
    return skin, rest
