"""The lines in plan that walls and eaves follow. Pure; points are (s, u) in the building's own
frame: s runs along one of its fronts and u square to it, on the left.

Along a wall `a` runs to the right as seen from outside, `d` goes into the wall and `z` up, so a
ring that is anticlockwise in (a, z) looks out. An eave's `o` is the distance out from the wall.
"""

import math


def frame(plan):
    """What gives a point (s, u, z) of a building's own frame its place in the model: the plan's
    `frame` has the frame's `origin` there and the way `toward` which s runs."""
    (x, y), (dx, dy) = plan["frame"]["origin"], plan["frame"]["toward"]
    n = math.hypot(dx, dy)
    return lambda s, u, z: (x + (s * dx - u * dy) / n, y + (s * dy + u * dx) / n, z)


def block_rings(plan):
    """The outlines in the model of a building drawn as `blocks` in its own frame, each with its
    `s` and `u` from and to; [] for a building whose parts have another form."""
    blocks = plan.get("blocks")
    if not isinstance(blocks, list) or "frame" not in plan:
        return []
    at = frame(plan)
    return [
        [at(s, u, 0.0)[:2] for s, u in ((s0, u0), (s1, u0), (s1, u1), (s0, u1))]
        for (s0, s1), (u0, u1) in ((b["s"], b["u"]) for b in blocks if "s" in b and "u" in b)
    ]


def heading(degrees):
    """The unit vector that points `degrees` from +s toward +u."""
    return math.cos(math.radians(degrees)), math.sin(math.radians(degrees))


class Line:
    """A straight wall face from `start`, running toward `degrees`."""

    def __init__(self, start, degrees):
        self.start, self.w = tuple(start), heading(degrees)
        self.into = (-self.w[1], self.w[0])

    def at(self, a, d=0.0):
        s, u = self.start
        return s + a * self.w[0] + d * self.into[0], u + a * self.w[1] + d * self.into[1]

    def reach(self, p):
        """(a, d) of a point."""
        v = [x - y for x, y in zip(p, self.start, strict=True)]
        return tuple(v[0] * e[0] + v[1] * e[1] for e in (self.w, self.into))

    def outward(self, _a):
        return -self.into[0], -self.into[1]

    def cross(self, other, d=0.0):
        """Where this wall's face, `d` inside it, meets the straight wall `other`: the `a`."""
        (_, d0), (_, d1) = other.reach(self.at(0, d)), other.reach(self.at(1, d))
        return -d0 / (d1 - d0)


class Arc:
    """A wall face on a true circle, seen from the circle's middle. `a` is 0 where the wall lies
    toward -s and grows to the north; a bearing counts degrees from there to the south."""

    def __init__(self, centre, radius):
        self.centre, self.radius = tuple(centre), radius

    def along(self, bearing):
        return -math.radians(bearing) * self.radius

    def at(self, a, d=0.0):
        r, (x, y) = self.radius + d, self.outward(a)
        return self.centre[0] - r * x, self.centre[1] - r * y

    def reach(self, p):
        x, y = self.centre[0] - p[0], self.centre[1] - p[1]
        return -math.atan2(y, x) * self.radius, math.hypot(x, y) - self.radius

    def outward(self, a):
        return math.cos(a / self.radius), -math.sin(a / self.radius)


def mitre(m, n, over=1.0):
    """The step in plan per metre out at a corner between the outward unit vectors `m` and `n`; the
    side of `m` goes out `over` times as far."""
    turn = m[0] * n[1] - m[1] * n[0]
    if abs(turn) < 1e-9:
        return m
    return (over * n[1] - m[1]) / turn, (m[0] - over * n[0]) / turn


def steps(a0, a1, most):
    """From a0 to a1 in equal steps no longer than `most`, both ends included."""
    n = max(1, math.ceil(abs(a1 - a0) / most - 1e-9))
    return [a0 + (a1 - a0) * i / n for i in range(n + 1)]


def grown(ring, e):
    """A closed anticlockwise ring moved out by `e` on every side."""
    out = []
    for p, q, r in zip([ring[-1], *ring[:-1]], ring, [*ring[1:], ring[0]], strict=True):
        (ax, ay), (bx, by) = ((q[0] - p[0], q[1] - p[1]), (r[0] - q[0], r[1] - q[1]))
        la, lb = math.hypot(ax, ay), math.hypot(bx, by)
        m = mitre((ay / la, -ax / la), (by / lb, -bx / lb))
        out.append((q[0] + e * m[0], q[1] + e * m[1]))
    return out
