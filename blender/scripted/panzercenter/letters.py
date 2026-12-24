"""The names over the front's doors in black serif capitals, one unit high: the ones of the music
school and four more, drawn after the photograph of 2026. Pure."""

from chapinhall.letters import SHAPES
from facade.patchwork import around
from kassertheater.letters import plate

MORE = {
    "E": [(0, 0), (0.57, 0), (0.61, 0.27), (0.58, 0.27), (0.5, 0.06), (0.22, 0.06), (0.22, 0.48),
          (0.38, 0.48), (0.42, 0.38), (0.45, 0.38), (0.45, 0.66), (0.42, 0.66), (0.38, 0.55),
          (0.22, 0.55), (0.22, 0.945), (0.47, 0.945), (0.54, 0.76), (0.57, 0.76), (0.56, 1),
          (0, 1), (0, 0.965), (0.07, 0.93), (0.07, 0.07), (0, 0.035)],
    "T": [(0.2, 0), (0.49, 0), (0.49, 0.035), (0.42, 0.07), (0.42, 0.945), (0.58, 0.945),
          (0.65, 0.74), (0.69, 0.74), (0.68, 1), (0.01, 1), (0, 0.74), (0.04, 0.74),
          (0.11, 0.945), (0.27, 0.945), (0.27, 0.07), (0.2, 0.035)],
    "Z": [(0, 0), (0.62, 0), (0.65, 0.28), (0.62, 0.28), (0.53, 0.06), (0.19, 0.06), (0.61, 0.97),
          (0.61, 1), (0.04, 1), (0.02, 0.74), (0.05, 0.74), (0.13, 0.945), (0.42, 0.945),
          (0, 0.035)],
}  # fmt: skip
R = (
    [(0, 0), (0.29, 0), (0.29, 0.035), (0.22, 0.07), (0.22, 0.46), (0.3, 0.46), (0.56, 0),
     (0.77, 0), (0.77, 0.035), (0.71, 0.06), (0.45, 0.48), (0.55, 0.55), (0.59, 0.65),
     (0.6, 0.74), (0.57, 0.87), (0.49, 0.96), (0.35, 1), (0, 1), (0, 0.965), (0.07, 0.93),
     (0.07, 0.07), (0, 0.035)],
    [(0.22, 0.52), (0.33, 0.52), (0.42, 0.6), (0.44, 0.73), (0.42, 0.86), (0.33, 0.945),
     (0.22, 0.945)],
)  # fmt: skip
ALL = SHAPES | {c: (ring, None) for c, ring in MORE.items()} | {"R": R}


def word(line, a, z, off, text, gap):
    """A word between two places on a wall as thin plates; `gap` is the space between letters in
    heights, the letters are as broad as the word then lets them be."""
    tall = z[1] - z[0]
    broad = [max(x for x, _ in ALL[c][0]) for c in text]
    wide = ((a[1] - a[0]) / tall - gap * (len(text) - 1)) / sum(broad)
    at, out = a[0], []
    for c, b in zip(text, broad, strict=True):
        outline, hole = ALL[c]
        rings = around(outline, [hole] if hole else [])
        out += plate(line, at, z, [[(wide * x, y) for x, y in ring] for ring in rings], off)
        at += (wide * b + gap) * tall
    return out
