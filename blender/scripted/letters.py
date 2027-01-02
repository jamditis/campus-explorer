"""Capitals drawn as strokes, for lettering inlaid in paving or fixed to a wall: no font file, the
same shapes in every build. Pure, tested in tests/py/test_letters.py.

A text (capitals, and a sign's wheelchair and arrow) becomes flat four-cornered pieces in its own
plane: x along the line with 0 at its middle, y up from the letters' feet, in metres. `placer` lays
that plane on the ground, straight or bent round a circle. The letters follow a thin geometric face
(Futura and its kin): round G and U, a pointed M.
"""

import math

import geom

T = 0.12  # a stroke's thickness, as all numbers below in heights of a capital
GAP, SPACE = 0.17, 0.42  # between two letters, and between two words
H = T / 2


def _arc(cx, cy, r, a0, a1, step=15):
    n = max(2, round(abs(a1 - a0) / step))
    turn = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    return [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in turn]


STEM = [(H, 0), (H, 1)]

# letter -> its width and its strokes, each a line of points along the stroke's middle
GLYPHS = {
    "A": (0.86, [[(0.06, 0), (0.43, 1)], [(0.8, 0), (0.43, 1)], [(0.17, 0.3), (0.69, 0.3)]]),
    "B": (0.62, [STEM, [(0, 1 - H), *_arc(0.28, 0.75, 0.25 - H, 90, -90), (0, 0.56)],
                 [(0, 0.5), *_arc(0.31, 0.28, 0.28 - H, 90, -90), (0, H)]]),
    "C": (0.86, [_arc(0.5, 0.5, 0.5 - H, 45, 315)]),
    "D": (0.74, [STEM, [(0, 1 - H), *_arc(0.24, 0.5, 0.5 - H, 90, -90), (0, H)]]),
    "E": (0.5, [STEM, *([(0, y), (x, y)] for y, x in ((H, 0.5), (0.5, 0.46), (1 - H, 0.5)))]),
    "F": (0.5, [STEM, [(0, 0.5), (0.45, 0.5)], [(0, 1 - H), (0.5, 1 - H)]]),
    "G": (1.0, [[*_arc(0.5, 0.5, 0.5 - H, 45, 345), (1 - H, 0.44), (1 - H, 0.5 + H)],
                [(1 - H, 0.5), (0.56, 0.5)]]),
    "&": (0.78, [[(0.72, 0.055), (0.17, 0.72), *_arc(0.32, 0.79, 0.15, 205, -45),
                  *_arc(0.28, 0.27, 0.21, 135, 300), (0.7, 0.46)]]),
    "H": (0.74, [STEM, [(0.68, 0), (0.68, 1)], [(0, 0.5), (0.74, 0.5)]]),
    "I": (0.12, [STEM]),
    "K": (0.68, [STEM, [(0.1, 0.42), (0.58, 1)], [(0.25, 0.6), (0.6, 0)]]),
    "L": (0.44, [STEM, [(0, H), (0.44, H)]]),
    "M": (1.0, [[(0.07, 0), (0.17, 1)], [(0.17, 1), (0.5, 0.1)], [(0.5, 0.1), (0.83, 1)],
                [(0.83, 1), (0.93, 0)]]),
    "N": (0.76, [STEM, [(0.08, 1), (0.68, 0)], [(0.7, 0), (0.7, 1)]]),
    "O": (1.0, [_arc(0.5, 0.5, 0.5 - H, 0, 360)]),
    "P": (0.58, [STEM, [(0, 1 - H), *_arc(0.28, 0.71, 0.29 - H, 90, -90), (0, 0.48)]]),
    "R": (0.62, [STEM, [(0, 1 - H), *_arc(0.3, 0.71, 0.29 - H, 90, -90), (0, 0.48)],
                 [(0.28, 0.48), (0.55, 0)]]),
    "S": (0.56, [[*_arc(0.28, 0.72, 0.22, 30, 270), *_arc(0.28, 0.28, 0.22, 75, -150)]]),
    "T": (0.56, [[(0.28, 0), (0.28, 1)], [(0, 1 - H), (0.56, 1 - H)]]),
    "U": (0.72, [[(H, 1), *_arc(0.36, 0.36, 0.36 - H, 180, 360), (0.72 - H, 1)]]),
    "V": (0.8, [[(0.07, 1), (0.4, 0)], [(0.73, 1), (0.4, 0)]]),
    "W": (1.16, [[(0.06, 1), (0.32, 0)], [(0.32, 0), (0.58, 1)], [(0.58, 1), (0.84, 0)],
                 [(0.84, 0), (1.1, 1)]]),
    "5": (0.62, [[(0.56, 1 - H), (0.12, 1 - H), (0.08, 0.58), *_arc(0.3, 0.32, 0.26, 115, -140)]]),
    "6": (0.6, [_arc(0.3, 0.3, 0.3 - H, 0, 360), [(0.08, 0.38), (0.38, 1)]]),
    ".": (T, [[(H, 0), (H, T)]]),
    "X": (0.7, [[(0.07, 0), (0.63, 1)], [(0.63, 0), (0.07, 1)]]),
    "Y": (0.76, [[(0.38, 0), (0.38, 0.46)], [(0.38, 0.4), (0.07, 1)], [(0.38, 0.4), (0.69, 1)]]),
    # the wheelchair and the arrow of a sign
    "\u267f": (0.86, [_arc(0.32, 0.9, 0.1 - H, 0, 360), [(0.33, 0.76), (0.35, 0.36)],
                  [(0.35, 0.56), (0.6, 0.56)], [(0.35, 0.36), (0.66, 0.36)],
                  [(0.62, 0.4), (0.74, 0.08)], [(0.7, 0.1), (0.86, 0.14)],
                  _arc(0.3, 0.3, 0.3 - H, 125, 345)]),
    "\u2192": (2.3, [[(0, 0.44), (2.1, 0.44)], [(0, 0.56), (2.1, 0.56)],
                 [(1.7, 0.955), (2.26, 0.5)], [(1.7, 0.045), (2.26, 0.5)]]),
}  # fmt: skip


