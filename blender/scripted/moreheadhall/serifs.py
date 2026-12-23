"""The letters MOREHEAD HALL over the doors: an upright type with serifs, read from a photograph at
330 pixels per metre. Pure; a letter is one or more outlines on a field one unit high, which the
theatre's `plate` turns into a raised plate."""

import math

from kassertheater.letters import plate

STEM, FINE, FOOT, THICK = 0.17, 0.075, 0.075, 0.06  # stems, thin strokes, serifs and their height


def _arc(x, y, rx, ry, a0, a1, n=6):
    turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    return [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in turn]


def _stem(x, top=()):
    """An upright with serifs, its left edge at `x`; `top` are points of its right side."""
    s, t = FOOT, THICK
    right = [(x + STEM + s, 0), (x + STEM + s, t), (x + STEM, t), *top]
    right += [(x + STEM, 1 - t), (x + STEM + s, 1 - t), (x + STEM + s, 1)]
    return [(x - s, 0), *right, (x - s, 1), (x - s, 1 - t), (x, 1 - t), (x, t), (x - s, t)]


def _h():
    a, b, x = 0.47, 0.47 + FINE, 0.55
    left, right = _stem(0, [(STEM, a), (STEM, b)]), _stem(x)
    k = right.index((x, 1 - THICK))
    right[k + 1 : k + 1] = [(x, b), (x, a)]
    return [left, right, [(STEM, a), (x, a), (x, b), (STEM, b)]], x + STEM


def _bars(ends):
    """A stem with level strokes to its right: [(height, thickness, length, tip), ...] going up;
    `tip` is how far the end of the stroke hangs back toward the letter's middle."""
    s, t = FOOT, THICK
    ring = [(-s, 0)]
    for y, h, long, tip in ends:
        if y == 0:
            ring += [(long, 0), (long + 0.02, tip), (long - 0.05, tip), (long - 0.1, h), (STEM, h)]
        elif y + h == 1:
            ring += [(STEM, y), (long - 0.1, y), (long - 0.05, 1 - tip), (long, 1 - tip), (long, 1)]
        else:
            ring += [(STEM, y), (long - 0.05, y), (long - 0.05, y - tip), (long, y - tip),
                     (long, y + h + tip), (long - 0.05, y + h + tip), (long - 0.05, y + h),
                     (STEM, y + h)]  # fmt: skip
    if ends[-1][0] + ends[-1][1] < 1:
        ring += [(STEM, 1 - t), (STEM + s, 1 - t), (STEM + s, 1)]
    return [[*ring, (-s, 1), (-s, 1 - t), (0, 1 - t), (0, t), (-s, t)]]


def _e():
    f = FINE
    return _bars([(0, f, 0.56, 0.24), (0.48, f, 0.4, 0.07), (1 - f, f, 0.52, 0.22)]), 0.56


def _l():
    return _bars([(0, FINE, 0.54, 0.26)]), 0.54


def _bowl(x, y0, y1, wide, thin=FINE, n=10):
    """The round of a D or an R, from the stem's right side at `x`."""
    m, r = (y0 + y1) / 2, (y1 - y0) / 2
    outer = _arc(x, m, wide, r, -90, 90, n)
    inner = _arc(x, m, wide - STEM, r - thin, 90, -90, n)
    return [*outer, *inner]


def _d():
    x = 0.32
    ring = _bowl(x, 0, 1, 0.42)
    k = len(ring) // 2
    f = FINE
    stem = [(-FOOT, 0), (STEM, 0), (STEM, f), (STEM, 1 - f), (STEM, 1), (-FOOT, 1)]
    stem += [(-FOOT, 1 - THICK), (0, 1 - THICK), (0, THICK), (-FOOT, THICK)]
    low = [(STEM, 0), (x, 0), ring[-1], (STEM, f)]
    high = [(STEM, 1 - f), ring[k], (x, 1), (STEM, 1)]
    return [stem, low, high, ring], x + 0.42


