# University Hall, exterior rebuilt whole (hlo-ceuh, Dec. 19, 2026).
# Plan and heights: 3DEP LiDAR (NJ_NW6Co_2017) and the OpenStreetMap outline. Bays, windows,
# gables, columns and
# roof tiers: public photos of 2007 to 2026 (USGBC, flickr, Commons, The College Tour) and
# photos of Dec. 1, 2026.
# Opening sizes and every part no photo shows (north-west wing, courtyard, low west block) are
# UNVERIFIED.
# The north tiles' old University Hall goes out with uh_strip_old.mjs.
import math

import bpy
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt

NAME = "UH_exterior_photo_lidar_UNVERIFIED"
ANG = math.radians(-3.6727309688)
CA, SA = math.cos(ANG), math.sin(ANG)
# south-east corner of the published outline; u runs east, v north along the walls
OX, OY = -124.1, 222.6

MATS = {  # role: (material of the model, colour and roughness if a test scene lacks it)
    "wall": ("North_Feliciano_stucco_white", (0.86, 0.84, 0.79), 0.8),
    # a "stone" name would get grey granite
    "stone": ("UH_trim_cream_render_smooth", (0.73, 0.65, 0.51), 0.85),
    # darker than the shared roof_tile(), as in the photos, so it has its own name
    "tile": ("MSU_roof_tile_dark_red", (0.17, 0.052, 0.032), 0.8),
    "red": ("UH_frame_redbrown_plain", (0.19, 0.05, 0.028), 0.7),
    "glass": ("North_Feliciano_glass_dark", (0.05, 0.06, 0.07), 0.05),
    "roof": ("OG_roof_membrane_light_grey_UNVERIFIED", (0.55, 0.55, 0.53), 0.75),
    "black": ("North_lantern_black_metal", (0.03, 0.03, 0.03), 0.4),
    "gold": ("North_Feliciano_letters_gold", (0.62, 0.42, 0.14), 0.35),
}
ROLE = list(MATS)
V, F, M = [], [], []


def world(p):
    u, v, z = p
    return (OX + u * CA - v * SA, OY + u * SA + v * CA, z)


def face(mat, pts, n=None):
    """One polygon of local points; n (local) is the side it must face."""
    if n is not None:
        q = [Vector(p) for p in pts]
        a = Vector((0, 0, 0))
        for i in range(len(q)):
            a += (q[i] - q[0]).cross(q[(i + 1) % len(q)] - q[0])
        if a.dot(Vector(n)) < 0:
            pts = pts[::-1]
    i = len(V)
    V.extend(world(p) for p in pts)
    F.append(tuple(range(i, i + len(pts))))
    M.append(ROLE.index(mat))


class Flat:
    """A wall plane: s runs left to right as seen from outside, z up, o outward."""

    def __init__(self, u, v, du, dv):
        self.o, self.d, self.n = (u, v), (du, dv), (dv, -du)

    def p(self, s, z, o=0.0):
        return (
            self.o[0] + self.d[0] * s + self.n[0] * o,
            self.o[1] + self.d[1] * s + self.n[1] * o,
            z,
        )

    def out(self, s=0):
        return (self.n[0], self.n[1], 0)

    def along(self, s=0):
        return (self.d[0], self.d[1], 0)


class Arc(Flat):
    """A curved wall, s along the arc from its southernmost point."""

    def __init__(self, u, v, r):
        self.c, self.r = (u, v), r

    def p(self, s, z, o=0.0):
        t, r = s / self.r, self.r + o
        return (self.c[0] + r * math.sin(t), self.c[1] - r * math.cos(t), z)

    def out(self, s=0):
        t = s / self.r
        return (math.sin(t), -math.cos(t), 0)

    def along(self, s=0):
        t = s / self.r
        return (math.cos(t), math.sin(t), 0)


def south(v):
    return Flat(0, v, 1, 0)  # s = u


def east(u):
    return Flat(u, 0, 0, 1)  # s = v


def north(v):
    return Flat(0, v, -1, 0)  # s = -u


def west(u):
    return Flat(u, 0, 0, -1)  # s = -v


def inside(p, loop):
    x, y, c = p[0], p[1], False
    for i in range(len(loop)):
        (x0, y0), (x1, y1) = loop[i - 1], loop[i]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def sheet(mat, pt, outline, holes=(), lines=(), n=None, nf=None):
    """Triangles of an outline less its holes, placed by pt(x, y)."""
    pts, edges = [], []
    for loop in [outline, *holes]:
        i = len(pts)
        pts += [Vector(p) for p in loop]
        edges += [(i + k, i + (k + 1) % len(loop)) for k in range(len(loop))]
    for a, b in lines:
        edges.append((len(pts), len(pts) + 1))
        pts += [Vector(a), Vector(b)]
    vs, _, fs, *_ = delaunay_2d_cdt(pts, edges, [], 1, 1e-5)
    for f in fs:
        c = sum((vs[i] for i in f), Vector((0, 0))) / len(f)
        if inside(c, outline) and not any(inside(c, h) for h in holes):
            face(mat, [pt(*vs[i]) for i in f], nf(c) if nf else n)


def wall(fr, outline, holes=(), mat="wall", o=0.0):
    lines = []
    if isinstance(fr, Arc):
        a, b = min(p[0] for p in outline), max(p[0] for p in outline)
        z0, z1 = min(p[1] for p in outline), max(p[1] for p in outline)
        k = math.ceil((b - a) / 1.2)
        lines = [((a + (b - a) * i / k, z0), (a + (b - a) * i / k, z1)) for i in range(1, k)]
    sheet(mat, lambda s, z: fr.p(s, z, o), outline, holes, lines, nf=lambda c: fr.out(c[0]))


# outlines, anticlockwise as seen from outside
def rect(s0, s1, z0, z1):
    return [(s0, z0), (s1, z0), (s1, z1), (s0, z1)]


def arch(c, w, z0, zs, n=16, rise=None):
    r = w / 2
    h = rise or r
    return [(c - r, z0), (c + r, z0)] + [
        (c + r * math.cos(math.pi * i / n), zs + h * math.sin(math.pi * i / n))
        for i in range(n + 1)
    ]


def disc(c, z, r, n=20):
    return [
        (c + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n))
        for i in range(n)
    ]


def foil(c, z, r, n=32):
    """Quatrefoil of outer radius r."""
    q, out = r / 2, []
    for i in range(n):
        a = 2 * math.pi * i / n
        best = 0
        for k in range(4):
            lx, lz = q * math.cos(k * math.pi / 2), q * math.sin(k * math.pi / 2)
            b = math.cos(a) * lx + math.sin(a) * lz
            d = b * b - q * q + q * q
            if b > 0 and d >= 0:
                best = max(best, b + math.sqrt(d))
        out.append((c + math.cos(a) * best, z + math.sin(a) * best))
    return out


def ring(mat, fr, a, b, o, side=None):
    """Flat ring between two outlines of equal length at depth o; side: depth its outer edge
    runs back to."""
    for i in range(len(a)):
        j = (i + 1) % len(a)
        face(mat, [fr.p(*a[i], o), fr.p(*a[j], o), fr.p(*b[j], o), fr.p(*b[i], o)], fr.out(a[i][0]))
        if side is not None:
            mx, mz = sum(p[0] for p in b) / len(b), sum(p[1] for p in b) / len(b)
            al, ds, dz = (
                fr.along(b[i][0]),
                (b[i][0] + b[j][0]) / 2 - mx,
                (b[i][1] + b[j][1]) / 2 - mz,
            )
            face(
                mat,
                [fr.p(*b[i], o), fr.p(*b[j], o), fr.p(*b[j], side), fr.p(*b[i], side)],
                (al[0] * ds, al[1] * ds, dz),
            )


def reveal(fr, loop, o0, o1, mat="wall"):
    mx, mz = sum(p[0] for p in loop) / len(loop), sum(p[1] for p in loop) / len(loop)
    for i in range(len(loop)):
        a, b = loop[i], loop[(i + 1) % len(loop)]
        al, ds, dz = fr.along(a[0]), mx - (a[0] + b[0]) / 2, mz - (a[1] + b[1]) / 2
        face(
            mat,
            [fr.p(*a, o0), fr.p(*b, o0), fr.p(*b, o1), fr.p(*a, o1)],
            (al[0] * ds, al[1] * ds, dz),
        )


def box(fr, mat, s0, s1, z0, z1, o0, o1, skip=""):
    """Box on a wall, back left open. skip: letters of t(op) b(ottom) l(eft) r(ight) f(ront)."""
    al, up = fr.along((s0 + s1) / 2), (0, 0, 1)
    neg = (-al[0], -al[1], 0)
    if "f" not in skip:
        face(
            mat,
            [fr.p(s0, z0, o1), fr.p(s1, z0, o1), fr.p(s1, z1, o1), fr.p(s0, z1, o1)],
            fr.out((s0 + s1) / 2),
        )
    if "t" not in skip:
        face(mat, [fr.p(s0, z1, o0), fr.p(s1, z1, o0), fr.p(s1, z1, o1), fr.p(s0, z1, o1)], up)
    if "b" not in skip:
        face(
            mat,
            [fr.p(s0, z0, o0), fr.p(s1, z0, o0), fr.p(s1, z0, o1), fr.p(s0, z0, o1)],
            (0, 0, -1),
        )
    for s, nn, k in ((s0, neg, "l"), (s1, al, "r")):
        if k not in skip:
            face(mat, [fr.p(s, z0, o0), fr.p(s, z0, o1), fr.p(s, z1, o1), fr.p(s, z1, o0)], nn)


