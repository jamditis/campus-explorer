"""Fieldstone over a wall with openings: the stones of facade/rubble.py, cut where an opening takes
a part of them. Pure. Each stone is its face and the slopes round it down to the mortar, which is
the wall's own face behind; the skin is open toward the wall."""

import math
import random

from facade.rubble import cells

LEAST = 0.004  # m2: a smaller piece of a stone is left to the mortar


def area(ring):
    return (
        sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, [*ring[1:], ring[0]], strict=True)) / 2
    )


def cut(ring, p, q):
    """The parts of a convex ring to the left and to the right of the line from p to q."""
    side = [(q[0] - p[0]) * (v[1] - p[1]) - (q[1] - p[1]) * (v[0] - p[0]) for v in ring]
    left, right = [], []
    for i, v in enumerate(ring):
        w, a, b = ring[i - 1], side[i - 1], side[i]
        if a * b < 0:
            t = a / (a - b)
            x = (w[0] + t * (v[0] - w[0]), w[1] + t * (v[1] - w[1]))
            left.append(x)
            right.append(x)
        if b >= 0:
            left.append(v)
        if b <= 0:
            right.append(v)
    return left, right


def outside(ring, hole):
    """What a convex hole leaves of a convex ring, as convex rings."""
    out, rest = [], ring
    for p, q in zip(hole, [*hole[1:], hole[0]], strict=True):
        rest, off = cut(rest, p, q)
        if len(off) > 2 and area(off) > 1e-9:
            out.append(off)
        if len(rest) < 3 or area(rest) < 1e-9:
            return [ring]  # they do not meet
    return out


def grown(ring, e):
    """A convex ring moved outward, so that stones keep a joint to the opening's edge."""
    n, out = len(ring), []
    for i, p in enumerate(ring):
        o, q = ring[i - 1], ring[(i + 1) % n]
        a, b = math.dist(o, p), math.dist(p, q)
        m, w = ((p[1] - o[1]) / a, (o[0] - p[0]) / a), ((q[1] - p[1]) / b, (p[0] - q[0]) / b)
        k = e / (1 + m[0] * w[0] + m[1] * w[1])
        out.append((p[0] + k * (m[0] + w[0]), p[1] + k * (m[1] + w[1])))
    return out


def laid(line, ring, holes, v, tones):
    """{what: faces} of the stones over a convex ring of (a, z): `v` has their `size` (long, high),
    the `seed`, the `joint` and how far they stand `out`."""
    chance, made = random.Random(v["seed"] + 1), {"joint": []}
    joint, out = v.get("joint", 0.014), v.get("out", 0.035)
    holes = [grown(h, 0.006) for h in holes]
    for cell in cells(ring, v["size"], v["seed"]):
        tone, parts = chance.choice(tones), [cell]
        for hole in holes:
            parts = [p for part in parts for p in outside(part, hole)]
        for part in parts:
            if area(part) < LEAST:
                continue
            n = len(part)
            m = [sum(p[k] for p in part) / n for k in (0, 1)]
            near = min(
                abs((q[0] - p[0]) * (m[1] - p[1]) - (q[1] - p[1]) * (m[0] - p[0])) / math.dist(p, q)
                for p, q in zip(part, [*part[1:], part[0]], strict=True)
                if math.dist(p, q) > 1e-6
            )
            low, high = (
                [(p[0] + k * (m[0] - p[0]), p[1] + k * (m[1] - p[1])) for p in part]
                for k in (min(0.3, e / max(near, 1e-6)) for e in (joint, 2.2 * joint))
            )
            foot = [(*line.at(a, 0.0), z) for a, z in low]
            top = [(*line.at(a, -out), z) for a, z in high]
            made.setdefault(tone, []).append(top)
            made[tone] += [[foot[i - 1], foot[i], top[i], top[i - 1]] for i in range(n)]
    del made["joint"]
    return made
