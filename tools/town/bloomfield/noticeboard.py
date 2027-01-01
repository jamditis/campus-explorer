"""A notice board on the lawn beside the walk at Broad Street, with sheets of writing too small to
read. An invention of this model: no such board stands in the street."""

import looks
from facade import Wall
from shaped import Shaped

PLACE, SOUTH = (46.6, -170.6), (0.21, -0.978)  # its middle; to its right, seen from the walk
WIDE, FOOT, HEAD = 1.5, 0.95, 2.05  # the board, and its edges over the ground

GREEN, DARK = looks.paint("#35503f", "wood"), looks.paint("#26382d", "wood")
CORK = looks.paint("#a98a62", "wood")
SHINGLE = ("shingle", "roof_4a4640", "#4a4640")
MATS = {
    "paper": looks.paint("#ece4cf"),
    "old": looks.paint("#d9d5c8"),
    "blue": looks.paint("#c3d3d6"),
    "ink": looks.paint("#2c3a33"),
    "faint": looks.paint("#8d8b82"),
    "pin": looks.paint("#b98a35", "metal"),
}


def build(m, p):
    x, y = SOUTH
    s = Shaped(m, (*PLACE, p.z(*PLACE)), (x, y, 0), (-y, x, 0))
    with m.inferred():
        frame(s)
        half = WIDE / 2
        a, b = s.at(-half, -0.03, 0), s.at(half, -0.03, 0)
        w = Wall(m, a[:2], b[:2], MATS)
        for at, z, wide, high, paper, lines in (
            (0.2, 1.52, 0.27, 0.38, "old", 6),
            (0.22, 1.08, 0.3, 0.34, "blue", 5),
            (0.57, 1.5, 0.3, 0.42, "blue", 7),
            (0.62, 1.07, 0.26, 0.34, "old", 5),
            (0.97, 1.3, 0.3, 0.44, "paper", 8),
            (1.31, 1.5, 0.24, 0.36, "blue", 6),
            (1.29, 1.1, 0.27, 0.32, "old", 4),
        ):
            note(w, at, a[2] + z, wide, high, paper, lines)


def frame(s):
    """Two posts, a board of cork in a green frame and a small roof of shingles."""
    half = WIDE / 2
    for way in (-1, 1):
        x = way * (half + 0.05)
        s.box((x - 0.05, x + 0.05), (-0.05, 0.05), (-0.4, 2.2), GREEN)
    s.box((-half, half), (-0.03, 0.03), (FOOT, HEAD), CORK)
    for z in (FOOT - 0.07, HEAD):
        s.box((-half, half), (-0.045, 0.045), (z, z + 0.07), GREEN)
    ends = [half + 0.2, -half - 0.2]
    for way in (-1, 1):  # each side of the roof is a board of its own; they meet at the ridge
        low = [(e, way * 0.3, 2.1) for e in ends] + [(e, 0, 2.32) for e in ends[::-1]]
        s.bar(low, [(x, y, z + 0.035) for x, y, z in low], SHINGLE)
    s.box((-half - 0.22, half + 0.22), (-0.035, 0.035), (2.33, 2.375), DARK)
    for way in (-1, 1):
        x = way * (half + 0.05)
        s.beam((x, 0, 1.98), (x, -0.24, 2.13), 0.05, 0.05, GREEN, (1, 0, 0))
        s.beam((x, 0, 1.98), (x, 0.24, 2.13), 0.05, 0.05, GREEN, (1, 0, 0))


def pin(w, s, z, out):
    r = 0.011
    ring = [(r, 0), (r / 2, r), (-r / 2, r), (-r, 0), (-r / 2, -r), (r / 2, -r)]
    w.m.poly([w.at(s + x, z + y, out) for x, y in ring], w.mats["pin"])


def note(w, s, z, wide, high, paper, lines):
    """A sheet with lines of writing too small to read."""
    w.flat(s - wide / 2, s + wide / 2, z, z + high, paper, 0.004)
    step = (high - 0.12) / lines
    for k in range(lines):
        end = wide * (0.36 - 0.1 * (k * 5 % 3))
        w.flat(s - wide * 0.38, s + end, z + 0.05 + step * k, z + 0.062 + step * k, "faint", 0.007)
    w.flat(s - wide * 0.3, s + wide * 0.3, z + high - 0.075, z + high - 0.05, "ink", 0.007)
    pin(w, s, z + high - 0.022, 0.011)
