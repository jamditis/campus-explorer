"""The stones round a round-headed arch: hoops of cast stone that step back from the wall, parted by
thin dark joints, level on the straight part and pointing to the middle on the round. Pure.

An arch is a dict: `at` its middle on the wall, `spring` where the round begins, `foot`, the `outer`
radius and `joints`: the heights `z` of the level ones, the angles `turn` of the others in degrees
from the right, how `wide` they are, and `spring`, whether there is one where the round begins (yes
if not said). Places are (a, z) on the wall.
"""

import math

from .patchwork import Piece, arc, box

PARTS = 48  # of the arch's half round


def _lean(a):
    """Half a joint of the arch as an angle, the same for every hoop so that their edges agree."""
    return math.degrees(a["joints"]["wide"] / 2 / a["outer"])


def _levels(a):
    """The joints of the straight part: heights of their middles, the last under the round."""
    half, last = a["joints"]["wide"] / 2, a["joints"].get("spring", True)
    levels = [z for z in a["joints"]["z"] if a["foot"] < z < a["spring"] - 0.1]
    return [*levels, a["spring"] - half] if last else levels


def _turns(a):
    """The stones of the round: [(first angle, last angle, pieces)]."""
    lean, first, out = _lean(a), 0.0, []
    for t in [*a["joints"]["turn"], None]:
        last = 180.0 if t is None else t - lean
        out.append((first, last, max(2, round((last - first) / 180 * PARTS))))
        first = last + 2 * lean
    return out


def stones(a, wide, narrow, d):
    """A hoop of the surround as its stones with thin dark joints between them: pieces. The joints
    lie in the stones' face, so that the sides along the round stay one smooth surface."""
    at, half, pieces = a["at"], a["joints"]["wide"] / 2, []
    for a0, a1 in ((at + narrow, at + wide), (at - wide, at - narrow)):
        z = a["foot"]
        for h in _levels(a):
            pieces.append(Piece(box(a0, a1, z, h - half), d, "stone", "stone"))
            pieces.append(Piece(box(a0, a1, h - half, h + half), d, "joint", "stone"))
            z = h + half
        if a["spring"] - z > 1e-6:
            pieces.append(Piece(box(a0, a1, z, a["spring"]), d, "stone", "stone"))
    centre, before = (at, a["spring"]), None
    for t0, t1, n in _turns(a):
        if before is not None:
            ring = arc(centre, wide, before, t0, 1) + arc(centre, narrow, t0, before, 1)
            pieces.append(Piece(ring, d, "joint", "stone"))
        ring = arc(centre, wide, t0, t1, n) + arc(centre, narrow, t1, t0, n)
        pieces.append(Piece(ring, d, "stone"))
        before = t1
    return pieces


def hoop(a, r, foot=None):
    """The outline of radius `r` of the surround, anticlockwise from its foot on the left, with
    every point that its stones have."""
    at, half = a["at"], a["joints"]["wide"] / 2
    foot = a["foot"] if foot is None else foot
    ups = [h for z in _levels(a) for h in (z - half, z + half)]
    ups = [z for z in ups if foot < z < a["spring"] - 1e-6]
    ring = [(at - r, foot), (at + r, foot), *((at + r, z) for z in ups)]
    for t0, t1, n in _turns(a):
        ring += arc((at, a["spring"]), r, t0, t1, n)
    return ring + [(at - r, z) for z in reversed(ups)]


def steps(a, orders, out):
    """All the hoops: the first from the `outer` radius stands `out` from the wall, each of the
    `orders` is the (radius, depth) of the next, and the last radius is the arch's `hole`."""
    radii = [a["outer"], *(r for r, _ in orders), a["hole"]]
    depths = [-out, *(d for _, d in orders)]
    pairs = zip(radii, radii[1:], strict=False)
    return [p for pair, d in zip(pairs, depths, strict=True) for p in stones(a, *pair, d)]