def strip(fr, mat, s0, s1, z0, z1, o):
    face(
        mat,
        [fr.p(s0, z0, o), fr.p(s1, z0, o), fr.p(s1, z1, o), fr.p(s0, z1, o)],
        fr.out((s0 + s1) / 2),
    )


def course(fr, mat, s0, s1, z0, z1, o, ends=""):
    """A string course or plinth; follows a curved wall in short pieces."""
    k = math.ceil((s1 - s0) / 1.2) if isinstance(fr, Arc) else 1
    for i in range(k):
        box(
            fr,
            mat,
            s0 + (s1 - s0) * i / k,
            s0 + (s1 - s0) * (i + 1) / k,
            z0,
            z1,
            0,
            o,
            ("" if i == 0 else "l") + ("" if i == k - 1 else "r") + ends,
        )


def window(fr, holes, c, w, z0, z1, cols=2, rows=4, sill=True, d=0.2):
    """The ordinary window: red frame with bars, dark glass, one reveal depth."""
    loop = rect(c - w / 2, c + w / 2, z0, z1)
    holes.append(loop)
    reveal(fr, loop, 0, -d)
    strip(fr, "glass", c - w / 2, c + w / 2, z0, z1, -d)
    t, o = 0.07, -d + 0.04
    ring("red", fr, rect(c - w / 2 + t, c + w / 2 - t, z0 + t, z1 - t), loop, o)
    for i in range(1, cols):
        s = c - w / 2 + w * i / cols
        strip(fr, "red", s - 0.025, s + 0.025, z0 + t, z1 - t, o)
    for i in range(1, rows):
        z = z0 + (z1 - z0) * i / rows
        strip(fr, "red", c - w / 2 + t, c + w / 2 - t, z - 0.02, z + 0.02, o)
    if sill:
        box(fr, "stone", c - w / 2 - 0.12, c + w / 2 + 0.12, z0 - 0.14, z0, 0, 0.1)


def pair(fr, holes, c, z0, z1, w=0.95, gap=1.9, rows=4):
    window(fr, holes, c - gap / 2, w, z0, z1, 2, rows, False)
    window(fr, holes, c + gap / 2, w, z0, z1, 2, rows, False)
    box(fr, "stone", c - (gap + w) / 2 - 0.15, c + (gap + w) / 2 + 0.15, z0 - 0.14, z0, 0, 0.1)


def band(fr, holes, s0, s1, z0, z1, parts=3):
    """The wide top-storey window: parts with thick red posts, each a grid."""
    loop = rect(s0, s1, z0, z1)
    holes.append(loop)
    reveal(fr, loop, 0, -0.25)
    strip(fr, "glass", s0, s1, z0, z1, -0.25)
    ring("red", fr, rect(s0 + 0.1, s1 - 0.1, z0 + 0.1, z1 - 0.1), loop, -0.17)
    n = parts * 3
    for i in range(1, n):
        s, t = s0 + (s1 - s0) * i / n, 0.09 if i % 3 == 0 else 0.03
        strip(fr, "red", s - t, s + t, z0 + 0.1, z1 - 0.1, -0.17)
    for i in range(1, 4):
        z = z0 + (z1 - z0) * i / 4
        strip(fr, "red", s0 + 0.1, s1 - 0.1, z - 0.025, z + 0.025, -0.175)


def chord(c, w, zs, s):
    return zs + math.sqrt(max((w / 2) ** 2 - (s - c) ** 2, 0))


def arched(
    fr,
    holes,
    c,
    w,
    z0,
    zs,
    d=0.35,
    posts=2,
    thin=1,
    step=0.75,
    trim=0.0,
    base=None,
    n=16,
    mat="wall",
):
    """Round-arched opening with a red grid. base: the height its doors and sign panel reach."""
    loop = arch(c, w, z0, zs, n)
    holes.append(loop)
    reveal(fr, loop, 0, -d, mat)
    sheet("glass", lambda s, z: fr.p(s, z, -d), loop, nf=lambda q: fr.out(q[0]))
    t = 0.09 if w < 3 else 0.14
    inn = arch(c, w - 2 * t, z0 + t, zs, n)
    ring("red", fr, inn, loop, -d + 0.08)
    bars = (posts + 1) * (thin + 1)
    lo = base or z0 + t
    for i in range(1, bars):
        s = c - w / 2 + w * i / bars
        h = (0.08 if w > 3 else 0.04) if i % (thin + 1) == 0 else 0.025
        strip(fr, "red", s - h, s + h, lo, chord(c, w - 2 * t, zs, s) + 0.03, -d + 0.07)
    z, k = lo + step, 1
    while z < zs + w / 2 - 0.35:
        hw = w / 2 - t if z <= zs else math.sqrt((w / 2 - t) ** 2 - (z - zs) ** 2)
        h = 0.06 if w > 3 and k % 3 == 0 else 0.025
        strip(fr, "red", c - hw, c + hw, z - h, z + h, -d + 0.075)
        z, k = z + step, k + 1
    if trim:
        ring(
            "stone",
            fr,
            arch(c, w, z0, zs, n)[1:] + [(c - w / 2, z0)],
            arch(c, w + 2 * trim, z0, zs, n)[1:] + [(c - w / 2 - trim, z0)],
            0.05,
            0,
        )


def shaped(fr, holes, loop_of, r, trim, bars=1, d=0.25):
    """Round or quatrefoil window; loop_of(radius) gives its outline."""
    loop = loop_of(r)
    holes.append(loop)
    reveal(fr, loop, 0, -d)
    sheet("glass", lambda s, z: fr.p(s, z, -d), loop, nf=lambda q: fr.out(q[0]))
    ring("red", fr, loop_of(r - 0.07), loop, -d + 0.05)
    c, z = (sum(p[i] for p in loop) / len(loop) for i in (0, 1))
    for i in range(bars):
        q = (i - (bars - 1) / 2) * 0.55 * r
        strip(fr, "red", c + q - 0.025, c + q + 0.025, z - r + 0.06, z + r - 0.06, -d + 0.05)
        strip(fr, "red", c - r + 0.06, c + r - 0.06, z + q - 0.025, z + q + 0.025, -d + 0.052)
    ring("stone", fr, loop, loop_of(r + trim), 0.09, 0)


def lathe(u, v, prof, mat="stone", n=16):
    for (r0, z0), (r1, z1) in zip(prof, prof[1:], strict=False):
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            q = [
                (u + r * math.cos(t), v + r * math.sin(t), z)
                for r, z, t in ((r0, z0, a), (r0, z0, b), (r1, z1, b), (r1, z1, a))
            ]
            if r0 < 1e-6:
                q = q[1:]
            elif r1 < 1e-6:
                q = q[:3]
            m = (a + b) / 2
            face(
                mat,
                q,
                (
                    math.cos(m) * abs(z1 - z0),
                    math.sin(m) * abs(z1 - z0),
                    (r0 - r1) * (1 if z1 >= z0 else -1),
                ),
            )


def ball(u, v, z, r=0.3):
    """Ball finial on a short neck; z is the top it stands on."""
    p = [(r * 0.62, z), (r * 0.62, z + 0.12), (r * 0.45, z + 0.16)]
    p += [
        (max(r * math.sin(math.pi * k / 6), 0), z + 0.12 + r - r * math.cos(math.pi * k / 6))
        for k in range(1, 7)
    ]
    lathe(u, v, p, n=10)


def column(u, v, z0, z1, r=0.44):
    lathe(
        u,
        v,
        [
            (r + 0.16, z0),
            (r + 0.16, z0 + 0.16),
            (r + 0.06, z0 + 0.3),
            (r, z0 + 0.36),
            (r * 0.98, (z0 + z1) / 2),
            (r * 0.86, z1 - 0.42),
            (r + 0.02, z1 - 0.36),
            (r + 0.02, z1 - 0.3),
            (r + 0.16, z1 - 0.16),
            (r + 0.16, z1),
        ],
    )


THIN = 0.36


def eave(edge, inner, z, gap=1.3, closed=False, deep=0.3, brackets=True, skip=()):
    """Deep bracketed eave between the roof edge and the wall line, point by point: soffit,
    fascia, brackets."""
    n = len(edge)
    for i in range(n if closed else n - 1):
        if i in skip:
            continue
        a, b, c, d = edge[i], edge[(i + 1) % n], inner[(i + 1) % n], inner[i]
        zs = z - deep
        ze = zs + THIN * deep  # the soffit rises to a thin outer edge
        face("red", [(*a, ze), (*b, ze), (*c, zs), (*d, zs)], (0, 0, -1))
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        du, dv = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        out = (dv, -du)
        if out[0] * (a[0] - d[0]) + out[1] * (a[1] - d[1]) < 0:
            out = (-dv, du)
        face("red", [(*a, ze), (*b, ze), (*b, z + 0.04), (*a, z + 0.04)], (*out, 0))
        if not brackets:
            continue
        # brackets between the two ends of the wall line, so none stands out past a corner
        t0 = (d[0] - a[0]) * du + (d[1] - a[1]) * dv
        t1 = (c[0] - a[0]) * du + (c[1] - a[1]) * dv
        over = abs((a[0] - d[0]) * out[0] + (a[1] - d[1]) * out[1])
        k = max(1, round((t1 - t0 - 0.5) / gap))
        for j in range(k + 1):
            t = t0 + 0.25 + (t1 - t0 - 0.5) * j / k
            x, y = a[0] + du * t, a[1] + dv * t
            fr = Flat(x - out[0] * over, y - out[1] * over, -out[1], out[0])
            lo, hi, w = zs - 0.26, zs, 0.09
            q = over - 0.2
            he = hi + THIN * deep * q / over
            face(
                "red",
                [fr.p(-w, lo, 0), fr.p(w, lo, 0), fr.p(w, he - 0.1, q), fr.p(-w, he - 0.1, q)],
                (0, 0, -1),
            )
            face(
                "red",
                [fr.p(-w, he - 0.1, q), fr.p(w, he - 0.1, q), fr.p(w, he, q), fr.p(-w, he, q)],
                (*out, 0),
            )
            for s in (-w, w):
                al = fr.along()
                face(
                    "red",
                    [fr.p(s, lo, 0), fr.p(s, he - 0.1, q), fr.p(s, he, q), fr.p(s, hi, 0)],
                    (al[0] * s, al[1] * s, 0),
                )


