"""What stands on the ground round Bloomfield's halls: clipped bushes, hedges, beds, benches, tables
and bins, as triangles. The names of the leaves' materials tell the viewer to draw leaves on them
(viewer/cat.js shrubPart)."""

import math
import zlib

from furniture import GLOBE
from shapely import affinity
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
SCARLET, BLOOM = ("", "trim_b3262b", "#b3262b"), ("", "trim_f1eee6", "#f1eee6")
SIDES, ROWS = 12, 6
# the forms that a bush grows to: how far its masses stand out, how many they are, how much wider it
# is one way than the other, where it is widest (0 the ground, 1 the top), how pointed its top is
FORMS = [(0.07, 5, 1.0, 0.42, 1.0), (0.16, 7, 1.22, 0.36, 1.0), (0.2, 9, 1.08, 0.5, 0.9),
         (0.12, 4, 1.35, 0.3, 1.1), (0.14, 6, 0.95, 0.3, 1.5),
         (0.22, 11, 1.15, 0.55, 0.8)]  # fmt: skip
FORM = {"NorwaySpruce": 1.6}  # the viewer draws this kind so much narrower than its list says


def leafy(mat):
    """The leaves of a plant in the colour of `mat`: the viewer reads it from the name."""
    if mat in (BODY, HEDGE):
        return mat
    return ("grass", f"BF_shrub_mass_own_{mat[2][1:]}", mat[2])


def conifer(p, at, high, r, kind="BlueSpruce"):
    """A fir with boughs down to the grass, of the viewer's own trees; no other stands there."""
    kinds = p.d["kinds"]
    if kind not in kinds:
        kinds.append(kind)
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], at) > 1.0]
    p.d["trees"].append([*at, high, r * FORM.get(kind, 1), kinds.index(kind)])


def bush(m, at, z, r, high, mat=BODY, form=None):
    """A bush on the ground `z` at `at`, about `r` its radius. Its place chooses one of FORMS, its
    turn and its masses, so that no two beside each other are one shape again; `form`: which."""
    seed = zlib.crc32(f"{at[0]:.1f} {at[1]:.1f}".encode())
    out, count, long, mid, tip = FORMS[seed % len(FORMS) if form is None else form]
    turn, k = seed % 628 / 100, 0.9 + (seed >> 9) % 100 / 450
    c, s = math.cos(turn), math.sin(turn)
    bumps = [(1 - 1.5 * (i + 0.5) / count, i * 2.39996 + turn) for i in range(count)]
    bumps = [(math.sqrt(1 - q * q) * math.cos(a), math.sqrt(1 - q * q) * math.sin(a), q)
             for q, a in bumps]  # fmt: skip
    pts = []
    for j in range(ROWS + 1):
        a = -0.5 + (math.pi / 2 + 0.5) * j / ROWS
        for i in range(1 if j == ROWS else SIDES):
            t = 2 * math.pi * (i + 0.5 * (j % 2)) / SIDES
            n = (math.cos(a) * math.cos(t), math.cos(a) * math.sin(t), math.sin(a))
            near = max(sum(p * q for p, q in zip(n, b, strict=True)) for b in bumps)
            far = 1 - out / 2 + out * max(0.0, near * 3.2 - 2.2)
            u, v = n[0] * far * long**0.5, n[1] * far / long**0.5
            up = abs(n[2]) ** tip * (1 if n[2] > 0 else -1) * far
            up = mid + ((1 - mid) if up > 0 else mid * 1.1) * up
            x, y = u * c - v * s, u * s + v * c
            pts.append((at[0] + r * k * x, at[1] + r * k * y, z + high * k * up))
    faces, top = [], ROWS * SIDES
    for j in range(ROWS):
        for i in range(SIDES):
            a, b = j * SIDES + i, j * SIDES + (i + 1) % SIDES
            p, q = a + SIDES, b + SIDES
            if j == ROWS - 1:
                faces.append((a, b, top))
            elif j % 2:
                faces += [(a, b, q), (a, q, p)]
            else:
                faces += [(a, b, p), (b, q, p)]
    m.tris(pts, faces, leafy(mat) if r > 0.12 else mat, smooth(pts, faces))


