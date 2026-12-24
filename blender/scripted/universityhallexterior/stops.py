"""The stops of the cut corners: a pavilion's corners are cut off at a slant, and a little over the
base of cut stones the cut runs out in a hollow curve into a square corner. Pure."""

import math

PARTS = 8  # of the curve


def stop(v, _plan):
    """What fills one cut corner up. `corner` is the square corner, `cut` the two ends of the
    slanted wall from left to right as seen, all as (s, u). `z` are three heights: the foot, where
    the cut begins and where it has its whole width; between those it is a quarter of an ellipse."""
    c, (p, q), (foot, low, high) = v["corner"], v["cut"], v["z"]
    left, right = [], []
    for i in range(PARTS + 1):
        t = math.pi / 2 * i / PARTS
        z = low + (high - low) * (1 - math.cos(t))
        for way, end in ((left, p), (right, q)):
            way.append((*(a + math.sin(t) * (b - a) for a, b in zip(c, end, strict=True)), z))
    # the back stands in the wall behind the slant, not on its face
    back = [(a + b) / 2 + 0.15 * ((a + b) / 2 - e) for a, b, e in zip(p, q, c, strict=True)]
    foot = [(*xy, foot) for xy in (p, c, q, back)]
    top = [left[-1], right[-1], (*back, high)]
    hollow = [[left[0], right[1], left[1]]]
    hollow += [[left[i], right[i], right[i + 1], left[i + 1]] for i in range(1, PARTS)]
    flat = [
        foot[::-1],
        top,
        [foot[0], foot[1], *left],
        [foot[1], foot[2], *reversed(right)],
        [foot[3], foot[0], top[0], top[2]],
        [foot[2], foot[3], top[2], top[1]],
    ]
    return {"round " + v["what"]: hollow, v["what"]: flat}
