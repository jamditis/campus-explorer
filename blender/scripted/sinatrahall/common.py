"""What the parts of Sinatra Hall share: which way round the north wing repeats the south wing, and
solids of revolution and of steps. Pure; faces are rings of (s, u, z) that look out."""

import math

from facade import blocks


class Twin:
    """One of the two wings. The north wing is the south wing turned over about the hall's middle
    and set back by `shift`: a place (s, u) of the south wing's plan is found in either."""

    def __init__(self, plan, north):
        self.north, self.length = north, plan["length"]
        self.back = plan["shift"] if north else 0.0

    def s(self, *values):
        return tuple(sorted(self.length - v if self.north else v for v in values))

    def u(self, *values):
        return tuple(v + self.back for v in values)

    def at(self, s, u):
        return self.length - s if self.north else s, u + self.back

    def path(self, points):
        """A path that keeps the outside on its right."""
        out = [self.at(*p) for p in points]
        return out[::-1] if self.north else out

    def ring(self, ring):
        """A face (s, u, z) that still looks out."""
        out = [(*self.at(*p[:2]), p[2]) for p in ring]
        return out[::-1] if self.north else out


def stacked(s, u, steps, inner=(0, 0, 0, 0)):
    """A closed body of level outlines round the rectangle `s` by `u`: `steps` are (how far out,
    height), going up. A side that `inner` marks (low s, high s, low u, high u) stays where it is,
    because something stands against it."""
    k = [0.0 if v else 1.0 for v in inner]
    rows = [
        [
            (s[0] - o * k[0], u[0] - o * k[2], z),
            (s[1] + o * k[1], u[0] - o * k[2], z),
            (s[1] + o * k[1], u[1] + o * k[3], z),
            (s[0] - o * k[0], u[1] + o * k[3], z),
        ]
        for o, z in steps
    ]
    skin = [
        [a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(4)
    ]
    return [*skin, rows[0][::-1], rows[-1]]


def ball(at, z, radius, foot=(), rows=10, sides=20):
    """A ball round the level `z` on the turned foot `foot`, (radius, height) going up: its round
    faces and its two flat ends."""
    from_ = -math.acos(foot[-1][0] / radius) if foot else -math.pi / 2 + 0.2
    turn = [from_ + (math.pi / 2 - 0.12 - from_) * i / rows for i in range(rows + 1)]
    round_ = [(radius * math.cos(t), z + radius * math.sin(t)) for t in turn]
    return blocks.turned(at, [*foot[:-1], *round_], sides)
