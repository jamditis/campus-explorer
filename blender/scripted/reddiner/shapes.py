"""Shapes that the diner's parts share: solids on a wall, bands along the wall's foot line, fluted
posts and thin plates of any outline.

Pure: a face is a ring of (s, u, z) that looks out. A wall is a `Line`; heights are metres. `o` is
how far something stands out of the wall, a minus lies behind its face.
"""

import math

from facade import blocks, lowroof
from facade.lines import Line
from facade.mass import upright
from facade.steelwork import solid


def box(line, a, z, o):
    """A closed box on a wall between two values each of `a`, `z` and `o`."""
    (a0, a1), (z0, z1) = a, z
    return upright(line, [(a0, z0), (a1, z0), (a1, z1), (a0, z1)], (-o[1], -o[0]))


def plate(line, ring, o):
    """A closed plate with the elevation `ring`, points (a, z) in either order, between two `o`."""
    turn = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, [*ring[1:], ring[0]], strict=True))
    return upright(line, ring if turn > 0 else ring[::-1], (-o[1], -o[0]))


def band(path, z, o):
    """A closed level band along a path that runs to the right as seen from outside."""
    return blocks.strip(path, [(o[0], z[0]), (o[1], z[0]), (o[1], z[1]), (o[0], z[1])])


def bead(path, z, high, parts=4):
    """A half-round bead along a path that fills two heights and stands `high` out."""
    middle, half = (z[0] + z[1]) / 2, (z[1] - z[0]) / 2
    turn = [math.pi * (i / parts - 0.5) for i in range(parts + 1)]
    round_ = [(high * math.cos(t), middle + half * math.sin(t)) for t in turn]
    return blocks.strip(path, [(-0.02, z[0]), *round_, (-0.02, z[1])])


def tube(path, z, o, radius):
    """A neon tube along a path, six-sided."""
    ring = [math.radians(60 * i - 90) for i in range(6)]
    return blocks.strip(path, [(o + radius * math.cos(t), z + radius * math.sin(t)) for t in ring])


def across(line, a, ring):
    """A closed bar with the cross-section `ring`, anticlockwise points (o, z), from a[0] to a[1]
    along a wall."""
    low, high = ([(*line.at(x, -o), z) for o, z in ring] for x in a)
    n = len(ring)
    sides = [[low[i], high[i], high[(i + 1) % n], low[(i + 1) % n]] for i in range(n)]
    return [*sides, low, high[::-1]]


def fluted(line, a, z, n, high, parts=4):
    """`n` upright half-round flutes side by side on a wall: (their rounds, their ends)."""
    wide, skin, ends = (a[1] - a[0]) / n, [], []
    for k in range(n):
        middle, r = a[0] + (k + 0.5) * wide, wide / 2 - 0.004
        turn = [math.pi * i / parts for i in range(parts + 1)]
        ring = [line.at(middle - r * math.cos(t), -high * math.sin(t)) for t in turn]
        ring = [line.at(middle - r, 0.03), *ring, line.at(middle + r, 0.03)]
        faces = solid(ring, *z)
        flat = [f for f in faces if len({round(v[2], 5) for v in f}) == 1]
        skin += [f for f in faces if f not in flat]
        ends += flat
    return skin, ends


def pyramid(line, a, z, o, high):
    """A flat pyramid over a diamond on a wall, its top `high` over its foot at `o`."""
    (a0, a1), (z0, z1) = a, z
    middle, level = (a0 + a1) / 2, (z0 + z1) / 2
    ring = [(middle, z0), (a1, level), (middle, z1), (a0, level)]
    foot = [(*line.at(x, -o), y) for x, y in ring]
    top = (*line.at(middle, -o - high), level)
    return [foot[::-1], *([foot[i], foot[(i + 1) % 4], top] for i in range(4))]


def disc(line, centre, radius, o, parts=40):
    """A round plate on a wall round `centre` (a, z)."""
    turn = [2 * math.pi * i / parts for i in range(parts)]
    ring = [(centre[0] + radius * math.cos(t), centre[1] + radius * math.sin(t)) for t in turn]
    return plate(line, ring, o)


def moved(path, o):
    """The path moved out by `o`, its corners mitred, its ends square to it."""
    ways = []
    for p, q in zip(path, path[1:], strict=False):
        n = math.dist(p, q)
        ways.append(((q[1] - p[1]) / n, (p[0] - q[0]) / n))
    return [lowroof.out(e, o)[:2] for e in lowroof.bend(path, ways)]


def walls(path):
    """The straight pieces of a path as wall lines with their lengths."""
    return [
        (Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))), math.dist(p, q))
        for p, q in zip(path, path[1:], strict=False)
    ]


def around(n):
    """`n` directions round a circle, in radians."""
    return [2 * math.pi * i / n for i in range(n)]


def longer(path, by=0.02):
    """The path a little longer at both ends, so that a trim ends proud of what it trims."""
    out = [tuple(v) for v in path]
    for i, j in ((0, 1), (-1, -2)):
        p, q = out[i], out[j]
        n = math.dist(p, q)
        out[i] = tuple(a + by * (a - b) / n for a, b in zip(p, q, strict=True))
    return out