def slope(pts, zf, mat="tile"):
    sheet(mat, lambda x, y: (x, y, zf(x, y)), pts, n=(0, 0, 1))


def hip(u0, v0, u1, v1, z, k, top=999.0, mat="tile"):
    """Hipped roof over a rectangle, cut level at `top`."""
    h = min(u1 - u0, v1 - v0) / 2
    h = min(h, (top - z) / k)
    a, b, c, d = u0 + h, v0 + h, u1 - h, v1 - h
    zt = z + k * h
    E = [(u0, v0, z), (u1, v0, z), (u1, v1, z), (u0, v1, z)]
    T = [(a, b, zt), (c, b, zt), (c, d, zt), (a, d, zt)]
    for i in range(4):
        j, q = (i + 1) % 4, [E[i], E[(i + 1) % 4], T[(i + 1) % 4], T[i]]
        if math.dist(T[i], T[j]) < 1e-6:
            q = q[:3]
        face(mat, q, (0, 0, 1))
    if c - a > 1e-6 and d - b > 1e-6:
        face("roof", T, (0, 0, 1))


def rc(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def skirt(fr, s0, s1, z, over=1.25, back=1.7, k=0.4, gap=1.3):
    """Lower tile roof along a wall: eave below, short slope up to the wall set back above it."""
    e = [fr.p(s0, 0, over)[:2], fr.p(s1, 0, over)[:2]]
    i = [fr.p(s0, 0, 0)[:2], fr.p(s1, 0, 0)[:2]]
    eave(e, i, z, gap)
    zt = z + k * (over + back)
    face(
        "tile",
        [fr.p(s0, z, over), fr.p(s1, z, over), fr.p(s1, zt, -back), fr.p(s0, zt, -back)],
        (0, 0, 1),
    )
    for s, g in ((s0, -1), (s1, 1)):
        al = fr.along()
        face(
            "red",
            [
                fr.p(s, z - 0.3, 0),
                fr.p(s, z - 0.3, over),
                fr.p(s, z, over),
                fr.p(s, zt, -back),
                fr.p(s, z, -back),
            ],
            (al[0] * g, al[1] * g, 0),
        )


def pipe(fr, s, z0, z1, o=0.0):
    box(fr, "red", s - 0.07, s + 0.07, z0, z1, o, o + 0.15, "tb")


def lantern(fr, s, z):
    """Wall lantern on a bracket."""
    box(fr, "black", s - 0.05, s + 0.05, z - 0.5, z + 0.1, 0, 0.05)
    box(fr, "black", s - 0.02, s + 0.02, z - 0.32, z - 0.26, 0, 0.42)
    u, v, _ = fr.p(s, 0, 0.42)
    lathe(
        u,
        v,
        [(0.0, z - 0.3), (0.12, z - 0.2), (0.2, z + 0.28), (0.24, z + 0.3), (0.0, z + 0.55)],
        "black",
        6,
    )


def gable_line(w, z0, z1):
    """Curved Mission gable outline from its right shoulder over the top to the left one; w
    is the half width."""
    h = z1 - z0
    half = [(w, z0), (w * 0.86, z0)]
    for i in range(1, 7):  # hollow curve up
        t = math.pi / 2 * i / 6
        half.append((w * (0.86 - 0.26 * math.sin(t)), z0 + h * 0.4 * (1 - math.cos(t))))
    half.append((w * 0.56, z0 + h * 0.4))
    half.append((w * 0.56, z0 + h * 0.47))
    for i in range(1, 7):  # round curve to the cap
        t = math.pi / 2 * i / 6
        half.append((w * (0.56 - 0.34 * (1 - math.cos(t))), z0 + h * (0.47 + 0.3 * math.sin(t))))
    half += [(w * 0.2, z0 + h * 0.77), (w * 0.2, z1)]
    return half + [(-x, z) for x, z in reversed(half)]


def gable(fr, c, line, thick=0.45):
    """Coping and back of a gable whose front is part of the wall sheet."""
    pts = [(c + x, z) for x, z in line]
    for (s0, z0), (s1, z1) in zip(pts, pts[1:], strict=False):
        al = fr.along()
        nn = (al[0] * (z1 - z0), al[1] * (z1 - z0), s0 - s1)
        lo = 0.13
        face(
            "stone",
            [
                fr.p(s0, z0 + 0.05, 0.09),
                fr.p(s1, z1 + 0.05, 0.09),
                fr.p(s1, z1 + 0.05, -thick - 0.06),
                fr.p(s0, z0 + 0.05, -thick - 0.06),
            ],
            nn,
        )
        for o, g in ((0.09, 1), (-thick - 0.06, -1)):
            face(
                "stone",
                [
                    fr.p(s0, z0 + 0.05, o),
                    fr.p(s1, z1 + 0.05, o),
                    fr.p(s1, z1 - lo, o),
                    fr.p(s0, z0 - lo, o),
                ],
                (fr.n[0] * g, fr.n[1] * g, 0),
            )
    z = pts[0][1]
    back = [*pts, (pts[-1][0], z - 2.2), (pts[0][0], z - 2.2)]
    sheet("wall", lambda s, q: fr.p(s, q, -thick), back, n=(-fr.n[0], -fr.n[1], 0))
    for s, g in ((pts[0][0], 1), (pts[-1][0], -1)):
        al = fr.along()
        face(
            "wall",
            [fr.p(s, z - 2.2, 0), fr.p(s, z, 0), fr.p(s, z, -thick), fr.p(s, z - 2.2, -thick)],
            (al[0] * g, al[1] * g, 0),
        )


def letters(fr, c, z, text, h, o):
    """Raised capitals on a wall or a cornice."""
    cu = bpy.data.curves.new("UH_letters_tmp", "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = text, h * 1.4, "CENTER", "CENTER"
    cu.resolution_u, cu.space_character = 2, 1.12
    ob = bpy.data.objects.new("UH_letters_tmp", cu)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    for p in me.polygons:
        face(
            "gold",
            [fr.p(c + me.vertices[i].co.x, z + me.vertices[i].co.y, o) for i in p.vertices],
            fr.out(c),
        )
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)


def doors(fr, c, w, z0, z1, sign, o):
    """Red double doors with narrow lights, and the sign panel over them."""
    strip(fr, "red", c - w / 2, c + w / 2, z0, sign, o)
    k = 4
    for i in range(k):
        a, b = c - w / 2 + w * i / k, c - w / 2 + w * (i + 1) / k
        for g in (0.3, 0.7):
            s = a + (b - a) * g
            strip(fr, "glass", s - 0.1, s + 0.1, z0 + 0.95, z1 - 0.3, o + 0.012)
        box(fr, "red", a + 0.02, b - 0.02, z0 + 0.2, z0 + 0.75, o, o + 0.03, "lr")
        if i:
            strip(fr, "black", a - 0.015, a + 0.015, z0, z1, o + 0.013)
    box(fr, "red", c - w / 2, c + w / 2, z1, z1 + 0.12, o, o + 0.08, "lr")
    box(fr, "red", c - w / 2, c + w / 2, sign - 0.1, sign, o, o + 0.08, "lr")


# ------------------------------------------------------------------ levels (metres, the
# model's datum)
G = 140.1  # paving at the entrances and the courtyard
BASE = 133.0  # walls run into the ground
LOW, UP = 154.2, 157.9  # edge of the lower and of the upper tile roof
K = 0.4  # roof pitch
TOP = 173.2  # edge of the tall block's roof


def portal_block():
    """Corner entrance block: two gabled fronts, cut corners."""
    u0, u1, v0, v1 = -13.7, -0.4, 0.4, 13.2
    ch = 1.9
    for fr, a, b in ((south(v0), u0 + ch, u1 - ch), (east(u1), v0 + ch, v1 - ch)):
        c = (a + b) / 2
        g = gable_line(2.85, 159.6, 161.35)
        holes = []
        pw = 3.15  # half width of the stone portal bay
        bay = rect(c - pw, c + pw, 137.5, 149.0)
        holes.append(bay)
        arched(fr, holes, c, 1.5, 154.35, 156.45, 0.25, 1, 0, 0.55, 0.22, n=14)
        box(fr, "stone", c - 1.05, c + 1.05, 154.2, 154.35, 0, 0.12)
        for q in (-2.0, 2.0):
            shaped(fr, holes, lambda r, q=q: foil(c + q, 156.2, r), 0.56, 0.2)  # noqa: B023
        t = rect(c - 2.05, c + 2.05, 150.5, 152.3)
        holes.append(t)
        reveal(fr, t, 0, -0.25)
        strip(fr, "glass", *(c - 2.05, c + 2.05, 150.5, 152.3), -0.25)
        ring("red", fr, rect(c - 1.97, c + 1.97, 150.58, 152.22), t, -0.18)
        for i in range(1, 9):
            s, h = c - 2.05 + 4.1 * i / 9, 0.1 if i % 3 == 0 else 0.025
            strip(fr, "red", s - h, s + h, 150.58, 152.22, -0.18)
        for z in (151.1, 151.7):
            strip(fr, "red", c - 1.97, c + 1.97, z - 0.025, z + 0.025, -0.185)
        # stone surround of the wide window, with its own little cornice
        for q in (-2.25, 2.25):
            box(fr, "stone", c + q - 0.17, c + q + 0.17, 150.3, 152.4, 0, 0.14)
            box(fr, "stone", c + q - 0.24, c + q + 0.24, 152.4, 152.62, 0, 0.24)
        box(fr, "stone", c - 2.45, c + 2.45, 152.62, 152.95, 0, 0.18)
        box(fr, "stone", c - 2.62, c + 2.62, 152.95, 153.12, 0, 0.36)
        line = [(c + x, z) for x, z in g]
        out = [
            (a, BASE),
            (b, BASE),
            (b, UP - 0.3),
            (line[0][0], UP - 0.3),
            *line,
            (line[-1][0], UP - 0.3),
            (a, UP - 0.3),
        ]
        wall(fr, out, holes)
        gable(fr, c, g)
        top = fr.p(c, 0, -0.2)
        box(fr, "stone", c - 0.42, c + 0.42, 161.35, 161.5, -0.6, 0.12)
        ball(top[0], top[1], 161.5, 0.27)
        for q in (-2.65, 2.65):
            p = fr.p(c + q, 0, -0.2)
            ball(p[0], p[1], 159.63, 0.22)
        # the portal bay: stone, set back, with the two-storey arch
        sb = -0.3
        back = Flat(*fr.p(0, 0, sb)[:2], *fr.d)
        reveal(fr, bay, 0, sb, "stone")
        ph = []
        arched(
            back, ph, c, 4.3, 137.5, 145.75, 0.4, 2, 1, 0.68, 0.32, base=143.9, n=20, mat="stone"
        )
        wall(back, bay, ph, "stone")
        box(back, "stone", c - 0.28, c + 0.28, 147.75, 148.45, 0, 0.16)
        doors(back, c, 4.02, G - 0.15, 142.95, 143.9, -0.4 + 0.09)
        letters(back, c, 143.4, "UNIVERSITY HALL", 0.26, -0.4 + 0.105)
        # pedestals, columns, balcony
        for q in (-2.78, 2.78):
            box(fr, "stone", c + q - 0.68, c + q + 0.68, 137.5, 142.0, sb, 1.0)
            box(fr, "stone", c + q - 0.76, c + q + 0.76, 142.0, 142.2, sb, 1.08)
            p = fr.p(c + q, 0, 0.34)
            column(p[0], p[1], 142.2, 148.75)
        box(fr, "stone", c - 3.45, c + 3.45, 148.75, 149.1, 0, 0.95)
        box(fr, "stone", c - 3.52, c + 3.52, 149.1, 149.85, 0, 1.0)
        box(fr, "stone", c - 3.72, c + 3.72, 149.85, 150.1, 0, 1.22)
        for q in (-3.05, 3.05):
            box(fr, "stone", c + q - 0.42, c + q + 0.42, 150.1, 150.75, 0.2, 1.04)
            p = fr.p(c + q, 0, 0.62)
            ball(p[0], p[1], 150.75, 0.24)
        for q in (-3.9, 3.9):
            lantern(fr, c + q, 143.3)
        for s0, s1 in ((a - 0.041, c - 3.46), (c + 3.46, b + 0.041)):
            box(fr, "stone", s0, s1, 137.5, 141.1, 0, 0.1, "lr")
            course(fr, "wall", s0, s1, 145.3, 145.5, 0.06, "lr")
    # cut corners and the two sides toward the wings
    r2 = math.sqrt(0.5)
    for (u, v), (du, dv) in (
        ((u1 - ch, v0), (r2, r2)),
        ((u0, v0 + ch), (r2, -r2)),
        ((u1, v1 - ch), (-r2, r2)),
    ):
        fr = Flat(u, v, du, dv)
        L = ch / r2
        wall(fr, rect(0, L, BASE, UP - 0.3))
        box(fr, "stone", -0.041, L + 0.041, 137.5, 141.1, 0, 0.1, "lr")
        c = fr.p(L / 2, 0, r2 * ch)  # the soffit runs in over the cut corner
        face(
            "red",
            [(*fr.p(0, 0)[:2], UP - 0.42), (*fr.p(L, 0)[:2], UP - 0.42), (c[0], c[1], UP - 0.42)],
            (0, 0, -1),
        )
        pipe(fr, L / 2 if du > 0 else L * 0.75, G, UP - 0.3, 0.02)
    wall(west(u0), rect(-v1, -v0 - ch, BASE, UP - 0.3))
    wall(north(v1), rect(-u1 + ch, -u0, BASE, UP - 0.3))
    # roof: four slopes, notched behind the gables, with an eave at each corner
    e = (-14.75, -0.85, 0.85, 14.4)
    cu, cv = (e[0] + e[2]) / 2, (e[1] + e[3]) / 2
    hu, hv = (u0 + u1) / 2, (v0 + v1) / 2

    def rz(x, y):
        return UP + K * min(x - e[0], e[2] - x, y - e[1], e[3] - y)

    h = min(e[2] - e[0], e[3] - e[1]) / 2
    ra, rb = (cu - (e[2] - e[0]) / 2 + h, cv), (cu + (e[2] - e[0]) / 2 - h, cv)
    n0, n1, m0, m1 = hu - 2.85, hu + 2.85, hv - 2.85, hv + 2.85
    slope([(e[0], e[1]), (n0, e[1]), (n0, 0.8), (n1, 0.8), (n1, e[1]), (e[2], e[1]), rb, ra], rz)
    slope([(e[2], e[1]), (e[2], m0), (-0.8, m0), (-0.8, m1), (e[2], m1), (e[2], e[3]), rb], rz)
    slope([(e[2], e[3]), (e[0], e[3]), ra, rb], rz)
    slope([(e[0], e[3]), (e[0], e[1]), ra], rz)
    z = UP
    for edge, inner in (
        ([(e[0], 12), (e[0], e[1]), (n0, e[1])], [(u0, 12), (u0, v0), (n0, v0)]),
        ([(n1, e[1]), (e[2], e[1]), (e[2], m0)], [(n1, v0), (u1, v0), (u1, m0)]),
        ([(e[2], m1), (e[2], e[3]), (-4, e[3])], [(u1, m1), (u1, v1), (-4, v1)]),
    ):
        eave(edge, inner, z, 1.5, deep=0.42)
        for p, q in ((edge[0], inner[0]), (edge[-1], inner[-1])):  # closed ends beside the gable
            face("red", [(*p, z - 0.42 * (1 - THIN)), (*q, z - 0.42), (*q, rz(*q)), (*p, z + 0.04)])


def south_front():
    """Two-tier front over the curved arcade."""
    fr, upr = south(5.8), south(7.4)
    b0, b1 = -38.2, -28.1
    rows = ((146.55, 148.45), (150.45, 152.35))
    for s0, s1, pairs, singles, pipes in (
        (-51.3, b0, (-45.0, -40.4), (-48.9,), (-42.7,)),
        (b1, -13.7, (-20.4,), (-25.6, -15.7), (-23.1,)),
    ):
        h = []
        for z0, z1 in rows:
            for c in pairs:
                pair(fr, h, c, z0, z1)
            for c in singles:
                window(fr, h, c, 0.95, z0, z1)
        wall(fr, rect(s0, s1, 145.0, LOW), h)
        h = []
        for i in range(5):
            window(upr, h, s0 + (s1 - s0) * (i + 0.5) / 5, 0.95, 155.55, 157.15, rows=3)
        wall(upr, rect(s0, s1, LOW, UP), h)
        for p in pipes:
            pipe(fr, p, 145.8, LOW - 0.3)
    skirt(fr, -51.3, b0, LOW)
    skirt(fr, b1, -13.7, LOW)
    # the bay that stands forward in the middle
    lo, hi = south(4.7), south(5.9)
    h = []
    for z0, z1 in rows:
        for c in (-35.3, -31.0):
            window(lo, h, c, 0.95, z0, z1)
    wall(lo, rect(b0, b1, 145.0, LOW), h)
    h = []
    for c in (-35.3, -31.0):
        window(hi, h, c, 0.95, 155.75, 157.35, rows=3)
    wall(hi, rect(b0, b1, LOW, UP + 0.2), h)
    for u, f in ((b0, west), (b1, east)):
        g = -1 if f is west else 1
        a, b = sorted((g * 4.7, g * 5.8))
        wall(f(u), rect(a, b, 145.0, LOW))
        a, b = sorted((g * 5.9, g * 7.4))
        wall(f(u), rect(a, b, LOW, UP + 0.2))
    for v, back, z in ((3.45, 5.9, LOW + 0.25), (4.65, 7.6, UP + 0.2)):
        q = [(b0 - 1.2, back), (b0 - 1.2, v), (b1 + 1.2, v), (b1 + 1.2, back)]
        w = [(b0, back), (b0, v + 1.25), (b1, v + 1.25), (b1, back)]
        eave(q, w, z, 1.4, deep=0.5)
        face("tile", [(*p, z + (0.5 if p[1] == back else 0.04)) for p in q], (0, 0, 1))


def arcade():
    """The curved ground-floor wing: five large red arches, moulding on top, terrace behind."""
    fr = Arc(-32.1, 22.6, 26.4)
    R = fr.r
    a, b = -math.radians(46.5) * R, math.radians(44.2) * R
    holes, cs = [], [math.radians(t) * R for t in (-30.2, -17.9, -5.6, 6.7, 19.0)]
    for c in cs:
        arched(fr, holes, c, 4.3, 136.5, 142.2, 0.4, 2, 1, 0.72, 0.28)
    window(fr, holes, math.radians(31) * R, 1.2, 141.0, 142.9, 2, 3)
    top = 146.15
    wall(fr, rect(a, b, BASE, top), holes)
    course(fr, "stone", a, b, 145.45, 145.6, 0.1)
    course(fr, "stone", a, b, 145.6, top, 0.22)
    ed = [a, *(c + g for c in cs for g in (-2.43, 2.43)), b]
    for s0, s1 in zip(ed[::2], ed[1::2], strict=False):
        if s1 - s0 > 0.3:
            course(fr, "stone", s0, s1, 137.0, 140.95, 0.1)
    for c, d in zip(cs, cs[1:], strict=False):
        lantern(fr, (c + d) / 2, 143.0)
    k = 32
    arcp = [fr.p(a + (b - a) * i / k, 0, 0.0)[:2] for i in range(k + 1)]
    inn = [fr.p(a + (b - a) * i / k, 0, -0.35)[:2] for i in range(k + 1)]
    for i in range(k):
        face(
            "stone",
            [(*arcp[i], top), (*arcp[i + 1], top), (*inn[i + 1], top), (*inn[i], top)],
            (0, 0, 1),
        )
        m = fr.out(a + (b - a) * (i + 0.5) / k)
        face(
            "wall",
            [(*inn[i], top), (*inn[i + 1], top), (*inn[i + 1], 145.6), (*inn[i], 145.6)],
            (-m[0], -m[1], 0),
        )
    sheet("roof", lambda x, y: (x, y, 145.8), [*inn, (-13.8, 5.9), (-51.2, 5.9)], n=(0, 0, 1))


def east_front():
    """Street wing: three small round windows, three arches under paired windows, two tile
    tiers."""
    fr, upr = east(-2.1), east(-3.8)
    a, b = 13.2, 53.4
    h = []
    for z in (142.0, 147.5, 151.6):
        shaped(fr, h, lambda r, z=z: disc(17.6, z, r), 0.62, 0.2)
    arches = (28.0, 33.9, 39.8)
    for c in arches:
        arched(fr, h, c, 3.5, 136.5, 142.3, 0.35, 2, 1, 0.72, 0.25)
    for z0, z1 in ((146.2, 148.2), (150.35, 152.35)):
        window(fr, h, 23.2, 0.95, z0, z1)
        for c in arches:
            pair(fr, h, c, z0, z1)
        for c in (44.8, 47.8, 50.8):
            window(fr, h, c, 0.95, z0, z1)
    wall(fr, rect(a, b, BASE, LOW), h)
    ed = [a, *(c + g for c in arches for g in (-2.0, 2.0)), b]
    for s0, s1 in zip(ed[::2], ed[1::2], strict=False):
        course(fr, "stone", s0, s1, 137.0, 140.95, 0.1)
    course(fr, "wall", a, b, 145.1, 145.4, 0.09)
    for s in (25.0, 42.6, 53.0, 14.4):
        pipe(fr, s, G - 0.3, LOW - 0.3)
    for s in (25.7, 30.95, 36.85, 42.0):
        lantern(fr, s, 143.0)
    h = []
    for i in range(13):
        window(upr, h, 15.9 + 2.85 * i, 0.95, 155.55, 157.15, rows=3)
    wall(upr, rect(a, b, LOW, UP), h)
    for s in (14.5, 25.0, 42.6):
        pipe(upr, s, LOW + 0.9, UP - 0.3)
    skirt(fr, a, b, LOW)


def ring_roof():
    """Upper tile roof over the three wings round the courtyard."""
    z = UP
    n = 46.4
    slope(
        [
            (-64.2, 6.1),
            (-2.55, 6.1),
            (-9.37, 12.92),
            (-10.64, 11.65),
            (-52.75, 11.65),
            (-55.7, 14.6),
        ],
        lambda x, y: z + K * (y - 6.1),
    )
    slope(
        [(-47.2, 17.2), (-52.75, 11.65), (-10.64, 11.65), (-16.2, 17.2)],
        lambda x, y: z + K * (17.2 - y),
    )
    slope([(-64.2, 6.1), (-55.7, 14.6), (-55.7, n), (-64.2, n)], lambda x, y: z + K * (x + 64.2))
    slope(
        [(-47.2, 17.2), (-47.2, 42.3), (-55.7, 42.3), (-55.7, 14.6), (-52.75, 11.65)],
        lambda x, y: z + K * (-47.2 - x),
    )
    slope(
        [(-2.55, 6.1), (-2.55, 54.5), (-9.37, 54.5), (-9.37, 12.92)],
        lambda x, y: z + K * (-2.55 - x),
    )
    slope(
        [(-16.2, 17.2), (-10.64, 11.65), (-9.37, 12.92), (-9.37, 55), (-16.2, 55)],
        lambda x, y: z + K * (x + 16.2),
    )
    eave([(-64.2, n), (-64.2, 6.1), (-39.4, 6.1)], [(-63.0, n), (-63.0, 7.4), (-39.4, 7.4)], z)
    eave([(-26.9, 6.1), (-14.75, 6.1)], [(-26.9, 7.4), (-14.75, 7.4)], z)
    eave([(-2.55, 14.4), (-2.55, 52.2)], [(-3.8, 14.4), (-3.8, 52.2)], z)
    eave(
        [(-47.2, 41), (-47.2, 17.2), (-16.2, 17.2), (-16.2, 42)],
        [(-48.4, 41), (-48.4, 16), (-15.0, 16), (-15.0, 42)],
        z,
        2.2,
    )


def courtyard():
    """Courtyard sides (no photo of them at eye level: plain rows, UNVERIFIED)."""
    rows = ((146.4, 148.2), (150.4, 152.2))
    for lo, hi, a, b in (
        (east(-46.6), east(-48.4), 16.0, 42.2),
        (west(-17.2), west(-15.0), -42.2, -16.0),
    ):
        h, n = [], 5
        for i in range(n):
            c = a + (b - a) * (i + 0.5) / n
            arched(lo, h, c, 2.6, 138.0, 142.2, 0.3, 1, 1, 0.8, 0.2, n=12)
            for z0, z1 in rows:
                pair(lo, h, c, z0, z1)
        wall(lo, rect(a, b, BASE, LOW), h)
        h = []
        for i in range(8):
            window(hi, h, a + (b - a) * (i + 0.5) / 8, 0.95, 155.6, 157.15, rows=3)
        wall(hi, rect(a, b, LOW, UP), h)
        skirt(lo, a, b, LOW, gap=2.2)
    fr = north(22.6)
    h = []
    for i in range(6):
        for z0, z1 in rows:
            window(fr, h, 19.6 + 4.95 * i, 0.95, z0, z1)
    wall(fr, rect(17.2, 46.6, 144.5, 155.0), h)
    face("roof", [(*p, 154.7) for p in rc(-48.4, 15.9, -15.0, 22.6)], (0, 0, 1))
    box(fr, "stone", 17.2, 46.6, 154.75, 155.0, -0.3, 0.08, "lr")
    up = north(16.0)
    h = []
    for i in range(8):
        window(up, h, 17 + 4.1 * i, 0.95, 155.6, 157.15, rows=3)
    wall(up, rect(15.0, 48.4, 154.6, UP), h)
    gal = north(25.2)
    h = []
    for i in range(6):
        arched(gal, h, 19.6 + 4.95 * i, 2.9, 138.0, 142.2, 0.3, 1, 1, 0.8, 0.2, n=12)
    wall(gal, rect(17.2, 46.6, BASE, 146.0), h)
    box(gal, "stone", 17.2, 46.6, 145.75, 146.0, -0.3, 0.12, "lr")
    face("roof", [(*p, 145.8) for p in rc(-46.6, 22.5, -17.2, 25.2)], (0, 0, 1))


def south_west():
    """Low hipped pavilion at the west end of the front, and the west wing over the lot."""
    u0, u1, v0 = -61.8, -51.3, -2.2
    fr = south(v0)
    h, m = [], (u0 + u1) / 2
    shaped(fr, h, lambda r: disc(m, 151.4, r), 0.5, 0.16)
    for c in (m - 2.9, m + 2.9):
        window(fr, h, c, 0.95, 150.45, 152.35)
    for z0, z1 in ((146.55, 148.45), (141.6, 143.6)):
        for c in (m - 2.9, m, m + 2.9):
            window(fr, h, c, 0.95, z0, z1)
    wall(fr, rect(u0, u1, BASE, LOW), h)
    for f, a, b, u in ((east, v0, 5.8, u1), (west, -5.8, -v0, u0)):
        q, h = f(u), []
        for z0, z1 in ((146.55, 148.45), (150.45, 152.35)):
            window(q, h, (a + b) / 2, 0.95, z0, z1)
        wall(q, rect(a, b, BASE, LOW), h)
        course(q, "wall", a, b, 145.1, 145.4, 0.09)
    course(fr, "wall", u0, u1, 145.1, 145.4, 0.09)
    course(fr, "stone", u0, u1, 135.0, 140.6, 0.1)
    wall(south(5.8), rect(-63.0, u0, BASE, LOW + 1))
    wall(south(7.4), rect(-63.0, u1, LOW, UP))
    e = [(-50.1, 6.5), (-50.1, -3.4), (-62.95, -3.4), (-62.95, 6.5)]
    eave(e, [(u1, 6.5), (u1, v0), (u0, v0), (u0, 6.5)], LOW)
    rv, mu = -3.4 + 6.425, -56.525
    zf = LOW + K * 6.425
    face("tile", [(-62.95, -3.4, LOW), (-50.1, -3.4, LOW), (mu, rv, zf)], (0, 0, 1))
    face("tile", [(-50.1, -3.4, LOW), (-50.1, 7.4, LOW), (mu, 7.4, zf), (mu, rv, zf)], (0, 0, 1))
    face("tile", [(-62.95, -3.4, LOW), (mu, rv, zf), (mu, 7.4, zf), (-62.95, 7.4, LOW)], (0, 0, 1))
    fr = west(-63.0)
    h = []
    for i in range(6):
        c = -9.2 - 6.2 * i
        for z0, z1 in ((155.0, 156.7), (150.6, 152.4), (146.5, 148.3)):
            pair(fr, h, c, z0, z1)
        if i < 2:
            pair(fr, h, c, 142.0, 143.8)
            pair(fr, h, c, 137.4, 139.2)
    wall(fr, rect(-46.2, -5.8, BASE - 1, UP), h)
    course(fr, "wall", -46.2, -5.8, 149.4, 149.6, 0.08)
    for s in (-12.3, -30.9):
        pipe(fr, s, 134.0, UP - 0.3)


def north_west():
    """The low block over the west lot and the north-west wing (window layout UNVERIFIED)."""
    fr, so = west(-75.9), south(23.4)
    h = []
    for c in (-28.0, -34.5, -41.0):
        pair(fr, h, c, 142.2, 144.0)
        pair(fr, h, c, 137.8, 139.6)
    wall(fr, rect(-46.0, -23.4, BASE - 1, 146.2), h)
    h = []
    for c in (-72.5, -66.3):
        pair(so, h, c, 142.2, 144.0)
    wall(so, rect(-75.9, -63.0, BASE - 1, 146.2), h)
    for f, a, b in ((fr, -46.0, -23.4), (so, -75.9, -63.0)):
        box(f, "stone", a, b, 145.9, 146.2, -0.3, 0.12)
    face("roof", [(*p, 145.8) for p in rc(-75.9, 23.4, -63.0, 46.0)], (0, 0, 1))
    z = 158.5
    u0, v0, _u1, v1 = -75.4, 46.0, -59.0, 76.5
    h = []
    fr = west(u0)
    for i in range(5):
        for z0 in (154.6, 150.5, 146.4, 142.2):
            pair(fr, h, -49.2 - 6.1 * i, z0, z0 + 1.8)
    wall(fr, rect(-v1, -v0, BASE - 4, z), h)
    h = []
    nn = north(v1)
    for c in (71.5, 65.5):
        for z0 in (154.6, 150.5, 146.4, 142.2):
            pair(nn, h, c, z0, z0 + 1.8)
    wall(nn, rect(57.0, -u0, BASE - 4, z), h)
    so = south(v0)
    h = []
    for c in (-71.6, -66.4):
        for z0 in (154.6, 150.5):
            pair(so, h, c, z0, z0 + 1.8)
    wall(so, rect(u0, -62.0, 145.0, z), h)
    for f, a, b in ((fr, -v1, -v0), (nn, 57.0, -u0)):
        course(f, "wall", a, b, 145.1, 145.4, 0.09)
    e0, f0, f1 = -76.6, 44.8, 77.7
    r, zr = -69.2, z + K * 7.4
    eave([(-62, f0), (e0, f0), (e0, f1), (-60, f1)], [(-62, v0), (u0, v0), (u0, v1), (-60, v1)], z)
    face("tile", [(e0, f0, z), (e0, f1, z), (r, f1 - 7.4, zr), (r, f0 + 7.4, zr)], (0, 0, 1))
    face("tile", [(e0, f0, z), (r, f0 + 7.4, zr), (-61.5, f0 + 7.4, zr), (-61.5, f0, z)], (0, 0, 1))
    face("tile", [(e0, f1, z), (r, f1 - 7.4, zr), (-59.5, f1 - 7.4, zr), (-59.5, f1, z)], (0, 0, 1))
    # plant well behind the ridge
    a, b = f0 + 7.4, f1 - 7.4
    face("roof", [(*p, 159.2) for p in rc(r, a, -57, b)], (0, 0, 1))
    face("wall", [(r, a, 159.2), (r, b, 159.2), (r, b, zr), (r, a, zr)], (1, 0, 0))
    face("wall", [(r, a, 159.2), (-61.5, a, 159.2), (-61.5, a, zr), (r, a, zr)], (0, 1, 0))
    face("wall", [(r, b, 159.2), (-59.5, b, 159.2), (-59.5, b, zr), (r, b, zr)], (0, -1, 0))
    for v in (55.4, 59.6, 63.8):
        block(-66.0, v, -61.6, v + 2.8, 159.2, 160.5, "roof")


def block(u0, v0, u1, v1, z0, z1, mat):
    q = rc(u0, v0, u1, v1)
    face(mat, [(*p, z1) for p in q], (0, 0, 1))
    for i, n in enumerate(((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))):
        a, b = q[i], q[(i + 1) % 4]
        face(mat, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], n)


