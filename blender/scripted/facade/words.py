"""Words in raised letters whose letters differ in breadth: the shapes come from the building's own
module. Pure; faces are rings of (s, u, z) that look out."""

from kassertheater.letters import plate

from .patchwork import around


def word(shapes, line, a, z, off, text, gap):
    """`text` between two places `a` on a wall and two heights as thin plates that stand `off` the
    wall. `shapes` is {letter: (outline, hole or None, ...)} on a field one unit high; `gap` is the
    space between two letters in heights, and all letters are stretched alike until the word
    fits."""
    tall = z[1] - z[0]
    broad = [max(x for x, _ in shapes[c][0]) for c in text]
    wide = ((a[1] - a[0]) / tall - gap * (len(text) - 1)) / sum(broad)
    at, out = a[0], []
    for c, b in zip(text, broad, strict=True):
        outline, *holes = shapes[c]
        rings = around(outline, [hole for hole in holes if hole])
        out += plate(line, at, z, [[(wide * x, y) for x, y in ring] for ring in rings], off)
        at += (wide * b + gap) * tall
    return out
