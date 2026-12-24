"""The two concrete landings at the slab's west doors with their steps and black rails. Pure;
`parts` as in slab.py, the numbers are in stoops.json."""

import math
from itertools import pairwise

from facade import blocks


def _steps(t):
    """The landing and its flight as one body whose outline seen from the side has the steps."""
    s0, s1 = t["landing"]
    n, foot = t["risers"], t["foot"]
    rise = (t["top"] - t["ground"]) / n
    ring = [(s0, foot), (s1 + (n - 1) * t["tread"], foot)]
    for k in range(n - 1, 0, -1):
        z = t["top"] - k * rise
        ring += [(s1 + k * t["tread"], z), (s1 + (k - 1) * t["tread"], z)]
    ring += [(s1, t["top"]), (s0, t["top"])]
    return ring


def solid(ring, u):
    """The outline (s, z) as a closed body between two values of u."""
    u0, u1 = u
    faces = []
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        faces.append([_p(p, u0), _p(p, u1), _p(q, u1), _p(q, u0)])
    return [*faces, [_p(q, u0) for q in ring], [_p(q, u1) for q in reversed(ring)]]


def _p(q, u):
    return q[0], u, q[1]


def _on(way, s):
    """The point of a way at the place `s`."""
    for p, q in pairwise(way):
        if p[0] <= s <= q[0]:
            t = (s - p[0]) / (q[0] - p[0])
            return tuple(a + t * (b - a) for a, b in zip(p, q, strict=True))
    raise ValueError(f"no point at {s}")


def _grip(way, s, r):
    """The lower handrail of a flight: it starts in a loop before the post at `s` and follows the
    guard to its end."""
    out, foot = r["loop"]
    post, high = _on(way, s), r["high"] - r["grip"]
    before = (post[0] - out, post[1], post[2])
    line = [before, *(p for p in way if p[0] > s)]
    line = [(*post[:2], post[2] + foot), (*before[:2], before[2] + foot)] + [
        (*p[:2], p[2] + high) for p in line
    ]
    return [("iron", 0.8 * r["rod"], p, q) for p, q in pairwise(line)]


def _hand(t, r):
    """The handrail at the wall over a flight, on a bracket near each end of its slope."""
    rods = _grip([tuple(p) for p in t["way"]], t["grip"], r)
    p, q = rods[-1][2:]
    for k in (0.1, 0.9):
        s, u, z = (a + k * (b - a) for a, b in zip(p, q, strict=True))
        rods.append(("iron", 0.6 * r["rod"], (s, u, z), (s, t["wall"], z)))
    return rods


def guard(t, r):
    """A guard along the points of its `way` (s, u, floor): two rails, `posts` at places along s
    and bars between."""
    way, rods = [tuple(p) for p in t["way"]], []
    for p, q in pairwise(way):
        for h in (r["low"], r["high"]):
            rods.append(("iron", r["rod"], (*p[:2], p[2] + h), (*q[:2], q[2] + h)))
        n = max(2, round(math.dist(p[:2], q[:2]) / r["pitch"]))
        for k in range(1, n):
            s, u, z = (a + (b - a) * k / n for a, b in zip(p, q, strict=True))
            rods.append(("iron", r["bar"], (s, u, z + r["low"]), (s, u, z + r["high"])))
    for s, u, z in (_on(way, s) for s in t["posts"]):
        rods.append(("iron", r["rod"] * 1.25, (s, u, z - 0.05), (s, u, z + r["high"])))
    return rods + (_grip(way, t["grip"], r) if "grip" in t else [])


def parts(p):
    out = []
    for t in p["stoops"]:
        pieces, rods = [("stoop", solid(_steps(t), t["u"]))], []
        if "inner" in t:
            q = t["inner"]
            pieces.append(("stoop", blocks.box(q["s"], q["u"], q["z"])))
        r = p["rail"] | t.get("rail", {})
        for rail in t["rails"]:
            rods += guard(rail, r)
        rods += _hand(t["hand"], r)
        out.append((t["label"], pieces, rods))
    return out
