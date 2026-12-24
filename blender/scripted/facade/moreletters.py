"""The letters V and Y for the type of serifs.py, whose `word` this module hands on with them and
with those of capitals.py."""

from moreheadhall.serifs import THICK

from . import capitals, serifs


def _v():
    t = THICK
    ring = [(0.38, -0.02), (0.45, -0.02), (0.75, 1 - t), (0.83, 1 - t), (0.83, 1), (0.55, 1),
            (0.55, 1 - t), (0.67, 1 - t), (0.47, 0.27), (0.24, 1 - t), (0.32, 1 - t), (0.32, 1),
            (0.0, 1), (0.0, 1 - t), (0.07, 1 - t)]  # fmt: skip
    return [ring], 0.83


def _y():
    t = THICK
    ring = [(0.24, 0), (0.58, 0), (0.58, t), (0.49, t), (0.49, 0.44), (0.72, 1 - t), (0.8, 1 - t),
            (0.8, 1), (0.53, 1), (0.53, 1 - t), (0.64, 1 - t), (0.46, 0.53), (0.24, 1 - t),
            (0.32, 1 - t), (0.32, 1), (0.0, 1), (0.0, 1 - t), (0.07, 1 - t), (0.33, 0.44),
            (0.33, t), (0.24, t)]  # fmt: skip
    return [ring], 0.8


serifs.LETTERS.update({"V": _v, "Y": _y})
word = capitals.word
