"""The broken face of a rock wall between two measured lines, its foot and its top. Pure geometry,
no Blender; tested in tests/py/test_quarrywall.py."""

import math
import random

BANDS = 4  # the face is broken this many times between foot and top
ROWS = BANDS + 2  # corners in a column: those of the bands, and the lip behind the top
UNDER = 0.8  # metres: the rock goes on under the ground at its foot
LIP = (0.5, 0.35)  # metres back and down behind the top, under the ground there
END = (0.6, 0.35)  # metres on and down past each end, into the bank


def between(p, q, t):
    return [a + (b - a) * t for a, b in zip(p, q, strict=True)]


def _past(p, q):
    """The point past `p`, away from `q`, that the end of the rock runs into the bank to."""
    n = math.dist(p[:2], q[:2]) or 1.0
    return [p[i] + (p[i] - q[i]) / n * END[0] for i in (0, 1)] + [p[2] - END[1]]


def columns(foot, top):
    """The pairs of points of the plan with one between each two, so that no bay is wider than
    3 m, and one past each end."""
    if len(foot) != len(top):
        raise ValueError("a rock face needs a top for every point of its foot")
    out = [(_past(foot[0], foot[1]), _past(top[0], top[1]))]
    for k, (a, b) in enumerate(zip(foot, top, strict=True)):
        out.append((a, b))
        if k + 1 < len(foot):
            out.append((between(a, foot[k + 1], 0.5), between(b, top[k + 1], 0.5)))
    return [*out, (_past(foot[-1], foot[-2]), _past(top[-1], top[-2]))]


def surface(p):
    """(corners, faces) of the face from the pairs of `foot` and `top` points [x, y, z]: a corner
    of the rock in every column and band, pushed in or out by up to `rough` metres and up or down
    a little, and a lip behind the top, so that no slot stays open to the ground there. `seed`
    gives the same rock every time. The faces look to the side where the ground is low."""
    rnd = random.Random(f"rock {p['seed']}")
    foot, top, rough = p["foot"], p["top"], p["rough"]
    pairs, corners = columns(foot, top), []
    for k, (a, b) in enumerate(pairs):
        nx, ny = a[0] - b[0], a[1] - b[1]  # from the top out to the foot
        n = math.hypot(nx, ny) or 1.0
        end = k in (0, 1, len(pairs) - 2, len(pairs) - 1)
        for i in range(BANDS + 1):
            x, y, z = between(a, b, i / BANDS)
            if 0 < i < BANDS and not end:
                out = rnd.uniform(-rough, rough)
                x, y = x + nx / n * out, y + ny / n * out
                z += rnd.uniform(-0.25, 0.25) * (b[2] - a[2]) / BANDS
            corners.append((x, y, z - UNDER if i == 0 else z))
        corners.append((b[0] - nx / n * LIP[0], b[1] - ny / n * LIP[0], b[2] - LIP[1]))
    faces = []
    # which way round a face looks to the low side: from the first bay with a width
    (ax, ay, _), (bx, by, _) = pairs[0][0], pairs[-1][0]
    tx, ty = pairs[0][1][0] - ax, pairs[0][1][1] - ay
    left = (bx - ax) * ty - (by - ay) * tx > 0  # the rock stands to the left of the line
    for k in range(len(pairs) - 1):
        for i in range(ROWS - 1):
            a, b = k * ROWS + i, (k + 1) * ROWS + i
            quad = (a, b, b + 1, a + 1)
            split = rnd.random() < 0.5
            parts = ([quad[0:3], (quad[0], quad[2], quad[3])] if split
                     else [(quad[0], quad[1], quad[3]), quad[1:4]])  # fmt: skip
            faces += [f if left else f[::-1] for f in parts]
    return corners, faces
