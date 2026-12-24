"""BOHN HALL in black serif capitals, one unit high: the shapes of the music school's letters with a
B drawn after the photograph of 2023. Pure."""

from facade.patchwork import around
from kassertheater.letters import plate
from panzercenter.letters import ALL

B = (
    [(0, 0), (0.36, 0), (0.5, 0.04), (0.6, 0.13), (0.63, 0.27), (0.6, 0.4), (0.5, 0.49),
     (0.41, 0.52), (0.52, 0.6), (0.56, 0.74), (0.52, 0.89), (0.43, 0.97), (0.32, 1), (0, 1),
     (0, 0.965), (0.07, 0.93), (0.07, 0.07), (0, 0.035)],
    [(0.21, 0.055), (0.34, 0.055), (0.44, 0.11), (0.48, 0.26), (0.44, 0.41), (0.33, 0.475),
     (0.21, 0.475)],
    [(0.21, 0.54), (0.31, 0.54), (0.39, 0.6), (0.42, 0.74), (0.39, 0.88), (0.31, 0.945),
     (0.21, 0.945)],
)  # fmt: skip


def shape(c):
    """A letter's outline and its holes."""
    if c == "B":
        return B[0], [*B[1:]]
    outline, hole = ALL[c]
    return outline, [hole] if hole else []


def word(line, a, z, off, text, gap):
    """A word between two places on a wall as thin plates; `gap` is the space between letters in
    heights, the letters are as broad as the word then lets them be."""
    tall = z[1] - z[0]
    broad = [max(x for x, _ in shape(c)[0]) for c in text]
    wide = ((a[1] - a[0]) / tall - gap * (len(text) - 1)) / sum(broad)
    at, out = a[0], []
    for c, b in zip(text, broad, strict=True):
        rings = around(*shape(c))
        out += plate(line, at, z, [[(wide * x, y) for x, y in ring] for ring in rings], off)
        at += (wide * b + gap) * tall
    return out
