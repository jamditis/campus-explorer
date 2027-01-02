"""Places where the railway hangs free: a walker beside the bank looks in under the bed and sees the
rails and ties against the sky. A bed is a sheet on walls, and whoever draws something beside it may
leave a wall out (build.py decks). Only over a street or a walk is the railway a bridge.

At each STEP along a track, on both of its sides, level looks go in under the bed, FINE metres
apart. One that reaches the middle of the track from a place in the open air, with nothing over it,
finds no wall."""

import numpy as np
from shapely import contains_xy, prepare
from shapely.geometry import LineString

STEP, ASIDE, FINE = 1.0, 14.0, 0.05  # metres
DEEP = 4.0  # metres under the bed down to which the looks go in
SPAN = 2.5  # a bridge begins so far from the street or the walk under it
SLIT, LEAST = 0.1, 2  # so much under the bed a look may pass, for the wall's top is straight
EDGE = 12.0  # so near to the plan's edge nothing is asked: the town ends there
STANDS = np.arange(0.75, ASIDE, 0.5)  # metres from the track to the places that are asked


def cut(t, at, along, across):
    """What a plane across the track cuts out of the triangles `t`: the two ends of each line, as
    (metres aside, height)."""
    e = (t[:, :, :2] - at) @ along + 1.3e-5
    hit = (e.min(1) < 0) & (e.max(1) > 0)
    t, e = t[hit], e[hit]
    v, z = (t[:, :, :2] - at) @ across, t[:, :, 2]
    lone = np.where((e > 0).sum(1) == 1, (e > 0).argmax(1), (e <= 0).argmax(1))
    r, ends = np.arange(len(t)), []
    for k in (1, 2):
        o = (lone + k) % 3
        f = e[r, lone] / (e[r, lone] - e[r, o])
        ends.append(np.stack([v[r, lone] + f * (v[r, o] - v[r, lone]),
                              z[r, lone] + f * (z[r, o] - z[r, lone])], 1))  # fmt: skip
    return ends


def crossed(a, b, at, k):
    """Where the lines from `a` to `b` have the value `at` on their axis `k`: the value on the other
    axis, nan for a line that does not get there. A row for each of `at`."""
    with np.errstate(all="ignore"):
        f = (at[:, None] - a[:, k]) / (b[:, k] - a[:, k])
        return np.where((f >= 0) & (f <= 1), a[:, 1 - k] + f * (b[:, 1 - k] - a[:, 1 - k]), np.nan)


def open_under(t, at, along, side, bed):
    """The heights of the level looks from that side that reach the middle of the track."""
    a, b = cut(t, at, along, np.array([-along[1], along[0]]) * side)
    high = np.arange(bed - DEEP, bed - SLIT, FINE)
    v = crossed(a, b, high, 1)
    first = np.where(v > 0.05, v, np.inf).min(1, initial=np.inf)  # the face that stops a look
    over = crossed(a, b, STANDS, 0)
    top = np.where(np.isnan(over), -np.inf, over).max(1, initial=-np.inf)
    return high[((STANDS < first[:, None]) & (top < high[:, None]) & (top > -np.inf)).any(1)]


def found(t, lines, bed, bridge, bounds):
    """[(x, y, side, lowest, highest)]: the heights, in metres under the bed. `t`: all triangles,
    [n, 3, 3]; `lines`: the middles of the tracks; `bed(x, y)`: its height; `bridge`: what it may
    stand over; `bounds`: the plan's box."""
    bridge = bridge.buffer(SPAN)
    prepare(bridge)
    x0, y0, x1, y1 = bounds
    lo, hi, out = t[:, :, :2].min(1), t[:, :, :2].max(1), []
    for line in map(LineString, lines):
        for k in range(round(line.length / STEP)):
            p, q = (np.array(line.interpolate(k * STEP + d).coords[0]) for d in (0.0, 0.1))
            inside = x0 + EDGE < p[0] < x1 - EDGE and y0 + EDGE < p[1] < y1 - EDGE
            if not inside or contains_xy(bridge, *p) or np.hypot(*(q - p)) < 1e-6:
                continue
            near = t[(lo < p + ASIDE).all(1) & (hi > p - ASIDE).all(1)]
            for side in (1, -1):
                z = bed(*p)
                free = z - open_under(near, p, (q - p) / np.hypot(*(q - p)), side, z)
                if len(free) >= LEAST:
                    out.append(tuple(round(float(v), 2) for v in (*p, side, free[0], free[-1])))
    return out


def town(m, lines, bed, bridge, bounds):
    """`found` in a mesh.Mesh."""
    parts = [np.asarray(pos, float)[np.asarray(idx, int).reshape(-1, 3)]
             for pos, _, idx in m.parts.values() if len(idx)]  # fmt: skip
    return found(np.concatenate(parts), lines, bed, bridge, bounds)
