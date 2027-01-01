"""A notice board on the lawn beside the walk at Broad Street, with a drawn poster of a canal boat
that climbs a hill. An invention of this model: no such board stands in the street."""

import letters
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
    "hill": looks.paint("#6d8262"),
    "red": looks.paint("#8a3f2f"),
    "white": looks.paint("#f2ecdc"),
    "sun": looks.paint("#e6b765"),
    "stone": looks.paint("#9a9486"),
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
        poster(w, half, a[2] + 1.02)
        for at, z, wide, high, paper, lines in (
            (0.2, 1.52, 0.27, 0.38, "old", 6),
            (0.22, 1.08, 0.3, 0.34, "blue", 5),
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


def poster(w, mid, z):
    """A hill with rails, a boat in its cradle halfway up, a rope and a stone house at the top."""
    wide, high = 0.72, 0.94
    s0 = mid - wide / 2
    w.flat(s0, s0 + wide, z, z + high, "paper", 0.004)
    foot, tall = z + 0.225, 0.47

    def draw(mat, layer, *pts):
        """A shape in hundredths of the picture, from its lower left corner."""
        flat = [(s0 + 0.03 + (wide - 0.06) * x / 100, foot + tall * y / 100) for x, y in pts]
        area = sum(
            a[0] * b[1] - b[0] * a[1] for a, b in zip(flat, [*flat[1:], flat[0]], strict=True)
        )
        flat = flat if area > 0 else flat[::-1]
        w.m.poly([w.at(x, y, 0.004 + 0.003 * layer) for x, y in flat], w.mats[mat])

    slope = lambda x: 14 + 0.52 * (x - 12)  # noqa: E731
    draw("blue", 1, (0, 0), (100, 0), (100, 100), (0, 100))
    draw("sun", 2, (14, 80), (17, 74), (23, 74), (26, 80), (23, 86), (17, 86))
    draw("hill", 2, (0, 0), (100, 0), (100, slope(80)), (80, slope(80)), (12, 14), (0, 13))
    for k in range(9):  # ties under the rails
        x = 15 + 7.4 * k
        draw(
            "ink", 3, (x, slope(x) - 5), (x + 2, slope(x) - 4), (x + 2, slope(x)), (x, slope(x) - 1)
        )
    draw("ink", 4, (12, 13), (80, slope(80) - 1), (80, slope(80) + 1), (12, 15))
    at = slope(80)  # the house on the hill
    draw("stone", 3, (82, at), (97, at), (97, at + 17), (82, at + 17))
    draw("red", 4, (80, at + 16), (99, at + 16), (89.5, at + 28))
    draw("ink", 4, (87.5, at), (92, at), (92, at + 10), (87.5, at + 10))
    draw("ink", 3, (58, slope(58) + 9), (82, at + 9), (82, at + 10.2), (58, slope(58) + 10.2))
    for x in (33, 53):  # wheels
        y = slope(x) + 3.5
        draw("ink", 5, (x - 3, y), (x - 1.5, y - 3.6), (x + 1.5, y - 3.6), (x + 3, y),
             (x + 1.5, y + 3.6), (x - 1.5, y + 3.6))  # fmt: skip
    up = lambda x, h: (x, slope(x) + h)  # noqa: E731
    draw("ink", 4, up(28, 5), up(60, 5), up(60, 8), up(28, 8))
    draw("red", 5, up(28, 8), up(57, 8), up(62, 13), up(62, 21), up(25, 21), up(25, 12))
    draw("white", 6, up(25, 18.5), up(62, 18.5), up(62, 21), up(25, 21))
    draw("white", 5, up(29, 21), up(39, 21), up(39, 31), up(29, 31))
    draw("ink", 6, up(32, 24), up(36, 24), up(36, 28), up(32, 28))
    letters.write(w, "BOATS UPHILL", 0.06, mid, z + 0.79, "red", 0.009)
    letters.write(w, "See the stone house on", 0.034, mid, z + 0.135, "ink", 0.009, bold=False)
    letters.write(w, "JFK DRIVE NORTH", 0.043, mid, z + 0.05, "ink", 0.009)
    for x in (0.03, wide - 0.03):
        for y in (0.025, high - 0.025):
            pin(w, s0 + x, z + y, 0.012)
