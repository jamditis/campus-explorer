"""The narrow capitals of the name over the entrance: those of facade/plainletters.py with an F and
an L. Pure."""

from facade.plainletters import FLAT, PEN
from facade.plainletters import SHAPES as PLAIN

F = [(0, 0), (PEN, 0), (PEN, 0.4), (0.6, 0.4), (0.6, 0.57), (PEN, 0.57), (PEN, 1 - FLAT),
     (0.66, 1 - FLAT), (0.66, 1), (0, 1)]  # fmt: skip
L = [(0, 0), (0.64, 0), (0.64, FLAT), (PEN, FLAT), (PEN, 1), (0, 1)]

SHAPES = {**PLAIN, "F": (F,), "L": (L,)}
