"""The letters W, K and F for the type of serifs.py, whose `word` this module hands on with them."""

from moreheadhall.serifs import FINE, FOOT, STEM, THICK, _bars

from . import serifs


def _w():
    t = THICK
    ring = [(0.29, -0.02), (0.35, -0.02), (0.55, 0.7), (0.75, -0.02), (0.81, -0.02), (1.07, 1 - t),
            (1.14, 1 - t), (1.14, 1), (0.91, 1), (0.91, 1 - t), (0.99, 1 - t), (0.83, 0.28),
            (0.63, 1), (0.46, 1), (0.51, 0.84), (0.365, 0.28), (0.25, 1 - t), (0.32, 1 - t),
            (0.32, 1), (0.0, 1), (0.0, 1 - t), (0.07, 1 - t)]  # fmt: skip
    return [ring], 1.14


def _k():
    s, t = FOOT, THICK
    ring = [(-s, 0), (STEM + s, 0), (STEM + s, t), (STEM, t), (STEM, 0.36), (0.27, 0.46), (0.52, t),
            (0.46, t), (0.46, 0), (0.8, 0), (0.8, t), (0.72, t), (0.385, 0.59), (0.6, 1 - t),
            (0.68, 1 - t), (0.68, 1), (0.42, 1), (0.42, 1 - t), (0.5, 1 - t), (STEM, 0.47),
            (STEM, 1 - t), (STEM + s, 1 - t), (STEM + s, 1), (-s, 1), (-s, 1 - t), (0, 1 - t),
            (0, t), (-s, t)]  # fmt: skip
    return [ring], 0.8


def _f():
    ((first, *rest),) = _bars([(0.46, FINE, 0.4, 0.07), (1 - FINE, FINE, 0.54, 0.22)])
    foot = [(STEM + FOOT, 0), (STEM + FOOT, THICK), (STEM, THICK)]
    return [[first, *foot, *rest]], 0.54


serifs.LETTERS.update({"W": _w, "K": _k, "F": _f})
word = serifs.word
