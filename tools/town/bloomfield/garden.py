"""What stands on the ground round Bloomfield's halls: clipped bushes, hedges, beds, benches, tables
and bins, as triangles. The names of the leaves' materials tell the viewer to draw leaves on them
(viewer/cat.js shrubPart)."""

import math

from furniture import GLOBE
from shapely.geometry import Polygon
from shapes import cdt

BODY = ("grass", "BF_shrub_mass", "#3f5a2b")
HEDGE = ("grass", "SW_foliage_hedge_bf", "#3a5529")
MULCH = ("mulch", "bed_mulch", "#5a4536")
IRON = ("metal", "trim_2e3133", "#2e3133")
BLUE = ("metal", "trim_1f55a8", "#1f55a8")
RED = ("wood", "trim_8e2a2c", "#8e2a2c")
GREEN = ("metal", "trim_1f4a3a", "#1f4a3a")
GREY = ("metal", "trim_8d9290", "#8d9290")
SIDES, ROWS = 10, 5


def bush(m, at, z, r, high):
    """A round bush on the ground `z` at `at`, `r` its radius, a little flat at its foot."""
    pts, faces, normals = [], [], []
    for j in range(ROWS + 1):
        a = -0.5 + (math.pi / 2 + 0.5) * j / ROWS
        for i in range(SIDES):
            t = 2 * math.pi * (i + 0.5 * (j % 2)) / SIDES
            n = (math.cos(a) * math.cos(t), math.cos(a) * math.sin(t), math.sin(a))
            pts.append((at[0] + r * n[0], at[1] + r * n[1], z + high * (0.42 + 0.58 * n[2])))
            normals.append(n)
    for j in range(ROWS):
        for i in range(SIDES):
            a, b = j * SIDES + i, j * SIDES + (i + 1) % SIDES
            c, d = a + SIDES, b + SIDES
            if j % 2:
                faces += [(a, b, d), (a, d, c)]
            else:
                faces += [(a, b, c), (b, d, c)]
    m.tris(pts, faces, BODY, normals)


def hedge(m, a, b, z, wide, high):
    """A clipped hedge from a to b on the ground z(x, y), in lengths of about three metres."""
    n = max(1, round(math.dist(a, b) / 3))
    u = tuple((b[i] - a[i]) / math.dist(a, b) for i in (0, 1))
    for k in range(n):
        p, q = (tuple(a[i] + (b[i] - a[i]) * t / n for i in (0, 1)) for t in (k, k + 1))
        c = tuple((p[i] + q[i]) / 2 for i in (0, 1))
        foot = z(*c)
        m.box(c, u, (math.dist(p, q) / 2, wide / 2), foot - 0.2, foot + high, HEDGE)


def bed(m, ring, z, lift=0.03):
    """A bed of bark on the ground z(x, y)."""
    for t in cdt(Polygon(ring).segmentize(3.0)):
        m.poly([(x, y, z(x, y) + lift) for x, y in t], MULCH)


def along(a, b):
    d = math.dist(a, b)
    return (b[0] - a[0]) / d, (b[1] - a[1]) / d


def bench(m, a, b, z, mat, back=None):
    """A seat from a to b on two feet; `back`: 1 or -1, the side of its back."""
    u, c, half = along(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b) / 2
    v = (-u[1], u[0])
    m.box(c, u, (half, 0.2), z + 0.4, z + 0.45, mat, bottom=True)
    for s in (-1, 1):
        foot = (c[0] + u[0] * s * (half - 0.3), c[1] + u[1] * s * (half - 0.3))
        m.box(foot, u, (0.03, 0.16), z - 0.1, z + 0.4, IRON)
    if back:
        rest = (c[0] + v[0] * 0.2 * back, c[1] + v[1] * 0.2 * back)
        m.box(rest, u, (half, 0.02), z + 0.5, z + 0.85, mat, bottom=True)


def table(m, c, u, z, mat):
    """A picnic table with a seat on either side, its length along the unit vector u."""
    v = (-u[1], u[0])
    m.box(c, u, (0.95, 0.37), z + 0.72, z + 0.77, mat, bottom=True)
    for s in (-1, 1):
        q = (c[0] + v[0] * 0.68 * s, c[1] + v[1] * 0.68 * s)
        m.box(q, u, (0.95, 0.13), z + 0.42, z + 0.46, mat, bottom=True)
        foot = (c[0] + u[0] * 0.6 * s, c[1] + u[1] * 0.6 * s)
        m.box(foot, v, (0.72, 0.03), z + 0.34, z + 0.4, IRON, bottom=True)
        for t in (-0.45, 0.45):
            m.box(
                (foot[0] + v[0] * t, foot[1] + v[1] * t), u, (0.03, 0.03), z - 0.1, z + 0.72, IRON
            )


def bin_(m, at, z):
    m.prism(ring_of(at, 0.27), z - 0.05, z + 0.85, IRON)


def lamp(m, at, z):
    """A black post with a glass lantern under a cap."""
    m.prism(ring_of(at, 0.17), z - 0.1, z + 0.5, IRON)
    m.prism(ring_of(at, 0.055), z + 0.5, z + 3.55, IRON, top=False)
    m.prism(ring_of(at, 0.14), z + 3.55, z + 3.62, IRON, bottom=True)
    low, high = ring_of(at, 0.11), ring_of(at, 0.2)
    for i in range(8):
        a, b, c, d = low[i - 1], low[i], high[i], high[i - 1]
        m.poly([(*a, z + 3.62), (*b, z + 3.62), (*c, z + 4.0), (*d, z + 4.0)], GLOBE)
        m.poly([(*d, z + 4.0), (*c, z + 4.0), (*at, z + 4.32)], IRON)


def ring_of(at, r):
    return [(at[0] + r * math.cos(math.pi * k / 4), at[1] + r * math.sin(math.pi * k / 4))
            for k in range(8)]  # fmt: skip
