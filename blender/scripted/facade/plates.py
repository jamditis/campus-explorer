"""Floors, ramps and walls whose edges slope, as closed shells. carved.py puts level boxes together;
this is for what rises along its length: a ramp, a floor that falls to its drains, a wall whose
sills follow a ramp. Pure.

A plate is cut into strips that follow one another along `a`. Across a strip lie its pieces, each a
list of lines [(b where the strip begins, b where it ends), ...] that rise from the piece's one edge
to the other; those between are folds. On a wall `b` is the height, on a floor the way to the left.
"""

from collections import defaultdict
from itertools import pairwise


def plate(strips, place):
    """A plate as {"face", "back", "rim"}, closed where strips of different width meet too.
    `strips` are (a0, a1, pieces) from left to right; `place(a, b, side)` gives a point its place on
    the face (side 0) or on the back (side 1)."""
    stops = defaultdict(set)  # where the faces on both sides of a cut have their corners
    for a0, a1, pieces in strips:
        for b0, b1 in (line for lines in pieces for line in lines):
            stops[a0].add(b0)
            stops[a1].add(b1)
    out, open_ = {"face": [], "back": [], "rim": []}, {}

    def way(a, b, c):
        """The points up a cut from b to c."""
        return [(a, b), *((a, v) for v in sorted(stops[a]) if b < v < c), (a, c)]

    def rim(p, q):
        """What closes the plate along the face's edge from p to q."""
        out["rim"].append([place(*q, 0), place(*p, 0), place(*p, 1), place(*q, 1)])

    for a0, a1, pieces in strips:
        for lines in pieces:
            for (b0, b1), (c0, c1) in pairwise(lines):
                up, down = way(a1, b1, c1), way(a0, b0, c0)[::-1]
                ring = [*(up if b1 < c1 else up[:1]), *(down if b0 < c0 else down[:1])]
                out["face"].append([place(*p, 0) for p in ring])
                out["back"].append([place(*p, 1) for p in reversed(ring)])
                for p, q in (*pairwise(up), *pairwise(down)):
                    if p != q and open_.pop((q, p), None) is None:
                        open_[p, q] = True
            rim((a0, lines[0][0]), (a1, lines[0][1]))
            rim((a1, lines[-1][1]), (a0, lines[-1][0]))
    for p, q in open_:
        rim(p, q)
    return out


def bar(ends, width, depth):
    """A closed bar between two points on the middle of its top, `width` wide and `depth` deep: a
    beam or a ceiling's stem. Its ends stand upright."""
    (s0, u0, z0), (s1, u1, z1) = ends
    n = ((s1 - s0) ** 2 + (u1 - u0) ** 2) ** 0.5
    x, y = -(u1 - u0) / n, (s1 - s0) / n  # to the left

    def place(a, b, side):
        return s0 + a * (s1 - s0) + b * x, u0 + a * (u1 - u0) + b * y, z0 + a * (z1 - z0) - side

    half = width / 2
    made = plate([(0, 1, [[(-half, -half), (half, half)]])], lambda a, b, k: place(a, b, k * depth))
    return [ring for faces in made.values() for ring in faces]
