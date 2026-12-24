"""A metal rail of upright bars between two level bars, with posts, along any line of points on the
ground, up a stair as well. Pure; faces are rings of (s, u, z) that look out.

`n` holds the numbers: `top` over the ground, `foot` of the lower bar, `step` between the bars,
`bar`, `post` and `rail` (width, height) in cross-section, and `posts`, the distance between posts.
"""

import math
from itertools import pairwise

from . import blocks, masonry


def rail(points, n):
    out, walk, z = [], [p[:2] for p in points], [p[2] for p in points]
    (w, h), top, foot = n["rail"], n["top"], n["foot"]
    for wide, z0, z1 in ((w, top - h, top), (0.7 * w, foot, foot + 0.6 * h)):
        profile = [(-wide / 2, z0), (wide / 2, z0), (wide / 2, z1), (-wide / 2, z1)]
        out += blocks.strip(walk, profile, z)
    for k, (p, q) in enumerate(pairwise(points)):
        long = math.dist(p[:2], q[:2])
        posts = max(1, round(long / n["posts"]))
        for i in range(posts + 1):
            if i or not k:  # the last post of one stretch is the first of the next
                x, y, g = _on(p, q, _clear(i / posts, long, n["post"], k, len(points)))
                out += _bar((x, y), p, q, n["post"], (g - 0.03, g + top - h / 2))
            if i == posts:
                break
            count = max(1, round(long / posts / n["step"]))
            for j in range(1, count):
                x, y, g = _on(p, q, (i + j / count) / posts)
                out += _bar((x, y), p, q, n["bar"], (g + foot + 0.014, g + top - 0.014))
    return out


def _clear(t, long, wide, k, count):
    """The first and the last post stand whole under the ends of the rail."""
    e = 0.5 * wide / long
    if k == 0 and t == 0:
        return e
    return 1 - e if k == count - 2 and t == 1 else t


def _on(p, q, t):
    return [a + (b - a) * t for a, b in zip(p, q, strict=True)]


def _bar(at, p, q, wide, z):
    """An upright bar with two sides along the rail."""
    n = 2 * math.dist(p[:2], q[:2]) / wide
    x, y = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    ring = [(at[0] + i * x - j * y, at[1] + i * y + j * x)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]  # fmt: skip
    return masonry.prism(ring, *z)
