"""The hall's name in black serif capitals: the letters of the other halls and a D, drawn after the
photograph of 2015. Pure."""

from facade.patchwork import around
from kassertheater.letters import plate
from panzercenter.letters import ALL

D = (
    [(0, 0), (0.35, 0), (0.55, 0.08), (0.68, 0.27), (0.72, 0.5), (0.68, 0.73), (0.55, 0.92),
     (0.35, 1), (0, 1), (0, 0.965), (0.07, 0.93), (0.07, 0.07), (0, 0.035)],
    [(0.22, 0.055), (0.33, 0.055), (0.46, 0.14), (0.54, 0.3), (0.56, 0.5), (0.54, 0.7),
     (0.46, 0.86), (0.33, 0.945), (0.22, 0.945)],
)  # fmt: skip
SHAPES = ALL | {"D": D}


def word(line, a, z, off, text, gap):
    """A word between two places on a wall as thin plates; `gap` is the space between letters in
    heights, and the letters are as broad as the word then lets them be."""
    tall = z[1] - z[0]
    broad = [max(x for x, _ in SHAPES[c][0]) for c in text]
    wide = ((a[1] - a[0]) / tall - gap * (len(text) - 1)) / sum(broad)
    at, out = a[0], []
    for c, b in zip(text, broad, strict=True):
        outline, hole = SHAPES[c]
        rings = around(outline, [hole] if hole else [])
        out += plate(line, at, z, [[(wide * x, y) for x, y in r] for r in rings], off)
        at += (wide * b + gap) * tall
    return out
