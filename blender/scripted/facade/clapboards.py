"""Walls of lapped boards: each course stands out at its foot and slips under the one above, so a
wall has the thin shadow lines of a timber house. Pure; places are (a, z) on a wall as in lines.py.

The boards lie on a solid wall whose face is at depth 0; their backs reach a little into it.
"""

from .lowroof import tube

BACK = 0.01  # m that a board reaches into the wall behind it
SMALL = 0.02  # m: shorter bits than this are left out


def _ends(outline, z):
    """The first and last `a` of a convex outline at the height z."""
    cut = []
    for (a, h), (b, k) in zip(outline, [*outline[1:], outline[0]], strict=True):
        if min(h, k) - 1e-9 <= z <= max(h, k) + 1e-9:
            cut += [a, b] if abs(k - h) < 1e-9 else [a + (z - h) / (k - h) * (b - a)]
    return min(cut), max(cut)


def courses(line, outline, openings, beat):
    """The boards that cover a convex `outline`, points (a, z), except its `openings`
    [(a0, a1, z0, z1)]. `beat` has a height at which a course starts (`from`), the courses' height
    (`high`) and how far a board's foot stands out (`out`). Each board is a closed solid."""
    start, high, out = beat["from"], beat["high"], beat["out"]
    low, top = min(z for _, z in outline), max(z for _, z in outline)
    cuts = {low, top, *(z for _, z in outline)}
    cuts |= {z for o in openings for z in o[2:] if low < z < top}
    first, last = int((low - start) // high), int((top - start) // high) + 1
    cuts |= {start + k * high for k in range(first, last + 1) if low < start + k * high < top}
    levels = []
    for z in sorted(cuts):
        if not levels or z - levels[-1] > 0.004:
            levels.append(z)
    faces = []
    for z0, z1 in zip(levels, levels[1:], strict=False):
        foot = start + high * ((0.5 * (z0 + z1) - start) // high)
        section = [
            (-BACK, z0),
            (out * (1 - (z0 - foot) / high), z0),
            (max(0.0, out * (1 - (z1 - foot) / high)), z1),
        ]
        if section[2][0] > 0.001:
            section.append((-BACK, z1))
        for left, right in _runs(outline, openings, z0, z1):
            rows = [[(*line.at(end[z > z0], -o), z) for o, z in section] for end in (left, right)]
            faces += tube(rows)
    return faces


def _runs(outline, openings, z0, z1):
    """What the openings leave of a course: [(left end, right end)], each as its `a` at both
    heights."""
    (l0, r0), (l1, r1) = _ends(outline, z0), _ends(outline, z1)
    ends, runs = (l0, l1), []
    for a0, a1, lo, hi in sorted(openings):
        if lo < z1 - 1e-6 and hi > z0 + 1e-6:
            runs.append((ends, (min(a0, r0), min(a0, r1))))
            ends = (max(a1, l0), max(a1, l1))
    runs.append((ends, (r0, r1)))
    return [(p, q) for p, q in runs if q[0] - p[0] > SMALL and q[1] - p[1] > -1e-9]
