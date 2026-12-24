"""What stands round the seats: the lanterns and the rail of the concourse, a tall pole behind it,
and at the outfield end of the third-base side the terrace's white fence and black rail.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs east and u north.
"""

from itertools import pairwise

from facade import blocks

from . import seats
from .shapes import post


def lantern(at, z, n):
    """A black post with a lantern under a wide cap; `n` has the heights and radii of its parts."""
    foot, neck, brim, tip = (z + h for h in n["z"])
    pole, wide, top = n["radius"]
    black = post(at, pole, (foot, neck + 0.02), 6) + post(at, (wide, top), (brim, tip), 6)
    return black, post(at, (pole * 2, wide * 0.7), (neck, brim + 0.01), 6)


def fence(points, n, end=True):
    """A white fence of level panels that step down with the ground: a solid board with a row of
    bars over it between square posts. A point is [s, u, the panel's top, its foot]; `end` puts a
    post at the last one."""
    out, half, last = [], n["post"] / 2, None
    for (s0, u0, top, foot), (s1, u1, *_) in pairwise(points):
        long = ((s1 - s0) ** 2 + (u1 - u0) ** 2) ** 0.5
        e, w = ((s1 - s0) / long, (u1 - u0) / long), n["thick"] / 2

        def box(a, z, w=w, at=(s0, u0), e=e):
            ring = [(a[0], -w), (a[1], -w), (a[1], w), (a[0], w)]
            ring = [(at[0] + x * e[0] - y * e[1], at[1] + x * e[1] + y * e[0]) for x, y in ring]
            low, high = ([(*q, h) for q in ring] for h in z)
            sides = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
            return [low[::-1], high, *sides]

        inner = half - 0.01, long - half + 0.01
        out += box(inner, (foot, top - n["open"])) + box(inner, (top - 0.06, top))
        count = round(long / n["step"])
        for i in range(1, count):
            a = i * long / count
            out += box((a - w, a + w), (top - n["open"] - 0.01, top - 0.05))
        high = max(top, last or top) + 0.12
        out += box((-half, half), (foot, high), half)
        last = top
    if not end:
        return out  # the next run begins with the post
    s, u, top, foot = points[-1]
    out += blocks.box((s - half, s + half), (u - half, u + half), (foot, top + 0.12))
    return out


def parts(p):
    if p["name"] == "Terrace":
        rail = [f for line in p["guards"] for f in seats.guard(line, seats.SIZES["guard"])]
        a, b = p["inferred"]
        line, n = p["fence"], p["sizes"]
        white = fence(line[: a + 1], n, False) + fence(line[b:], n)
        west = fence(line[a : b + 1], n, False)
        return [
            ("", [("white", white), ("black", rail)], []),
            ("_west_UNVERIFIED", [("white", west)], []),
        ]
    black, lens = [], []
    for s, u in p["lanterns"]:
        a, b = lantern((s, u), p["level"], p["lantern"])
        black, lens = black + a, lens + b
    s, u, foot, top, r0, r1 = p["pole"]
    made = [("black", black), ("lens", lens), ("timber", post((s, u), (r0, r1), (foot, top)))]
    edge = [(*q, p["level"]) for q in p["edge"]]
    return [("", made, seats.tubes(edge, seats.SIZES["rail"], "black"))]
