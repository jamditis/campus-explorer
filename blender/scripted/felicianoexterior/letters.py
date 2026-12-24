"""The gold letters over the south and east doors of the Feliciano School of Business, and the year
cut into the stone beside the east ones. The shapes are those of yogistadium/figures.py; the F is
drawn here. Pure."""

from facade.patchwork import Piece, around
from facade.words import word
from yogistadium import figures

GAP = 0.13  # between two letters, in heights of a letter
SHAPES = {c: figures.SHAPES[c] for c in "ABCEHILNOSU0125"} | {
    "F": ([(0, 0), (0.2, 0), (0.2, 0.41), (0.6, 0.41), (0.6, 0.58), (0.2, 0.58), (0.2, 0.83),
           (0.66, 0.83), (0.66, 1), (0, 1)],),
}  # fmt: skip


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
