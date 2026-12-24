"""The gold letters over the south and east doors of the Feliciano School of Business, and the year
cut into the stone beside the east ones. The shapes are those of yogistadium/figures.py, drawn
with a finer pen; the F is drawn here. Pure."""

import math

from facade.lines import grown
from facade.patchwork import Piece, around
from facade.words import word
from yogistadium import figures

GAP = 0.13  # between two letters, in heights of a letter
FINE = 0.022  # how far the simpler outlines may leave the drawn ones, in heights of a letter
THIN = 0.02  # by how much every stroke loses on both sides, in heights of a letter


def plain(ring, fine=FINE):
    """A closed ring with only those of its points that hold its shape to `fine`."""

    def held(points):
        (x0, y0), (x1, y1) = points[0], points[-1]
        long = math.hypot(x1 - x0, y1 - y0)
        off = [abs((x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)) / long for x, y in points]
        k = max(range(len(points)), key=off.__getitem__)
        return (
            held(points[: k + 1])[:-1] + held(points[k:])
            if off[k] > fine
            else [points[0], points[-1]]
        )

    far = max(range(len(ring)), key=lambda i: math.dist(ring[0], ring[i]))
    return held(ring[: far + 1])[:-1] + held([*ring[far:], ring[0]])[:-1]


def thinner(outline, *eyes):
    """A letter drawn with a finer pen, as high as before."""
    rings = [grown(outline, -THIN), *(grown(eye, THIN) for eye in eyes)]
    k = 1 / (1 - 2 * THIN)
    return tuple([(k * (x - THIN), k * (y - THIN)) for x, y in ring] for ring in rings)


_F = [(0, 0), (0.2, 0), (0.2, 0.41), (0.6, 0.41), (0.6, 0.58), (0.2, 0.58), (0.2, 0.83),
      (0.66, 0.83), (0.66, 1), (0, 1)]  # fmt: skip
SHAPES = {c: thinner(*map(plain, figures.SHAPES[c])) for c in "ABCEHILNOSU0125"}
SHAPES["F"] = thinner(_F)


def line_of(line, text, a, z, off, space=0.36):
    """A line of words as closed plates between two values each of `a` and of `z`, and between the
    two distances `off` before the wall. All letters are stretched alike, not the spaces."""
    broad = {c: max(x for x, _ in SHAPES[c][0]) for c in set(text) - {" "}}
    words, tall = text.split(), z[1] - z[0]
    drawn = [(sum(broad[c] for c in w), GAP * (len(w) - 1)) for w in words]
    free = (a[1] - a[0]) / tall - space * (len(words) - 1) - sum(g for _, g in drawn)
    k, at, out = free / sum(b for b, _ in drawn), a[0], []
    for w, (b, g) in zip(words, drawn, strict=True):
        wide = (b * k + g) * tall
        out += word(SHAPES, line, (at, at + wide), z, off, w, GAP)
        at += wide + space * tall
    return out


def cut(outline, text, a, z, d, deep, what):
    """An outline with figures cut into it, as patchwork pieces: the face at `d`, the figures
    `deep` in it. `a` is where the first begins, and they keep their own proportions."""
    tall, at, holes, pieces = z[1] - z[0], a, [], []
    for c in text:
        ring, *eyes = ([(at + x * tall, z[0] + y * tall) for x, y in r] for r in SHAPES[c])
        holes.append(ring)
        pieces += [Piece(r, d + deep, what) for r in around(ring, eyes)]
        pieces += [Piece(eye, d, what) for eye in eyes]
        at += (max(x for x, _ in SHAPES[c][0]) + 0.22) * tall
    return [Piece(r, d, what) for r in around(outline, holes)] + pieces
