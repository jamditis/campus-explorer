"""A frame of its own for one building of a town: `s` along it, `v` to the left of that, z up."""

import math

from facade import Wall
from shapes import cdt


class Frame:
    def __init__(self, m, origin, turn):
        self.m, self.o, self.a = m, origin, turn  # turn: the unit vector of s in the plan
        self.b = (-turn[1], turn[0])

    def xy(self, s, v):
        o, a, b = self.o, self.a, self.b
        return o[0] + a[0] * s + b[0] * v, o[1] + a[1] * s + b[1] * v

    def back(self, x, y):
        dx, dy = x - self.o[0], y - self.o[1]
        return dx * self.a[0] + dy * self.a[1], dx * self.b[0] + dy * self.b[1]

    def face(self, mat, *pts):
        """A flat convex face, anticlockwise from outside."""
        self.m.poly([(*self.xy(s, v), z) for s, v, z in pts], mat)

    def wall(self, a, b, mats):
        """The wall from a to b, its outside on the right."""
        return Wall(self.m, self.xy(*a), self.xy(*b), mats)

    def box(self, s, v, z, mat, bottom=False, top=True):
        """`s`, `v` and `z`: from and to."""
        c = self.xy((s[0] + s[1]) / 2, (v[0] + v[1]) / 2)
        self.m.box(c, self.a, ((s[1] - s[0]) / 2, (v[1] - v[0]) / 2), z[0], z[1], mat, bottom, top)

    def sheet(self, mat, poly, z):
        """A plan polygon laid on z(s, v)."""
        for g in getattr(poly, "geoms", [poly]):
            if not g.is_empty and g.geom_type == "Polygon":
                for t in cdt(g):
                    self.face(mat, *((s, v, z(s, v)) for s, v in t))

    def bar(self, p, q, half, mat):
        """A square bar between two points (s, v, z); it must not stand upright."""
        d = [q[i] - p[i] for i in range(3)]
        k = math.hypot(*d)
        d = [c / k for c in d]
        h = math.hypot(d[0], d[1])
        side = (-d[1] / h * half, d[0] / h * half, 0.0)
        up = (-d[2] * d[0] / h * half, -d[2] * d[1] / h * half, h * half)
        turn = [(1, -1), (1, 1), (-1, 1), (-1, -1)]
        ring = [[tuple(e[i] + a * side[i] + b * up[i] for i in range(3)) for a, b in turn]
                for e in (p, q)]  # fmt: skip
        for i in range(4):
            j = (i + 1) % 4
            self.face(mat, ring[0][i], ring[1][i], ring[1][j], ring[0][j])

    def fence(self, a, b, z, mat, tall=1.07, step=2.4):
        """Posts and rails from a to b on z(s, v); the bars between are a sheet's work, not here."""
        n = max(1, round(math.dist(a, b) / step))
        at = [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
        for s, v in at:
            self.box((s - 0.03, s + 0.03), (v - 0.03, v + 0.03), (z(s, v), z(s, v) + tall), mat)
        for p, q in zip(at, at[1:], strict=False):
            for h in (0.15, 0.45, 0.76, tall):
                self.bar((*p, z(*p) + h), (*q, z(*q) + h), 0.026 if h == tall else 0.014, mat)

    def pierced(self, a, b, z0, top, hole, thick, mat):
        """A wall from a to b (its outside on the right) with a round-headed way through it.
        `top`: the height of its upper edge as [(along, z), ...]; `hole`: (middle, half its width,
        height where the arch begins)."""
        length, (mid, half, spring) = math.dist(a, b), hole
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        at = lambda t, z, k: (a[0] + u[0] * t - u[1] * k, a[1] + u[1] * t + u[0] * k, z)  # noqa: E731
        arc = [mid - half * math.cos(math.pi * i / 16) for i in range(17)]
        cuts = sorted({0.0, length, *(t for t, _ in top if 0 < t < length), *arc})
        for t0, t1 in zip(cuts, cuts[1:], strict=False):
            if t1 - t0 < 1e-6:
                continue
            open_ = abs((t0 + t1) / 2 - mid) < half
            low = [spring + math.sqrt(max(0.0, half * half - (t - mid) ** 2)) if open_ else z0
                   for t in (t0, t1)]  # fmt: skip
            high = [between(top, t) for t in (t0, t1)]
            self.face(mat, at(t0, low[0], 0), at(t1, low[1], 0), at(t1, high[1], 0),
                      at(t0, high[0], 0))  # fmt: skip
            self.face(mat, at(t1, low[1], thick), at(t0, low[0], thick), at(t0, high[0], thick),
                      at(t1, high[1], thick))  # fmt: skip
            if open_:
                self.face(mat, at(t0, low[0], 0), at(t0, low[0], thick), at(t1, low[1], thick),
                          at(t1, low[1], 0))  # fmt: skip
        t0, t1 = mid - half, mid + half
        self.face(mat, at(t0, z0, 0), at(t0, z0, thick), at(t0, spring, thick), at(t0, spring, 0))
        self.face(mat, at(t1, z0, thick), at(t1, z0, 0), at(t1, spring, 0), at(t1, spring, thick))


def between(table, t):
    for (a, za), (b, zb) in zip(table, table[1:], strict=False):
        if t <= b:
            return za + (zb - za) * max(0.0, t - a) / max(b - a, 1e-9)
    return table[-1][1]
