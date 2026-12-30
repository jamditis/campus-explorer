"""Walls with real openings of any outline: round and pointed arches, circles, doors, gables. A wall
is a polygon in its own frame (metres along it, height) less its openings, each with its reveals,
its glass, its tracery and the stones round it. Needs shapely."""

import math

from facade import Wall
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt, edges


def arch(mid, half, foot, head, n=8):
    """A round-headed opening as an outline, anticlockwise from outside."""
    top = head - half
    turns = (math.pi * k / n for k in range(n + 1))
    return [(mid - half, foot), (mid + half, foot),
            *((mid + half * math.cos(t), top + half * math.sin(t)) for t in turns)]  # fmt: skip


def pointed(mid, half, foot, spring, head, n=6):
    """A pointed opening: two arcs from `spring` that meet at `head`."""
    rise = head - spring
    r = (half * half + rise * rise) / (2 * half)  # each arc's middle lies on the line of springing
    end = math.asin(min(1.0, rise / r))
    end = math.pi - end if rise > r else end
    right = [(half - r + r * math.cos(end * k / n), spring + r * math.sin(end * k / n))
             for k in range(n)]  # fmt: skip
    return [(mid - half, foot), (mid + half, foot), *((mid + s, z) for s, z in right), (mid, head),
            *((mid - s, z) for s, z in right[::-1])]  # fmt: skip


def circle(mid, z, r, n=20):
    turns = (2 * math.pi * k / n for k in range(n))
    return [(mid + r * math.cos(t), z + r * math.sin(t)) for t in turns]


def pane(mid, half, foot, head):
    return [(mid - half, foot), (mid + half, foot), (mid + half, head), (mid - half, head)]


class Face(Wall):
    """A wall from `a` to `b` (its outside on the right); `mats` as in facade.Wall."""

    def sheet(self, shape, mat, out=0.0):
        for g in getattr(shape, "geoms", [shape]):
            if g.geom_type == "Polygon" and g.area > 1e-4:
                for t in cdt(g):
                    self.m.poly([self.at(s, z, out) for s, z in t], self.mats[mat])

    def rim(self, shape, mat, out, back=0.0):
        """The edges of a shape that stands `out` metres before the wall, back to it."""
        for g in getattr(shape, "geoms", [shape]):
            if g.geom_type == "Polygon" and g.area > 1e-4:
                for (a, za), (b, zb) in edges(g):
                    self.m.poly([self.at(a, za, back), self.at(b, zb, back), self.at(b, zb, out),
                                 self.at(a, za, out)], self.mats[mat])  # fmt: skip

    def raised(self, shape, mat, out, back=0.0):
        self.sheet(shape, mat, out)
        self.rim(shape, mat, out, back)
        if back < 0:  # a coping that looks over the roof behind it has a back too
            for g in getattr(shape, "geoms", [shape]):
                if g.geom_type == "Polygon" and g.area > 1e-4:
                    for t in cdt(g):
                        self.m.poly([self.at(s, z, back) for s, z in t[::-1]], self.mats[mat])

    def skin(self, outline, holes, mat="wall", depth=0.25, glass="glass", reveal=None):
        """The wall itself with `holes` (outlines) in it, their reveals, and what closes them."""
        cut = [Polygon(h) for h in holes]
        self.sheet(Polygon(outline).difference(unary_union(cut)), mat)
        for h in cut:
            self.rim(h, reveal or mat, -depth, 0.0)
            self.sheet(h, glass, -depth)

    def bars(self, hole, lines, wide, mat="frame", depth=0.25, rim=0.08):
        """Tracery: lines of points, `wide` metres across, and a frame round the opening."""
        shape = Polygon(hole)
        parts = [LineString(c).buffer(wide / 2, cap_style="flat") for c in lines]
        if rim:
            parts.append(shape.difference(shape.buffer(-rim, join_style="mitre")))
        self.sheet(unary_union(parts).intersection(shape), mat, -depth + 0.05)

    def surround(self, hole, wide, out, mat="trim", foot=None):
        """The dressed stones round an opening, above `foot` (else all round)."""
        shape = Polygon(hole)
        band = shape.buffer(wide, join_style="mitre", mitre_limit=2).difference(shape)
        if foot is not None:
            x0, _, x1, z1 = band.bounds
            band = band.intersection(box(x0 - 1, foot, x1 + 1, z1 + 1))
        self.raised(band, mat, out)

    def quoins(self, z0, z1, out=0.04, mat="trim", long=0.62, short=0.38, tall=0.34, ends=(0, 1)):
        """Long and short corner stones at both ends of the wall."""
        n = max(1, round((z1 - z0) / tall))
        h = (z1 - z0) / n
        for k in range(n):
            for e in ends:
                wide = long if (k + e) % 2 else short
                s = 0.0 if e == 0 else self.len - wide
                self.slab(s, s + wide, z0 + h * k, z0 + h * (k + 1) - 0.02, out, mat)


def ring_of(mid, z, r0, r1, n=24):
    return Point(mid, z).buffer(r1, quad_segs=n // 4).difference(
        Point(mid, z).buffer(r0, quad_segs=n // 4))  # fmt: skip


def slope(m, pts, mat, deep=0.16, edge=None):
    """A roof plane (plan metres and height, anticlockwise from above) as a board `deep` thick."""
    low = [(x, y, z - deep) for x, y, z in pts]
    m.poly(pts, mat)
    m.poly(low[::-1], edge or mat)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        m.poly([low[i], low[j], pts[j], pts[i]], edge or mat)


def beam(m, a, b, half, mat):
    """A level square bar between two points, at the height of the first."""
    d = math.dist(a[:2], b[:2])
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    m.box(c, u, (d / 2, half), a[2] - half, a[2] + half, mat, bottom=True)


def bar(m, a, b, half, mat):
    """A square bar between two points of any height (a rail); its ends stay open."""
    d = math.dist(a[:2], b[:2])
    n = (-(b[1] - a[1]) / d * half, (b[0] - a[0]) / d * half)
    p, q = (((c[0] - n[0], c[1] - n[1]), (c[0] + n[0], c[1] + n[1]), c[2]) for c in (a, b))
    r = [[(*e[i], e[2] + k * half) for i, k in ((0, -1), (0, 1), (1, 1), (1, -1))] for e in (p, q)]
    for i in range(4):
        j = (i + 1) % 4
        m.poly([r[0][i], r[1][i], r[1][j], r[0][j]], mat)


def plate(m, foot, along, shape, half, mat):
    """An upright plate 2 `half` thick: `shape` is (metres from `foot` the way `along`, height)."""
    u = along
    end = (foot[0] + u[0], foot[1] + u[1])
    for a, b, k in ((foot, end, 1), (end, foot, -1)):
        w = Face(m, a, b, {"it": mat})
        g = Polygon([(s if k > 0 else 1 - s, z) for s, z in shape])
        w.sheet(g, "it", half)
        if k > 0:
            w.rim(g, "it", half, -half)
