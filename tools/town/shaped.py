"""Shapes in a frame that stands any way: leaning, turned, small. For machines, boats, furniture and
all else that is no wall. Pure (tests/py/test_town_shaped.py). Each closed shape looks outside,
whichever way its points were given."""

import math


def sub(a, b):
    return tuple(p - q for p, q in zip(a, b, strict=True))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(p * q for p, q in zip(a, b, strict=True))


def unit(a):
    k = math.sqrt(dot(a, a))
    return tuple(p / k for p in a)


def volume(faces):
    """Six times what closed faces hold, below 0 when they look inside."""
    o = faces[0][0]
    return sum(
        dot(sub(f[0], o), cross(sub(f[i], o), sub(f[i + 1], o)))
        for f in faces
        for i in range(1, len(f) - 1)
    )


class Shaped:
    """`o`: where its 0 lies; `x`, `y`, `z`: its axes in the plan's metres, right-handed. Their
    length is the scale."""

    def __init__(self, m, o, x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1)):
        self.m, self.o, self.axes = m, tuple(o), (tuple(x), tuple(y), tuple(z))

    def at(self, *p):
        return tuple(self.o[i] + sum(p[k] * self.axes[k][i] for k in range(3)) for i in range(3))

    def way(self, *p):
        """A direction, one metre long."""
        return unit(tuple(sum(p[k] * self.axes[k][i] for k in range(3)) for i in range(3)))

    def inner(self, o, scale=1.0, turn=0.0, lean=0.0):
        """A frame in this one: at `o`, turned `turn` degrees about z, then `lean` about its x."""
        a, b = math.radians(turn), math.radians(lean)
        x = (math.cos(a), math.sin(a), 0)
        y = (-math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b))
        z = cross(x, y)
        there = [
            tuple(scale * sum(v[k] * self.axes[k][i] for k in range(3)) for i in range(3))
            for v in (x, y, z)
        ]
        return Shaped(self.m, self.at(*o), *there)

    def face(self, mat, *pts):
        """A flat face, anticlockwise from where it is seen."""
        self.m.poly([self.at(*p) for p in pts], mat)

    def body(self, faces, mat):
        """A closed shape of flat faces, in any order of their points that is the same for all."""
        faces = [[self.at(*p) for p in f] for f in faces]
        back = volume(faces) < 0
        for f in faces:
            self.m.poly(f[::-1] if back else f, mat)

    def box(self, x, y, z, mat):
        """`x`, `y` and `z`: from and to."""
        a = [(p, q, z[0]) for p, q in ((x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1]))]
        self.bar(a, [(p, q, z[1]) for p, q, _ in a], mat)

    def bar(self, low, high, mat):
        """What lies between two outlines of the same number of points."""
        n = len(low)
        sides = [[low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)]
        self.body([low[::-1], high, *sides], mat)

    def beam(self, a, b, wide, tall, mat, up=(0, 0, 1)):
        """A straight timber from a to b, `wide` across and `tall` along `up`."""
        d = unit(sub(b, a))
        side = unit(cross(d, up))
        top = cross(side, d)
        ring = [
            tuple(s * wide / 2 * side[i] + t * tall / 2 * top[i] for i in range(3))
            for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        self.bar(*([tuple(p[i] + r[i] for i in range(3)) for r in ring] for p in (a, b)), mat)

    def turned(self, a, b, profile, mat, n=16):
        """A round body about the line from a to b: `profile` [(metres along it, radius)], smooth
        round it, with an edge at each step of the profile."""
        d = unit(sub(b, a))
        u = unit(cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
        v = cross(d, u)
        spin = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
        out = [tuple(c * u[i] + s * v[i] for i in range(3)) for c, s in spin]
        put = lambda t, r, w: self.at(*(a[i] + d[i] * t + w[i] * r for i in range(3)))  # noqa: E731
        for (t0, r0), (t1, r1) in zip(profile, profile[1:], strict=False):
            if abs(t1 - t0) + abs(r1 - r0) < 1e-9:
                continue
            long = math.hypot(t1 - t0, r1 - r0)
            lean, flat = (r0 - r1) / long, (t1 - t0) / long
            pts = [put(t, r, w) for t, r in ((t0, r0), (t1, r1)) for w in out]
            norm = [self.way(*(flat * w[i] + lean * d[i] for i in range(3))) for w in out] * 2
            faces = []
            for k in range(n):
                j = (k + 1) % n
                faces += [(k, j, n + j)] if r1 > 1e-9 else []
                faces += [(k, n + j, n + k)] if r0 > 1e-9 and r1 > 1e-9 else []
                if r1 <= 1e-9:
                    faces.append((k, j, n + k))
                elif r0 <= 1e-9:
                    faces[-1] = (k, n + j, n + k)
            self.m.tris(pts, faces, mat, norm)

    def rod(self, a, b, r, mat, n=10):
        """A round bar with flat ends."""
        long = math.sqrt(dot(sub(b, a), sub(b, a)))
        self.turned(a, b, [(0, 0), (0, r), (long, r), (long, 0)], mat, n)

    def wheel(self, c, d, r, wide, mat, rim=0.12, hub=0.16, spokes=6, n=24):
        """A wheel round c, its axle along d, with spokes; `spokes` 0: a disc."""
        d = unit(d)
        a, b = (tuple(c[i] + s * d[i] * wide / 2 for i in range(3)) for s in (-1, 1))
        if not spokes:
            self.rod(a, b, r, mat, n)
            return
        self.turned(a, b, [(0, r - rim), (0, r), (wide, r), (wide, r - rim), (0, r - rim)], mat, n)
        self.turned(a, b, [(-0.02, 0), (-0.02, hub), (wide + 0.02, hub), (wide + 0.02, 0)], mat, 12)
        u = unit(cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
        v = cross(d, u)
        for k in range(spokes):
            t = 2 * math.pi * k / spokes
            w = [math.cos(t) * u[i] + math.sin(t) * v[i] for i in range(3)]
            self.beam(
                tuple(c[i] + w[i] * hub * 0.8 for i in range(3)),
                tuple(c[i] + w[i] * (r - rim * 0.5) for i in range(3)),
                rim * 0.8,
                wide * 0.55,
                mat,
                d,
            )

    def loft(self, rings, mat, ends=True):
        """A skin through closed outlines of the same number of points, its corners sharp."""
        n, faces = len(rings[0]), []
        for p, q in zip(rings, rings[1:], strict=False):
            for i in range(n):
                j = (i + 1) % n
                faces += [[p[i], p[j], q[j]], [p[i], q[j], q[i]]]
        caps = [rings[0][::-1], rings[-1]]
        back = volume([[self.at(*p) for p in f] for f in faces + caps]) < 0
        for f in faces + (caps if ends else []):
            pts = [self.at(*p) for p in f]
            self.m.poly(pts[::-1] if back else pts, mat)
