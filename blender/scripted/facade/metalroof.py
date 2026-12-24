"""Hipped sheet metal roofs with standing seams, and what goes with them: caps on hips and ridges,
snow rails, a gutter on a boxed eave with a level soffit, brackets under it. Pure; faces are rings
of (s, u, z) that look out.

`rect` is the outline of a roof at its lip, (s0, s1, u0, u1), and `q` its rise per metre.
"""

import math

from . import blocks, lowroof, seams

SHEET = 0.06  # m, how thick the roof's own body is at the lip


def hip(rect, z, q):
    """The four planes of a hipped roof whose lip lies at the level `z`: [front (toward -u), right,
    back, left]. The ridge runs along the longer side; over a square the planes meet in a point."""
    s0, s1, u0, u1 = rect
    half = min(s1 - s0, u1 - u0) / 2
    along = s1 - s0 > u1 - u0
    if along:
        a, b = (s0 + half, u0 + half), (s1 - half, u0 + half)
    else:
        a, b = (s0 + half, u0 + half), (s0 + half, u1 - half)
    a, b = (*a, z + q * half), (*b, z + q * half)
    p, r, t, v = ((s0, u0, z), (s1, u0, z), (s1, u1, z), (s0, u1, z))
    if abs(s1 - s0 - u1 + u0) < 1e-6:
        return [[p, r, a], [r, t, a], [t, v, a], [v, p, a]]
    if along:
        return [[p, r, b, a], [r, t, b], [t, v, a, b], [v, p, a]]
    return [[p, r, a], [r, t, b, a], [t, v, b], [v, p, a, b]]


def hips(planes):
    """The lines where the planes of one roof meet over its lip, each once: hips and ridge."""
    low = min(p[2] for ring in planes for p in ring)
    seen, out = set(), []
    for ring in planes:
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            key = frozenset(tuple(round(c, 4) for c in v) for v in (p, q))
            if key in seen:
                out.append((p, q) if p[2] <= q[2] else (q, p))
            seen.add(key)
    return [(p, q) for p, q in out if max(p[2], q[2]) > low + 1e-6]


def clipped(ring, axis, value, sign):
    """What is left of a flat face where `sign` * (its coordinate - `value`) is positive."""
    out = []
    for p, q in zip(ring, [*ring[1:], *ring[:1]], strict=True):
        a, b = sign * (p[axis] - value), sign * (q[axis] - value)
        if a >= 0:
            out.append(p)
        if (a > 0 > b) or (a < 0 < b):
            t = a / (a - b)
            out.append(tuple(x + t * (y - x) for x, y in zip(p, q, strict=True)))
    return out if len(out) > 2 else []


def cap(p, q, wide, high, deep=0.09, past=(0.0, 0.0)):
    """A flat-topped cap along the line from p to q, `high` over it, its sides `deep` in the roof;
    it runs `past` both ends."""
    long = math.dist(p, q)
    way = [(b - a) / long for a, b in zip(p, q, strict=True)]
    p = [a - past[0] * w for a, w in zip(p, way, strict=True)]
    q = [a + past[1] * w for a, w in zip(q, way, strict=True)]
    level = math.hypot(way[0], way[1])
    across = (way[1] / level, -way[0] / level, 0.0)  # to the right of the way
    up = (-way[0] * way[2] / level, -way[1] * way[2] / level, level)
    rows = [
        [
            tuple(v[i] + x * across[i] + h * up[i] for i in range(3))
            for x, h in ((-wide / 2, -deep), (wide / 2, -deep), (wide / 2, high), (-wide / 2, high))
        ]
        for v in (p, q)
    ]
    return _oriented(lowroof.tube(rows))


def _oriented(faces):
    """The faces of a closed body, turned to look out if they look in."""
    at = faces[0][0]
    size = 0.0
    for ring in faces:
        a = [x - y for x, y in zip(ring[0], at, strict=True)]
        for i in range(1, len(ring) - 1):
            b, c = ([x - y for x, y in zip(ring[k], at, strict=True)] for k in (i, i + 1))
            size += (
                a[0] * (b[1] * c[2] - b[2] * c[1])
                + a[1] * (b[2] * c[0] - b[0] * c[2])
                + a[2] * (b[0] * c[1] - b[1] * c[0])
            )
    return faces if size > 0 else [ring[::-1] for ring in faces]


def sheet(planes, n, under=None):
    """A roof over flat `planes` as {"red": sheet with its seams, "soffit": the underside}: `n` has
    the seams' `pitch`, their width `rib` and their height `high`. The body reaches down to the
    level `under`, or `SHEET` below the lowest point of the planes."""
    low = min(p[2] for ring in planes for p in ring) if under is None else under
    sides, floor = lowroof.body(planes, low - (SHEET if under is None else 0.0))
    ribs = [f for ring in planes for f in seams.ribs(ring, n["pitch"], n["rib"], n["high"], 0.03)]
    return {"red": [*planes, *sides, *ribs], "soffit": floor}


