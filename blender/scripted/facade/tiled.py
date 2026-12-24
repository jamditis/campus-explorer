"""A tiled roof that runs round a building between two rows of points: its eave below and its crest
above, corner for corner. Round clay tiles show where one sees them, at the eave and on the hips.

Pure. The points go from left to right as seen from outside; faces are rings of (s, u, z) that look
out. `t` holds the numbers: pitch, radius, low, out and reach of the tile ends (russhall/slopes.py),
and `cap`, the length, radius and height of the tiles on the hips and, for a roof far up, in how
many `parts` the round of each is drawn (6).
"""

import math

from russhall import slopes

from . import blocks, lowroof


def planes(eave, crest):
    """The roof's faces, one for each side; where two crest points are one, a triangle."""
    out = []
    for p, q, t, r in zip(eave, eave[1:], crest[1:], crest, strict=False):
        out.append([p, q, t] if t == r else [p, q, t, r])
    return out


def fall(p, q, r):
    """How steep a side from `p` to `q` is that rises to `r`."""
    way = blocks.side([p[:2], q[:2]], 0)[0]
    return (r[2] - p[2]) / way.reach(r[:2])[1]


def roof(eave, crest, t, hips, thick=0.06, bare=()):
    """[(material key, faces), ...]: the tiles on their board, the tile ends along the eave and the
    round tiles on the hips. `hips` are the places of the corners where two sides meet in a hip,
    `bare` the sides without tile ends."""
    return laid(planes(eave, crest), [(eave[k], crest[k]) for k in hips], t, thick, bare)


def laid(tops, hips, t, thick=0.06, bare=()):
    """The same for slopes of any outline: each begins with its eave, from left to right as seen
    from outside. `hips` are pairs of points, the foot and the head of each."""
    under, edges = slopes.slab(tops, thick)
    ends, caps, feet = [], [], {tuple(foot) for foot, _ in hips}
    for k, (p, q, *_, r) in enumerate(tops):
        if k in bare:
            continue
        line, long = blocks.side([p[:2], q[:2]], 0)
        near = tuple(p) in feet, tuple(q) in feet
        ends += slopes.tile_ends(line, 0, long, p[2], fall(p, q, r), t, hips=near)
    c = t["cap"]
    for foot, head in hips:
        parts = c.get("parts", 6)
        caps += lowroof.ridge([foot, head], c["length"], c["radius"], c["high"], parts=parts)
    return [
        ("tile", tops),
        ("shade", [*under, *edges]),
        *slopes.clay(ends),
        *slopes.clay(caps, "tile"),
    ]


def crown(points, t):
    """Round tiles along a level crest or a ridge."""
    c, caps = t["cap"], []
    size, how = (c["length"], c["radius"], c["high"]), {"rise": 0.0, "parts": c.get("parts", 6)}
    for p, q in zip(points, points[1:], strict=False):
        if math.dist(p, q) > c["length"]:
            caps += lowroof.ridge([p, q], *size, **how)
    return slopes.clay(caps, "tile")
