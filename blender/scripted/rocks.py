"""Field stones and boulders: a rounded block with a few broken faces, each stone its own from the
place it lies at. Pure, tested in tests/py/test_rocks.py."""

import math
import random

SIDES = 12
ROWS = (-0.28, 0.1, 0.42, 0.72, 1.05)  # the angle of each ring of corners over the ground, radians


def _direction(turn, rise):
    return math.cos(turn) * math.cos(rise), math.sin(turn) * math.cos(rise), math.sin(rise)


def stone(length, width, height, seed):
    """(corners, faces) of a stone `length` by `width` that stands `height` out of the ground, its
    middle at 0, 0 and its foot under it. `seed`: any text; the same text gives the same stone."""
    rnd = random.Random(f"stone {seed}")
    lobes = [(k, rnd.uniform(0.03, 0.09), rnd.uniform(0, math.tau)) for k in (2, 3, 5)]
    # broken faces: planes that cut the block, most of them leaning, one near level on its top
    cuts = [(_direction(rnd.uniform(0, math.tau), rnd.uniform(1.2, 1.45)), rnd.uniform(0.5, 0.68))]
    for k in range(6):
        turn = math.tau * (k + rnd.uniform(-0.35, 0.35)) / 6
        cuts.append((_direction(turn, rnd.uniform(0.0, 0.75)), rnd.uniform(0.68, 0.95)))

    def corner(turn, rise):
        r = 1 + sum(a * math.cos(k * turn + at) for k, a, at in lobes) + rnd.uniform(-0.03, 0.03)
        p = [r * c for c in _direction(turn, rise)]
        for n, d in cuts:
            over = sum(a * b for a, b in zip(p, n, strict=True)) - d
            if over > 0:
                p = [a - over * b for a, b in zip(p, n, strict=True)]
        return p

    v = [corner(math.tau * (i + 0.5 * (k % 2)) / SIDES, rise)
         for k, rise in enumerate(ROWS) for i in range(SIDES)]  # fmt: skip
    v.append([sum(p[k] for p in v[-SIDES:]) / SIDES for k in (0, 1, 2)])  # the middle of its top
    v[-1][2] *= 1.02
    lo = [min(p[k] for p in v) for k in (0, 1)]
    hi = [max(p[k] for p in v) for k in (0, 1, 2)]
    scale = length / (hi[0] - lo[0]), width / (hi[1] - lo[1]), height / hi[2]
    mid = (hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2, 0.0
    v = [tuple((p[k] - mid[k]) * scale[k] for k in (0, 1, 2)) for p in v]
    f, top = [], len(v) - 1
    for k in range(len(ROWS) - 1):
        for i in range(SIDES):
            j = (i + 1) % SIDES
            a, b, c, d = k * SIDES + i, k * SIDES + j, (k + 1) * SIDES + i, (k + 1) * SIDES + j
            f += [(a, b, c), (b, d, c)] if k % 2 == 0 else [(a, b, d), (a, d, c)]
    f += [(top - SIDES + i, top - SIDES + (i + 1) % SIDES, top) for i in range(SIDES)]
    return v, f
