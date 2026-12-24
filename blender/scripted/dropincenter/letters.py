"""The gold serif capitals DROP IN CENTER and HEALTH PROMOTION. Most of them are the letters of
Morehead and Chapin Hall; the T is drawn here. Pure."""

from chapinhall.letters import glyph
from kassertheater.letters import plate
from moreheadhall.serifs import FINE, LETTERS, STEM

SPACE = 0.55


def _t():
    f, x = FINE, 0.3
    ring = [(x - 0.075, 0), (x + STEM + 0.075, 0), (x + STEM + 0.075, 0.06), (x + STEM, 0.06),
            (x + STEM, 1 - f), (0.68, 1 - f), (0.72, 0.76), (0.77, 0.76), (0.77, 1), (0, 1),
            (0, 0.76), (0.05, 0.76), (0.09, 1 - f), (x, 1 - f), (x, 0.06),
            (x - 0.075, 0.06)]  # fmt: skip
    return [ring], 0.77


def shape(letter):
    """(the outlines of a letter one unit high, how wide it is)."""
    if letter == "T":
        return _t()
    if letter in LETTERS:
        return LETTERS[letter]()
    rings = glyph(letter, 0.02)
    left = min(x for r in rings for x, _ in r)
    return [[(x - left, y) for x, y in r] for r in rings], max(
        x for r in rings for x, _ in r
    ) - left


def word(line, text, a, z, off):
    """A text between two places on a wall as closed plates, with even gaps between its letters."""
    tall = z[1] - z[0]
    made = [None if c == " " else shape(c) for c in text]
    broad = [tall * (SPACE if m is None else m[1]) for m in made]
    gap = (a[1] - a[0] - sum(broad)) / max(1, len(text) - 1)
    x, out = a[0], []
    for m, wide in zip(made, broad, strict=True):
        if m is not None:
            out += plate(line, x + tall * min(p[0] for r in m[0] for p in r), z, m[0], off)
        x += wide + gap
    return out