def tall_block():
    """The seven-storey block: stepped corners, wide windows under the eave."""
    z = TOP
    b0, b1 = 169.75, 172.45
    s1 = [(166.6, 168.3), (162.4, 164.1)]
    A, B = south(42.2), south(54.8)
    ea, eb = east(-17.4), east(-9.4)
    h = []
    for a, b in ((-22.5, -18.3), (-27.4, -23.2), (-32.3, -28.1)):
        band(A, h, a, b, b0, b1, 1)
    for c in (-20.4, -25.3, -30.2, -36.0, -42.0, -48.0):
        for z0, z1 in s1:
            pair(A, h, c, z0, z1)
    for i in range(5):  # toward the courtyard
        c = -43.6 + 5.85 * i
        for z0 in (158.2, 154.0, 149.8, 145.9):
            pair(A, h, c, z0, z0 + 1.7)
        arched(A, h, c, 3.4, 138.0, 142.2, 0.3, 2, 1, 0.8, 0.22, n=12)
    wall(A, rect(-57.6, -17.4, BASE, z), h)
    h = []
    band(ea, h, 43.4, 53.6, b0, b1, 3)
    for z0, z1 in s1:
        for c in (44.8, 48.5, 52.2):
            window(ea, h, c, 0.95, z0, z1)
    wall(ea, rect(42.2, 54.8, 157.0, z), h)
    h = []
    band(B, h, -16.6, -10.5, b0, b1, 2)
    for z0, z1 in s1:
        pair(B, h, -13.4, z0, z1)
    wall(B, rect(-17.4, -9.4, 157.0, z), h)
    h = []
    band(eb, h, 55.9, 65.0, b0, b1, 3)
    for z0, z1 in s1:
        for c in (57.0, 60.4, 63.8):
            window(eb, h, c, 0.95, z0, z1)
    wall(eb, rect(54.8, 66.6, 157.0, z), h)
    fr = north(79.8)
    h = []
    for i in range(6):
        c = 14.6 + 7.35 * i
        if i < 4:
            band(fr, h, c - 2.3, c + 2.3, b0, b1, 1)
        for z0 in (166.5, 162.3, 158.1, 153.9, 149.7, 145.5):
            pair(fr, h, c - 1.75, z0, z0 + 1.75, gap=1.5)
            pair(fr, h, c + 1.75, z0, z0 + 1.75, gap=1.5)
        window(fr, h, c, 1.6, 141.2, 143.2, 3, 3)
    wall(fr, rect(10.4, 57.6, BASE, z), h)
    wall(west(-57.6), rect(-79.8, -42.2, BASE, 178.0))
    for f, a, b in (
        (A, -55.0, -17.4),
        (ea, 42.2, 54.8),
        (B, -17.4, -9.4),
        (eb, 54.8, 66.5),
        (fr, 10.5, 55.0),
    ):
        course(f, "stone", a, b, 169.2, 169.5, 0.14)
        course(f, "stone", a, b, 165.2, 165.4, 0.09)
    course(fr, "stone", 10.5, 57.6, 144.5, 144.8, 0.12)
    # roof: slopes to a level plant deck
    k, d = 0.45, 10.6
    zt = z + k * d
    E = [(-57.6, 41.0), (-16.2, 41.0), (-16.2, 53.6), (-8.2, 53.6), (-8.2, 70.35)]
    T = [
        (-57.6, 51.6),
        (-26.8, 51.6),
        (-26.8, 64.2),
        (-18.8, 64.2),
        (-18.8, 70.35),
        (-10.6, 70.35),
        (-57.6, 70.35),
    ]
    for i in range(4):
        face("tile", [(*E[i], z), (*E[i + 1], z), (*T[i + 1], zt), (*T[i], zt)], (0, 0, 1))
    face("tile", [(-10.6, 80.95, z), (-57.6, 80.95, z), (*T[6], zt), (*T[5], zt)], (0, 0, 1))
    face("tile", [(*T[4], zt), (*T[5], zt), (-10.6, 70.35, z + k * 2.4)], (0, -1, 0))
    sheet("roof", lambda x, y: (x, y, zt), [T[0], T[1], T[2], T[3], T[4], T[6]], n=(0, 0, 1))
    eave(
        E[:5],
        [(-57.6, 42.2), (-17.4, 42.2), (-17.4, 54.8), (-9.4, 54.8), (-9.4, 70.35)],
        z,
        1.5,
        skip=(),
    )
    eave([(-10.9, 80.95), (-57.6, 80.95)], [(-10.9, 79.8), (-57.6, 79.8)], z, 1.5)
    block(-56.5, 56.0, -42.5, 65.0, zt, zt + 0.9, "roof")
    for u in (-37, -32, -26):
        block(u, 58.5, u + 2.2, 60.7, zt, zt + 1.1, "roof")
    # the two stair towers at the west end
    for a, b, c, dd in ((-62.0, 42.2, -55.5, 54.3), (-60.8, 67.4, -55.6, 78.6)):
        zz = 179.1
        for f, p, q in (
            (south(b), a, c),
            (north(dd), -c, -a),
            (west(a), -dd, -b),
            (east(c), b, dd),
        ):
            h = []
            m = (p + q) / 2
            for t in (-1.5, 1.5):
                loop = arch(m + t, 1.5, 175.4, 177.0, 10)
                h.append(loop)
                reveal(f, loop, 0, -0.15)
                sheet("wall", lambda s, y, f=f: f.p(s, y, -0.15), loop, n=f.out())
            if f.n[0] < 0.5:
                for z0 in (171.2, 167.0, 162.8):
                    window(f, h, m + 1.5, 0.95, z0, z0 + 1.7)
            wall(f, rect(p, q, BASE, zz), h)
            course(f, "stone", p, q, 173.9, 174.15, 0.1)
        e = rc(a - 1.2, b - 1.2, c + 1.2, dd + 1.2)
        eave(e, rc(a, b, c, dd), zz, 1.4, closed=True)
        hip(a - 1.2, b - 1.2, c + 1.2, dd + 1.2, zz, K)


