"""The letters F, G, I and Y of the name over the door, for the plates of kassertheater/letters.py,
which has the others: a plain upright type with even strokes. Pure."""

from kassertheater.letters import PEN as P
from kassertheater.letters import glyph

OWN = {
    "G": [[(0.8, 0.52), (0.44, 0.52), (0.44, 0.52 - P), (0.8 - P, 0.52 - P), (0.8 - P, 0.24),
           (0.46, P), (0.32, P), (P, 0.32), (P, 0.68), (0.32, 1 - P), (0.46, 1 - P),
           (0.64, 0.74), (0.8, 0.8), (0.56, 1), (0.26, 1), (0, 0.74), (0, 0.26), (0.26, 0),
           (0.52, 0), (0.8, 0.12)]],
    "F": [[(0, 0), (P, 0), (P, 0.42), (0.44, 0.42), (0.44, 0.42 + P), (P, 0.42 + P), (P, 1 - P),
           (0.52, 1 - P), (0.52, 1), (0, 1)]],
    "I": [[(0, 0), (P, 0), (P, 1), (0, 1)]],
    "Y": [[(0.33, 0), (0.33 + P, 0), (0.33 + P, 0.42), (0.81, 1), (0.63, 1), (0.4075, 0.58),
           (0.18, 1), (0, 1), (0.33, 0.42)]],
}  # fmt: skip


def rings(text, gap=0.14, space=0.42):
    """The words as [(letter's outlines, where its left edge stands)] on a field one unit high,
    and their whole length."""
    out, x = [], 0.0
    for c in text:
        if c == " ":
            x += space - gap
            continue
        held = OWN.get(c) or glyph(c)
        a = [p[0] for ring in held for p in ring]
        out.append((held, x))
        x += max(a) - min(a) + gap
    return out, x - gap
