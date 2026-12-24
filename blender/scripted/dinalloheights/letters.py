"""The names on the halls in black serif capitals, one unit high: those of Panzer Athletic Center
and Schmitt Hall, whose type is of the same kind, with B, G, K and W drawn after the photographs of
the four names. Pure."""

from facade.patchwork import around
from kassertheater.letters import plate
from panzercenter.letters import ALL
from schmitthall.letters import SHAPES

GAP = 0.07  # between two letters, in heights
SPACE = 0.42  # between two words

MORE = {
    "W": [(0, 1), (0, 0.965), (0.06, 0.94), (0.27, 0), (0.33, 0), (0.53, 0.66), (0.72, 0),
          (0.78, 0), (1, 0.94), (1.06, 0.965), (1.06, 1), (0.82, 1), (0.82, 0.965), (0.92, 0.94),
          (0.78, 0.27), (0.58, 0.94), (0.48, 0.94), (0.35, 0.27), (0.21, 0.94), (0.3, 0.965),
          (0.3, 1)],
    "K": [(0, 0), (0.29, 0), (0.29, 0.035), (0.22, 0.07), (0.22, 0.4), (0.31, 0.5), (0.56, 0.06),
          (0.5, 0.035), (0.5, 0), (0.8, 0), (0.8, 0.035), (0.74, 0.06), (0.42, 0.61),
          (0.66, 0.93), (0.74, 0.965), (0.74, 1), (0.48, 1), (0.48, 0.965), (0.56, 0.93),
          (0.22, 0.49), (0.22, 0.93), (0.29, 0.965), (0.29, 1), (0, 1), (0, 0.965), (0.07, 0.93),
          (0.07, 0.07), (0, 0.035)],
    "G": [(0.5, -0.01), (0.62, 0.02), (0.74, 0.08), (0.74, 0.4), (0.8, 0.44), (0.8, 0.475),
          (0.52, 0.475), (0.52, 0.44), (0.59, 0.4), (0.59, 0.1), (0.5, 0.05), (0.36, 0.08),
          (0.24, 0.2), (0.18, 0.35), (0.16, 0.5), (0.18, 0.68), (0.25, 0.85), (0.36, 0.94),
          (0.47, 0.96), (0.58, 0.91), (0.66, 0.8), (0.69, 0.7), (0.72, 0.7), (0.71, 1),
          (0.68, 1), (0.65, 0.96), (0.56, 1), (0.45, 1.01), (0.28, 0.97), (0.13, 0.86),
          (0.03, 0.7), (0, 0.5), (0.03, 0.3), (0.12, 0.14), (0.28, 0.02), (0.4, -0.01)],
}  # fmt: skip
B = [(0, 0), (0.36, 0), (0.52, 0.05), (0.61, 0.15), (0.62, 0.28), (0.57, 0.42), (0.45, 0.52),
     (0.54, 0.6), (0.58, 0.73), (0.55, 0.88), (0.46, 0.97), (0.33, 1), (0, 1), (0, 0.965),
     (0.07, 0.93), (0.07, 0.07), (0, 0.035)]  # fmt: skip
BOWLS = [
    [(0.22, 0.06), (0.35, 0.06), (0.44, 0.13), (0.46, 0.27), (0.43, 0.4), (0.34, 0.48),
     (0.22, 0.48)],
    [(0.22, 0.54), (0.32, 0.54), (0.4, 0.62), (0.42, 0.74), (0.4, 0.87), (0.32, 0.945),
     (0.22, 0.945)],
]  # fmt: skip
GLYPHS = {
    c: (ring, [hole] if hole else []) for c, (ring, hole) in {"D": SHAPES["D"], **ALL}.items()
}
GLYPHS |= {c: (ring, []) for c, ring in MORE.items()} | {"B": (B, BOWLS)}


def word(line, a, z, off, text):
    """The text between two places on a wall as thin plates that stand between the two distances
    `off` from it; the letters are as broad as the text then lets them be."""
    tall = z[1] - z[0]
    broad = [max(x for x, _ in GLYPHS[c][0]) if c != " " else SPACE for c in text]
    wide = ((a[1] - a[0]) / tall - GAP * (len(text) - 1)) / sum(broad)
    at, out = a[0], []
    for c, b in zip(text, broad, strict=True):
        if c != " ":
            rings = around(*GLYPHS[c])
            out += plate(line, at, z, [[(wide * x, y) for x, y in ring] for ring in rings], off)
        at += (wide * b + GAP) * tall
    return out