def _stroke(line):
    """The four-cornered pieces of one stroke. A straight one that stands or leans is cut level at
    its ends, so its foot and head lie on the letter's two lines."""
    if len(line) == 2 and abs(line[1][1] - line[0][1]) > abs(line[1][0] - line[0][0]):
        (x0, y0), (x1, y1) = sorted(line, key=lambda p: p[1])
        half = H * math.hypot(x1 - x0, y1 - y0) / (y1 - y0)
        return [[(x0 - half, y0), (x0 + half, y0), (x1 + half, y1), (x1 - half, y1)]]
    left, right = geom.offset(line, H), geom.offset(line, -H)
    pairs = list(zip(right, left, strict=True))
    return [[a, b, d, c] for (a, c), (b, d) in zip(pairs, pairs[1:], strict=False)]


def pieces(text, height, places=None):
    """The pieces of a line of text, `height` metres high. `places` gives the middle of each letter
    along the line, in metres from the line's middle, where they were measured."""
    marks = [c for c in text if c != " "]
    unknown = sorted(set(marks) - set(GLYPHS))
    if unknown:
        raise ValueError(f"{text!r}: no strokes for {', '.join(unknown)}")
    if places is None:
        at, x = [], 0.0
        for c in text:
            if c == " ":
                x += SPACE - GAP
                continue
            at.append(x + GLYPHS[c][0] / 2)
            x += GLYPHS[c][0] + GAP
        middle = (x - GAP) / 2
        places = [(a - middle) * height for a in at]
    if len(places) != len(marks):
        raise ValueError(f"{text!r}: {len(marks)} letters, but {len(places)} places")
    out = []
    for c, place in zip(marks, places, strict=True):
        width, strokes = GLYPHS[c]
        for ring in (r for line in strokes for r in _stroke(line)):
            out.append([(place + (x - width / 2) * height, y * height) for x, y in ring])
    return out


def fitted(text, start, end, foot, height):
    """The pieces of a text whose first letter begins at `start` and whose last one ends at `end`: a
    narrow or a wide face, as the letters on a board were measured. Its feet stand at `foot`."""
    rings = pieces(text, height)
    low, high = min(x for r in rings for x, _ in r), max(x for r in rings for x, _ in r)
    k = (end - start) / (high - low)
    return [[(start + (x - low) * k, foot + y) for x, y in r] for r in rings]


def placer(at, angle, radius=None):
    """(x, y) of the text's plane -> a point of the ground. `at` is the middle of the line's feet,
    `angle` the direction it reads in, degrees anticlockwise from east. With a `radius` the feet
    stand on a circle round the reader, and the heads look away from its middle."""
    a, (x0, y0) = math.radians(angle), at
    u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    if radius is None:
        return lambda x, y: (x0 + u[0] * x + v[0] * y, y0 + u[1] * x + v[1] * y)

    def put(x, y):
        t = x / radius
        s, r = math.sin(t) * (radius + y), math.cos(t) * (radius + y) - radius
        return x0 + u[0] * s + v[0] * r, y0 + u[1] * s + v[1] * r

    return put
