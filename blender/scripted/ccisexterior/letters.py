"""The black letters over the entrance of the Center for Computing and Information Science: the
narrow capitals of facade/plainletters.py with an F and a U. Pure: a part is (label, [(material
key, faces), ...], rods); a face is a ring of (s, u, z) that looks out."""

from facade import words
from facade.lines import Line
from facade.plainletters import FLAT, PEN
from facade.plainletters import SHAPES as PLAIN

F = [
    (0, 0),
    (PEN, 0),
    (PEN, 0.4),
    (0.6, 0.4),
    (0.6, 0.57),
    (PEN, 0.57),
    (PEN, 1 - FLAT),
    (0.66, 1 - FLAT),
    (0.66, 1),
    (0, 1),
]
U = [
    (0, 1),
    (0, 0.25),
    (0.06, 0.1),
    (0.2, 0),
    (0.56, 0),
    (0.7, 0.1),
    (0.76, 0.25),
    (0.76, 1),
    (0.56, 1),
    (0.56, 0.29),
    (0.47, 0.18),
    (0.29, 0.18),
    (0.2, 0.29),
    (0.2, 1),
]
SHAPES = {**PLAIN, "F": (F,), "U": (U,)}


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    (at, way), out = plan["wall"], []
    line = Line(tuple(at), way)
    for text, a, b in plan["words"]:
        out += words.word(SHAPES, line, (a, b), plan["z"], plan["off"], text, plan["gap"])
    return [("", [("black", out)], [])]
