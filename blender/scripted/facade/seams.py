"""Sheet metal roofs with standing seams: the ribs that run down a slope. Pure; faces are rings of
(s, u, z) that look out."""

import math


def fall(ring):
    """The way up a sloping flat face in plan, as the unit vector, and its slope."""
    n = [0.0, 0.0, 0.0]
    for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
        for k in range(3):
            i, j = (k + 1) % 3, (k + 2) % 3
            n[k] += (p[i] - q[i]) * (p[j] + q[j]) / 2
    x, y = -n[0] / n[2], -n[1] / n[2]
    slope = math.hypot(x, y)
    return (x / slope, y / slope), slope


def _crossings(ring, across, v):
    """Where the line `v` along `across` cuts the outline of a face."""
    out, at = [], [p[0] * across[0] + p[1] * across[1] for p in ring]
    pairs = zip(ring, [*ring[1:], ring[0]], at, [*at[1:], at[0]], strict=True)
    for p, q, a, b in pairs:
        if (a > v) != (b > v):
            t = (v - a) / (b - a)
            out.append(tuple(x + t * (y - x) for x, y in zip(p, q, strict=True)))
    return out


def ribs(ring, pitch, wide, high, short=0.0, least=0.3):
    """The seams on a flat sloping face with the outline `ring`, `pitch` apart, as closed solids:
    `wide` at the foot, `high` over the sheet, `short` of the outline at both ends. Seams shorter
    than `least` stay away."""
    (x, y), slope = fall(ring)
    across, rise = (y, -x), math.hypot(1, slope)  # to the right of the way up
    at = [p[0] * across[0] + p[1] * across[1] for p in ring]
    count = max(1, round((max(at) - min(at)) / pitch))
    step, faces = (max(at) - min(at)) / count, []
    for k in range(count):
        ends = _crossings(ring, across, min(at) + (k + 0.5) * step)
        ends = sorted(ends, key=lambda p: p[2])[:: max(1, len(ends) - 1)]
        if len(ends) < 2 or math.dist(*ends) < least + 2 * short:
            continue
        rows = []
        for (s, u, z), way in zip(ends, (short, -short), strict=True):
            foot = s + way * x / rise, u + way * y / rise, z + way * slope / rise - 0.004
            right, left = (
                (foot[0] + e * across[0], foot[1] + e * across[1], foot[2])
                for e in (wide / 2, -wide / 2)
            )
            head = foot[0] - high * slope * x / rise, foot[1] - high * slope * y / rise
            rows.append([left, right, (*head, foot[2] + high / rise)])
        low, top = rows
        faces += [low, top[::-1]]
        faces += [[low[i], top[i], top[i - 2], low[i - 2]] for i in range(3)]
    return faces
