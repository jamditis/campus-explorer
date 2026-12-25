"""The pale joints between the stones at the foot of the Feliciano School of Business: level lines,
and between them short upright ones that change their place from course to course. Pure; places are
(a, z) on a wall's line."""

from facade.patchwork import Piece, box


def joints(n, places, z, at=lambda v: v):
    """The joints in the rectangle between two `places` and two heights: (the level ones, the
    upright ones), each as ((a0, a1), (z0, z1)). `n` gives a level joint `z`, the height of a
    course and the length of a stone, and where the upright joints of the course over `z` stand;
    `at` turns such a place into one of the rectangle's own axis."""
    half, (z0, z1), clear = n["wide"] / 2, z, 0.05
    first = n["z"] + n["course"] * round((z0 - n["z"]) / n["course"] - 1)
    levels = [first + n["course"] * k for k in range(round((z1 - z0) / n["course"]) + 3)]
    flat = [(tuple(places), (v - half, v + half)) for v in levels if z0 + clear < v < z1 - clear]
    upright = []
    for v in levels:
        low = z0 if v <= z0 + clear else v + half  # where the level joint is left out
        high = z1 if v + n["course"] >= z1 - clear else v + n["course"] - half
        odd = round((v - n["z"]) / n["course"]) % 2
        for j in range(-60, 61):
            a = at(n["at"] + n["long"] * (j + odd / 2))
            if high - low > clear and places[0] + clear < a < places[1] - clear:
                upright.append(((a - half, a + half), (low, high)))
    return flat, upright


def filled(n, places, z, at):
    """The same rectangle as patchwork pieces: its stones and its joints."""
    flat, upright = joints(n, places, z, at)
    out = [Piece(box(*a, *v), 0.0, "cap") for a, v in flat + upright]
    edges = [z[0], *(e for _, v in flat for e in v), z[1]]
    for low, high in zip(edges[::2], edges[1::2], strict=True):
        cuts = sorted(a for a, v in upright if low - 1e-6 < v[0] and v[1] < high + 1e-6)
        ends = [places[0], *(e for a in cuts for e in a), places[1]]
        out += [
            Piece(box(*p, low, high), 0.0, "stone") for p in zip(ends[::2], ends[1::2], strict=True)
        ]
    return out
