"""Words in a bold sans-serif of both cases, as railway signs have them: flat faces for film on a
board or a pane, each letter drawn with a few strokes of the pen. Pure; faces are rings of
(s, u, z) that look at the reader."""

import math
from itertools import pairwise

PEN = 0.18  # the breadth of a stroke, for capitals one unit high
LOW = 0.74  # how high the small letters are
H = PEN / 2
SPACE, GAP = 0.36, 0.13  # between two words and between two letters


def _box(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _lean(x0, x1, y0, y1, wide=1.12 * PEN):
    """A slanting stroke cut level at both ends; its left corners stand at `x0` and `x1`."""
    return [(x0, y0), (x0 + wide, y0), (x1 + wide, y1), (x1, y1)]


def _arc(x, y, rx, ry, a0, a1, fine):
    """Points of an oval from one angle to another, in degrees, `fine` to a quarter."""
    n = max(1, round(abs(a1 - a0) / 90 * fine))
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in turn]


def _pull(path):
    """The quads of a stroke along a line of points, square at its ends and mitred between."""
    ways = [
        [(b - a) / math.dist(p, q) for a, b in zip(p, q, strict=True)] for p, q in pairwise(path)
    ]
    closed = math.dist(path[0], path[-1]) < 1e-9
    before, after = (ways[-1], ways[0]) if closed else (ways[0], ways[-1])
    sides = []
    for (x, y), a, b in zip(path, [before, *ways], [*ways, after], strict=True):
        nx, ny = -(a[1] + b[1]), a[0] + b[0]
        k = PEN / (nx * nx + ny * ny)
        sides.append(((x + nx * k, y + ny * k), (x - nx * k, y - ny * k)))
    return [[a[1], b[1], b[0], a[0]] for a, b in pairwise(sides)]


def _oval(x0, x1, y0, y1, fine, a0=0, a1=360):
    """The stroke round an oval that fills a field."""
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    return _pull(_arc(x, y, (x1 - x0) / 2 - H, (y1 - y0) / 2 - H, a0, a1, fine))


def _arch(x, fine, wide=0.62):
    """The arch of an n and its right leg, sprung from a stem that begins at `x`."""
    r = (wide - PEN) / 2
    return _pull([*_arc(x + H + r, LOW - H - r, r, r, 160, 0, fine), (x + wide - H, 0)])


def _snake(wide, high, fine):
    """An s: two bows that meet in the middle."""
    x, r = wide / 2, (high - PEN) / 4
    top = _arc(x, high - H - r, wide / 2 - H - 0.01, r, 25, 270, fine)
    foot = _arc(x, H + r, wide / 2 - H, r, 90, -155, fine)
    return _pull([*top, *foot[1:]])


