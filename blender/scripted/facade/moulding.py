"""A moulding that follows a line drawn on a wall: the coping of a curved gable, the band round an
arch or a panel. Pure; faces are rings of (s, u, z) that look out."""

import math
from itertools import pairwise

from .lines import mitre


def along(line, path, profile, closed=False):
    """A closed solid along `path`, points (a, z) on the wall with the moulding's outer side on
    the left: over a gable or an arch from its left foot to the right. `profile` is an
    anticlockwise ring of (d, e): d into the wall, e out from the path. With `closed` the path runs
    round, clockwise."""
    ends = [path[-1], *path, path[0]] if closed else [path[0], *path, path[-1]]
    rows = []
    for p, q, r in zip(ends, path, ends[2:], strict=False):
        m, n = _left(p, q), _left(q, r)
        a, z = mitre(m or n, n or m) if closed or (m and n) else (m or n)
        rows.append([(*line.at(q[0] + e * a, d), q[1] + e * z) for d, e in profile])
    k = len(profile)
    pairs = pairwise([*rows, rows[0]] if closed else rows)
    skin = [[a[j], a[(j + 1) % k], b[(j + 1) % k], b[j]] for a, b in pairs for j in range(k)]
    return skin if closed else [*skin, rows[0][::-1], rows[-1]]


def _left(p, q):
    n = math.dist(p, q)
    return ((p[1] - q[1]) / n, (q[0] - p[0]) / n) if n else None
