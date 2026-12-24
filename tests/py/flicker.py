"""Which faces of a building flicker: solids.shared_planes over all of it, asked so that the answer
does not depend on how the building lies to the axes."""

import math

from solids import plane, shared_planes

TURN = math.radians(7)


def turned(rings):
    """The faces a little off the axes, so that no test point falls on an edge in plan."""
    c, s = math.cos(TURN), math.sin(TURN)
    return [[(x * c - y * s, x * s + y * c, z) for x, y, z in ring] for ring in rings]


def underside(ring):
    """Whether a face looks straight down. The feet of boards and mouldings on two walls that meet
    in a corner lie in one plane, in one colour, in the shade: nothing flickers there."""
    flat = plane(ring)
    return flat is None or flat[0][2] < -0.95


def flickering(rings):
    """Places where two faces lie in one plane in view; none is the aim."""
    every = turned(rings)
    return shared_planes([f for f in every if not underside(f)], every)