def smooth(pts, faces):
    """The normal at each point of a closed skin: the mean of the faces that meet there."""
    out = [[0.0, 0.0, 0.0] for _ in pts]
    for f in faces:
        a, b, c = (pts[i] for i in f)
        u, v = (
            [q - p for p, q in zip(a, b, strict=True)],
            [q - p for p, q in zip(a, c, strict=True)],
        )
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        for i in f:
            out[i] = [p + q for p, q in zip(out[i], n, strict=True)]
    return [tuple(v / (math.hypot(*n) or 1.0) for v in n) for n in out]


def cypress(m, at, z, r, high, mat, sides=16, tiers=20):
    """A narrow evergreen, `r` its radius near the foot: one closed skin, uneven all round, on
    which the viewer draws the leaves. Its place chooses its turn and its masses."""
    seed = zlib.crc32(f"{at[0]:.1f} {at[1]:.1f}".encode())
    turn, rows = seed % 628 / 100, max(5, tiers // 2)
    pts, faces, top = [], [], rows * sides
    for k in range(rows):
        t = k / rows
        wide = r * (0.8 + 0.2 * min(1, t * 5)) * (1 - t**1.6) ** 0.8
        for i in range(sides):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / sides
            q = wide * (1 + 0.07 * math.sin(3 * a + turn + 5 * t) + 0.05 * math.sin(5 * a - 9 * t))
            up = 0 if k == 0 else 0.25 * high / rows * math.sin(2 * a + 2.4 * k + turn)
            pts.append((at[0] + q * math.cos(a), at[1] + q * math.sin(a), z + high * t + up))
    pts.append((*at, z + high))
    for k in range(rows):
        for i in range(sides):
            a, b = k * sides + i, k * sides + (i + 1) % sides
            p, q = a + sides, b + sides
            if k == rows - 1:
                faces.append((a, b, top))
            elif k % 2:
                faces += [(a, b, q), (a, q, p)]
            else:
                faces += [(a, b, p), (b, q, p)]
    m.tris(pts, faces, leafy(mat), smooth(pts, faces))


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
    """Small plants in bloom (the kit's) on the ground z(x, y), their colours in turn."""
    for k, (x, y) in enumerate(spots if m.props else ()):
        kind, tint = "bloom", mats[k * 7 // 4 % len(mats)][2]
        m.props.grow(kind, x, y, z(x, y), 2.4 * k, max(0.8, r / 0.14), tint)


def cannas(m, c, z, r=0.75, n=16):
    """Tall dark-leaved cannas with red heads, the kit's, about `n` stems of them."""
    for k in range(round(n / 3) if m.props else 0):
        a, q = k * 2.4, (r - 0.2) * math.sqrt((k + 0.4) / (n / 3))
        x, y = c[0] + q * math.cos(a), c[1] + q * math.sin(a)
        m.props.grow("canna", x, y, z, 1.7 * k, 0.95 + 0.1 * math.sin(k * 1.9))


def in_bloom(m, ring, z, step=0.62):
    """A bed full of low red and white flowers over their leaves (the kit's), close together."""
    g = Polygon(ring)
    for t in cdt(g.segmentize(3.0)):
        m.poly([(x, y, z(x, y) + 0.05) for x, y in t], MULCH)
    u = max(zip(ring, [*ring[1:], ring[0]], strict=True), key=lambda e: math.dist(*e))
    way = along(*u)
    inner = g.buffer(-0.38, join_style="mitre")
    if inner.is_empty or not m.props:
        return
    turned = affinity.rotate(inner, -math.atan2(way[1], way[0]), origin=ring[0], use_radians=True)
    x0, y0, x1, y1 = turned.bounds
    nx, ny = (max(1, round((b - a) / step)) for a, b in ((x0, x1), (y0, y1)))
    for i in range(nx + 1):
        for j in range(ny + 1):
            at = Point(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)
            if turned.distance(at) > 0.01:
                continue
            e, n = at.x - ring[0][0], at.y - ring[0][1]
            x = ring[0][0] + e * way[0] - n * way[1]
            y = ring[0][1] + e * way[1] + n * way[0]
            quarter = (3 * i + 5 * j + i * j) % 4 * math.pi / 2
            m.props.grow("bed_flowers", x, y, z(x, y) + 0.04, quarter + math.atan2(way[1], way[0]))
