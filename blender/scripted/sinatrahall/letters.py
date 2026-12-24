"""The name over the entrance in raised capitals with serifs: the letters of facade/serifs.py, and
the F and the full stop that they lack. Pure."""

from itertools import pairwise

from facade.serifs import GAP, LEAN, LETTERS
from kassertheater.letters import plate
from moreheadhall.serifs import FINE, FOOT, STEM, THICK

SPACE = 0.66  # between two words, in letter heights: wider than the kit's, as on the wall


def _f():
    s, t, f = FOOT, THICK, FINE
    ring = [
        (-s, 0), (STEM + s, 0), (STEM + s, t), (STEM, t), (STEM, 0.46), (0.35, 0.46), (0.35, 0.39),
        (0.4, 0.39), (0.4, 0.6), (0.35, 0.6), (0.35, 0.53), (STEM, 0.53), (STEM, 1 - f),
        (0.42, 1 - f), (0.47, 0.78), (0.52, 0.78), (0.52, 1), (-s, 1), (-s, 1 - t), (0, 1 - t),
        (0, t), (-s, t),
    ]  # fmt: skip
    return [ring], 0.52


def _stop():
    return [[(0, 0), (0.16, 0), (0.16, 0.16), (0, 0.16)]], 0.16


ALL = {**LETTERS, "F": _f, ".": _stop}


def line_of(line, text, a, z, off):
    """The letters of `text` as closed plates between two values each of `a` and `z` on the wall
    `line`, standing between the two distances `off` before it."""
    x, places = 0.0, []
    for before, c in pairwise(" " + text):
        if c == " ":
            x += SPACE
            continue
        rings, _ = ALL[c]()
        x -= LEAN * (before + c).count("A")
        left, right = (f(v for ring in rings for v, _ in ring) for f in (min, max))
        places.append((x - left, rings))
        x += right - left + GAP
    tall = z[1] - z[0]
    k, faces = (a[1] - a[0]) / ((x - GAP) * tall), []
    for x0, rings in places:
        shape = [[(round(v * k, 5), round(h, 5)) for v, h in ring] for ring in rings]
        faces += plate(line, a[0] + x0 * k * tall, z, shape, off)
    return faces
