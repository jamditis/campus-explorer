"""A wall that bulges out on a true circle, with windows, bases and joints at depths of their own.

Pure. Along such a wall the place is a bearing in degrees that grows to the right as seen from
outside, the way `lines.heading` turns: from +s toward +u. `d` goes into the wall and `z` up. The
patches are those of relief.py with bearings in place of `a`; the wall is cut into upright strips
that are narrow enough to pass for round. Faces are rings of (s, u, z) that look out.
"""

import math
from itertools import pairwise

from .lines import steps


class Bow:
    """The face of a round wall about `centre`, seen from outside."""

    def __init__(self, centre, radius):
        self.centre, self.radius = tuple(centre), radius

    def at(self, degrees, d=0.0):
        turn, r = math.radians(degrees), self.radius - d
        return self.centre[0] + r * math.cos(turn), self.centre[1] + r * math.sin(turn)

    def points(self, first, last, most=3.0, marks=()):
        """The bearings from `first` to `last`, no more than `most` apart, with those in `marks`."""
        low, high = sorted((first, last))
        stops = sorted({low, high, *(m for m in marks if low < m < high)})
        out = [v for a, b in zip(stops, stops[1:], strict=False) for v in steps(a, b, most)[:-1]]
        return [*out, high] if first < last else [high, *out[::-1]]


def skin(bow, bearings, z, patches, face="wall"):
    """The skin over `bearings`, which grow, between two heights: {what: [ring]}. Where what lies
    side by side has different depths, the piece that stands further out has the side between. The
    keys of round faces start with "round "; the sides of openings are flat."""
    heights = sorted({*z, *(h for p in patches for h in p.z if z[0] < h < z[1])})

    def kind(b, h):
        for p in reversed(patches):
            if p.covers(b, h):
                return p.d, p.what
        return 0.0, face

    columns = [
        _runs([(h, k, kind((b + c) / 2, (h + k) / 2)) for h, k in pairwise(heights)])
        for b, c in pairwise(bearings)
    ]
    # what meets on each upright line: the heights of all corners there, and the depths at each
    lines = [
        sorted({h for column in columns[max(i - 1, 0) : i + 1] for r in column for h in r[:2]})
        for i in range(len(bearings))
    ]
    met = {
        (i, h): {r[2][0] for c in columns[max(i - 1, 0) : i + 1] for r in c if r[0] <= h <= r[1]}
        for i, stops in enumerate(lines)
        for h in stops
    }
    out = {}

    def way(i, h, d, e):
        """The points at one corner from the depth d to e, the first without the last."""
        between = sorted((v for v in met[i, h] if min(d, e) < v < max(d, e)), reverse=d > e)
        return [(*bow.at(bearings[i], v), h) for v in (d, *between)]

    def step(d, e, what, other, *sides):
        """The side between two depths, the way round as for what stands further out."""
        ring = [q for i, h, x, y in sides for q in way(i, h, x, y)]
        out.setdefault(what if d < e else other, []).append(ring)

    for i, column in enumerate(columns):
        for h, k, (d, what) in column:
            right = [(*bow.at(bearings[i + 1], d), v) for v in lines[i + 1] if h <= v <= k]
            left = [(*bow.at(bearings[i], d), v) for v in lines[i] if h <= v <= k]
            out.setdefault("round " + what, []).append([*right, *left[::-1]])
        for (_, k, (d, what)), (_, _, (e, other)) in pairwise(column):
            if d != e:
                ring = (i, k, d, d), (i + 1, k, d, e), (i + 1, k, e, e), (i, k, e, d)
                step(d, e, what, other, *ring)
        if i + 1 == len(columns):
            break
        for h, k in pairwise(lines[i + 1]):
            (d, what), (e, other) = (
                next(r[2] for r in c if r[0] <= h and k <= r[1]) for c in (column, columns[i + 1])
            )
            if d != e:
                j = i + 1
                step(d, e, what, other, (j, h, d, e), (j, h, e, e), (j, k, e, d), (j, k, d, d))
    return out


def _runs(cells):
    """Cells of one kind that stand on each other, as one."""
    out = []
    for h, k, kind in cells:
        if out and out[-1][2] == kind:
            out[-1] = out[-1][0], k, kind
        else:
            out.append((h, k, kind))
    return out