def east_pavilion():
    """Second entrance beside the tower: tall square-headed portal, quatrefoils, small gable
    with a spire."""
    u1, v0, v1, ch = 2.9, 53.4, 66.4, 1.6
    fr = east(u1)
    c = 60.5
    a, b = v0 + ch, v1
    g = gable_line(3.35, 159.9, 161.75)
    line = [(c + x, z) for x, z in g]
    h = []
    bay = rect(c - 3.2, c + 3.2, 137.5, 150.6)
    h.append(bay)
    shaped(fr, h, lambda r: foil(c, 154.2, r), 1.0, 0.34, 2)
    for q in (-3.1, 3.1):
        shaped(fr, h, lambda r, q=q: foil(c + q, 154.5, r), 0.5, 0.18)
    n = arch(c, 0.75, 156.6, 158.0, 10)
    h.append(n)
    reveal(fr, n, 0, -0.3)
    sheet("wall", lambda s, z: fr.p(s, z, -0.3), n, n=fr.out())
    ring("stone", fr, n, arch(c, 1.1, 156.45, 158.0, 10), 0.07, 0)
    zc = UP - 0.3
    wall(
        fr, [(a, BASE), (b, BASE), (b, zc), (line[0][0], zc), *line, (line[-1][0], zc), (a, zc)], h
    )
    gable(fr, c, g)
    p = fr.p(c, 0, -0.2)
    box(fr, "stone", c - 0.5, c + 0.5, 161.75, 161.9, -0.6, 0.12)
    lathe(
        p[0],
        p[1],
        [(0.34, 161.9), (0.34, 162.1), (0.2, 162.2), (0.24, 162.4), (0.06, 163.1), (0, 163.2)],
        n=8,
    )
    for q in (-3.1, 3.1):
        p = fr.p(c + q, 0, -0.2)
        ball(p[0], p[1], 159.95, 0.26)
    sb = -0.35
    back = Flat(*fr.p(0, 0, sb)[:2], *fr.d)
    reveal(fr, bay, 0, sb, "stone")
    w, zt = 4.3, 149.6
    d = rect(c - w / 2, c + w / 2, 137.5, zt)
    wall(back, bay, [d], "stone")
    reveal(back, d, 0, -0.4, "stone")
    strip(back, "glass", c - w / 2, c + w / 2, 143.9, zt, -0.4)
    ring(
        "red",
        back,
        rect(c - w / 2 + 0.14, c + w / 2 - 0.14, 143.9, zt - 0.14),
        rect(c - w / 2, c + w / 2, 143.9, zt),
        -0.32,
    )
    for i in range(1, 9):
        s, t = c - w / 2 + w * i / 9, 0.1 if i % 3 == 0 else 0.025
        strip(back, "red", s - t, s + t, 143.9, zt - 0.1, -0.32)
    for i in range(1, 8):
        z = 143.9 + (zt - 143.9) * i / 8
        t = 0.2 if i == 5 else 0.025
        strip(back, "red", c - w / 2 + 0.1, c + w / 2 - 0.1, z - t, z + t, -0.325)
    doors(back, c, w, G - 0.15, 142.95, 143.9, -0.31)
    letters(back, c, 143.4, "UNIVERSITY HALL", 0.26, -0.295)
    for q in (-2.85, 2.85):
        box(fr, "stone", c + q - 0.66, c + q + 0.66, 137.5, 141.9, sb, 1.0)
        box(fr, "stone", c + q - 0.74, c + q + 0.74, 141.9, 142.1, sb, 1.08)
        p = fr.p(c + q, 0, 0.34)
        column(p[0], p[1], 142.1, 150.3)
    box(fr, "stone", c - 3.5, c + 3.5, 150.3, 151.0, 0, 0.95)
    box(fr, "stone", c - 3.72, c + 3.72, 151.0, 151.25, 0, 1.2)
    for q in (-3.05, 3.05):
        box(fr, "stone", c + q - 0.4, c + q + 0.4, 151.25, 151.85, 0.2, 1.0)
        p = fr.p(c + q, 0, 0.6)
        ball(p[0], p[1], 151.85, 0.26)
    for q in (-4.2, 4.2):
        lantern(fr, c + q, 143.3)
    for s0, s1 in ((a - 0.041, c - 3.52), (c + 3.52, b)):
        box(fr, "stone", s0, s1, 137.5, 141.1, 0, 0.1, "lr")
    r2 = math.sqrt(0.5)
    cc = Flat(u1 - ch, v0, r2, r2)
    wall(cc, rect(0, ch / r2, BASE, zc))
    box(cc, "stone", -0.041, ch / r2 + 0.041, 137.5, 141.1, 0, 0.1, "lr")
    face(
        "red", [(u1 - ch, v0, UP - 0.42), (u1, v0, UP - 0.42), (u1, v0 + ch, UP - 0.42)], (0, 0, -1)
    )
    so = south(v0)
    wall(so, rect(-3.9, u1 - ch, BASE, zc))
    box(so, "stone", -2.1, u1 - ch + 0.041, 137.5, 141.1, 0, 0.1, "lr")
    pipe(so, -1.6, G, zc)
    e0, e1, f0 = -9.4, 4.1, 52.2
    r, _zr = (f0 + 67.0) / 2, UP + K * (67.0 - f0) / 2

    def rz(x, y):
        return UP + K * min(y - f0, 67.0 - y, e1 - x)

    ru = e1 - (67.0 - f0) / 2
    slope([(e0, f0), (e1, f0), (ru, r), (e0, r)], rz)
    slope([(e0, r), (ru, r), (e1, 67.0), (e0, 67.0)], rz)
    m0, m1 = c - 3.35, c + 3.35
    slope([(e1, f0), (e1, m0), (2.4, m0), (2.4, m1), (e1, m1), (e1, 67.0), (ru, r)], rz)
    eave([(-3.9, f0), (e1, f0), (e1, m0)], [(-3.9, v0), (u1, v0), (u1, m0)], UP, 1.5, deep=0.42)
    eave([(e1, m1), (e1, 67.0)], [(u1, m1), (u1, 67.0)], UP, 1.3, deep=0.42)
    for m in (m0, m1):
        face(
            "red",
            [
                (e1, m, UP - 0.42 * (1 - THIN)),
                (u1, m, UP - 0.42),
                (u1, m, rz(u1, m)),
                (e1, m, UP + 0.04),
            ],
        )
    face(
        "red",
        [
            (u1, 67.0, UP - 0.42),
            (e1, 67.0, UP - 0.42 * (1 - THIN)),
            (e1, 67.0, UP),
            (u1, 67.0, rz(u1, 67.0) + 0.5),
        ],
        (0, 1, 0),
    )
    face("tile", [(1.8, 66.4, UP), (e1, 66.4, UP), (e1, 67.0, UP), (1.8, 67.0, UP)], (0, 0, 1))


