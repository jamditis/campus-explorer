"""What grows and stands in front yards: shrubs, a hedge, beds, pots, fences, carts, a mailbox.

A leaf body is a ball that bulges in a number of soft masses, drawn out to its size. Each level of
detail reads the same form at fewer points and is made as large in volume.
Pieces that join (hedge, strip, fences) run along y and repeat at their length: a post stands at
the low y end only, so the last bay of a run wants a post of its next piece or a wall.
"""

import math
import random

import numpy as np
from shape import prop, shade

LEAF = "#4f6b35"
YEW = "#3f5a33"
WHITE = "#e6e5df"
IRON = "#26282a"
ZINC = "#a3a8a9"
RUBBER = "#2b2b2c"
CLAY = "#b0664a"
BODY = (700, 200, 40)
OTHER = (900, 220, 40)
FENCE = (900, 200, 24)


# ---- leaf bodies ----
def geodesic(n):
    """Directions and faces of an octahedron, each side cut into n."""
    pts, faces = [], []
    for sx, sy, sz in np.ndindex(2, 2, 2):
        a, b, c = np.diag([1 - 2 * sx, 1 - 2 * sy, 1 - 2 * sz]).astype(float)
        if (sx + sy + sz) % 2:
            a, b = b, a
        num = {}
        for i in range(n + 1):
            for j in range(n + 1 - i):
                num[i, j] = len(pts)
                v = a * i + b * j + c * (n - i - j)
                pts.append(v / np.linalg.norm(v))
        for i in range(n):
            for j in range(n - i):
                faces.append((num[i, j], num[i + 1, j], num[i, j + 1]))
                if i + j < n - 1:
                    faces.append((num[i + 1, j], num[i + 1, j + 1], num[i, j + 1]))
    return np.array(pts), np.array(faces)


