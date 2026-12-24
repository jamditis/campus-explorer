"""Storeys of ribbon windows between solid bands, on any outline: the bands as closed blocks, a dark
core of glass behind them, and the frames in the openings. Pure; faces are rings of (s, u, z) that
look out, an outline is anticlockwise as seen from above, a side k runs from its corner k to the
next one.
"""

import math

from . import blocks
from .lines import Line
from .relief import Patch, skin


def corners(lines):
    """The outline whose sides lie on `lines`, (degrees of the way out, distance along it), one
    after the other: side k on line k."""
    out = []
    for (a, d), (b, e) in zip([lines[-1], *lines[:-1]], lines, strict=True):
        (p, q), (r, s) = _unit(a), _unit(b)
        turn = p * s - q * r
        out.append(((d * s - e * q) / turn, (e * p - d * r) / turn))
    return out


def _unit(degrees):
    t = math.radians(degrees)
    return round(math.cos(t), 12), round(math.sin(t), 12)


def side(ring, k):
    return blocks.side(ring, k)


def bar(line, a, d, z, cut=(0.0, 0.0)):
    """A closed box on a wall between two values each of `a`, `d` and `z`; `cut` shortens each end
    by so much for every metre of depth, where it meets the next wall's bar in a mitre."""
    (a0, a1), (d0, d1), (z0, z1), (x, y) = a, d, z, cut
    ring = [(a0 + x * d0, d0), (a1 - y * d0, d0), (a1 - y * d1, d1), (a0 + x * d1, d1)]
    ring = [line.at(*p) for p in ring]
    low, high = ([(*p, h) for p in ring] for h in (z0, z1))
    walls = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
    return [low[::-1], high, *walls]


def band(ring, z, sides, n):
    """A solid band as {"wall", "joint"}: a level groove `groove` under its top on the `sides`, and
    upright joints about `panel` apart from their left ends; `starts` has the place of the first
    one on a side where that is another, by the side's number as a text."""
    (z0, z1), skins = z, {}
    for k in sides:
        line, long = side(ring, k)
        w, e = n["joint"] / 2, 0.04
        cuts = []
        if n.get("groove") and z1 - n["groove"] - z0 > 0.2:
            h = z1 - n["groove"]
            cuts.append(Patch(e, long - e, h - w, h + w, 0.03, "joint"))
        at = n.get("starts", {}).get(str(k), n["panel"])
        while at < long - 0.35 * n["panel"]:
            cuts.append(Patch(at - w, at + w, z0 + e, z1 - e, 0.03, "joint"))
            at += n["panel"]
        if cuts:
            skins[k] = skin(line, (0.0, long), z, cuts)
    made = blocks.shell(ring, z0, z1, skins)
    made["wall"] += made.pop("dark")
    return made


def core(ring, z, back, sides=None):
    """The glass behind the openings: one closed block, `back` inside the outline, or that far only
    inside its `sides`, where the others lie within the building."""
    widths = [back if sides is None or k in sides else 0.05 for k in range(len(ring))]
    return blocks.shell(blocks.drawn_in(ring, widths), *z)


def turn(ring, k):
    """How much a wall that lies one metre inside is shorter at the left end of side k."""
    p, q, r = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    b = math.atan2(r[1] - q[1], r[0] - q[0])
    return math.tan(((b - a + math.pi) % (2 * math.pi) - math.pi) / 2)


def bends(ring):
    """{corner: what `turn` gives for it}, for blocks that are cut out of one building: a corner
    that is not in the list lies on a straight wall."""
    return {tuple(round(c, 4) for c in p): turn(ring, k) for k, p in enumerate(ring)}


def frames(ring, k, z, n, span=None, known=None):
    """The frames in the opening between two heights on side k: a sill and a head rail, posts
    `pane` apart, and a broad post at each corner. `span` leaves out what lies past two places;
    `known` are the bends of the whole building's outline, None where the wall runs on
    into another block."""
    line, long = side(ring, k)
    back, deep, w = n["back"], n["back"] - n["deep"], n["post"] / 2
    j = (k + 1) % len(ring)
    left, right = turn(ring, k), turn(ring, j)
    if known is not None:
        left, right = (known.get(tuple(round(c, 4) for c in ring[i]), 0.0) for i in (k, j))
    (lo, hi), (z0, z1) = span or (0.0, long), z
    x, y = (left or 0.0) if lo <= 0 else 0.0, (right or 0.0) if hi >= long else 0.0
    d0, d1 = deep - 0.04, back + 0.03
    p, q = 0.25 if left is None else 0.0, 0.25 if right is None else 0.0
    out = bar(line, (lo - p, hi + q), (deep, d1), (z0 - 0.02, z0 + n["sill"]), (x, y))
    p, q = 1.1 * p, 1.1 * q
    out += bar(line, (lo - p, hi + q), (deep - 0.02, d1), (z1 - n["head"], z1 + 0.02), (x, y))
    first, last = lo + x * back + n["corner"], hi - y * back - n["corner"]
    if x:
        out += bar(line, (lo, first), (d0, d1), (z0 - 0.02, z1 + 0.02), (x, 0.0))
    if y:
        out += bar(line, (last, hi), (d0, d1), (z0 - 0.02, z1 + 0.02), (0.0, y))
    count = max(1, round((last - first) / n["pane"]))
    for i in range(1, count):
        a = first + i * (last - first) / count
        out += bar(line, (a - w, a + w), (d0, d1), (z0 - 0.02, z1 + 0.02))
    return out


def grid(ring, k, z, rows, n):
    """The lines of a wall of mirror glass: upright ones about `pane` apart from corner to corner,
    level ones at the heights `rows`."""
    line, long = side(ring, k)
    w, back = n["line"] / 2, 0.06
    ends = turn(ring, k), turn(ring, (k + 1) % len(ring))
    count, out = max(1, round(long / n["pane"])), []
    for i in range(ends[0] > 0.9, count + (ends[1] <= 0.9)):  # none in a corner of 90 degrees
        a = min(max(i * long / count, 0.012), long - 0.012)
        lo, hi = max(a - w, 0.0), min(a + w, long)
        out += bar(line, (lo, hi), (-0.02, back), z)
    for h in rows:
        if z[0] < h < z[1]:
            out += bar(line, (0.0, long), (-0.036, back), (h - w, h + w), ends)
    return out


def wall_line(p, q):
    """A wall's line from p to q."""
    return Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
