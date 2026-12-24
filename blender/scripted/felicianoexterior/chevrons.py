"""The terrace rail of the Feliciano School of Business: posts, three level bars, and between two
posts a thin upright from which slanting bars fall to both sides. Pure."""

import math
from itertools import pairwise

from facade.lines import steps
from facade.masonry import block


def rail(line, posts, z, n):
    """The rail along `line` with its posts at the places `posts`, standing on the height `z`."""
    (low, high), out, half = n["bars"], [], n["post"] / 2
    for a in posts:
        out += block(line, (a - half, a + half), (-half, half), (z - 0.02, z + n["top"] - 0.01))
    ends = posts[0] - n["past"][0], posts[-1] + n["past"][1]
    levels = [(n["top"] - 0.03, n["top"], 0.022), (high, high + 0.025, 0.014),
              (low - 0.025, low, 0.014)]  # fmt: skip
    for z0, z1, deep in levels:
        out += block(line, ends, (-deep, deep), (z + z0, z + z1))
    for a0, a1 in pairwise(posts):
        mid, t = (a0 + a1) / 2, n["thin"] / 2
        between = z + low - 0.01, z + high + 0.01
        out += block(line, (mid - t, mid + t), (-t, t), between)
        out += slants(line, a0 + half, mid - t, between, n)
        out += slants(line, a1 - half, mid + t, between, n)
    return out


def slants(line, foot, head, z, n):
    """Parallel bars that rise from the post at `foot` toward the upright at `head`."""
    way, long, fall = math.copysign(1, head - foot), abs(head - foot), n["rise"]
    reach, out = (z[1] - z[0]) / fall, []
    count = round((long + reach) / n["step"])
    for start in steps(-reach, long, (long + reach) / count)[1:-1]:
        x0, x1 = max(0.0, start), min(long, start + reach)
        ends = [(foot + way * x, z[0] + (x - start) * fall) for x in (x0, x1)]
        out += stick(line, *ends, n["thin"] / 2)
    return out


def stick(line, p, q, r):
    """A thin three-sided bar between two points (a, z) in the plane of the rail."""
    k = r / math.dist(p, q)
    x, y = (p[1] - q[1]) * k, (q[0] - p[0]) * k
    edges = [(x, y, -r / 2), (-x, -y, -r / 2), (0.0, 0.0, r)]
    low, high = ([(*line.at(a + i, d), z + j) for i, j, d in edges] for a, z in (p, q))
    sides = [[low[i - 1], low[i], high[i], high[i - 1]] for i in range(3)]
    return [low[::-1], high, *sides]