def volume(p, f):
    t = p[f]
    return np.einsum("ij,ij->", t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6


class Bush:
    """A body of `size` (x, y, z) on the ground, with `n` masses round its middle at `mid` z, each
    `wide` (radians) and standing out by `out` of the body."""

    def __init__(self, size, seed, n=17, mid=0.42, out=0.26, wide=0.62, rough=0.02):
        dice = np.random.default_rng(seed)
        k = np.arange(n) + 0.5
        z, a = 1 - 1.55 * k / n, k * 2.39996 + seed + dice.uniform(-0.25, 0.25, n)
        flat = np.sqrt(1 - z * z)
        self.c = np.stack([flat * np.cos(a), flat * np.sin(a), z], 1)
        self.r = out * dice.uniform(0.7, 1.25, n)
        self.wide = wide * dice.uniform(0.85, 1.2, n)
        self.wave = dice.normal(0, 4.5, (6, 3)), dice.uniform(0, 6.3, 6)
        self.size, self.mid, self.rough = np.array(size), mid, rough
        self.lo, self.hi = np.zeros(3), np.ones(3)
        d, self.f = geodesic(16)
        p = self.raw(d)
        self.lo, self.hi = p.min(0), p.max(0)
        self.v = volume(self.at(d), self.f)

    def raw(self, d):
        off = np.arccos(np.clip(d @ self.c.T, -1, 1)) / self.wide
        far = 1 + (self.r * np.sqrt(np.maximum(1 - off * off, 0))).max(1)
        far = far * (1 + self.rough * np.sin(d @ self.wave[0].T + self.wave[1]).sum(1) / 2)
        p = d * far[:, None]
        # the skirt goes down to the ground, and not in to a point
        flat = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)
        p[:, :2] *= np.where(d[:, 2] < 0, flat**-0.7, 1)[:, None]
        return p

    def at(self, d, k=1.0):
        """Where the body ends in the directions d; what is under the ground is laid on it."""
        p = self.raw(d) * k
        top, wide = self.size[2] * (1 - self.mid), self.hi - self.lo
        xy = (p[:, :2] - (self.hi + self.lo)[:2] / 2) / wide[:2] * self.size[:2]
        z = p[:, 2] / self.hi[2] * top + self.size[2] * self.mid
        return np.column_stack([xy, np.clip(z, 0, self.size[2] * 1.02)])

    def add(self, s, n, colour=LEAF, foot=True):
        d, f = geodesic(n)
        k = 1.0
        for _ in range(6):
            k *= (self.v / volume(self.at(d, k), f)) ** (1 / 3)
        p = self.at(d, k)
        if not foot:
            f = f[p[f][:, :, 2].max(1) > 0.01]
        s.tris(p, f, "leaf", colour)

    def far(self, s, n, colour=LEAF, foot=True):
        """The body from afar: rings on the ground, at its widest and at its shoulder, a top."""
        z = np.repeat((-0.75, 0.02, 0.68), n)
        a = (np.tile(np.arange(n), 3) + np.repeat((0, 0.5, 0), n)) * 2 * math.pi / n
        flat = np.sqrt(1 - z * z)
        d = np.vstack([np.column_stack([flat * np.cos(a), flat * np.sin(a), z]), (0, 0, 1)])
        f = skin(2, n, True) + [(a + n, b + n, c + n) for a, b, c in skin(2, n)]
        f += [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
        f += [(0, i + 1, i) for i in range(1, n - 1)]
        k = 1.0
        for _ in range(6):
            p = self.at(d, k)
            p[:n, 2] = 0
            k *= (self.v / volume(p, np.array(f))) ** (1 / 3)
        s.tris(p, f if foot else f[: 2 - n], "leaf", colour)


ROUND = Bush((1.1, 1.06, 0.9), 3, out=0.28, wide=0.6)
LOW = Bush((1.3, 1.24, 0.6), 8, n=20, mid=0.3, wide=0.56)
TALL = Bush((1.0, 0.96, 1.7), 5, n=23, mid=0.4, out=0.3, wide=0.53)
HYDRANGEA = Bush((1.16, 1.16, 0.92), 12, n=14, mid=0.4, out=0.2)
# no two gardens keep one shape: a wide and a leaning one, a loose one, a small tight one, a cone
WIDE = Bush((1.5, 1.05, 0.75), 21, n=15, mid=0.36, out=0.34, wide=0.7, rough=0.05)
LOOSE = Bush((1.15, 1.3, 1.15), 34, n=22, mid=0.44, out=0.32, wide=0.52, rough=0.035)
SMALL = Bush((0.72, 0.68, 0.62), 47, n=9, mid=0.46, out=0.16, wide=0.8)
CONE = Bush((0.95, 0.9, 1.45), 52, n=19, mid=0.26, out=0.24, wide=0.5, rough=0.05)
ARCHED = Bush((1.45, 1.35, 1.0), 63, n=22, mid=0.5, out=0.28, wide=0.5, rough=0.04)
SIDES = (9, 5)


def bush(s, lod, body, colour):
    if lod < 2:
        body.add(s, SIDES[lod], colour)
    else:
        body.far(s, 7, colour)


@prop("shrub_round", most=BODY, reach=200)
def shrub_round(s, lod):
    """A boxwood or yew kept round by hand, 1.1 m wide and 0.9 high (the size asked for)."""
    bush(s, lod, ROUND, LEAF)


@prop("shrub_low", most=BODY, reach=200)
def shrub_low(s, lod):
    """A spreading juniper or azalea under a window, 1.3 m wide and 0.6 high (as asked for)."""
    bush(s, lod, LOW, LEAF)


@prop("shrub_tall", most=BODY, reach=260)
def shrub_tall(s, lod):
    """An upright yew or holly at a corner, 1.0 m wide and 1.7 high (as asked for)."""
    bush(s, lod, TALL, YEW)


@prop("shrub_wide", most=BODY, reach=200)
def shrub_wide(s, lod):
    """Two or three azaleas grown into one, 1.5 m wide along a wall and 0.75 high."""
    bush(s, lod, WIDE, "#55703c")


@prop("shrub_loose", most=BODY, reach=200)
def shrub_loose(s, lod):
    """A rhododendron or viburnum that nobody clips, 1.2 m wide and as high, uneven all round."""
    bush(s, lod, LOOSE, "#45602f")


@prop("shrub_small", most=BODY, reach=160)
def shrub_small(s, lod):
    """A young boxwood, 0.7 m wide and 0.6 high."""
    bush(s, lod, SMALL, "#5a7a3a")


@prop("shrub_cone", most=BODY, reach=220)
def shrub_cone(s, lod):
    """A dwarf spruce or a holly that narrows to its top, 0.95 m wide and 1.45 high."""
    bush(s, lod, CONE, "#3c5836")


@prop("shrub_red", most=BODY, reach=200)
def shrub_red(s, lod):
    """A barberry, its arching twigs red all summer, 1.4 m wide and 1.0 high."""
    bush(s, lod, ARCHED, "#6d3434")


@prop("shrub_gold", most=BODY, reach=200)
def shrub_gold(s, lod):
    """A golden euonymus or a spirea, 1.4 m wide and 1.0 high."""
    bush(s, lod, ARCHED, "#8a9440")


@prop("hydrangea", most=OTHER, reach=200)
def hydrangea(s, lod):
    """A bigleaf hydrangea 1.2 m wide, 1.0 high; its flower heads are 0.15 to 0.2 m wide."""
    if lod < 2:
        HYDRANGEA.add(s, (7, 4)[lod], "#58783c", foot=lod == 0)
    else:
        HYDRANGEA.far(s, 6, "#58783c", foot=False)
    dice = random.Random(4)
    hues = ("#9db4d6", "#e4dfc6", "#8fa6d2", "#b3bfe0", "#dfe0cf")
    n = 15 if lod < 2 else 10
    turns = (0, 1, 2, 4, 3, 2, 1, 0, 4, 2, 3, 0, 1, 2, 0)  # blue and cream on every side
    for i in range(n):
        z = 0.95 - 0.9 * (i + 0.5) / n
        a = i * 2.39996 + dice.uniform(-0.2, 0.2)
        flat = math.sqrt(1 - z * z)
        d = np.array([[flat * math.cos(a), flat * math.sin(a), z]])
        p = HYDRANGEA.at(d)[0]
        r = dice.uniform(0.09, 0.112) * (1, 1.05, 1.6)[lod]
        way = (d[0][0], d[0][1], d[0][2] + 0.35)
        head(s, p, way, r, hues[turns[i]], lod, dice)


def head(s, p, way, r, hue, lod, dice):
    """A flower head: the outer part of a rough ball, that looks along `way`."""
    turn, lean = math.degrees(math.atan2(way[1], way[0])), math.hypot(way[0], way[1])
    with s.move(*p, turn=turn, pitch=math.degrees(math.atan2(lean, way[2]))):
        if lod == 2:
            s.poly([polar(r, 3, i + 0.3, r * 0.55) for i in range(3)], "paint", hue)
        elif lod == 1:
            fan(s, (0, 0, 0), r, r * 0.65, 6, hue, 0.3)
        else:
            rows = [
                [polar(r * k * dice.uniform(0.95, 1.06), 6, i - 0.5 * j, r * z) for i in range(6)]
                for j, (k, z) in enumerate(((0.86, -0.45), (1.0, 0.1), (0.66, 0.68)))
            ]
            pts = [p for row in rows for p in row] + [(0, 0, r * 0.93)]
            f = skin(3, 6) + [(12 + i, 12 + (i + 1) % 6, 18) for i in range(6)]
            s.tris(pts, f, "paint", [shade(hue, dice.uniform(0.86, 1.07)) for _ in f])


def polar(r, n, i, z, at=(0, 0)):
    a = 2 * math.pi * i / n
    return at[0] + r * math.cos(a), at[1] + r * math.sin(a), z


def skin(rows, n, half=False):
    """The faces between `rows` rings of n points, from below to above. `half`: each ring is turned
    by half a side against the one under it."""
    f = []
    for i in range(rows - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            f += [(a, b, a + n), (b, b + n, a + n)] if half else [(a, b, b + n), (a, b + n, a + n)]
    return f


def fan(s, c, r, h, n, hue, turn=0.0, mat="paint"):
    """A low cone of n petals with its rim at c: a flower from afar."""
    pts = [polar(r, n, i + turn, c[2], c) for i in range(n)] + [(c[0], c[1], c[2] + h)]
    f = [(i, (i + 1) % n, n) for i in range(n)]
    tone = (hue, shade(hue, 0.86)) if n > 3 else (hue, hue)
    s.tris(pts, f, mat, [tone[i % 2] for i in range(n)])


@prop("arborvitae", most=BODY, solid=(-0.4, -0.4, 0.4, 0.4, 3.2), reach=260)
def arborvitae(s, lod):
    """An 'Emerald Green' arborvitae: a narrow cone 1.1 m wide and 3.6 high (as asked for)."""
    n, m = ((20, 16), (11, 8), (6, 3))[lod]
    rows = []
    fat = (math.pi / n / math.sin(math.pi / n)) ** 0.75 * (1, 1.0, 1.02)[lod]
    for j in range(m + 1):
        t = j / m if lod < 2 else (0, 0.24, 0.68, 1)[j]
        z = 3.6 * t
        r = 0.55 * min(1, 0.9 + 1.2 * t) * max(0, 1 - max(0, t - 0.08) / 0.92) ** 0.64
        row = []
        for i in range(n):
            a = 2 * math.pi * (i - j / 2) / n
            wave = 0.03 * math.sin(3 * a + 2.1 * z) + 0.03 * math.sin(2 * a - 1.4 * z + 2)
            if lod == 0:  # sprays that stand out here and there, and in no line
                wave += 0.05 * math.sin(5 * a - 5.3 * z + 1) * math.sin(3 * a + 7.1 * z)
            k = r * fat * (1.0 + wave)
            row.append((k * math.cos(a), k * math.sin(a), z))
        rows.append(row)
    s.loft(rows, "leaf", "#48683a", caps=(True, False))


@prop("hedge", most=BODY, solid=(-0.35, -1, 0.35, 1, 1.1), reach=200)
def hedge(s, lod):
    """A clipped privet hedge: 2.0 m along y, 0.7 deep, 1.1 high; it repeats at its length."""
    side = (
        [(0.305, 0), (0.32, 0.22), (0.33, 0.46), (0.33, 0.7), (0.325, 0.9), (0.285, 1.02)]
        + [(0.19, 1.065), (0.06, 1.075)],
        [(0.305, 0), (0.33, 0.5), (0.325, 0.92), (0.24, 1.06)],
        [(0.32, 0), (0.345, 0.93), (0.235, 1.08)],
    )[lod]
    ring = [(-x, z) for x, z in side] + side[::-1]
    m, w = (18, 9, 1)[lod], math.pi
    rows = []
    for j in range(m + 1):
        y = -1 + 2 * j / m
        row = []
        for x, z in ring:
            up = math.sin(w * y + 5 * x) + math.sin(3 * w * y + 1 + 4 * x) * (lod < 2)
            out = math.sin(2 * w * y + 5 * z + (x > 0) * 2) + math.sin(3 * w * y - 6 * z)
            k = min(1, z * 3)
            x += math.copysign(0.011 * out * (lod < 2) * k, x)
            row.append((x, y, z + 0.01 * up * max(0, z - 0.7) / 0.38))
        rows.append(row)
    s.loft(rows, "hedge", "#506f38", caps=False)
    for y, turn in ((-1, -1), (1, 1)):
        end = rows[0] if y < 0 else rows[-1]
        s.poly(end[::turn], "hedge", "#506f38")


# ---- flowers ----
LOWS = ((1.0, 0.0), (0.76, 0.66))  # a plant in a bed: how wide, and how high up
POTTED = ((0.6, -0.1), (1.0, 0.38), (0.72, 0.8))  # one whose leaves hang over a rim


def plant(s, at, r, h, hue, dice, tufts=6, size=0.045, form=LOWS):
    """A bedding plant: a mound of leaves with flowers over it."""
    x, y, z = at
    n = 6
    spin = dice.random()
    rows = [
        [polar(r * k * dice.uniform(0.92, 1.08), n, i + spin, z + h * t, at) for i in range(n)]
        for k, t in form
    ]
    m = len(rows) * n
    f = skin(len(rows), n) + [(m - n + i, m - n + (i + 1) % n, m) for i in range(n)]
    s.tris([p for row in rows for p in row] + [(x, y, z + h)], f, "leaf", LEAF)
    for i in range(tufts):
        k = 0.1 if i == 0 else dice.uniform(0.5, 0.88)
        a = 2 * math.pi * (i / max(1, tufts - 1) + spin) + dice.uniform(-0.25, 0.25)
        up = z + h * (1.0 - 0.3 * k if k < 0.72 else 0.78 - 1.6 * (k - 0.72))
        way, lean = math.degrees(a), 12 + 75 * max(0, k - 0.45)
        with s.move(x + r * k * math.cos(a), y + r * k * math.sin(a), up, turn=way, pitch=lean):
            q = size * dice.uniform(0.85, 1.2)
            fan(s, (0, 0, 0), q, q * 0.4, 5, shade(hue, dice.uniform(0.9, 1.05)), dice.random())


def cover(s, rows, spots, size, dice, closed=True):
    """The leaves of many plants as one uneven skin over `rows`, and flowers strewn on it: `spots`
    [(x, y, hue), ...], each two faces that lie on the leaves."""
    p, n = np.array([v for row in rows for v in row], float), len(rows[0])
    f = skin(len(rows), n, closed)
    f = np.array([t for i, t in enumerate(f) if closed or i // 2 % n < n - 1])
    s.tris(p, f, "leaf", LEAF)
    a, b, c = p[f[:, 0]], p[f[:, 1]], p[f[:, 2]]
    way = np.cross(b - a, c - a)
    keep = way[:, 2] > 1e-7
    a, b, c, way = a[keep], b[keep], c[keep], way[keep]
    for x, y, hue in spots:
        q = np.array([x, y])
        side = [(v[:, 0] - u[:, 0]) * (y - u[:, 1]) - (v[:, 1] - u[:, 1]) * (x - u[:, 0])
                for u, v in ((a, b), (b, c), (c, a))]  # fmt: skip
        on = np.flatnonzero(np.min(side, axis=0) >= -1e-9)
        if not len(on):
            continue
        z = a[on, 2] - ((q - a[on, :2]) * way[on, :2]).sum(1) / way[on, 2]
        up = way[on[z.argmax()]]
        up = up / np.linalg.norm(up) + [dice.uniform(-0.25, 0.25) for _ in range(3)]
        up /= np.linalg.norm(up)
        e = np.cross(up, (math.cos(7 * x), math.sin(7 * x), 0.1))
        e *= size * dice.uniform(0.85, 1.2) / np.linalg.norm(e)
        g, at = np.cross(up, e), np.array([x, y, z.max()]) + up * size * 0.3
        s.poly([at + e, at + g, at - e, at - g], "paint", shade(hue, dice.uniform(0.9, 1.05)))


def mix(a, b, k):
    """The colour between a and b, `k` of it b."""
    two = [[int(c[i : i + 2], 16) for i in (1, 3, 5)] for c in (a, b)]
    return "#" + "".join(f"{round(u * (1 - k) + v * k):02x}" for u, v in zip(*two, strict=True))


FAR = "#465c2d"  # the leaves that the viewer draws, as one colour
RED, PINK, IVORY = "#c43a40", "#dd8296", "#ebe4d8"


def blade(s, a, lean, long, wide, hue, z):
    """A blade of grass that bends out: two faces on each side."""
    c, d = math.cos(a), math.sin(a)
    mid = (lean * 0.35 * c, lean * 0.35 * d, z + long * 0.62)
    tip = (lean * c, lean * d, z + long)
    o = (-d * wide / 2, c * wide / 2)
    pts = [(o[0], o[1], z), (-o[0], -o[1], z), (mid[0] - o[0], mid[1] - o[1], mid[2])]
    pts += [(mid[0] + o[0], mid[1] + o[1], mid[2]), tip]
    f = [(0, 1, 2), (0, 2, 3), (3, 2, 4)]
    s.tris(pts, f + [t[::-1] for t in f], "paint", hue)


def crown(s, low, high, top, hue):
    """What grows in a pot from afar: six sides and a top, leaf and flower in one colour."""
    pts = [polar(r, 6, i, z) for r, z in (low, high) for i in range(6)] + [(0, 0, top)]
    f = skin(2, 6) + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)]
    tones = [mix(FAR, hue, (0.16, 0.34, 0.24)[i // 2 % 3]) for i in range(12)]
    s.tris(pts, f, "paint", tones + [mix(FAR, hue, (0.4, 0.28)[i % 2]) for i in range(6)])


@prop("flowerpot", most=OTHER, reach=120)
def flowerpot(s, lod):
    """A round cast planter 0.75 m wide and 0.52 high, geraniums round a dracaena spike."""
    grey = "#9d9890"
    dice = random.Random(3)
    n = (18, 10, 6)[lod]
    fat = (1, 1.01, 1.06)[lod]
    wall = [(0.23, 0), (0.25, 0.04), (0.287, 0.13), (0.32, 0.27), (0.345, 0.44)]
    wall += [(0.375, 0.445), (0.375, 0.515), (0.365, 0.525), (0.325, 0.525), (0.315, 0.46)]
    if lod == 1:
        wall = [(0.235, 0), (0.31, 0.2), (0.35, 0.44), (0.375, 0.45), (0.375, 0.525)]
    if lod == 2:
        wall = [(0.24, 0), (0.37, 0.52)]
    s.lathe([(r * fat, z) for r, z in wall], "paint", grey, n)
    if lod == 0:
        s.lathe([(0.32, 0.47), (0, 0.5)], "paint", "#4a382c", 10)
    hues = ("#c8404a", "#e08a9c", "#c8404a", IVORY)
    if lod == 0:
        for i in range(8):
            x, y, _ = polar(0.255, 8, i, 0)
            plant(s, (x, y, 0.49), 0.14, 0.2, hues[i % 4], dice, 6, 0.042, POTTED)
        for i in range(11):
            hue = ("#6f8a48", "#5d7a40", "#7f9654")[i % 3]
            lean, long = dice.uniform(0.05, 0.3), dice.uniform(0.42, 0.62)
            blade(s, i * 2.4, lean, long, 0.024, hue, 0.5)
    elif lod == 1:
        line = ((0.365, 0.5), (0.39, 0.57), (0.31, 0.67), (0.12, 0.68))
        rows = [[polar(r * dice.uniform(0.95, 1.03), 10, i + j / 2, z + dice.uniform(-0.015, 0.015))
                 for i in range(10)] for j, (r, z) in enumerate(line)]  # fmt: skip
        spots = []
        for i in range(22):
            x, y, _ = polar(0.11 + 0.26 * math.sqrt((i + 0.5) / 22), 1, i * 0.381966, 0)
            spots.append((x, y, hues[dice.randrange(4)]))
        cover(s, rows, spots, 0.058, dice)
        for i in range(6):
            blade(s, i * 2.4, 0.1 + 0.15 * (i % 2), 0.45 + 0.02 * i, 0.042, "#6f8a48", 0.5)
    else:
        crown(s, (0.3975, 0.52), (0.3, 0.67), 0.7, "#cf6673")
        for a in (0.4, 2.0):
            wide, c, d = 0.09, math.cos(a), math.sin(a)
            tri = [(-wide * c, -wide * d, 0.66), (wide * c, wide * d, 0.66), (0, 0, 1.08)]
            s.poly(tri, "paint", "#6f8a48")
            s.poly(tri[::-1], "paint", "#6f8a48")


@prop("steps_pot", most=OTHER, reach=120)
def steps_pot(s, lod):
    """A clay pot 0.35 m wide and 0.3 high, as sold for steps, with one red geranium in it."""
    dice = random.Random(9)
    n = (20, 10, 6)[lod]
    wall = [(0.115, 0), (0.15, 0.215), (0.172, 0.218), (0.175, 0.29), (0.168, 0.297)]
    wall += [(0.152, 0.297), (0.146, 0.25)]
    if lod == 1:
        wall = [(0.115, 0), (0.15, 0.215), (0.175, 0.22), (0.175, 0.297), (0.14, 0.29)]
    if lod == 2:
        wall = [(0.12, 0), (0.183, 0.297)]
    s.lathe(wall, "paint", CLAY, n)
    if lod == 2:
        crown(s, (0.183, 0.297), (0.15, 0.44), 0.53, "#dc4a50")
        return
    if lod == 1:
        line = ((0.16, 0.285), (0.176, 0.35), (0.155, 0.43), (0.085, 0.5))
        rows = [[polar(r * dice.uniform(0.94, 1.04), 9, i + j / 2, z + dice.uniform(-0.01, 0.01))
                 for i in range(9)] for j, (r, z) in enumerate(line)]  # fmt: skip
        rows.append([(0, 0, 0.525)] * 9)
        spots = []
        for i in range(34):
            x, y, _ = polar(0.172 * math.sqrt((i + 0.5) / 34), 1, i * 0.381966, 0)
            spots.append((x, y, ("#c8323a", "#d2434a", "#bd2f3a")[i % 3]))
        cover(s, rows, spots, 0.031, dice)
        return
    s.lathe([(0.15, 0.262), (0, 0.275)], "paint", "#4a382c", 8)
    geranium = ("#c8323a", "#d2434a", "#bd2f3a")
    leaves = 5
    for i in range(leaves):
        x, y, _ = polar(0.085, leaves, i, 0)
        plant(s, (x, y, 0.28), 0.1, 0.17, geranium[i % 3], dice, 6, 0.027, POTTED)
    plant(s, (0, 0, 0.33), 0.11, 0.19, geranium[0], dice, 7, 0.03, POTTED)


def paddle(s, a, foot, long, wide, rise, hue, parts=3):
    """A broad leaf that goes up out of a stem, bends over and ends in a point: two halves with a
    fold between them, seen from both sides."""
    c, d = math.cos(a), math.sin(a)
    line = [(k / parts, math.sin(math.pi * (0.1 + 0.9 * (k / parts)) ** 0.8)) for k in range(parts)]
    rows = []
    for t, w in [*line, (1.0, 0.0)]:
        out, up = long * (0.25 * t + 0.75 * t * t), rise * (1.55 * t - 0.62 * t * t)
        half = wide / 2 * w
        for side in (-1, 0, 1):
            x, y = foot[0] + out * c - side * half * d, foot[1] + out * d + side * half * c
            rows.append((x, y, foot[2] + up + 0.35 * half * abs(side)))
    f = []
    for k in range(parts):
        for j in (0, 1):
            p, q = 3 * k + j, 3 * k + 3 + j
            f += [(p, q, q + 1), (p, q + 1, p + 1)] if k < parts - 1 else [(p, 3 * parts, p + 1)]
    tones = [shade(hue, 1.12 if t[0] % 3 == 0 else 0.9) for t in f]
    s.tris(rows, [t[::-1] for t in f], "paint", tones)
    s.tris(rows, f, "paint", [shade(t, 0.82) for t in tones])


@prop("canna", most=(900, 410, 120), reach=160)
def canna(s, lod):
    """Three cannas in a clump, 1.25 m high: bronze leaves 0.45 m long, a spike of red flowers."""
    dice = random.Random(12)
    bronze, reds = ("#6b4238", "#5c3d33", "#754a3a"), ("#cf2f2a", "#d9453a", "#b9272a")
    for i in range(3):
        x, y, _ = polar(0.17, 3, i, 0)
        high, spin = 0.92 + 0.12 * i, 2.1 * i
        if lod < 2:
            s.tube([(x, y, 0), (x, y, high + 0.2)], 0.011, "paint", "#5f5a38", (5, 3)[lod])
        for k in range((6, 5, 3)[lod]):
            z = high * (0.06 + 0.14 * k * (1, 1.2, 2)[lod])
            long = (0.36 - 0.025 * k) * dice.uniform(0.9, 1.1) * (1, 1, 1.15)[lod]
            hue = bronze[(i + k) % 3]
            paddle(s, spin + 2.3 * k, (x, y, z), long, 0.2, 0.42, hue, (4, 3, 2)[lod])
        if lod == 2:
            fan(s, (x, y, high + 0.12), 0.08, 0.16, 4, reds[0], i)
            continue
        for k in range((14, 7)[lod]):  # petals round the spike, the lower ones open
            t, a = k / (13, 6)[lod], 2.4 * k + spin
            r = (0.085 - 0.04 * t) * (1, 1.3)[lod]
            with s.move(x, y, high + 0.04 + 0.19 * t, turn=math.degrees(a), pitch=-8 - 34 * t):
                q = [(0, 0, 0), (r * 0.7, -r * 0.75, r * 0.5), (r * 1.5, 0, r * 1.15)]
                q += [(r * 0.7, r * 0.75, r * 0.5)]
                hue = reds[k % 3]
                s.tris(q, [(0, 1, 2), (0, 2, 3)], "paint", [hue, shade(hue, 0.86)])
                s.tris(q, [(2, 1, 0), (3, 2, 0)], "paint", [shade(hue, 0.8), shade(hue, 0.9)])


BEDDING = [(-0.2, -0.21), (0.17, -0.2), (-0.02, 0.0), (-0.22, 0.2), (0.2, 0.19)]


@prop("bed_flowers", most=OTHER, reach=120)
def bed_flowers(s, lod):
    """0.7 m by 0.7 of a bed planted close with low red and white begonias, 0.24 m high."""
    dice = random.Random(21)
    hues = ("#c8323a", IVORY, "#d2434a", "#c8323a", "#bd2f3a")
    if lod == 0:
        for (x, y), hue in zip(BEDDING, hues, strict=True):
            plant(s, (x, y, 0.0), 0.225, 0.23, hue, dice, 15, 0.03)
        return
    n, m = ((5, 5), (3, 2))[lod - 1]
    high = lambda i, j: 0.0 if i in (0, n - 1) else 0.2 + 0.03 * math.sin(2.3 * i + 3.1 * j)  # noqa: E731
    if lod == 1:
        rows = [[(0.38 * (2 * j / (m - 1) - 1), 0.38 * (2 * i / (n - 1) - 1),
                  high(i, j) if 0 < j < m - 1 else 0.0) for j in range(m)]
                for i in range(n)]  # fmt: skip
        spots = [(0.62 * dice.random() - 0.31, 0.62 * dice.random() - 0.31, hues[k % 5])
                 for k in range(26)]  # fmt: skip
        cover(s, rows, spots, 0.045, dice, closed=False)
        return
    ring = lambda e, z: [(-e, -e, z), (e, -e, z), (e, e, z), (-e, e, z)]  # noqa: E731
    leaf = mix(FAR, hues[0], 0.05)
    s.loft([ring(0.36, 0), ring(0.33, 0.2)], "paint", leaf, caps=False)
    q = ring(0.33, 0.2)
    s.tris([*q, (0, 0, 0.23)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], "paint",
           [mix(FAR, h, k) for h, k in ((hues[0], 0.5), (IVORY, 0.35), (hues[2], 0.4),
                                        (hues[4], 0.3))])  # fmt: skip


@prop("bloom", most=OTHER, reach=120)
def bloom(s, lod):
    """One low plant in flower, 0.3 m wide and 0.22 high; the spot colours its flowers."""
    dice = random.Random(5)
    n = (7, 5, 4)[lod]
    rows = [[polar(0.15 * k * dice.uniform(0.94, 1.06), n, i, 0.2 * t) for i in range(n)]
            for k, t in LOWS]  # fmt: skip
    f = skin(2, n) + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    s.tris([p for row in rows for p in row] + [(0, 0, 0.2)], f, "leaf", LEAF)
    for i in range((13, 7, 3)[lod]):
        k = math.sqrt((i + 0.4) / (13, 7, 3)[lod])
        a, r = 2.39996 * i, 0.135 * k
        up = 0.215 - 0.1 * k * k
        with s.move(*polar(r, 1, a / (2 * math.pi), up), turn=math.degrees(a), pitch=60 * k * k):
            q = (0.027, 0.036, 0.062)[lod] * dice.uniform(0.85, 1.2)
            fan(s, (0, 0, 0), q, q * 0.45, (5, 4, 3)[lod], "#ffffff", dice.random(), "petal")


# ---- fences ----
def bar(s, a, b, wide, mat, colour, caps=False):
    """A square bar from a to b."""
    s.tube([a, b], wide * math.sqrt(0.5), mat, colour, 4, caps)


def sheet(s, y0, y1, z0, z1, x, colour):
    """A flat face that is seen from both sides."""
    q = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    s.poly(q, "paint", colour)
    s.poly(q[::-1], "paint", colour)


@prop("fence_picket", most=FENCE, solid=(-0.05, -1.2, 0.05, 1.2, 1.05), reach=200)
def fence_picket(s, lod):
    """White pickets 89 mm wide (a 1x4) with 59 mm between, a 4x4 post: a bay of 2.4 m."""
    post = -1.15
    if lod == 2:
        # the lawn shows between the pickets: from afar both are one light tone
        veil = "#d3d5ca"
        sheet(s, -1.1, 1.2, 0.07, 0.97, 0.02, veil)
        with s.move(y=post):
            rows = [ring(-0.05, 0.05, 0.05, z) for z in (0, 1.03)]
            s.loft(rows, "paint", WHITE, caps=(False, True))
        for z in (0.27, 0.77):
            s.poly([(-0.02, 1.2, z - 0.045), (-0.02, -1.1, z - 0.045), (-0.02, -1.1, z + 0.045),
                    (-0.02, 1.2, z + 0.045)], "paint", WHITE)  # fmt: skip
        return
    tall = 0.99 if lod == 0 else 1.035
    s.box((0, post, tall / 2), (0.1, 0.1, tall), "paint", WHITE, 0.006 if lod == 0 else 0)
    if lod == 0:
        s.box((0, post, 1.0), (0.09, 0.09, 0.024), "paint", WHITE)
        with s.move(y=post):
            cap = ((0.05, 1.01), (0.05, 1.022), (0.004, 1.05))
            s.loft([ring(-k, k, k, z) for k, z in cap], "paint", WHITE)
    for z in (0.27, 0.77):
        s.box((-0.012, 0.05, z), (0.038, 2.3, 0.089), "paint", shade(WHITE, 0.95))
    w = 0.0445
    for i in range(15):
        y = -1.1 + 0.059 + w + i * (0.089 + 0.0594)
        k = shade(WHITE, 1 - 0.03 * (i * 5 % 3))
        with s.move(0.0165, y, 0):
            if lod == 0:
                top = [(w, 0.9), (0.031, 0.95), (0, 0.985), (-0.031, 0.95), (-w, 0.9)]
                s.plate([(-w, 0.06), (w, 0.06), *top], 0.019, "paint", k)
            else:
                edge = [(-w, 0.06), (w, 0.06), (w, 0.91), (0, 0.985), (-w, 0.91)]
                for x, e in ((0.0095, 1), (-0.0095, -1)):
                    s.poly([(x, a, b) for a, b in edge][::e], "paint", k)
                for q, e in ((w, 1), (-w, -1)):
                    rim = [(0.0095, q, 0.06), (-0.0095, q, 0.06), (-0.0095, q, 0.91)]
                    s.poly([*rim, (0.0095, q, 0.91)][::e], "paint", k)


@prop("fence_iron", most=FENCE, solid=(-0.04, -1.2, 0.04, 1.2, 1.2), reach=200)
def fence_iron(s, lod):
    """Black iron: 5/8 in pickets with 3 13/16 in between, a 2 in post: a bay of 2.4 m."""
    post = -1.175
    if lod == 2:
        sheet(s, -1.2, -1.145, 0, 1.17, 0, IRON)
        for z, h in ((0.15, 0.025), (0.99, 0.025)):
            sheet(s, -1.145, 1.2, z - h, z + h, 0.004, IRON)
        for i in range(6):
            y = -1.0 + i * 0.4
            tri = [(-0.004, y - 0.032, 0.05), (-0.004, y + 0.032, 0.05), (-0.004, y, 1.2)]
            s.poly(tri, "paint", IRON)
            s.poly(tri[::-1], "paint", IRON)
        return
    bar(s, (0, post, 0), (0, post, 1.16), 0.05, "paint", IRON, caps=True)
    if lod == 0:
        s.box((0, post, 1.165), (0.062, 0.05, 0.012), "paint", IRON)
        s.ball((0, post, 1.185), (0.024, 0.024, 0.024), "paint", IRON, 8, 4)
    for z in (0.15, 0.92, 1.05):
        bar(s, (0, -1.15, z), (0, 1.2, z), 0.03 if lod == 0 else 0.032, "paint", IRON, caps=True)
    for i in range(20):
        y = -1.15 + 0.0967 + 0.008 + i * 0.1127
        if lod == 0:
            bar(s, (0, y, 0.05), (0, y, 1.1), 0.016, "paint", IRON)
            rows = [(0.0115, 1.095), (0.021, 1.125), (0, 1.2)]
            with s.move(0, y, 0):
                s.lathe(rows, "paint", IRON, 4, turn=math.pi / 4)
        else:
            q = [(0, y - 0.01, 0.05), (0, y + 0.01, 0.05), (0, y + 0.01, 1.1), (0, y, 1.2)]
            q.append((0, y - 0.01, 1.1))
            s.poly(q, "paint", IRON)
            s.poly(q[::-1], "paint", IRON)


@prop("fence_chain", most=FENCE, solid=(-0.04, -1.2, 0.04, 1.2, 1.2), reach=200)
def fence_chain(s, lod):
    """Galvanised chain link 4 ft high: post 2 3/8 in, top rail 1 3/8 in: a bay of 2.4 m."""
    post, n = -1.17, (12, 6, 4)[lod]
    tall = 1.17 if lod == 0 else 1.19
    s.tube([(0, post, 0), (0, post, tall)], 0.03, "paint", ZINC, n, caps=False)
    if lod == 0:
        s.ball((0, post, 1.168), (0.033, 0.03, 0.032), "paint", ZINC, 12, 3, low=0)
        for z in (0.12, 0.45, 0.8, 1.06):
            s.lathe([(0.03, z - 0.012), (0.0335, z - 0.01), (0.0335, z + 0.01), (0.03, z + 0.012)],
                    "paint", shade(ZINC, 0.9), 10, (0, post + 0.0005))  # fmt: skip
    else:
        s.poly([polar(0.03, n, i + 0.5, 1.19, (0, post)) for i in range(n)], "paint", ZINC)
    thick = (0.0175, 0.018, 0.022)[lod]
    s.tube([(0, -1.15, 1.14), (0, 1.2, 1.14)], thick, "paint", ZINC, (8, 5, 4)[lod], caps=lod < 2)
    if lod == 2:
        s.tube([(0, -1.15, 0.06), (0, 1.2, 0.06)], 0.01, "paint", ZINC, 3, caps=False)
        return
    bar(s, (0, -1.15, 0.05), (0, 1.2, 0.05), 0.007, "paint", ZINC)
    step, wide = ((0.1, 0.0045), (0.2, 0.009))[lod]
    x0, z0, z1 = 0.021, 0.04, 1.14
    for i in range(round((2.36 + z1 - z0) / step)):
        for way in (1, -1):
            # one wire at 45 degrees, cut where the bay ends
            a = -1.14 - (z1 - z0) + (i + 0.6) * step
            lo, hi = max(a, -1.14), min(a + z1 - z0, 1.2)
            if hi - lo < 0.03:
                continue
            p, q = (lo, z0 + lo - a), (hi, z0 + hi - a)
            if way < 0:
                p, q = (p[0], z0 + z1 - p[1]), (q[0], z0 + z1 - q[1])
            x = x0 + 0.003 * way
            if lod == 0:
                s.tube([(x, *p), (x, *q)], wide / 1.7, "paint", ZINC, 3, caps=False)
            else:
                o = wide * 0.35
                f = [(x, p[0] + o * way, p[1] - o), (x, q[0] + o * way, q[1] - o)]
                f += [(x, q[0] - o * way, q[1] + o), (x, p[0] - o * way, p[1] + o)]
                s.poly(f[::way], "paint", ZINC)
                s.poly(f[::-way], "paint", ZINC)


# ---- carts, mailbox ----
def ring(x0, x1, y, z, b=0.0):
    """A level oblong from x0 to x1 and y to each side, its corners cut by b."""
    if not b:
        return [(x0, -y, z), (x1, -y, z), (x1, y, z), (x0, y, z)]
    c = b * 0.29
    out = []
    for px, py, sx, sy in ((x0, -y, 1, 1), (x1, -y, -1, 1), (x1, y, -1, -1), (x0, y, 1, -1)):
        q = [(px, py + sy * b, z), (px + sx * c, py + sy * c, z), (px + sx * b, py, z)]
        out += q if sx == sy else q[::-1]
    return out


def cart(s, lod, body, lid):
    """A two-wheeled house cart of 64 gallons; its lid opens at the front, x."""
    dark = shade(body, 0.8)
    if lod == 2:
        rows = [ring(-0.24, 0.25, 0.25, 0.02), ring(-0.31, 0.33, 0.29, 0.95)]
        s.loft(rows, "paint", body, caps=False)
        rows = [ring(-0.39, 0.37, 0.305, 0.94), ring(-0.38, 0.36, 0.3, 0.99)]
        rows.append(ring(-0.3, 0.22, 0.2, 1.05))
        s.loft(rows, "paint", lid, caps=(False, True))
        for e in (-1, 1):
            y, h = 0.269 * e, 0.0645
            back = [(-0.402, y, 0.127 - h), (-0.402, y, 0.127 + h)]
            fore = [(-0.178, y, 0.127 + h), (-0.178, y, 0.127 - h)]
            q = [*back, (-0.29, y, 0.256), *fore, (-0.29, y, 0)]
            s.poly(q[::e], "paint", RUBBER)
            inner = [(x, 0.2 * e, z) for x, _, z in back]
            s.poly([*back, *inner[::-1]][::-e], "paint", RUBBER)
        return
    b = 0.06 if lod == 0 else 0
    # the foot leaves room for the wheels, the rear leans out over them
    rows = [ring(-0.17, 0.225, 0.235, 0.0, b), ring(-0.18, 0.245, 0.245, 0.25, b)]
    rows += [ring(-0.285, 0.25, 0.248, 0.32, b), ring(-0.31, 0.315, 0.285, 0.9, b)]
    s.loft(rows, "paint", body, caps=(False, False))
    rim = [ring(-0.31, 0.315, 0.285, 0.9, b), ring(-0.325, 0.335, 0.3, 0.905, b)]
    rim.append(ring(-0.325, 0.335, 0.3, 0.955, b))
    s.loft(rim, "paint", dark, caps=False)
    top = [ring(-0.345, 0.36, 0.312, 0.95, b), ring(-0.345, 0.365, 0.314, 0.972, b)]
    top += [ring(-0.33, 0.34, 0.295, 0.995, b), ring(-0.28, 0.24, 0.21, 1.045, b)]
    if lod == 1:
        top.pop(1)
    s.loft(top, "paint", lid, caps=(lod == 0, True))
    for y in (-0.235, 0.235):
        n = 16 if lod == 0 else 9
        with s.move(-0.29, y, 0.127, roll=90):
            wheel = [(0, -0.034), (0.129, -0.03), (0.129, 0.03), (0, 0.034)]
            e = 1 if y < 0 else -1  # the wheel's outer side
            if lod:
                wheel.insert(3, (0.08, 0.034))
                with s.move(roll=0 if e > 0 else 180):
                    s.lathe(wheel, "paint", [RUBBER, RUBBER, RUBBER, "#5c5e5e"], n)
                continue
            with s.move(roll=0 if e > 0 else 180):
                s.lathe([(0, -0.03), (0.12, -0.034), (0.127, -0.026)], "paint", RUBBER, n)
                s.lathe([(0.127, -0.026), (0.127, 0.022), (0.112, 0.034), (0.08, 0.032)],
                        "paint", RUBBER, n)  # fmt: skip
                hub = [(0.08, 0.032), (0.074, 0.016), (0.03, 0.022), (0, 0.034)]
                s.lathe(hub, "paint", "#6b6d6d", 16)
    grip = -0.405
    if lod:
        bar(s, (grip, -0.24, 0.965), (grip, 0.24, 0.965), 0.03, "paint", dark, caps=True)
        for y in (-0.2, 0.2):
            bar(s, (-0.31, y, 0.92), (grip, y, 0.965), 0.035, "paint", dark)
        bar(s, (0.312, -0.18, 0.7), (0.312, 0.18, 0.7), 0.03, "paint", "#6f7272")
        return
    s.tube([(-0.29, -0.2, 0.127), (-0.29, 0.2, 0.127)], 0.012, "paint", "#7d7f7f", 6, caps=False)
    s.tube([(grip, -0.25, 0.965), (grip, 0.25, 0.965)], 0.016, "paint", dark, 8)
    for y in (-0.2, 0.0, 0.2):
        s.tube([(-0.315, y, 0.915), (-0.37, y, 0.93), (grip, y, 0.963)], 0.017, "paint", dark, 4)
    # the bar that the lorry's arm takes hold of, in its two cheeks
    s.tube([(0.325, -0.17, 0.7), (0.325, 0.17, 0.7)], 0.014, "paint", "#6f7272", 6)
    for y in (-0.185, 0.185):
        s.box((0.302, y, 0.7), (0.08, 0.03, 0.09), "paint", dark)
    # ribs down the front and a raised blank panel on each side
    s.box((0.29, 0, 0.825), (0.05, 0.4, 0.02), "paint", dark)
    for y in (-0.12, 0.12):
        with s.move(0.274, y, 0.45, pitch=6.4):
            s.box((0, 0, 0), (0.02, 0.03, 0.36), "paint", body)
    for e in (-1, 1):
        with s.move(-0.02, e * 0.2675, 0.63, roll=-e * 3.65):
            s.box((0, 0, 0), (0.3, 0.012, 0.3), "paint", shade(body, 1.06))
    for y in (-0.14, 0.14):
        s.box((-0.02, y, 1.03), (0.46, 0.05, 0.036), "paint", lid)


@prop("cart_bin", most=OTHER, solid=(-0.42, -0.31, 0.37, 0.31, 1.05), reach=200)
def cart_bin(s, lod):
    """A green house bin on wheels: 64 gallons, 0.63 m wide, 0.79 deep, 1.05 high."""
    cart(s, lod, "#33503d", "#2f4938")


@prop("cart_recycle", most=OTHER, solid=(-0.42, -0.31, 0.37, 0.31, 1.05), reach=200)
def cart_recycle(s, lod):
    """A blue recycling cart with a yellow lid, as large as the bin."""
    cart(s, lod, "#2f5d92", "#d3b250")