def clock(fr, c, z, r=1.35):
    n = 32
    d = disc(c, z, r, n)
    for m, q, o in (
        ("black", disc(c, z, r, n), 0.1),
        ("wall", disc(c, z, r * 0.9, n), 0.115),
        ("black", disc(c, z, r * 0.62, n), 0.125),
        ("wall", disc(c, z, r * 0.57, n), 0.135),
    ):
        face(m, [fr.p(*p, o) for p in q], fr.out())
    reveal_out = [(*p,) for p in d]
    for i in range(n):
        a, b = reveal_out[i], reveal_out[(i + 1) % n]
        al = fr.along()
        t = (a[0] + b[0]) / 2 - c, (a[1] + b[1]) / 2 - z
        face(
            "black",
            [fr.p(*a, 0), fr.p(*b, 0), fr.p(*b, 0.1), fr.p(*a, 0.1)],
            (al[0] * t[0], al[1] * t[0], t[1]),
        )

    def hand(ang, r0, r1, w, o):
        sx, sz = math.sin(ang), math.cos(ang)
        q = [
            (c + sx * rr + sz * ww, z + sz * rr - sx * ww)
            for rr, ww in ((r0, -w), (r0, w), (r1, w), (r1, -w))
        ]
        face("black", [fr.p(*p, o) for p in q], fr.out())

    for i in range(12):
        hand(math.pi * i / 6, r * 0.65, r * 0.86, 0.055, 0.14)
    hand(math.radians(305), -0.2, r * 0.5, 0.07, 0.16)
    hand(math.radians(60), -0.25, r * 0.8, 0.05, 0.165)


