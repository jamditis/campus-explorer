"""The solids that the TV tower's parts share. Pure; faces are rings of (s, u, z) that look out."""

import math

from facade import blocks
from facade.lines import Line, heading
from facade.steelwork import solid

__all__ = ["Line", "across", "beam", "mesh_panel", "post", "slab", "solid", "spun"]


def spun(at, degrees, profile, sides=12, tilt=0.0):
    """A round solid on its side: (its skin, its two ends). Its axis goes out from the point `at`
    toward `degrees` in plan and rises by `tilt` degrees; `profile` is [(radius, way out), ...]."""
    skin, ends = blocks.turned((0.0, 0.0), profile, sides)
    (x, y), up = heading(degrees), math.radians(tilt)
    axis = (x * math.cos(up), y * math.cos(up), math.sin(up))
    right = (y, -x, 0.0)
    high = (-x * math.sin(up), -y * math.sin(up), math.cos(up))

    def place(p):
        # seen against the axis, right and high turn the way that keeps the faces looking out
        return tuple(
            a + p[0] * h + p[1] * r + p[2] * w
            for a, h, r, w in zip(at, high, right, axis, strict=True)
        )

    return tuple([[place(p) for p in ring] for ring in rings] for rings in (skin, ends))


def across(at, degrees, out, side):
    """The point `out` in front of `at` and `side` to its left, looking toward `degrees`."""
    x, y = heading(degrees)
    return at[0] + out * x - side * y, at[1] + out * y + side * x


def slab(at, degrees, wide, deep, z):
    """An upright box that looks toward `degrees`, its middle at `at`."""
    ring = [
        across(at, degrees, o * deep / 2, a * wide / 2)
        for o, a in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    return solid(ring, *z)


def post(at, z, wide=0.1):
    """A square post round a point in plan."""
    return slab(at, 0.0, wide, wide, z)


def beam(p, q, wide, z):
    """A level box along the line from p to q in plan."""
    degrees = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    middle = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    return slab(middle, degrees, wide, math.dist(p, q), z)


def mesh_panel(p, q, foot, high, thick=0.016):
    """Fence wire between two points in plan, its lower edge at the heights `foot` of the two."""
    n = math.dist(p, q)
    x, y = (q[1] - p[1]) / n * thick / 2, (p[0] - q[0]) / n * thick / 2
    front = [(p[0] + x, p[1] + y), (q[0] + x, q[1] + y)]
    back = [(p[0] - x, p[1] - y), (q[0] - x, q[1] - y)]
    (a, b), (c, d) = front, back
    low, top = foot, [z + high for z in foot]
    ring = [(*a, low[0]), (*b, low[1]), (*b, top[1]), (*a, top[0])]
    rear = [(*c, low[0]), (*d, low[1]), (*d, top[1]), (*c, top[0])]
    sides = [[ring[(i + 1) % 4], ring[i], rear[i], rear[(i + 1) % 4]] for i in range(4)]
    return [ring, rear[::-1], *sides]
