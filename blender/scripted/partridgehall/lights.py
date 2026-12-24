"""Windows under an arc of a circle as pieces for facade/patchwork.py, and other curved outlines of
this building. Pure; outlines are (a, z), `m` the middle of the window on its wall."""

import math

from facade.patchwork import Piece, around

TURN = 7.5  # degrees between two points of an arc


def radius(half, side, crown):
    """The radius of the arc that rises from `side` at both ends to `crown`, and the level of its
    centre."""
    rise = crown - side
    r = (half * half + rise * rise) / (2 * rise)
    return r, crown - r


def cell(x0, x1, z0, z1, r, zc):
    """What lies between x0 and x1 and between two levels under the arc about (0, zc), as an
    anticlockwise outline."""
    if z0 > zc:  # the arc may cut a lower corner off
        reach = math.sqrt(r * r - (z0 - zc) ** 2)
        x0, x1 = max(x0, -reach), min(x1, reach)

    def top(x):
        return min(z1, zc + math.sqrt(max(0.0, r * r - x * x)))

    xs = {x0, x1}
    if 0 < z1 - zc < r:
        half = math.sqrt(r * r - (z1 - zc) ** 2)
        xs |= {x for x in (-half, half) if x0 < x < x1}
    for k in range(1, round(180 / TURN)):
        x = r * math.cos(math.radians(k * TURN))
        if x0 + 0.01 < x < x1 - 0.01 and top(x) < z1 - 1e-6:
            xs.add(x)
    ring = [(x0, z0), (x1, z0), *((x, top(x)) for x in sorted(xs, reverse=True))]
    return [p for p, q in zip(ring, [*ring[1:], ring[0]], strict=True) if math.dist(p, q) > 1e-6]


def moved(ring, m):
    return [(m + x, z) for x, z in ring]


def glazed(m, x, foot, arc, posts, rails, g, d):
    """A window between the two ends `x` over `foot` and under the arc `arc` (radius, level of the
    centre): its outline, and its frame `d` behind the wall's face with the panes behind it."""
    (x0, x1), (r, zc), bar = x, arc, g["bar"]
    outer = moved(cell(x0, x1, foot, math.inf, r, zc), m)
    across = [x0 + bar / 2, *posts, x1 - bar / 2]
    up = [foot + bar / 2, *rails, math.inf]
    panes = [
        moved(cell(a + bar / 2, b - bar / 2, h + bar / 2, k - bar / 2, r - bar, zc), m)
        for a, b in zip(across, across[1:], strict=False)
        for h, k in zip(up, up[1:], strict=False)
    ]
    frame = [Piece(ring, d, g["frame"]) for ring in around(outer, panes)]
    return outer, frame + [Piece(ring, d + g["deep"], g["pane"]) for ring in panes]


def arched(m, half, foot, spring, crown):
    """An opening with upright sides and a flat arc over them."""
    r, zc = radius(half, spring, crown)
    return moved(cell(-half, half, foot, math.inf, r, zc), m)


def flower(m, z, square, lobe, chord, parts=8):
    """A square with a flat lobe on the middle of each side."""
    r, back = radius(chord, 0.0, lobe - square)
    first = math.degrees(math.acos(chord / r))
    ring = []
    for turn in (0, 90, 180, 270):  # the lower, right, upper and left side
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        side = [(-square, -square)]
        for k in range(parts + 1):
            t = math.radians(180 + first + (180 - 2 * first) * k / parts)
            side.append((r * math.cos(t), -square - back + r * math.sin(t)))
        ring += [(m + x * c - y * s, z + x * s + y * c) for x, y in side]
    return ring