def tower():
    """Clock tower: white shaft with a sunk panel on each side, stone cornice, belfry with
    open arches."""
    u0, u1, v0, v1 = -10.6, 1.8, 66.4, 79.6
    zt = 178.5
    sides = ((south(v0), u0, u1), (east(u1), v0, v1), (north(v1), -u1, -u0), (west(u0), -v1, -v0))
    for i, (fr, a, b) in enumerate(sides):
        c = (a + b) / 2
        low = 173.2 if i == 3 else BASE
        pw = 2.35
        h = []
        strips = [rect(c - pw, c + pw, 174.45, 177.9)]
        if i == 1:
            strips.append(rect(c - pw, c + pw, 142.0, 173.7))
        elif i == 0:
            strips.append(rect(c - pw, c + pw, 158.0, 173.7))
        elif i == 2:
            strips.append(rect(c - pw, c + pw, 142.0, 173.7))
        for k, q in enumerate(strips):
            h.append(q)
            reveal(fr, q, 0, -0.14)
            ph = []
            sunk = Flat(*fr.p(0, 0, -0.14)[:2], *fr.d)
            if k and i == 1:
                for z in (171.0, 166.8, 162.6, 158.4, 154.2, 150.0):
                    window(sunk, ph, c, 1.0, z, z + 1.7, rows=3)
            wall(sunk, q, ph)
        if i != 1:
            for z in (171.4, 167.6) if i == 0 else (171.4, 167.2, 163.0):
                for s in (c - 3.9, c + 3.9) if i == 0 else (c + 3.9,) if i == 2 else ():
                    window(fr, h, s, 0.95, z, z + 1.6, rows=3)
        wall(fr, rect(a, b, low, zt), h)
        for s0, s1 in ((a, c - pw), (c + pw, b)):
            course(fr, "wall", s0, s1, 173.9, 174.15, 0.09)
        clock(Flat(*fr.p(0, 0, -0.14)[:2], *fr.d), c, 176.15)
        # cornice (mitred by its corners running past the wall)
        box(fr, "stone", a - 0.16, b + 0.16, zt, zt + 0.35, -0.6, 0.16)
        box(fr, "stone", a - 0.38, b + 0.38, zt + 0.35, zt + 0.7, -0.8, 0.38)
        if i == 1:
            box(fr, "stone", a, b, 137.5, 141.1, 0, 0.1, "lr")
    ztop = zt + 0.7
    face("stone", [(*p, ztop - 0.02) for p in rc(u0, v0, u1, v1)], (0, 0, 1))
    for u in (u0 + 0.15, u1 - 0.15):
        for v in (v0 + 0.15, v1 - 0.15):
            ball(u, v, ztop, 0.33)
    # belfry: eight-sided, flared foot, two open arches on each main side
    cu, cv, hw, ch = (u0 + u1) / 2, (v0 + v1) / 2 - 0.4, 4.0, 1.15

    def octo(r, c):
        return [
            (cu - r + c, cv - r),
            (cu + r - c, cv - r),
            (cu + r, cv - r + c),
            (cu + r, cv + r - c),
            (cu + r - c, cv + r),
            (cu - r + c, cv + r),
            (cu - r, cv + r - c),
            (cu - r, cv - r + c),
        ]

    prev = None
    for i in range(6):  # flare
        t = i / 5
        q = [(*p, ztop + 1.5 * t) for p in octo(hw + 0.95 * (1 - t) ** 2, ch)]
        if prev:
            for k in range(8):
                j = (k + 1) % 8
                m = ((prev[k][0] + prev[j][0]) / 2 - cu, (prev[k][1] + prev[j][1]) / 2 - cv, 0.2)
                face("wall", [prev[k], prev[j], q[j], q[k]], m)
        prev = q
    zb, ze = ztop + 1.5, 185.9
    O = octo(hw, ch)  # noqa: E741
    I = octo(hw - 0.55, ch - 0.2)  # noqa: E741
    for k in range(8):
        a, b = O[k], O[(k + 1) % 8]
        L = math.dist(a, b)
        fr = Flat(*a, (b[0] - a[0]) / L, (b[1] - a[1]) / L)
        h = []
        if k % 2:
            c = fr.p(L / 2, 0, ch * math.sqrt(0.5))
            face("red", [(*a, ze - 0.05), (*b, ze - 0.05), (c[0], c[1], ze - 0.05)], (0, 0, -1))
        else:
            for s in (L / 2 - 0.98, L / 2 + 0.98):
                q = arch(s, 1.5, zb + 0.15, 183.6, 12)
                h.append(q)
                reveal(fr, q, 0, -0.55)
                box(fr, "wall", s - 0.75, s + 0.75, zb + 0.1, zb + 0.95, -0.4, -0.15)
            box(fr, "wall", L / 2 - 2.0, L / 2 - 1.73, 183.5, 183.65, 0, 0.07)
            box(fr, "wall", L / 2 - 0.23, L / 2 + 0.23, 183.5, 183.65, 0, 0.07)
            box(fr, "wall", L / 2 + 1.73, L / 2 + 2.0, 183.5, 183.65, 0, 0.07)
        wall(fr, rect(0, L, zb, ze), h)
        ia, ib = I[k], I[(k + 1) % 8]
        s0 = (ia[0] - a[0]) * fr.d[0] + (ia[1] - a[1]) * fr.d[1]
        s1 = (ib[0] - a[0]) * fr.d[0] + (ib[1] - a[1]) * fr.d[1]
        o = (ia[0] - a[0]) * fr.n[0] + (ia[1] - a[1]) * fr.n[1]
        sheet(
            "wall",
            lambda s, z, fr=fr, o=o: fr.p(s, z, o),
            rect(s0, s1, zb, ze),
            h,
            n=(-fr.n[0], -fr.n[1], 0),
        )
    face("roof", [(*p, zb + 0.02) for p in I], (0, 0, 1))
    face("wall", [(*p, ze - 0.35) for p in I], (0, 0, -1))
    e = 5.55
    eave(
        rc(cu - e, cv - e, cu + e, cv + e),
        rc(cu - hw, cv - hw, cu + hw, cv + hw),
        ze + 0.3,
        1.5,
        closed=True,
        deep=0.35,
    )
    hip(cu - e, cv - e, cu + e, cv + e, ze + 0.3, 0.3)
    z = ze + 0.3 + 0.3 * e - 0.15
    block(cu - 0.45, cv - 0.45, cu + 0.45, cv + 0.45, z - 0.2, z + 0.7, "stone")
    lathe(
        cu,
        cv,
        [
            (0.5, z + 0.7),
            (0.5, z + 0.85),
            (0.28, z + 0.95),
            (0.3, z + 1.2),
            (0.07, z + 2.0),
            (0, z + 2.1),
        ],
        n=8,
    )


