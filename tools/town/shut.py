"""Closes the gaps that gaps.py finds at the foot of what stands on a cut in the ground. Under a
recess or beside a base that is smaller than its cut it lays earth, as high as the ground there. Two
walls that do not meet get a strip of the same wall between them. Real doors, ledges and floors
belong in the module that draws the building; this is for the slits that remain."""

import gaps
import numpy as np
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapes import cdt

EARTH = ("mulch", "bed_mulch", "#5a4536")
REACH = 5.0  # metres of earth round a gap
WIDE = 1.1  # metres: wider than that it is a recess, no slit
STEP = 0.02


class Faces:
    """All faces of a mesh.Mesh, to ask what a level look meets."""

    def __init__(self, m):
        keys, parts = [], []
        for key, (pos, _, idx) in m.parts.items():
            if len(idx):
                parts.append(np.asarray(pos, float)[np.asarray(idx, int).reshape(-1, 3)])
                keys += [key] * len(parts[-1])
        self.t, self.keys = np.concatenate(parts), keys
        self.low, self.high = self.t.min(1), self.t.max(1)

    def near(self, x, y, far):
        a = (self.high[:, 0] > x - far) & (self.low[:, 0] < x + far)
        a &= (self.high[:, 1] > y - far) & (self.low[:, 1] < y + far)
        return np.flatnonzero(a)


def hits(t, eye, way, offs, z, far):
    """How far a level look along `way` goes at each of `offs` beside the eye, and which of `t`
    ends it (-1: none)."""
    u = np.array([-way[1], way[0]])
    rel = t[:, :, :2] - eye
    p = np.stack([rel @ u, t[:, :, 2] - z, rel @ way], 2)  # across, up, along
    a, b, c = p[:, 0], p[:, 1], p[:, 2]
    n = np.cross(b - a, c - a)
    ok = n[:, 2] < -1e-9  # it looks back to the eye
    with np.errstate(all="ignore"):
        side = np.ones((len(offs), len(t)), bool)
        for q, r in ((a, b), (b, c), (c, a)):
            e = r - q
            cross = e[:, 0] * (0 - q[:, 1]) - e[:, 1] * (offs[:, None] - q[:, 0])
            side &= cross <= 1e-6
        plane = a[:, 2] - (n[:, 0] * (offs[:, None] - a[:, 0]) + n[:, 1] * (0 - a[:, 1])) / n[:, 2]
        d = np.where(side & ok & (plane > 1e-3) & (plane < far), plane, np.inf)
    which = d.argmin(1)
    best = d[np.arange(len(offs)), which]
    return best, np.where(np.isfinite(best), which, -1)


def earth(m, faces, place, cut, ground):
    """Earth in the cut round a place; where a floor lies lower than the ground, none."""
    x, y = place
    some, edge = faces.near(x, y, REACH), cut.boundary
    t = faces.t[some]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    foot = ground(x, y)
    low = t[(n[:, 2] > 0.3 * np.linalg.norm(n, axis=1)) & (t[:, :, 2].max(1) < foot - 0.15)]
    floors = unary_union([Polygon(q[:, :2]).buffer(0.02) for q in low])
    area = Point(x, y).buffer(REACH).intersection(cut).difference(floors)
    for g in getattr(area, "geoms", [area]):
        if g.geom_type == "Polygon" and g.area > 1e-3:
            g = orient(g.simplify(0.01))
            for q in cdt(g):
                m.poly([(*p[:2], ground(*p[:2]) - 0.01) for p in q], EARTH)
            for ring in (g.exterior, *g.interiors):  # its side, where the ground round it is lower
                for a, b in zip(ring.coords, ring.coords[1:], strict=False):
                    if edge.distance(Point((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)) < 0.02:
                        za, zb = ground(*a) - 0.01, ground(*b) - 0.01
                        m.poly([(*a, za - 0.5), (*b, zb - 0.5), (*b, zb), (*a, za)], EARTH)


def strip(m, faces, place, way, foot, high):
    """A strip of wall over a slit between two walls. Whether there was one."""
    way, u = np.array(way), np.array([-way[1], way[0]])
    eye = np.array(place) - gaps.OFF * way
    some = faces.near(*place, 6.0)
    t = faces.t[some]
    far, offs = gaps.OFF + 3.0, np.arange(-1.6, 1.6 + STEP, STEP)
    d, which = hits(t, eye, way, offs, foot + max(0.3, high * 0.5), far)
    wall = d < gaps.OFF + 1.6
    open_ = np.flatnonzero(~wall)
    if not len(open_):
        return False
    k = open_[abs(offs[open_]).argmin()]
    i, j = k, k
    while i > 0 and not wall[i]:
        i -= 1
    while j < len(offs) - 1 and not wall[j]:
        j += 1
    if abs(offs[k]) > 0.5 or not (wall[i] and wall[j]) or offs[j] - offs[i] > WIDE:
        return False
    top, mid = foot, offs[(i + j) // 2]
    for z in np.arange(foot + 0.1, foot + 16, 0.1):
        now, _ = hits(t, eye, way, np.array([offs[i], mid, offs[j]]), z, far)
        if now[1] <= max(d[i], d[j]) + 0.6 or not np.isfinite(now[[0, 2]]).any():
            break
        top = z + 0.05
    a, b = (eye + way * (d[q] + 0.01) + u * offs[q] for q in (i, j))
    mats = [faces.keys[some[which[q]]][0] for q in (i, j)]
    mat = next((q for q in mats if q[0] in ("brick", "plaster", "stone", "siding")), mats[0])
    # from the eye, `u` points to the left: the strip's outside looks back to the eye
    m.poly([(*b, foot - 0.6), (*a, foot - 0.6), (*a, top), (*b, top)], mat)
    return True


def once(m, rows, cut, ground):
    faces, edges, many = Faces(m), gaps.edges(cut.simplify(0.02)), 0
    for x, y, _, high, *_ in rows:
        e = edges[np.hypot(edges[:, 0] - x, edges[:, 1] - y).argmin()]
        if high > 0.25:
            many += strip(m, faces, (x, y), e[2:], ground(x, y), high)
        earth(m, faces, (x, y), cut, ground)
    return many


def town(m, rows, cut, ground, solid, bounds):
    """Closes the `rows` of gaps.town in the mesh. How many it closed with wall, and the rows that
    are left."""
    many, left = 0, rows
    for _ in range(3):  # what is long takes more than one round
        if left:
            many += once(m, left, cut, ground)
            left = gaps.town(m, cut, ground, solid, bounds, left)
    return many, left
