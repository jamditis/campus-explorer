"""What stands on the ground round Bloomfield's halls: clipped bushes, hedges, beds, benches, tables
and bins, as triangles. The names of the leaves' materials tell the viewer to draw leaves on them
(viewer/cat.js shrubPart)."""

import math

from furniture import GLOBE
from shapely.geometry import Point, Polygon
from shapes import cdt

BODY = ("grass", "BF_shrub_mass", "#3f5a2b")
HEDGE = ("grass", "SW_foliage_hedge_bf", "#3a5529")
MULCH = ("mulch", "bed_mulch", "#5a4536")
IRON = ("metal", "trim_2e3133", "#2e3133")
BLUE = ("metal", "trim_1f55a8", "#1f55a8")
RED = ("wood", "trim_8e2a2c", "#8e2a2c")
GREEN = ("metal", "trim_1f4a3a", "#1f4a3a")
GREY = ("metal", "trim_8d9290", "#8d9290")
CANNA = ("", "trim_4d2f30", "#4d2f30")
SCARLET, BLOOM = ("", "trim_b3262b", "#b3262b"), ("", "trim_f1eee6", "#f1eee6")
SIDES, ROWS = 10, 5


def bush(m, at, z, r, high, mat=BODY):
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
    m.tris(pts, faces, mat, normals)


def cypress(m, at, z, r, high, mat, sides=16, tiers=20):
    """A narrow evergreen, `r` its radius near the foot: tiers of boughs, uneven all round."""
    for k in range(tiers):
        t = k / (tiers + 0.6)
        foot, wide = high * t, r * (0.8 + 0.2 * min(1, t * 5)) * (1 - t**1.6) ** 0.8
        ring = []
        for i in range(sides):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / sides
            q = wide * (1 + 0.1 * math.sin(i * 2.4 + k * 1.7) + 0.06 * (-1) ** i)
            drop = 0.1 * math.sin(i * 3.1 + k)
            ring.append((at[0] + q * math.cos(a), at[1] + q * math.sin(a), z + foot + drop))
        top = min(high, foot + high * 0.24)
        tip = (*at, z + top)
        for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
            m.poly([a, b, tip], mat)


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


def bin_(m, at, z, mat=IRON):
    """A round bin; in another colour it stands in slats of it."""
    m.prism(ring_of(at, 0.27), z - 0.05, z + 0.85, IRON)
    for k in range(12 if mat != IRON else 0):
        t = 2 * math.pi * k / 12
        u = (math.cos(t), math.sin(t))
        m.box((at[0] + 0.29 * u[0], at[1] + 0.29 * u[1]), u, (0.012, 0.045), z, z + 0.8, mat)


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


def grass(m, at, z, r, high, leaf, plume, blades=70):
    """A clump of tall ornamental grass: blades that lean out, light plumes at their tops."""
    for k in range(blades):
        a, q = k * 2.39996, math.sqrt((k + 0.5) / blades)
        u = (math.cos(a), math.sin(a))
        v = (-u[1] * 0.022, u[0] * 0.022)
        tall = high * (0.72 + 0.28 * math.sin(k * 1.7) ** 2)
        knee = [(at[0] + u[0] * r * q * s, at[1] + u[1] * r * q * s) for s in (0.3, 0.62, 1.0)]
        parts = (((knee[0], 0.0), (knee[1], 0.62), leaf, 1.6, 1.2),
                 ((knee[1], 0.6), (knee[2], 1.0), plume, 1.7, 0.5))  # fmt: skip
        for (p, low), (o, up), mat, w0, w1 in parts:
            quad = [(p[0] - v[0] * w0, p[1] - v[1] * w0, z + tall * low),
                    (p[0] + v[0] * w0, p[1] + v[1] * w0, z + tall * low),
                    (o[0] + v[0] * w1, o[1] + v[1] * w1, z + tall * up),
                    (o[0] - v[0] * w1, o[1] - v[1] * w1, z + tall * up)]  # fmt: skip
            m.poly(quad, mat)
            m.poly(quad[::-1], mat)


def flowers(m, spots, z, mats, r=0.1):
    """Small plants in bloom on the ground z(x, y), their colours in turn."""
    for k, (x, y) in enumerate(spots):
        low, high = z(x, y), 0.17 + 0.05 * math.sin(k * 2.7)
        ring = [(x + r * math.cos(t), y + r * math.sin(t), low + 0.08)
                for t in (math.pi * j / 2.5 + k for j in range(5))]  # fmt: skip
        upper = [(x + (p - x) * 0.62, y + (q - y) * 0.62, low + high * 0.9) for p, q, _ in ring]
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
            c, d, mat = upper[(i + 1) % 5], upper[i], mats[k * 7 // 4 % len(mats)]
            m.poly([a, b, c, d], mat)
            m.poly([d, c, (x, y, low + high)], mat)
            m.poly([(a[0], a[1], low), (b[0], b[1], low), b, a], BODY)


def cannas(m, c, z, r=0.75, n=16):
    """Tall dark-leaved cannas with red heads."""
    for k in range(n):
        a, q = k * 2.4, r * math.sqrt((k + 0.4) / n)
        x, y = c[0] + q * math.cos(a), c[1] + q * math.sin(a)
        high = 1.15 + 0.25 * math.sin(k * 1.9)
        for i in range(4):
            t = a + 1.7 * i
            u = (math.cos(t), math.sin(t))
            h0 = z + high * (0.15 + 0.18 * i)
            foot, tip = (x, y, h0), (x + u[0] * 0.34, y + u[1] * 0.34, h0 + 0.42)
            e0, e1 = ((x + u[0] * 0.18 - u[1] * e, y + u[1] * 0.18 + u[0] * e, h0 + 0.24)
                    for e in (0.09, -0.09))  # fmt: skip
            m.poly([foot, e1, tip, e0], CANNA)
            m.poly([foot, e0, tip, e1], CANNA)
        if k % 2:
            m.box((x, y), (1, 0), (0.05, 0.05), z + high, z + high + 0.2, SCARLET)


def in_bloom(m, ring, z, step=0.32):
    """A bed full of low red and white flowers over their leaves, close together."""
    g = Polygon(ring)
    inner = g.buffer(-0.2)
    for t in cdt(g.segmentize(3.0)):
        m.poly([(x, y, z(x, y) + 0.05) for x, y in t], MULCH)
    for t in cdt(inner.segmentize(3.0)):
        m.poly([(x, y, z(x, y) + 0.1) for x, y in t], BODY)
    x0, y0, x1, y1 = g.bounds
    n = 0
    for i in range(int((x1 - x0) / step) + 1):
        for j in range(int((y1 - y0) / step) + 1):
            n += 1
            x = x0 + step * (i + 0.5 * (j % 2)) + 0.06 * math.sin(n * 2.3)
            y = y0 + step * j + 0.06 * math.sin(n * 3.7)
            if not inner.contains(Point(x, y)):
                continue
            low, r = z(x, y) + 0.09, 0.15 + 0.025 * math.sin(n * 1.9)
            top = (x, y, low + 0.13 + 0.04 * math.sin(n * 5.1))
            mat = BLOOM if n * 7 // 3 % 3 == 0 else SCARLET
            pts = [(x + r * math.cos(1.2566 * k + n), y + r * math.sin(1.2566 * k + n), low)
                   for k in range(5)]  # fmt: skip
            for a, b in zip(pts, pts[1:] + pts[:1], strict=True):
                m.poly([a, b, top], mat)
