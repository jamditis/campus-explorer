"""Gable roofs of timber houses: thin sheets of shingles over their planes, the cornice that climbs
a gable between its level returns, and square posts with moulded heads and feet. Pure; faces look
out."""

import math
from collections import Counter

from .lowroof import tube


def sheet(tops, thick):
    """A closed sheet, `thick` upright, under flat faces that look up and share their edges."""

    def key(p):
        return tuple(round(c, 5) for c in p)

    count = Counter((key(p), key(q)) for ring in tops for p, q in _edges(ring))
    faces = [*tops, *([_down(p, thick) for p in reversed(ring)] for ring in tops)]
    for ring in tops:
        for p, q in _edges(ring):
            if not count[key(q), key(p)]:
                faces.append([_down(p, thick), _down(q, thick), q, p])
    return faces


def _edges(ring):
    return zip(ring, [*ring[1:], ring[0]], strict=True)


def _down(p, t):
    return p[0], p[1], p[2] - t


def rake(line, apex, fall, foot, profile):
    """The cornice that climbs a gable on both sides of its `apex` (a, z), the highest line of its
    outer edge; `fall` is the roof's slope, one number or one for each side. It is cut level at the
    height `foot` (one or two), where it stands on the level cornice. `profile` is an anticlockwise
    ring of (out from the wall, z square to the slope), its top at 0."""
    falls = fall if isinstance(fall, list | tuple) else (fall, fall)
    feet = foot if isinstance(foot, list | tuple) else (foot, foot)
    left, right = (math.sqrt(1 + k * k) for k in falls)
    rows = [[], [], []]
    for o, e in profile:
        # the two lines of this corner of the profile, and where they meet over the apex
        z0, z1 = apex[1] + e * left, apex[1] + e * right
        shift = (z0 - z1) / (falls[0] + falls[1])
        top = (apex[0] - shift, z0 - falls[0] * shift)
        marks = (
            (apex[0] - (z0 - feet[0]) / falls[0], feet[0]),
            top,
            (apex[0] + (z1 - feet[1]) / falls[1], feet[1]),
        )
        for row, (a, z) in zip(rows, marks, strict=True):
            row.append((*line.at(a, -o), z))
    return tube(rows)


def pitched(line, apex, fall, half, profile):
    """The same moulding for a low gable: cut upright `half` out on both sides of the apex, with its
    heights upright too, so that it meets the level mouldings of the eaves."""
    marks = ((apex[0] - half, apex[1] - fall * half), apex, (apex[0] + half, apex[1] - fall * half))
    return tube([[(*line.at(a, -o), z + e) for o, e in profile] for a, z in marks])


def squared(at, profile, chamfer=0.0):
    """A closed square post round the point `at`: `profile` is [(half width, z), ...] going up, and
    `chamfer` takes that much off its four edges."""
    rows = []
    for h, z in profile:
        c = min(chamfer, 0.8 * h)
        ring = [(-h, -h), (h, -h), (h, h), (-h, h)]
        if c:
            ring = [
                (-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c),
                (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c),
            ]  # fmt: skip
        rows.append([(at[0] + x, at[1] + y, z) for x, y in ring])
    n = len(rows[0])
    skin = [
        [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(n)
    ]
    return [*skin, rows[0][::-1], rows[-1]]