def caps(planes, n, lines=None):
    """The caps on all hips and ridges of a roof, or on some of its `lines`; the ridge's runs past
    both its ends."""
    top = max(p[2] for ring in planes for p in ring)
    out = []
    for p, q in hips(planes) if lines is None else lines:
        level = abs(p[2] - q[2]) < 1e-6
        wide, high = n["ridge"] if level and p[2] > top - 1e-6 else n["hip"]
        past = (n["past"], n["past"]) if level else (-0.05, 0.0)
        out += cap(p, q, wide, high, past=past)
    return out


def rail(p, q, up, n, short=0.35):
    """A snow rail along a piece of the lip from p to q: its bars and the clamps that hold them."""
    bars, clamps = rail_apart(p, q, up, n, short)
    return bars + clamps


def rail_apart(p, q, up, n, short=0.35):
    """(bars, clamps) of a snow rail from p to q, to the right as seen from outside. `up` is the
    roof's rise per metre; `n` has how far `back` from the lip the rail stands, its `bars` as
    heights over the sheet, their thickness `bar` and the clamps' `step`."""
    long, (x, y) = math.dist(p[:2], q[:2]), blocks._right(p[:2], q[:2])
    way, half = ((q[0] - p[0]) / long, (q[1] - p[1]) / long), n["bar"] / 2
    bars, clamps = [], []

    def box(a, b, d, z):
        """A box along the lip between a and b, `d` in from it and `z` over the sheet there."""
        ring = []
        for t, o in ((a, d[0]), (b, d[0]), (b, d[1]), (a, d[1])):
            ring.append((p[0] + t * way[0] - o * x, p[1] + t * way[1] - o * y))
        low, high = (p[2] + up * n["back"] + h for h in z)
        return [
            [(*v, low) for v in reversed(ring)],
            [(*v, high) for v in ring],
            *(
                [(*v, low), (*w, low), (*w, high), (*v, high)]
                for v, w in zip(ring, [*ring[1:], ring[0]], strict=True)
            ),
        ]

    d = n["back"]
    for h in n["bars"]:
        bars += box(short, long - short, (d - half, d + half), (h - half, h + half))
    count = max(1, round((long - 2 * short) / n["step"]))
    for k in range(count):
        a = short + (k + 0.5) * (long - 2 * short) / count
        clamps += box(a - 0.012, a + 0.012, (d + half + 0.004, d + half + 0.03), (-0.05, n["top"]))
    return bars, clamps


def eave(points, z, n, closed=False):
    """Gutter, fascia and soffit under the lip `points` at the level `z`, to the right as seen from
    outside: {"bronze": faces, "soffit": faces}. `n`: the `gutter` as (its foot under the lip, its
    width), the soffit's level `drop` under the lip and how far `inner` it reaches in."""
    (foot, wide), t = n["gutter"], 0.016
    trough = [
        (-wide, -foot),
        (-0.05, -foot),
        (-t, -foot + 0.07),
        (-t, -0.005),
        (-2 * t, -0.005),
        (-2 * t, -foot + 0.07),
        (-0.055, -foot + t),
        (-wide + t, -foot + t),
        (-wide + t, -0.01),
        (-wide, -0.01),
    ]
    board = [(-wide - 0.03, -n["drop"] - 0.03), (-wide - 0.004, -n["drop"] - 0.03)]
    board += [(-wide - 0.004, -0.02), (-wide - 0.03, -0.02)]
    under = [(-n["inner"], -n["drop"]), (-wide - 0.034, -n["drop"]), (-wide - 0.034, -0.075)]
    under += [(-n["inner"], -0.075)]

    def run(profile):
        ring = [(o, z + h) for o, h in profile]
        return blocks.loop(points, ring) if closed else blocks.strip(points, ring)

    return {"bronze": [*run(trough), *run(board)], "soffit": run(under)}


def arm(line, a, wide, high, reach, parts=6):
    """A bracket under an eave as a closed body: its top lies level with the point (a, z) given as
    `a` = (place on the wall, level of the soffit); a hollow curve runs from a short square nose
    `reach` out down to a narrower foot."""
    at, top = a
    nose, foot = 0.12 * high, 0.3 * reach
    curve = [math.pi / 2 * k / parts for k in range(parts + 1)]
    ring = [(0.0, top - high), (foot, top - high)]
    ring += [
        (reach - (reach - foot) * math.cos(t), top - high + (high - nose) * math.sin(t))
        for t in curve[1:]
    ]
    ring += [(reach, top), (0.0, top)]
    return _oriented(lowroof.bracket(line, at, wide, ring))