def _r():
    x, y0 = 0.26, 0.46
    ring = _bowl(x, y0, 1, 0.33)
    k, f = len(ring) // 2, FINE
    stem = _stem(0)
    cut = stem.index((STEM, 1 - THICK))
    stem[cut : cut + 3] = [(STEM, y0), (STEM, y0 + f), (STEM, 1 - f), (STEM, 1)]
    low = [(STEM, y0), (x, y0), ring[-1], (STEM, y0 + f)]
    high = [(STEM, 1 - f), ring[k], (x, 1), (STEM, 1)]
    leg = [(x, y0), (0.52, 0), (0.78, 0), (0.78, THICK), (0.7, THICK), ring[2], ring[1]]
    return [stem, low, high, ring, leg], 0.78


def _o():
    outer = _arc(0.46, 0.5, 0.46, 0.52, 0, 360, 20)[:-1]
    inner = _arc(0.46, 0.5, 0.46 - STEM, 0.52 - FINE, 0, 360, 20)[:-1]
    half = 14
    return [
        [*outer[: half + 1], *reversed(inner[: half + 1])],
        [*outer[half:], outer[0], inner[0], *reversed(inner[half:])],
    ], 0.92


def _a():
    y, f, s, t = 0.3, FINE, FOOT, THICK

    # a thin stroke on the left, a stem on the right, one bar between them
    def left(h):
        return 0.09 + h * 0.36

    def right(h):
        return 0.72 - h * 0.31

    thin = [(-0.02, 0), (0.24, 0), (0.24, t), (left(t) + f, t), (left(y) + f, y),
            (left(y + f) + f, y + f), (left(0.86) + f * 0.55, 0.86), (left(1) + 0.02, 1.03),
            (left(t), t), (-0.02, t)]  # fmt: skip
    thick = [(right(t) - STEM, t), (right(0) - STEM - s, t), (right(0) - STEM - s, 0),
             (0.86, 0), (0.86, t), (right(t) + 0.02, t), thin[7], thin[6],
             (right(y + f) - STEM, y + f), (right(y) - STEM, y)]  # fmt: skip
    bar = [thin[4], thick[9], thick[8], thin[5]]
    return [thin, thick, bar], 0.86


def _m():
    s, t, w = FOOT, THICK, 0.98
    mid, low = w / 2, 0.02
    left = [
        (-s, 0),
        (0.17, 0),
        (0.17, t),
        (0.1, t),
        (0.13, 0.72),
        (mid - 0.04, low),
        (mid, low),
        (mid, 0.3),
        (0.2, 1),
        (-s, 1),
        (-s, 1 - t),
        (0.02, 1 - t),
        (0.03, t),
        (-s, t),
    ]
    right = [
        (mid, low),
        (mid + 0.03, low),
        (w - STEM - 0.02, 0.76),
        (w - STEM, t),
        (w - STEM - s, t),
        (w - STEM - s, 0),
        (w + s, 0),
        (w + s, t),
        (w, t),
        (w - 0.02, 1 - t),
        (w + s, 1 - t),
        (w + s, 1),
        (w - 0.2, 1),
        (mid, 0.3),
    ]
    return [left, right], w


LETTERS = {"A": _a, "D": _d, "E": _e, "H": _h, "L": _l, "M": _m, "O": _o, "R": _r}
GAP, SPACE = 0.2, 0.94


def word(line, text, a, z, off):
    """The letters of `text` as closed plates between the two values of `a` and of `z`."""
    x, places = 0.0, []
    for c in text:
        if c == " ":
            x += SPACE
            continue
        rings, wide = LETTERS[c]()
        places.append((x, rings))
        x += wide + GAP
    k = (a[1] - a[0]) / ((x - GAP) * (z[1] - z[0]))
    out = []
    for x0, rings in places:
        shape = [[(px * k, py) for px, py in ring] for ring in rings]
        out += plate(line, a[0] + x0 * k * (z[1] - z[0]), z, shape, off)
    return out
