"""Mouldings along some neighbouring sides of an outline in plan: a belt that runs round three
walls and stops where the next one begins. Pure; faces are rings of (s, u, z) that look out."""

import math
from itertools import pairwise

from .blocks import _right, side
from .lowroof import bend, sweep

INTO = 0.04  # m: how far an end that meets another wall runs into it
PAST = 0.02  # m: how far an end at an outer corner runs past the wall behind it


def convex(ring, k):
    """Whether an anticlockwise ring turns outward at its corner `k`."""
    (a, b), (c, d), (e, f) = (ring[(k + i) % len(ring)] for i in (-1, 0, 1))
    return (c - a) * (f - d) - (d - b) * (e - c) > 0


def path(ring, sides):
    """The corners along neighbouring `sides`, given by their places in the ring; an end in an inner
    corner runs on a little into the wall there, at an outer one a little past the wall."""
    n = len(ring)
    at = [sides[0], *(k + 1 for k in sides)]
    points = [ring[k % n] for k in at]
    for i, j, k in ((0, 1, at[0]), (-1, -2, at[-1])):
        on = PAST if convex(ring, k % n) else INTO
        p, q = points[i], points[j]
        far = math.dist(p, q)
        points[i] = tuple(a + on * (a - b) / far for a, b in zip(p, q, strict=True))
    return points


def pieces(ring, sides, gaps):
    """The path along neighbouring sides cut open at `gaps`: spans along a side by its place in the
    ring, such as a window in the way of a belt."""
    points = path(ring, sides)
    found, run = [], points[:1]
    for k, corner in zip(sides, points[1:], strict=True):
        line = side(ring, k)[0]
        for a0, a1 in sorted(gaps.get(k, ())):
            found.append([*run, line.at(a0)])
            run = [line.at(a1)]
        run.append(corner)
    return [*found, run]


def course(ring, sides, profile, z=0.0, gaps=()):
    """A closed moulding along neighbouring sides; `profile` is an anticlockwise ring of (out from
    the wall, height over `z`), and `gaps` leaves out what `pieces` cuts."""
    out = []
    for points in pieces(ring, sides, dict(gaps)):
        ways = [_right(p, q) for p, q in pairwise(points)]
        out += sweep(bend(points, ways), [(o, z + h) for o, h in profile])
    return out
