"""A wall in a parking deck that stands beside its ramps: rows of openings through all storeys, each
with a sill that follows the ramp. Pure; faces are rings of (s, u, z) that look out."""

from . import plates


def wall(line, a, thick, foot, tops, columns):
    """The wall along `line` between two values of `a`, from the height `foot` up to `tops`, a level
    top or [(a, z), ...]. `columns` are (a0, a1, [(sill at a0, sill at a1, head), ...]) from left to
    right, their openings from below."""
    tops = tops if isinstance(tops, list) else [(a[0], tops), (a[1], tops)]

    def top(x):
        for (x0, z0), (x1, z1) in zip(tops, tops[1:], strict=False):
            if x <= x1 + 1e-9:
                return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
        return tops[-1][1]

    def solid(p, q):
        return p, q, [[(foot, foot), (top(p), top(q))]]

    strips, at = [], a[0]
    for a0, a1, holes in columns:
        lines, low = [], (foot, foot)
        for left, right, head in holes:
            lines.append([low, (left, right)])
            low = (head, head)
        lines.append([low, (top(a0), top(a1))])
        strips += [solid(at, a0), (a0, a1, lines)]
        at = a1
    strips.append(solid(at, a[1]))
    strips = [s for s in strips if s[1] - s[0] > 1e-6]
    return plates.plate(strips, lambda x, z, k: (*line.at(x, k * thick), z))
