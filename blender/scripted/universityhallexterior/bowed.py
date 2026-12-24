"""The bowed storey before the south wing: a wall on a true circle with arched windows and thin
upright joints, closed to a solid under the floor of the terrace on it. Pure."""

from itertools import pairwise

from facade import patchwork
from facade.lines import steps
from facade.patchwork import Piece, box
from facade.relief import merged, rim, walk

from . import fronts, walls

HALF, SUNK = 0.008, 0.03  # m: half the width of an upright joint, and its depth


def body(v, plan):
    """The storey that a plan entry tells: its `front`, its two `ends`, the `arches` of a kind, by
    bearing, and the `windows` in its straight ends [place, kind, foot of the glass], the heights
    `z` of its foot and of the floor, from where the `joints` between the arches begin, and the u of
    its `back`, inside the wing."""
    wall, k = fronts.front(v["front"]), plan["kinds"][v["kind"]]
    middles, (first, last) = [wall.a(p) for p in v["arches"]], (wall.a(p) for p in v["ends"])
    half, pieces, low = k["half"] + k["splay"][0][0], [], (v["z"][0], v["joints"])
    for m in middles:
        pieces += _over(m, half, k, v["z"])
    for m, n in pairwise(middles):
        c = (m + n) / 2
        pieces += [_strip(p, q, v["z"]) for p, q in ((m + half, c - HALF), (c + HALF, n - half))]
        pieces += [_strip(c - HALF, c + HALF, low), _joint(c, (v["joints"], v["z"][1]))]
    for a, b in ((-wall.turn, middles[0] - half), (middles[-1] + half, wall.turn)):
        pieces += [_strip(p, q, v["z"]) for p, q in pairwise(steps(a, b, 0.6))]
    for (place, name, z), ends in zip(
        v["windows"], ((first, -wall.turn), (wall.turn, last)), strict=True
    ):
        pieces += _window(wall.a(place), z, plan["kinds"][name], box(*ends, *v["z"]))
    made = patchwork.skin(wall, pieces)
    windows = (fronts.window(wall, m, k) for m in middles)
    return merged(_closed(made, wall.at(first), wall.at(last), v), *windows)


def _window(a, z, k, wall):
    """A straight window about `a` with its raised surround, and the piece of `wall` round it."""
    half, high, (w, top, out) = k["wide"] / 2, z + k["high"], k["surround"]
    whole, hole = box(a - half - w, a + half + w, z, high + top), box(a - half, a + half, z, high)
    panes = [
        box(*x, *y)
        for x in walls.spans(a - half, a + half, k["bar"], k["lites"][0], k["post"])
        for y in walls.spans(z, high, k["bar"], k["lites"][1], k["cross"])
    ]
    ring = [whole[0], hole[0], hole[3], hole[2], hole[1], *whole[1:]]
    pieces = [Piece(r, 0.0, "wall") for r in patchwork.around(wall, [whole])]
    pieces.append(Piece(ring, -out, "wall"))
    pieces += [Piece(r, k["back"], "frame", "wall") for r in patchwork.around(hole, panes)]
    return pieces + [Piece(r, k["back"] + k["deep"], "glass", "frame") for r in panes]


def _joint(a, z):
    return Piece(box(a - HALF, a + HALF, *z), SUNK, "joint", "wall")


def _strip(a, b, z):
    return Piece(box(a, b, *z), 0.0, "wall")


def _over(m, half, k, z):
    """The wall over and under an arch about `m` in upright strips as narrow as the arch's own
    pieces, and the joint over its crown."""
    head = fronts.hole(m, k)[1:]
    crown, top = k["spring"] + half + 0.02, z[1]
    out = [_strip(m - half, m + half, (z[0], k["foot"]))]
    out.append(_joint(m, (crown, top)))
    for (b, h), (a, g) in pairwise(head):  # from right to left
        if b - a < 1e-6:
            continue
        left, right = [(a, top)], [(b, top)]
        if abs(a - m) < 1e-6:  # the joint stands at its left
            left = [(m + HALF, top), (m + HALF, crown), (m, crown)]
        elif abs(b - m) < 1e-6:
            right = [(m, crown), (m - HALF, crown), (m - HALF, top)]
        out.append(Piece([(a, g), (b, h), *right, *left], 0.0, "wall"))
    return out


def _closed(made, left, right, v):
    """The skin with its sides, its back, its underside and the floor on it."""
    edge, back, (low, high) = rim(made), v["back"], v["z"]
    foot = walk(edge, (*left, low), (*right, low))
    top = walk(edge, (*right, high), (*left, high))[::-1]
    for ring, z in ((foot, low), (top, high)):
        ring += [(right[0], back, z), (left[0], back, z)]
    sides = [[foot[i], foot[i + 1], top[i + 1], top[i]] for i in (-3, -2, -1)]
    return merged(made, {"wall": [*sides, foot[::-1]], v["floor"]: [top]})
