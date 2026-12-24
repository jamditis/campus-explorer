"""Walls of split-face concrete blocks in running bond: the mortar lies a little behind the wall's
face, as a patch for relief.skin, and the blocks stand in it as closed boxes flush with that face.
Pure.

`n` has the `course` (a block's height with its joint), the `long` (its length with its joint), the
`joint`, how `deep` it lies, and one joint's height `z` and place `a` that set the bond."""

import math

from .masonry import block
from .relief import Patch


def levels(z, n):
    """The courses between two heights: [(which one, its foot, its head)]."""
    half, out = n["joint"] / 2, []
    for k in range(
        math.floor((z[0] - n["z"]) / n["course"]), math.ceil((z[1] - n["z"]) / n["course"])
    ):
        low = n["z"] + k * n["course"]
        z0, z1 = max(z[0], low + half), min(z[1], low + n["course"] - half)
        if z1 - z0 > 2 * half:
            out.append((k, z0, z1))
    return out


def joints(a, z, n, edge=0.02):
    """The level joints only, for walls far from any path: patches of a wall of blocks. The
    outermost `edge` stays plain, so that the next wall can join on."""
    found = [z1 for _, _, z1 in levels(z, n)][:-1]
    return [Patch(a[0] + edge, a[1] - edge, h, h + n["joint"], n["deep"], "mortar") for h in found]


def bed(a, z, n, edge=0.02):
    """The mortar behind the blocks of `bond`, as the first of the wall's patches."""
    return Patch(a[0] + edge, a[1] - edge, z[0] + edge, z[1] - edge, n["deep"], "mortar")


def _less(box, hole, gap):
    """What is left of a block round an opening with a joint round it, as rectangles."""
    (a0, a1, z0, z1), (h0, h1, y0, y1) = box, hole
    h0, h1, y0, y1 = h0 - 2.6 * gap, h1 + 2.6 * gap, y0 - 2.6 * gap, y1 + 2.6 * gap
    if a1 <= h0 or a0 >= h1 or z1 <= y0 or z0 >= y1:
        return [box]
    lo, hi = max(a0, h0), min(a1, h1)
    out = [(a0, lo, z0, z1), (hi, a1, z0, z1), (lo, hi, z0, y0), (lo, hi, y1, z1)]
    return [r for r in out if r[1] - r[0] > 6 * gap and r[3] - r[2] > 6 * gap]


def bond(line, a, z, n, holes=(), edge=0.02):
    """The blocks of a wall between two values of `a` and of `z`, as closed boxes. They stay clear
    of the `holes` (a0, a1, z0, z1)."""
    half, out = n["joint"] / 2, []
    (a0, a1), z = (a[0] + edge, a[1] - edge), (z[0] + edge, z[1] - edge)
    for k, z0, z1 in levels(z, n):
        shift = n["a"] + (k % 2) * n["long"] / 2
        for i in range(
            math.floor((a0 - shift) / n["long"]), math.ceil((a1 - shift) / n["long"]) + 1
        ):
            p, q = shift + i * n["long"] + half, shift + (i + 1) * n["long"] - half
            pieces = [(max(a0, p), min(a1, q), z0, z1)]
            pieces = [r for r in pieces if r[1] - r[0] > 2 * half]
            for hole in holes:
                pieces = [r for piece in pieces for r in _less(piece, hole, half)]
            for x0, x1, y0, y1 in pieces:
                out += block(line, (x0, x1), (0.0, n["deep"] + 0.02), (y0, y1))
    return out