def _shapes(c, f):
    """The faces of one letter; `f` is how fine its rounds are."""
    stem, small = _box(0, PEN, 0, 1), _box(0, PEN, 0, LOW)
    if c == "A":
        return [_lean(0, 0.35, 0, 1), _lean(0.7, 0.35, 0, 1), _box(0.25, 0.65, 0.2, 0.36)]
    if c == "B":
        bowls = [
            [(PEN, z1 - H), *_arc(0.42, (z0 + z1) / 2, 0.24, (z1 - z0) / 2 - H, 90, -90, f)]
            + [(PEN, z0 + H)]
            for z0, z1 in ((0, 0.58), (0.42, 1))
        ]
        return [stem, *_pull(bowls[0]), *_pull(bowls[1])]
    if c == "C":
        return _oval(0, 0.88, -0.01, 1.01, f, 40, 320)
    if c == "D":
        return [stem, *_pull([(PEN, 1 - H), *_arc(0.4, 0.5, 0.35, 0.5 - H, 90, -90, f), (PEN, H)])]
    if c == "E":
        bars = ((0, PEN, 0.66), (0.41, 0.41 + PEN, 0.6), (1 - PEN, 1, 0.66))
        return [stem, *(_box(PEN, x, y0, y1) for y0, y1, x in bars)]
    if c == "F":
        return [stem, _box(PEN, 0.66, 1 - PEN, 1), _box(PEN, 0.58, 0.4, 0.4 + PEN)]
    if c == "G":
        lip = [_box(0.46, 0.86, 0.36, 0.36 + PEN), _box(0.86 - PEN, 0.86, 0.12, 0.36)]
        return [*_oval(0, 0.9, -0.01, 1.01, f, 45, 318), *lip]
    if c == "H":
        return [stem, _box(0.6, 0.78, 0, 1), _box(PEN, 0.6, 0.42, 0.42 + PEN)]
    if c == "I":
        return [stem]
    if c == "J":
        return _pull([*_arc(0.3, H + 0.2, 0.21, 0.2, 190, 360, f), (0.51, 1)])
    if c == "K":
        return [stem, _lean(PEN, 0.52, 0.36, 1), _lean(0.56, 0.28, 0, 0.58)]
    if c == "L":
        return [stem, _box(PEN, 0.62, 0, PEN)]
    if c == "M":
        sides = [stem, _box(0.76, 0.94, 0, 1)]
        return [*sides, _lean(0.38, PEN - 0.02, 0, 1, 0.17), _lean(0.39, 0.61, 0, 1, 0.17)]
    if c == "N":
        return [stem, _box(0.6, 0.78, 0, 1), _lean(0.55, 0.03, 0, 1)]
    if c == "O":
        return _oval(0, 0.94, -0.01, 1.01, f)
    if c in "PR":
        bowl = [(PEN, 1 - H), *_arc(0.46, 0.72, 0.22, 0.19, 90, -90, f), (PEN, 0.53)]
        return [stem, *_pull(bowl), *([_lean(0.56, 0.36, 0, 0.46)] if c == "R" else [])]
    if c == "Q":
        return [*_oval(0, 0.94, -0.01, 1.01, f), _lean(0.74, 0.5, -0.08, 0.28)]
    if c == "S":
        return _snake(0.76, 1.01, f)
    if c == "T":
        return [_box(0.28, 0.46, 0, 1 - PEN), _box(0, 0.74, 1 - PEN, 1)]
    if c == "U":
        return _pull([(H, 1), *_arc(0.38, H + 0.29, 0.29, 0.29, 180, 360, f), (0.67, 1)])
    if c == "V":
        return [_lean(0.3, 0, 0, 1), _lean(0.3, 0.6, 0, 1)]
    if c == "W":
        half = [_lean(0.24, 0, 0, 1), _lean(0.24, 0.44, 0, 1)]
        return [*half, *[[(x + 0.44, y) for x, y in ring] for ring in half]]
    if c == "Y":
        return [_box(0.32, 0.5, 0, 0.4), _lean(0.31, 0, 0.4, 1), _lean(0.31, 0.62, 0.4, 1)]
    if c == "a":
        leg = [*_arc(0.32, LOW - H - 0.15, 0.21, 0.15, 160, 0, f), (0.53, 0)]
        bowl = [(0.44, 0.42), *_arc(0.23, 0.245, 0.14, 0.155, 95, 270, f), (0.44, 0.14)]
        return [*_pull(leg), *_pull(bowl)]
    if c == "b":
        return [stem, *_oval(0, 0.68, 0, LOW, f, -145, 145)]
    if c == "c":
        return _oval(0, 0.68, 0, LOW, f, 45, 315)
    if c == "d":
        return [_box(0.5, 0.5 + PEN, 0, 1), *_oval(0, 0.68, 0, LOW, f, 35, 325)]
    if c == "e":
        return [*_oval(0, 0.7, 0, LOW, f, 8, 320), _box(0.17, 0.53, 0.3, 0.42)]
    if c == "f":
        hook = _pull([(0.2, 0), *_arc(0.36, 0.83, 0.16, 0.08, 180, 90, f), (0.42, 0.91)])
        return [*hook, _box(0, 0.11, LOW - 0.14, LOW), _box(0.29, 0.42, LOW - 0.14, LOW)]
    if c == "g":
        tail = [(0.57, LOW), *_arc(0.33, -0.06, 0.24, 0.13, 0, -160, f)]
        return [*_oval(0, 0.64, 0, LOW, f, 35, 325), *_pull(tail)]
    if c == "h":
        return [stem, *_arch(0, f)]
    if c == "i":
        return [small, _box(0, PEN, 1 - 0.16, 1)]
    if c == "k":
        return [stem, _lean(PEN, 0.4, 0.28, LOW), _lean(0.42, 0.24, 0, 0.42)]
    if c == "l":
        return [stem]
    if c == "m":
        return [small, *_arch(0, f), *_arch(0.44, f)]
    if c == "n":
        return [small, *_arch(0, f)]
    if c == "o":
        return _oval(0, 0.72, -0.005, LOW + 0.005, f)
    if c == "p":
        return [_box(0, PEN, -0.26, LOW), *_oval(0, 0.68, 0, LOW, f, -145, 145)]
    if c == "r":
        return [small, *_pull(_arc(0.34, 0.42, 0.24, LOW - H - 0.42, 165, 75, f))]
    if c == "s":
        return _snake(0.62, LOW, f)
    if c == "t":
        hook = _pull([(0.2, 0.93), *_arc(0.33, 0.2, 0.13, 0.11, 180, 270, f), (0.41, H)])
        return [*hook, _box(0, 0.11, LOW - 0.14, LOW), _box(0.29, 0.41, LOW - 0.14, LOW)]
    if c == "u":
        r = (0.62 - PEN) / 2
        bowl = _pull([(H, LOW), *_arc(H + r, H + r, r, r, 180, 340, f)])
        return [*bowl, _box(0.62 - PEN, 0.62, 0, LOW)]
    if c == "v":
        return [_lean(0.24, 0, 0, LOW), _lean(0.24, 0.48, 0, LOW)]
    if c == "w":
        half = [_lean(0.2, 0, 0, LOW), _lean(0.2, 0.36, 0, LOW)]
        return [*half, *[[(x + 0.36, y) for x, y in ring] for ring in half]]
    if c == "x":
        return [_lean(0, 0.46, 0, LOW), _lean(0.46, 0, 0, LOW)]
    if c == "y":
        tail = _box(0.02, 0.24, -0.26, -0.11)
        return [_lean(0.24, 0, 0.02, LOW), _lean(0.135, 0.48, -0.26, LOW), tail]
    if c == "z":
        bars = [_box(0, 0.56, LOW - 0.15, LOW), _box(0, 0.56, 0, 0.15)]
        return [*bars, _lean(0.0, 0.34, 0.15, LOW - 0.15, 0.22)]
    if c == "2":
        bow = [*_arc(0.33, 0.68, 0.24, 0.32 - H, 170, -35, f), (0.12, H)]
        return [*_pull(bow), _box(0.02, 0.66, 0, PEN)]
    if c == "3":
        top = _arc(0.31, 0.745, 0.23, 0.255 - H, 160, -90, f)
        foot = _arc(0.31, 0.295, 0.25, 0.295 - H, 90, -160, f)
        return [*_pull(top), *_pull(foot)]
    if c == "4":
        return [_box(0.42, 0.6, 0, 1), _lean(0, 0.36, 0.3, 1), _box(0, 0.74, 0.2, 0.36)]
    if c == "5":
        belly = [(0.1, 0.6), *_arc(0.33, 0.33, 0.25, 0.33 - H, 90, -150, f)]
        return [_box(0.06, 0.06 + PEN, 0.5, 1), _box(0.24, 0.64, 1 - PEN, 1), *_pull(belly)]
    if c == "7":
        return [_box(0, 0.68, 1 - PEN, 1), _lean(0.12, 0.46, 0, 1 - PEN)]
    if c == "&":
        return [
            *_oval(0.1, 0.56, 0.5, 1.01, f),
            *_oval(0, 0.62, -0.01, 0.6, f),
            _lean(0.62, 0.3, 0, 0.5),
        ]
    if c == "'":
        return [_box(0, PEN, 0.68, 1)]
    if c == ".":
        return [_box(0, PEN, 0, PEN)]
    if c == "-":
        return [_box(0, 0.4, 0.34, 0.34 + PEN)]
    if c == "/":
        return [_lean(0, 0.26, -0.03, 1.03, 0.13)]
    raise KeyError(c)