for part in (
    portal_block,
    south_front,
    arcade,
    east_front,
    ring_roof,
    courtyard,
    south_west,
    north_west,
    tall_block,
    east_pavilion,
    tower,
):
    part()

if bpy.data.objects.get(NAME):
    raise SystemExit("FUH1 already applied: " + NAME)
me = bpy.data.meshes.new(NAME)
centre = Vector(world((-32.0, 38.0, 140.0)))
me.from_pydata([Vector(p) - centre for p in V], [], F)
for _role, (name, rgb, rough) in MATS.items():
    m = bpy.data.materials.get(name)
    if m is None:
        if not name.startswith(("UH_", "MSU_roof_tile_dark")) and len(bpy.data.objects) > 1000:
            raise SystemExit("FUH1 material missing: " + name)
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*rgb, 1)
        b.inputs["Roughness"].default_value = rough
    me.materials.append(m)
me.polygons.foreach_set("material_index", M)
me.validate()
import bmesh  # noqa: E402

bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
bm.to_mesh(me)
bm.free()
me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
me.set_sharp_from_angle(angle=math.radians(32))
ob = bpy.data.objects.new(NAME, me)
ob.matrix_world = Matrix.Translation(centre)
bpy.context.scene.collection.objects.link(ob)
me.calc_loop_triangles()
print(
    "FUH1 University Hall exterior:",
    len(me.loop_triangles),
    "triangles,",
    len(me.materials),
    "materials",
)
