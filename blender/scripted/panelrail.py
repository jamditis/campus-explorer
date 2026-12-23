"""The maroon panel rail of the Kasser Theater's terrace and its court, as the drone photos of
December 2020 show it: square posts, a top rail, a second rail a hand under it, a third over the
wall, and in each bay thin bars that climb from both posts to a thin upright in the middle.
Pure: the bars as lines, tested in tests/py/test_panelrail.py; `details.rail` and the terrace's
model.py make the meshes.
"""

import math

POST, MID, BAR, PITCH = 0.06, 0.026, 0.018, 0.11  # the members, and how far apart the thin bars
TOP, LOW = 0.045, 0.032  # how thick the top rail is, and the other two
SECOND, BOTTOM = 0.14, 0.1  # how far the second is under the top, and the last over the wall
SPAN = 1.12  # from post to post, metres, at most


def climb(a, b, z0, z1):
    """The thin bars of half a bay between two distances along the rail and two heights: parallel
    to the diagonal that climbs from `a` to `b`."""
    run = abs(b - a)
    rise, n, out = (z1 - z0) / run, math.ceil(run / PITCH), []
    for i in range(-n + 1, n):
        x0, x1 = max(0.0, i * PITCH), min(run, run + i * PITCH)
        if x1 - x0 < 0.04:
            continue
        way = 1 if b > a else -1
        lo, hi = (z0 + (x - i * PITCH) * rise for x in (x0, x1))
        out.append(((a + way * x0, lo), (a + way * x1, hi)))
    return out


def bay(p, q, z0, z1, height):
    """All of a bay but its posts, as (from, to, thickness): from the post at `p` to the one at
    `q`, on a wall that stands at `z0` under the first and at `z1` under the second."""
    long = math.dist(p[:2], q[:2])
    at = lambda d, h: (  # noqa: E731
        p[0] + (q[0] - p[0]) * d / long,
        p[1] + (q[1] - p[1]) * d / long,
        z0 + (z1 - z0) * d / long + h,
    )
    second = height - SECOND
    out = [(at(0, height - TOP / 2), at(long, height - TOP / 2), TOP)]
    out += [(at(0, h), at(long, h), LOW) for h in (second, BOTTOM)]
    out.append((at(long / 2, BOTTOM), at(long / 2, second), MID))
    for post in (POST / 2, long - POST / 2):
        bars = climb(post, long / 2, BOTTOM, second)
        out += [(at(*a), at(*b), BAR) for a, b in bars]
    return out
