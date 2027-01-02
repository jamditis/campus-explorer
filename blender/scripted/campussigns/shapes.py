"""What the signs have in common: a place to put them, and quads, boxes and lines of words in it.
Pure; faces are rings of (s, u, z) that look out."""

import math

from facade import typed

CLEAR = 0.003  # film stands this far before its board
PRESS = 0.86  # the signs' letters are narrower than those of typed.py, and their words wider apart


class Stand:
    """A sign's own space at the plan point `at`: x to the right of who reads its front, y toward
    them and z up from its foot. The front looks `looks` degrees from east; `back` is the same sign
    as one reads its other side."""

    def __init__(self, at, looks):
        self.at, self.looks = at, looks
        t = math.radians(looks)
        self.out, self.right = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))

    def back(self):
        return Stand(self.at, self.looks + 180)

    def p(self, x, y, z):
        (s, u, foot), a, b = self.at, self.right, self.out
        return (s + x * a[0] + y * b[0], u + x * a[1] + y * b[1], foot + z)

    def front(self, x, z, y):
        """The quad between two values of x and of z that looks at the reader from `y`."""
        return [
            self.p(*q) for q in ((x[0], y, z[0]), (x[1], y, z[0]), (x[1], y, z[1]), (x[0], y, z[1]))
        ]

    def box(self, x, y, z):
        out = [self.front(x, z, y[1]), self.back().front((-x[1], -x[0]), z, -y[0])]
        for a, ys in ((x[0], y), (x[1], y[::-1])):
            out.append(
                [
                    self.p(a, b, c)
                    for b, c in ((ys[0], z[0]), (ys[1], z[0]), (ys[1], z[1]), (ys[0], z[1]))
                ]
            )
        for c, xs in ((z[1], x[::-1]), (z[0], x)):
            out.append(
                [
                    self.p(a, b, c)
                    for a, b in ((xs[0], y[0]), (xs[1], y[0]), (xs[1], y[1]), (xs[0], y[1]))
                ]
            )
        return out

    def words(self, text, x, z, high, y, room=None, press=PRESS):
        """A line of `text` that begins at `x` with its feet at `z`, pressed into `room`."""
        text = text.replace(" ", "  ")
        long = typed.length(text, high) * press
        long = min(long, room) if room else long
        at = self.p(x + long / 2, y + CLEAR, z)
        return typed.word(text, at, self.looks + 90, high, long)

    def centred(self, text, x, z, high, y, room, press=PRESS):
        text = text.replace(" ", "  ")
        long = min(typed.length(text, high) * press, room)
        return typed.word(text, self.p(x, y + CLEAR, z), self.looks + 90, high, long)