def _line(text, fine):
    """The faces of a line of text with capitals one unit high, from x = 0, and its length."""
    x, drawn = -GAP, []
    for c in text:
        if c == " ":
            x += SPACE - GAP
            continue
        faces = _shapes(c, fine)
        left = min(p[0] for ring in faces for p in ring)
        x += GAP - left
        drawn += [[(x + a, b) for a, b in ring] for ring in faces]
        x += max(p[0] for ring in faces for p in ring)
    return drawn, x


def length(text, high):
    """How long `text` is with capitals `high` metres high, neither pressed nor spread."""
    return _line(text, 1)[1] * high


def word(text, at, toward, high, long):
    """`text` with capitals `high` metres high and `long` metres from end to end, its middle and
    its feet at `at` (s, u, z), read toward `toward` degrees from +s."""
    way = math.cos(math.radians(toward)), math.sin(math.radians(toward))
    (drawn, x), out = _line(text, 3 if high > 0.2 else 2), []
    for ring in drawn:
        turn = sum(
            a[0] * b[1] - a[1] * b[0] for a, b in zip(ring, [*ring[1:], ring[0]], strict=True)
        )
        across = [((a / x - 0.5) * long, b * high) for a, b in (ring if turn > 0 else ring[::-1])]
        out.append([(at[0] + a * way[0], at[1] + a * way[1], at[2] + b) for a, b in across])
    return out
