"""The iron cresting on the tower of Bond House: castings cut from flat iron as the photographs of
1978 show them. A spike with barbs carries two pairs of scrolls, arches with a leaf join the spikes,
crossed bars stand below, and a leafy finial with four arms stands at every corner. Pure; faces are
rings of (s, u, z) that look out, rods are round bars.
"""

import math

from facade.blocks import side
from facade.mass import upright

# half outlines, (beside the middle, over the deck) in metres, from the top down
SPIKE = [
    (0.0, 0.56), (0.017, 0.53), (0.006, 0.505), (0.006, 0.488), (0.045, 0.486), (0.045, 0.473),
    (0.006, 0.471), (0.006, 0.455), (0.03, 0.453), (0.03, 0.44), (0.006, 0.438), (0.006, -0.01),
]  # fmt: skip
FINIAL = [
    (0.0, 0.86), (0.02, 0.83), (0.012, 0.8), (0.038, 0.785), (0.02, 0.75), (0.046, 0.73),
    (0.022, 0.69), (0.042, 0.66), (0.02, 0.62), (0.036, 0.59), (0.015, 0.55), (0.024, 0.52),
    (0.009, 0.47), (0.009, -0.01),
]  # fmt: skip
ARMS = 0.69  # m over the deck
REACH = 0.13  # m: an arm


def mirrored(half):
    """The whole outline of a casting that is the same on both sides, anticlockwise."""
    left = [(-x, z) for x, z in half if x > 0]
    return [*left, *half[::-1]]


def ribbon(path, wide):
    """The outline of a flat bar along points (a, z), `wide` at each of them."""
    left, right = [], []
    for k, ((a, z), w) in enumerate(zip(path, wide, strict=True)):
        p, q = path[max(0, k - 1)], path[min(len(path) - 1, k + 1)]
        n = math.dist(p, q)
        x, y = (p[1] - q[1]) / n * w / 2, (q[0] - p[0]) / n * w / 2
        left.append((a + x, z + y))
        right.append((a - x, z - y))
    return right + left[::-1]


def scroll(foot, centre, r, turns, close):
    """A scroll that leaves the spike at the height `foot` and curls round a `centre` through the
    angles `turns`; `close` is the share of its radius that is left at the end."""
    path = [(0.002, foot)]
    for k, t in enumerate(turns):
        size = r * (1 - (1 - close) * k / (len(turns) - 1))
        t = math.radians(t)
        path.append((centre[0] + size * math.cos(t), centre[1] + size * math.sin(t)))
    return ribbon(path, [0.012] * len(path))


HIGH = scroll(0.372, (0.058, 0.408), 0.043, (-80, -15, 55, 125, 205), 0.6)
LOW = scroll(0.272, (0.056, 0.25), 0.038, (95, 20, -60, -150), 0.6)


def both(ring):
    return ring, [(-a, z) for a, z in ring[::-1]]


def deck_cresting(ring, n):
    """The cresting over the four sides of the deck: (faces, rods)."""
    base, faces, rods = n["z"], [], []
    for k in range(len(ring)):
        line, long = side(ring, k)

        def cut(shape, a, thick, line=line):
            """A casting at the place `a`; those that cross have not the same thickness, so that no
            two faces lie in one plane."""
            faces.extend(upright(line, [(a + x, base + z) for x, z in shape], (-thick, thick)))

        step = long / (n["spikes"] + 1)
        rods.append(("iron", 0.009, (*line.at(0.0), base + 0.015), (*line.at(long), base + 0.015)))
        for i in range(n["spikes"] + 1):
            arch = [(0.0, 0.265), (0.17, 0.325), (0.5, 0.345), (0.83, 0.325), (1.0, 0.265)]
            cut(ribbon([(x * step, z) for x, z in arch], (0.01, 0.01, 0.034, 0.01, 0.01)),
                i * step, 0.005)  # fmt: skip
            if i:
                a = i * step
                cut(mirrored(SPIKE), a, 0.009)
                for shape in (*both(HIGH), *both(LOW)):
                    cut(shape, a, 0.007)
                cut(ribbon([(-0.1, 0.076), (0.1, 0.168)], (0.012, 0.012)), a, 0.005)
                cut(ribbon([(-0.1, 0.168), (0.1, 0.076)], (0.012, 0.012)), a, 0.007)
        for a in (0.0, long):
            cut(mirrored(FINIAL), a, 0.01)
            z = base + ARMS
            for reach in (-REACH, REACH):
                rods.append(("iron", 0.007, (*line.at(a), z), (*line.at(a + reach), z)))
                bud = [(0.0, -0.022), (0.022, 0.0), (0.0, 0.03), (-0.022, 0.0)]
                cut([(reach + x, ARMS + h) for x, h in bud], a, 0.012)
    return faces, rods
