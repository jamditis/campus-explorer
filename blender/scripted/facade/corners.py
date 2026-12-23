"""Walls that meet at a square corner along its mitre, so that each stays a closed body of its own
and nothing overlaps there, neither the walls nor the bands on them. Pure."""

from .lines import Line
from .lowroof import tube

NEAR = 1e-6


class Cornered(Line):
    """A wall face of the length `long`. At an end that `ends` marks the next wall stands at a
    right angle: what lies behind the face steps back there as far as it lies behind it, and what
    stands out reaches as far round."""

    def __init__(self, start, degrees, long, ends=(True, True)):
        super().__init__(start, degrees)
        self.long, self.ends = long, ends

    def at(self, a, d=0.0):
        if self.ends[0] and abs(a) < NEAR:
            a += d
        elif self.ends[1] and abs(a - self.long) < NEAR:
            a -= d
        return super().at(a, d)


def strip(line, a0, a1, profile):
    """A band along a wall as a closed body; `profile` is an anticlockwise ring of (out, z)."""
    return tube([[(*line.at(a, -o), z) for o, z in profile] for a in (a0, a1)])
