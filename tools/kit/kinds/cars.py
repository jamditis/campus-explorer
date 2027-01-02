"""Parked cars of the 2020s, of no maker: one generator, seven bodies.

The left half is built and mirrored. A body is three skins:
- the shell: columns round the plan from the middle of the nose to the middle of the tail, rows from
  the sill (or the edge of a wheel arch) up to the hood, the belt and the deck;
- the deck: the hood, the shoulder under the windows and the boot lid, a field of heights;
- the cabin: columns that lean from a ring at the belt to a ring at the roof, then the roof.
What lies on a skin (lamps, grille, plate, handles) follows its facets, some mm outside them.
"""

import math
from dataclasses import dataclass, field

import numpy as np
from shape import prop

BODY = "#e8e8e8"
RUBBER, TREAD, HOLE = "#222324", "#2a2b2c", "#1b1c1e"
TRIM, SEAM, GRILLE = "#27292b", "#3b3d3f", "#202224"
ALLOY, RED = "#aeb2b5", "#8f1a1d"
LAMP, GLOW = ("#767d82", "#a3abb0", "#a3abb0"), "#e4e9ec"  # the housing at each lod, and its light
PLATE = "#ece2ae"
MOST = (3600, 804, 120)
ARCH = 2.25  # how square a wheel arch is (2 is an ellipse)


@dataclass
class Car:
    """Sizes in metres, x from the middle of the length. A curve is [(x, value), ...]."""

    long: float
    wide: float
    axles: tuple  # x of the front and of the rear wheels
    wheel: float  # the tyre's radius
    deck: list  # height of the hood, belt and boot lid at the middle line
    roof: list  # height of the roof at its middle line
    screen: tuple  # x of the windscreen's foot and head at the middle line
    rear: tuple  # the same of the rear window
    side: list  # from the A pillar back: (x at the belt, x at the roof, the cell behind it, lod)
    base: float  # half width of the cabin at the belt
    top: float  # half width at the roof's edge
    doors: list  # x of the seams from belt to sill
    handles: list
    sill: float = 0.2
    nose: tuple = (0.75, 2.6)  # depth of the rounding in plan, and how square it is
    tail: tuple = (0.5, 3.2)
    drop: float = 0.075  # how far the hood falls to its sides
    crease: float = 0.85  # the shoulder line, of the height from sill to deck
    clad: float = 0.0  # width of the dark plastic round the arches and along the sill
    gap: float = 0.038  # between tyre and arch
    front_in: list = field(
        default_factory=lambda: [
            (0, 0.1),
            (0.14, 0.015),
            (0.35, 0),
            (0.6, 0.012),
            (0.85, 0.06),
            (1, 0.15),
        ]
    )
    rear_in: list = field(
        default_factory=lambda: [
            (0, 0.1),
            (0.12, 0.02),
            (0.3, 0),
            (0.51, 0.004),
            (0.595, 0.04),
            (0.85, 0.045),
            (1, 0.075),
        ]
    )
    glass_top: tuple = (0.93, 0.87, 0.9)  # of the windscreen, the sides and the rear window
    rear_glass: float = 0.05  # where the rear window begins
    crown: float = 0.055  # how far the roof falls to its sides
    bend: float = 2.2  # how late it falls: more is a flatter roof with rounder edges
    lamps: tuple = ()  # (y inside, x of the outer end, low, high at the inside, low, high outside)
    tails: tuple = ()
    grille: tuple = ()  # (half width, low, high)
    intake: tuple = ()
    plates: tuple = (0.45, 0.8)  # height of the middle of the front and of the rear plate
    bed: tuple = ()  # x of a pickup's cab wall and tailgate, half width, floor
    rails: tuple = ()  # x of both ends of the roof rails
    mirror: tuple = (0.12, 0.1, 0.075)
    spokes: int = 5
    steel: bool = False
    lip: float = 0.0  # how far the roof stands out over the rear window
    blind: bool = False  # a van: no rear windows


def curve(knots):
    """A smooth line through `knots` that does not swing past them."""
    k = np.array(sorted(knots), float)
    x, y = k[:, 0], k[:, 1]
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.concatenate([d[:1], np.zeros(len(x) - 2), d[-1:]])
    for i in range(1, len(x) - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])

    def at(v):
        v = min(max(v, x[0]), x[-1])
        i = min(max(int(np.searchsorted(x, v)) - 1, 0), len(h) - 1)
        t = (v - x[i]) / h[i]
        return float(
            y[i] * (1 + 2 * t) * (1 - t) ** 2
            + m[i] * h[i] * t * (1 - t) ** 2
            + y[i + 1] * t * t * (3 - 2 * t)
            + m[i + 1] * h[i] * t * t * (t - 1)
        )

    return at


def grid(s, p, look):
    """A skin over the points p[i][j]; `look(i, j)` gives (mat, colour) of a cell, or None."""
    n, pts, cells = len(p[0]), [v for r in p for v in r], {}
    for i in range(len(p) - 1):
        for j in range(n - 1):
            if kind := look(i, j):
                a, b = i * n + j, (i + 1) * n + j
                cells.setdefault(kind, []).extend([(a, b, b + 1), (a, b + 1, a + 1)])
    for (mat, colour), f in cells.items():
        s.tris(pts, f, mat, colour)


class Shell:
    """The skin from the sill to the deck, on the left."""

    SIDE = [
        (0, 0.06),
        (0.1, 0.03),
        (0.24, 0.004),
        (0.45, 0.018),
        (0.65, 0.02),
        (0.85, 0),
        (0.93, 0.012),
        (1, 0.045),
    ]

    def __init__(self, c, lod):
        self.c, self.lod, self.half = c, lod, c.long / 2
        self.deck = curve(c.deck)
        self.arch = c.wheel + c.gap
        self.cols = self.columns()
        self.tops = [self.crest(v) for v in self.cols]
        self.levels = [self.rows(i) for i in range(len(self.cols))]

    # the plan: 0 is the middle of the nose, 1 and 2 the ends of the straight side, 3 the tail
    def plan(self, u):
        """(x, y, way out) at `u`."""
        c, w = self.c, self.c.wide / 2
        if 1 <= u <= 2:
            x0, x1 = self.half - c.nose[0], c.tail[0] - self.half
            x, y, out = x0 + (x1 - x0) * (u - 1), w, (0.0, 1.0)
        else:
            (deep, n), f, way = (c.nose, u, 1) if u < 1 else (c.tail, 3 - u, -1)
            f = min(max(f, 0), 1) * math.pi / 2
            a, b = max(math.cos(f), 0) ** (2 / n), max(math.sin(f), 0) ** (2 / n)
            x, y = way * (self.half - deep + deep * a), w * b
            out = np.array([way * a ** (n - 1) / deep, b ** (n - 1) / w])
            out = tuple(out / np.linalg.norm(out))
        return x, y * (1 - 0.035 * (x / self.half) ** 2), out

    def u_of(self, x):
        """Where the side of the car is at `x`."""
        c = self.c
        x0, x1 = self.half - c.nose[0], c.tail[0] - self.half
        if x1 <= x <= x0:
            return 1 + (x - x0) / (x1 - x0)
        (deep, n), way = (c.nose, 1) if x > x0 else (c.tail, -1)
        f = math.acos(min(1, (way * x - self.half + deep) / deep) ** (n / 2)) * 2 / math.pi
        return f if way > 0 else 3 - f

    def u_at(self, y, way):
        """Where the nose (way 1) or the tail (-1) is `y` from the middle."""
        f = (
            math.asin(
                min(1, 2 * y / self.c.wide) ** ((self.c.nose if way > 0 else self.c.tail)[1] / 2)
            )
            * 2
            / math.pi
        )
        return f if way > 0 else 3 - f

    def columns(self):
        c, lod = self.c, self.lod
        ends = [(0, 0.25, 0.46, 0.64, 0.8, 0.92), (0, 0.45, 0.78), (0, 0.7)][lod]
        if c.bed and lod == 1:  # its nose is nearly flat
            ends = (0, 0.68)
        keep = []
        if lod < 2:
            turn = np.linspace(0, math.pi, [9, 6][lod])
            for x in c.axles:
                keep += [
                    x + math.copysign(self.arch * abs(math.cos(t)) ** (2 / ARCH), math.cos(t))
                    for t in turn
                ]
                keep += (
                    [x + self.arch + c.clad, x - self.arch - c.clad] if c.clad and lod == 0 else []
                )
            for x in c.doors:
                keep += [x + 0.004, x - 0.004] if lod == 0 else []
        else:
            keep = [] if c.bed else [c.screen[0] - 0.2]
        if c.bed:
            keep += [c.bed[0]]
        hard = sorted(self.u_of(x) for x in keep)
        soft = [*ends, *(3 - v for v in ends)] + ([1.5] if lod == 0 else [])
        near = 0.05 if lod == 0 else 0.09
        busy = [(x - self.arch, x + self.arch) for x in c.axles] if lod < 2 else []
        soft = [
            v
            for v in soft
            if v in (0, 3)
            or (
                all(abs(v - h) > near for h in hard)
                and not any(a < self.plan(v)[0] < b for a, b in busy)
            )
        ]
        return sorted([*hard, *soft])

    def inset(self, t, out):
        """How far inside the plan the skin is at `t` of its height."""
        c, ax = self.c, out[0]
        ends = c.front_in if ax > 0 else c.rear_in
        k, b = np.array(ends), np.array(self.SIDE)
        return np.interp(t, k[:, 0], k[:, 1]) * ax * ax + np.interp(t, b[:, 0], b[:, 1]) * (
            1 - ax * ax
        )

    def height(self, x, y):
        return self.deck(x) - self.c.drop * (2 * abs(y) / self.c.wide) ** 2.4

    def crest(self, u):
        x, y, out = self.plan(u)
        d = self.inset(1, out)
        x, y = x - out[0] * d, max(0, y - out[1] * d)
        return x, y, self.height(x, y)

    def spot(self, i, z, off=0.0):
        x, y, out = self.plan(self.cols[i])
        t = (z - self.c.sill) / (self.tops[i][2] - self.c.sill)
        if self.lod == 2:  # upright below the edge, as the sides of the other levels are
            t = 0.35 if t < 0.95 else t
        if self.lod == 1 and 0.02 < t < 0.3:
            t = 0.3
        d = self.inset(t, out) - off
        return x - out[0] * d, max(0, y - out[1] * d), z

    def on(self, u, z, off):
        """A point `off` outside the facets."""
        i, t = self.between(u)

        a, b = self.facet(i, z, off), self.facet(i + 1, z, off)
        return tuple(a + (b - a) * t)

    def between(self, u):
        """The column before `u`, and how far along the facet to the next one it is."""
        i = min(max(int(np.searchsorted(self.cols, u)) - 1, 0), len(self.cols) - 2)
        a, b, p = (np.array(self.plan(v)[:2]) for v in (self.cols[i], self.cols[i + 1], u))
        return i, float((p - a) @ (b - a) / ((b - a) @ (b - a)))

    def facet(self, i, z, off):
        """The point of column `i` at the height `z`, on the line between two rows."""
        rows = self.levels[i]
        p = np.array([self.spot(i, v, off) for v in rows])
        return np.array([np.interp(z, rows, p[:, 0]), np.interp(z, rows, p[:, 1]), z])

    def levels_at(self, u):
        i, t = self.between(u)

        return np.array(self.levels[i]) * (1 - t) + np.array(self.levels[i + 1]) * t

    def over(self, x, r):
        """The lower edge at `x` for arches of the radius `r`."""
        z = self.c.sill
        if self.lod < 2:
            for a in self.c.axles:
                k = min(1, abs(x - a) / r)
                z = max(
                    z, self.c.sill + (self.c.wheel + r - self.c.sill) * (1 - k**ARCH) ** (1 / ARCH)
                )
        return z

    def rows(self, i):
        c, x = self.c, self.plan(self.cols[i])[0]
        top = self.tops[i][2]
        line = c.sill + c.crease * (top - c.sill)
        low = self.over(x, self.arch)
        lip = c.clad and self.lod == 0
        band = max(
            self.over(x, self.arch + c.clad) if lip else low + (c.clad or 0.022),
            c.sill + (c.clad * 1.6 or 0.045),
        )
        band = min(band, line - 0.03)
        low = min(low, band - 0.012)
        up = [[0.3, 0.68, 1], [1], [1]][self.lod]
        if self.lod == 0:  # behind, the rows go to the ledge of the bumper
            k = min(1, max(0, self.cols[i] - 2) / 0.3)
            up = [0.3 + 0.3 * k, 0.68 + 0.02 * k, 1]
        z = [low, band, *(band + (line - band) * k for k in up)]
        z += [line + (top - line) * k for k in [(0.5, 1), (1,), (1,)][self.lod]]
        return z if self.lod < 2 else [z[0], c.sill + 0.93 * (top - c.sill), top]

    def draw(self, s):
        c, lod = self.c, self.lod
        n = len(self.cols)
        p = [[self.spot(i, v) for v in self.levels[i]] for i in range(n)]
        xs = [self.plan(u)[0] for u in self.cols]
        seam = {
            i
            for i in range(n - 1)
            for d in c.doors
            if lod == 0 and abs((xs[i] + xs[i + 1]) / 2 - d) < 1e-3
        }

        def look(i, j):
            lip = any(abs((xs[i] + xs[i + 1]) / 2 - a) < self.arch for a in c.axles)
            if j == 0 and lod < 2 and (c.clad or not lip):
                return "paint", TRIM
            return ("paint", SEAM) if i in seam and j else ("gloss", BODY)

        grid(s, p, look)
        if lod < 2:
            self.wells(s, p)
        if lod < 2:  # the dark under the floor, between the wheels
            x0, x1, y = self.half - 0.4, 0.4 - self.half, c.wide / 2 - 0.335
            low, high = c.sill - (0.05 if c.sill < 0.4 else 0.16), c.sill + 0.12
            ring = [(x0, 0), (x0, y), (x1, y), (x1, 0)]
            grid(s, [[(*v, low), (*v, high)] for v in ring], lambda i, j: ("paint", HOLE))
            if lod == 0:
                s.poly([(*v, low) for v in ring], "paint", HOLE)

    def wells(self, s, p):
        """The dark inside of the arches."""
        for a in self.c.axles:
            edge = [
                p[i][0]
                for i, u in enumerate(self.cols)
                if abs(self.plan(u)[0] - a) < self.arch + 1e-4
            ]
            y = self.c.wide / 2 - 0.34
            grid(s, [[(e[0], y, e[2]), e] for e in edge], lambda i, j: ("paint", HOLE))
            if edge:
                s.poly([(e[0], y, e[2]) for e in edge][::-1], "paint", HOLE)

    def cover(self, s, cabin):
        """The hood, the shoulder and the boot lid; `cabin` (front, rear) x that the cabin hides."""
        c, lod = self.c, self.lod
        ts = [(1, 0.92, 0.62, 0), (1, 0.8, 0), (1, 0)][lod]
        p = []
        for x, y, z in self.tops:
            row = [(x, y * t, z if t == 1 else self.height(x, y * t)) for t in ts]
            if c.bed and x <= c.bed[0] + 1e-6 and lod < 2:
                front = x > c.bed[0] - 1e-6
                q = (c.bed[0] + 0.025 if front else max(x, c.bed[1]), min(y, c.bed[2]))
                row = [(x, y, z)] + [(*q, z + 0.004)] * (len(ts) - 1)
            p.append(row)

        def look(i, j):
            hid = cabin[1] < p[i + 1][0][0] and p[i][0][0] < cabin[0]
            if c.bed and lod == 2 and p[i][0][0] <= c.bed[0] + 1e-6:
                return "paint", "#3a3c3e"
            return None if hid and j >= 1 else ("gloss", BODY)

        grid(s, p, look)
        if c.bed and lod < 2:
            (x0, x1, y, f), z = (c.bed[0] + 0.025, *c.bed[1:]), self.deck(c.bed[1]) - 0.78 * c.drop
            walls = [
                [(x1, y, f), (x0, y, f), (x0, y, z), (x1, y, z)],
                [(x0, y, f), (x0, 0, f), (x0, 0, z), (x0, y, z)],
                [(x1, 0, f), (x1, y, f), (x1, y, z), (x1, 0, z)],
                [(x0, 0, f), (x0, y, f), (x1, y, f), (x1, 0, f)],
            ]
            # nobody sees the floor over the rail from as far as lod 1
            for q in walls[: 4 - lod]:
                s.poly(q, "paint", "#3a3c3e")

    def patch(self, s, u0, u1, low, high, mat, colour, off=0.006):
        """A piece on the skin; `low` and `high`: a height, or one at each end."""
        off += [0, 0.006, 0.012][self.lod]
        us = [u0, *(v for v in self.cols if u0 + 0.01 < v < u1 - 0.01), u1]
        if self.lod == 2:  # one facet, that of the nose or the tail, under the edge of the deck
            u0, u1 = us = us[:2] if u0 < 1 else us[-2:]
            edge = min(self.levels_at(u)[1] for u in us) - 0.004
            sink = max(0, np.max(high) - edge)
            low, high = np.subtract(low, sink), np.subtract(high, sink)
        lo, hi = np.broadcast_to(low, 2), np.broadcast_to(high, 2)
        ends = [[v[0] + (v[1] - v[0]) * (u - u0) / (u1 - u0) for v in (lo, hi)] for u in us]
        bends = [self.levels_at(u) for u in us]
        cut = [
            j
            for j in range(len(bends[0]))
            if any(a + 0.004 < v[j] < b - 0.004 for v, (a, b) in zip(bends, ends, strict=True))
        ]
        if self.lod == 2:
            cut = []
        p = []
        for u, v, (a, b) in zip(us, bends, ends, strict=True):
            p.append([self.on(u, z, off) for z in (a, *(min(max(v[j], a), b) for j in cut), b)])
        grid(s, p, lambda i, j: (mat, colour))


class Cabin:
    """The windows, the pillars and the roof, on the left."""

    def __init__(self, c, shell):
        self.c, self.shell, self.lod = c, shell, shell.lod
        self.roof = curve(c.roof)
        front = [(0, 0, "f"), (0.5, 0.045, "f"), (0.88, 0.17, "f")]
        back = [(0.86, 0.09, "r"), (0.5, 0.02, "r"), (0, 0, "r")]
        if self.lod:
            front, back = [front[0], front[2]], [back[0], back[2]]
        a, d = c.side[0], c.side[-1]
        self.cols = [(c.screen[0] - k, c.screen[1] - k * 0.8, y, "f") for y, k, _ in front]
        self.cols[-1] = (*self.cols[-1][:3], "body")
        self.cols += [(x0, x1, 1, kind) for x0, x1, kind, lod in c.side if lod >= self.lod]
        self.cols[-1] = (d[0], d[1], 1, "body")
        if self.lod == 2:
            self.cols[-1], back = (d[0], d[1], 1, "r"), back[-1:]
        self.cols += [(c.rear[0] + k, c.rear[1] + k, y, "r") for y, k, _ in back]
        self.hides = a[0] - 0.12, d[0] + 0.12

    def top_z(self, x, y):
        return self.roof(x) - self.c.crown * (abs(y) / self.c.top) ** self.c.bend

    def spot(self, i, q, off=0.0):
        """A point of column `i`, `q` of the way from the belt to the roof's edge."""
        c = self.c
        x0, x1, y, _ = self.cols[i]
        end = y < 1
        way = 0 if not end else (1 if i < len(self.cols) / 2 else -1)
        y0, y1 = y * c.base, y * c.top
        z0, z1 = self.shell.height(x0, y0) - 0.02, self.top_z(x1, y1)
        bow = 4 * q * (1 - q) * 0.022 + off + (c.lip if way < 0 and q == 1 else 0)
        return (
            x0 + (x1 - x0) * q + way * bow,
            y0 + (y1 - y0) * q + (0 if y == 0 else (y if end else 1) * bow),
            z0 + (z1 - z0) * q,
        )

    def tops(self, i):
        y = self.cols[i][2]
        f, m, r = self.c.glass_top
        return m if y == 1 else (f if i < len(self.cols) / 2 else r)

    def draw(self, s):
        c, lod, n = self.c, self.lod, len(self.cols)
        p = []
        for i in range(n):
            g = self.tops(i)
            lo = 0.055
            if i > n / 2 and (self.cols[i][2] < 1 or self.cols[i + 1][2] < 1):
                lo, g = c.rear_glass + 0.04, c.glass_top[2]
            q = [(0, lo, 0.5, g, 1), (0, g, 1), (0, 1)][lod]
            p.append([self.spot(i, k) for k in q])

        def look(i, j):
            kind = self.cols[i][3]
            last = len(p[0]) - 2
            if lod == 2:
                return (
                    ("gloss", BODY)
                    if kind == "body" or (kind == "r" and c.blind)
                    else ("glass", "#1c2226")
                )
            if kind == "body" or j == last or (kind == "r" and c.blind):
                return "gloss", BODY
            if j == 0 and lod == 0:
                return ("gloss", BODY) if kind == "r" and c.rear_glass > 0.06 else ("paint", TRIM)
            return (
                ("paint", TRIM if kind == "post" else SEAM)
                if kind in ("post", "seam")
                else ("glass", "#1c2226")
            )

        grid(s, p, look)
        ts = [(1, 0.94, 0.72, 0.36, 0), (1, 0.82, 0), (1, 0)][lod]
        roof = []
        for r in p:
            x, y, z = r[-1]
            roof.append([(x, y * t, z if t == 1 else self.top_z(x, y * t)) for t in ts])
        grid(s, roof, lambda i, j: ("gloss", BODY))


def wheel(s, c, x, lod):
    """A wheel that stands in its arch, its outer side 20 mm inside the body's."""
    r, wide = c.wheel, 0.23
    rim = r * (0.72 if not c.steel else 0.64)
    alloy = ALLOY if not c.steel else "#85898c"
    y = c.wide / 2 * (1 - 0.035 * (2 * x / c.long) ** 2) - 0.02
    if lod == 2:
        y += 0.012
        a = [(52, 1.16), (128, 1.16), (202, 1.05), (247, 1.08), (293, 1.08), (338, 1.05)]
        s.poly(
            [
                (x - r * k * math.cos(math.radians(t)), y, r + r * k * math.sin(math.radians(t)))
                for t, k in a
            ],
            "paint",
            "#4e5153",
        )
        w, top = 1 if x > 0 else -1, max(r * 0.6, c.sill + 0.05)
        q = [
            (x + w * r * 0.42, y - wide, 0),
            (x + w * r * 0.42, y, 0),
            (x + w * r * 0.97, y, top),
            (x + w * r * 0.97, y - wide, top),
        ]
        s.poly(q if w > 0 else q[::-1], "paint", RUBBER)
        return
    n = [18, 10][lod]
    with s.move(x, y, r, roll=-90):
        if lod == 1:
            s.lathe(
                [(r, -wide), (r, -0.02), (rim, 0)], "paint", [TREAD, RUBBER], n, turn=math.pi / 2
            )
            a = [math.pi / 2 + 2 * math.pi * k / n for k in range(n)]
            edge = [(rim * math.cos(v), rim * math.sin(v), 0) for v in a]
            gap = "#3c3f42" if not c.steel else "#5b5e61"
            for k in range(n):  # a fan: five light spokes and the dark between them
                s.poly([(0, 0, 0), edge[k], edge[(k + 1) % n]], "paint", gap if k % 2 else alloy)
            back = [(r * 0.97 * math.cos(v), r * 0.97 * math.sin(v), -wide) for v in a[9::-4]]
            s.poly(back, "paint", HOLE)
            return
        prof = [(0, -wide), (r * 0.97, -wide), (r, -0.03), (r * 0.93, -0.003), (rim, -0.006)]
        s.lathe(prof[1:], "paint", [TREAD, RUBBER, RUBBER], n, turn=math.pi / 2)
        s.poly(
            [
                (r * 0.97 * math.sin(t), r * 0.97 * math.cos(t), -wide)
                for t in np.arange(n) * 2 * math.pi / n
            ],
            "paint",
            HOLE,
        )
        s.lathe(
            [(rim, -0.006), (rim * 0.93, -0.014), (rim * 0.88, -0.07), (0, -0.075)],
            "paint",
            [alloy, "#5a5d60", "#2c2e30"],
            n,
            turn=math.pi / 2,
        )
        for k in range(c.spokes):
            for side in (-1, 1):
                with s.move(turn=360 / c.spokes * k + 90 + side * 13):
                    a, b, h, g = 0.035, rim * 0.95, 0.02, 0.026
                    f = [
                        (a, -h, -0.026),
                        (b, -g / 2 - side * 0.006, -0.012),
                        (b, g / 2 + side * 0.006, -0.012),
                        (a, h, -0.026),
                    ]
                    e = [(px, py * 1.3, pz - 0.03) for px, py, pz in f]
                    s.poly(f, "paint", alloy)
                    s.poly([e[0], e[1], f[1], f[0]], "paint", "#7b7f82")
                    s.poly([f[3], f[2], e[2], e[3]], "paint", "#7b7f82")
        s.lathe([(0.062, -0.03), (0.05, -0.016), (0, -0.013)], "paint", "#989ca0", 6)


def plate(s, x, z, way, lod):
    """The half of a New Jersey plate (12 x 6 inches) on the left of the middle line; its characters
    are the sheet's (words.py)."""
    y0, y1, h = 0, 0.152, 0.076
    order = 1 if way > 0 else -1

    def face(a, b, lo, hi, d, colour):
        q = [(x + way * d, a, lo), (x + way * d, b, lo), (x + way * d, b, hi), (x + way * d, a, hi)]
        s.poly(q[::order], "paint", colour)

    if lod == 0:
        face(y0, y1 + 0.014, z - h - 0.012, z + h + 0.012, 0.0, TRIM)
        if np.linalg.det(s.at[-1][:3, :3]) > 0:  # once, and not on the mirrored half
            with s.move(x=x, turn=0 if way > 0 else 180):
                s.words("plate", z, 0.29, 0.145, 0.008)
    face(y0, y1, z - h, z + h, 0.006, PLATE)


def van_doors(s, c, cabin):
    """The seam between the rear doors, and their hinges."""
    i = len(cabin.cols) - 1
    p = [cabin.spot(i, q, 0.005) for q in (0.02, 0.35, 0.65, 0.97)]
    grid(
        s,
        [[(x, 0.006, z) for x, _, z in p], [(x, 0, z) for x, _, z in p]],
        lambda i, j: ("paint", SEAM),
    )
    for q in (0.12, 0.72):
        a = cabin.spot(i - 2, q, 0.0)
        s.box((a[0] - 0.008, a[1] - 0.035, a[2]), (0.03, 0.09, 0.05), "paint", "#55585b")


def ribbon(s, pts, wide, mat, colour):
    """A thin line that lies on the deck, given from its rear to its front or from left to right."""
    p = np.array(pts, float)
    d = np.gradient(p, axis=0)
    side = np.cross((0, 0, 1.0), d)
    side = side / np.linalg.norm(side, axis=1)[:, None] * wide / 2
    grid(
        s,
        [[tuple(a - b), tuple(a + b)] for a, b in zip(p, side, strict=True)],
        lambda i, j: (mat, colour),
    )


def fittings(s, c, shell, cabin, lod):
    """What lies on the skins of the left half."""
    y, w, h = c.grille
    shell.patch(s, 0, shell.u_at(y, 1), w, (h, h - 0.01), "paint", GRILLE, 0.005)
    if lod == 0:
        for k in range(1, 4):
            z = w + (h - w) * k / 4
            shell.patch(
                s, 0, shell.u_at(y * 0.97, 1), z - 0.008, z + 0.008, "paint", "#6d7174", 0.012
            )
    if c.intake and lod < (1 if c.bed else 2):
        y, w, h = c.intake
        shell.patch(s, 0, shell.u_at(y, 1), w, (h, h - 0.03), "paint", GRILLE, 0.005)
    for spec, colour, way in ((c.lamps, LAMP[lod], 1), (c.tails, RED, -1)):
        y, x, lo0, hi0, lo1, hi1 = spec
        u = sorted([shell.u_at(y, way), shell.u_of(x)])
        lo, hi = (lo0, lo1), (hi0, hi1)
        if way < 0:
            lo, hi = lo[::-1], hi[::-1]
        shell.patch(s, *u, lo, hi, "paint", colour, 0.007)
        if lod == 0:
            m = [(a + b) / 2 for a, b in zip(lo, hi, strict=True)]
            t = [(b - a) for a, b in zip(lo, hi, strict=True)]
            v = u[0] + (u[1] - u[0]) * 0.12, u[0] + (u[1] - u[0]) * 0.86
            low, high = (
                [a - 0.3 * b for a, b in zip(m, t, strict=True)],
                [a + 0.12 * b for a, b in zip(m, t, strict=True)],
            )
            shell.patch(s, *v, low, high, "paint", GLOW if way > 0 else "#b8433f", 0.012)
    if c.bed:  # the bumper of a pickup is a bar of its own
        u = shell.u_at(c.wide * 0.48, -1)
        shell.patch(s, u, 3, c.sill + 0.05, c.sill + 0.3, "paint", "#7d8184", 0.005)
    if lod == 2:
        return
    if c.blind:  # the dark bumper of a van
        u = shell.u_at(c.wide * 0.45, -1)
        shell.patch(s, u, 3, c.sill + 0.08, c.sill + 0.28, "paint", TRIM, 0.005)
    with_front = shell.on(0, c.plates[0], 0.014)[0]
    plate(s, with_front, c.plates[0], 1, lod)
    plate(
        s, min(shell.on(3, c.plates[1] + d, 0.014)[0] for d in (-0.08, 0.08)), c.plates[1], -1, lod
    )
    # the mirror
    a = c.side[0]
    x, z = a[0] - 0.1, shell.height(a[0], c.base) + 0.075
    y, m = c.wide / 2 + 0.06, c.mirror
    if lod:
        p, q, h = 0.06, m[0] * 0.8, m[2] * 0.9
        ring = [(x - p, y - q - 0.05), (x + p, y - 0.03), (x - p, y + q)]
        grid(
            s,
            [[(*v, z - h - 0.03), (*v, z + h)] for v in [*ring, ring[0]]],
            lambda i, j: ("gloss", BODY) if i < 2 else ("glass", "#5a6268"),
        )
        s.poly([(*v, z + h) for v in ring], "gloss", BODY)
        if c.rails:
            s.tube(
                [(x, c.top * 0.9, cabin.top_z(x, c.top * 0.9) + 0.03) for x in c.rails],
                0.022,
                "paint",
                "#4a4d50",
                3,
                False,
            )
        return
    rows = []
    for k, f in ((-0.4, 0.86), (-0.1, 1), (0.35, 0.9), (0.62, 0.5)):
        t = [math.pi * (i + 0.5) / 4 for i in range(8)]
        rows.append(
            [
                (
                    x + k * 0.15,
                    y + m[0] * f * np.sign(math.cos(v)) * abs(math.cos(v)) ** 0.7,
                    z + m[2] * f * np.sign(math.sin(v)) * abs(math.sin(v)) ** 0.7,
                )
                for v in t
            ]
        )
    s.loft(rows, "gloss", BODY, caps=(False, True))
    s.poly(rows[0][::-1], "glass", "#5a6268")
    s.box((x + 0.02, y - m[0] - 0.03, z - 0.05), (0.07, 0.14, 0.035), "paint", TRIM)
    # the handles
    for h in c.handles:
        u, zz = shell.u_of(h), shell.height(h, c.wide / 2)
        zz = c.sill + c.crease * (zz - c.sill) - 0.05
        q = shell.on(u, zz, 0.012)
        s.box((q[0], q[1], zz), (0.19, 0.03, 0.026), "gloss", BODY)
        s.poly(
            [
                (q[0] + 0.07, q[1] - 0.006, zz - 0.045),
                (q[0] - 0.07, q[1] - 0.006, zz - 0.045),
                (q[0] - 0.07, q[1] - 0.006, zz - 0.013),
                (q[0] + 0.07, q[1] - 0.006, zz - 0.013),
            ],
            "paint",
            SEAM,
        )
    # the seam over the rear bumper, and the dark foot of it
    ledge = c.sill + 0.6 * (shell.tops[-1][2] - c.sill)
    if c.bed or c.blind:  # the tailgate and the doors of a van go down to the bumper
        ledge = c.sill + 0.33
    shell.patch(s, shell.u_at(c.wide * 0.4, -1), 3, ledge, ledge + 0.009, "paint", SEAM, 0.007)
    low = c.sill + 0.08
    if not c.bed and not c.blind:
        u = shell.u_at(c.wide * 0.33, -1)
        shell.patch(s, u, 3, low, (low + 0.065, low + 0.08), "paint", TRIM, 0.005)
    if not c.blind and not c.bed:
        u = shell.u_at(c.wide * 0.4, -1)
        shell.patch(s, u - 0.006, u, ledge, shell.levels_at(u)[-1] - 0.004, "paint", SEAM, 0.004)
    # the seam of the hood, and the wiper
    x0, x1 = c.screen[0] - 0.12, shell.half - 0.3
    edge = [
        (x, (0.83 - 0.05 * k) * c.wide / 2)
        for k, x in ((k / 5, x0 + (x1 - x0) * k / 5) for k in range(6))
    ]
    ribbon(s, [(x, y, shell.height(x, y) + 0.007) for x, y in edge], 0.009, "paint", SEAM)
    y = c.base * 0.72  # the wiper, on the foot of the windscreen
    a, b = np.array(cabin.spot(0, 0.08, 0.02)), np.array(cabin.spot(1, 0.09, 0.02))
    ribbon(s, [a, b, a + (b - a) * y / b[1] - (0.03, 0, 0)], 0.014, "paint", TRIM)
    if c.blind:
        van_doors(s, c, cabin)
        u, top = shell.u_at(0.006, -1), shell.levels_at(3)[-1]
        shell.patch(s, u, 3, ledge, top - 0.004, "paint", SEAM, 0.004)
    if c.rails:
        xs = np.linspace(*c.rails, 5)
        s.tube(
            [
                (x, c.top * 0.9, cabin.top_z(x, c.top * 0.9) + (0.045 if 0 < i < 4 else 0))
                for i, x in enumerate(xs)
            ],
            0.016,
            "paint",
            "#4a4d50",
            4,
        )


def car(s, lod, c):
    """Both halves of the car, its wheels, and what stands on the middle line."""
    shell = Shell(c, lod)
    cabin = Cabin(c, shell)
    for way in (1, -1):
        with s.move(scale=(1, way, 1)):
            shell.draw(s)
            shell.cover(s, cabin.hides)
            cabin.draw(s)
            for x in c.axles:
                wheel(s, c, x, lod)
            fittings(s, c, shell, cabin, lod)


def solid(c):
    return (-c.long / 2, -c.wide / 2, c.long / 2, c.wide / 2, round(max(z for _, z in c.roof), 2))


SEDAN = Car(
    long=4.9,
    wide=1.84,
    axles=(1.5, -1.325),
    wheel=0.335,
    deck=[
        (2.45, 0.74),
        (2.2, 0.81),
        (1.5, 0.93),
        (0.95, 1.0),
        (0, 1.0),
        (-1.3, 1.045),
        (-2.0, 1.075),
        (-2.45, 1.05),
    ],
    roof=[(0.3, 1.36), (0.1, 1.405), (-0.3, 1.45), (-0.8, 1.425), (-1.3, 1.335)],
    screen=(1.02, 0.18),
    rear=(-1.98, -1.22),
    side=[
        (0.72, -0.02, "g", 2),
        (0.2, -0.16, "g", 0),
        (-0.22, -0.26, "post", 1),
        (-0.31, -0.35, "g", 1),
        (-0.8, -0.72, "g", 0),
        (-1.33, -0.93, "body", 2),
        (-1.66, -0.97, "body", 2),
    ],
    base=0.80,
    top=0.575,
    doors=[0.86, -0.27, -1.2],
    handles=[-0.05, -1.02],
    lamps=(0.5, 1.8, 0.6, 0.71, 0.67, 0.79),
    tails=(0.4, -2.08, 0.81, 0.95, 0.82, 0.95),
    grille=(0.47, 0.54, 0.68),
    intake=(0.62, 0.235, 0.4),
    plates=(0.46, 0.73),
)
HATCH = Car(
    long=4.35,
    wide=1.79,
    axles=(1.33, -1.31),
    wheel=0.325,
    deck=[
        (2.175, 0.76),
        (1.95, 0.84),
        (1.33, 0.95),
        (0.9, 1.0),
        (0, 1.0),
        (-1.3, 1.03),
        (-2.175, 1.04),
    ],
    roof=[(0.4, 1.38), (0.15, 1.43), (-0.3, 1.465), (-1.0, 1.445), (-1.7, 1.375)],
    screen=(0.95, 0.2),
    rear=(-2.03, -1.66),
    side=[
        (0.68, 0.02, "g", 2),
        (0.2, -0.12, "g", 0),
        (-0.22, -0.25, "post", 1),
        (-0.31, -0.34, "g", 1),
        (-0.8, -0.78, "g", 0),
        (-1.3, -1.2, "body", 2),
        (-1.86, -1.52, "body", 2),
    ],
    base=0.78,
    top=0.575,
    doors=[0.76, -0.27, -1.1],
    handles=[-0.06, -0.94],
    nose=(0.7, 2.6),
    tail=(0.45, 3.0),
    lip=0.06,
    glass_top=(0.93, 0.87, 0.84),
    rear_glass=0.08,
    lamps=(0.5, 1.6, 0.64, 0.75, 0.71, 0.84),
    tails=(0.46, -1.86, 0.78, 0.93, 0.78, 0.94),
    grille=(0.47, 0.62, 0.7),
    intake=(0.6, 0.235, 0.43),
    plates=(0.51, 0.7),
)
CROSSOVER = Car(
    long=4.6,
    wide=1.855,
    axles=(1.36, -1.33),
    wheel=0.362,
    sill=0.25,
    clad=0.055,
    deck=[
        (2.3, 0.92),
        (2.1, 0.99),
        (1.36, 1.085),
        (0.95, 1.13),
        (0, 1.12),
        (-1.3, 1.16),
        (-2.3, 1.16),
    ],
    roof=[(0.5, 1.59), (0.25, 1.645), (-0.3, 1.68), (-1.1, 1.665), (-1.9, 1.59)],
    screen=(1.0, 0.34),
    rear=(-2.15, -1.8),
    side=[
        (0.73, 0.16, "g", 2),
        (0.25, 0.0, "g", 0),
        (-0.2, -0.22, "post", 1),
        (-0.29, -0.31, "g", 1),
        (-0.75, -0.75, "g", 0),
        (-1.42, -1.36, "body", 2),
        (-1.97, -1.66, "body", 2),
    ],
    base=0.815,
    top=0.63,
    doors=[0.76, -0.25, -1.1],
    handles=[-0.03, -0.92],
    drop=0.07,
    nose=(0.66, 2.8),
    tail=(0.42, 3.4),
    lip=0.07,
    glass_top=(0.93, 0.88, 0.84),
    rear_glass=0.09,
    lamps=(0.55, 1.78, 0.8, 0.9, 0.87, 0.97),
    tails=(0.46, -2.0, 0.92, 1.05, 0.92, 1.07),
    grille=(0.5, 0.65, 0.87),
    intake=(0.58, 0.33, 0.47),
    plates=(0.56, 0.83),
    rails=(-1.55, 0.0),
)
SUV = Car(
    long=5.0,
    wide=2.0,
    axles=(1.55, -1.4),
    wheel=0.385,
    sill=0.27,
    clad=0.05,
    deck=[
        (2.5, 1.0),
        (2.3, 1.07),
        (1.55, 1.15),
        (1.05, 1.19),
        (0, 1.18),
        (-1.4, 1.2),
        (-2.5, 1.19),
    ],
    roof=[(0.6, 1.69), (0.35, 1.745), (-0.3, 1.78), (-1.4, 1.77), (-2.25, 1.715)],
    screen=(1.1, 0.42),
    rear=(-2.36, -2.12),
    side=[
        (0.83, 0.24, "g", 2),
        (0.3, 0.05, "g", 0),
        (-0.18, -0.2, "post", 1),
        (-0.28, -0.3, "g", 1),
        (-1.14, -1.13, "post", 0),
        (-1.26, -1.24, "g", 0),
        (-1.98, -1.86, "body", 2),
        (-2.21, -1.99, "body", 2),
    ],
    base=0.88,
    top=0.7,
    doors=[0.86, -0.23, -1.12],
    handles=[0.0, -0.93],
    drop=0.065,
    nose=(0.6, 3.2),
    tail=(0.4, 4.0),
    lip=0.07,
    glass_top=(0.93, 0.88, 0.84),
    rear_glass=0.09,
    lamps=(0.62, 2.06, 0.84, 0.99, 0.88, 1.01),
    tails=(0.62, -2.2, 0.9, 1.1, 0.9, 1.1),
    grille=(0.58, 0.68, 0.95),
    intake=(0.66, 0.34, 0.5),
    plates=(0.59, 0.85),
    rails=(-1.9, 0.05),
    mirror=(0.13, 0.1, 0.09),
)
MINIVAN = Car(
    long=5.15,
    wide=1.99,
    axles=(1.6, -1.45),
    wheel=0.36,
    sill=0.21,
    deck=[
        (2.575, 0.86),
        (2.35, 0.94),
        (1.6, 1.06),
        (1.25, 1.1),
        (0, 1.07),
        (-1.4, 1.09),
        (-2.575, 1.1),
    ],
    roof=[(0.7, 1.6), (0.45, 1.67), (-0.3, 1.74), (-1.4, 1.735), (-2.35, 1.665)],
    screen=(1.42, 0.52),
    rear=(-2.43, -2.18),
    side=[
        (1.13, 0.34, "g", 2),
        (0.5, 0.1, "g", 0),
        (-0.02, -0.08, "post", 1),
        (-0.12, -0.18, "g", 1),
        (-1.12, -1.12, "post", 0),
        (-1.22, -1.22, "g", 0),
        (-2.1, -1.93, "body", 2),
        (-2.28, -2.05, "body", 2),
    ],
    base=0.875,
    top=0.7,
    doors=[0.93, -0.07, -1.16],
    handles=[0.13, -0.24],
    crown=0.05,
    nose=(0.8, 2.6),
    tail=(0.42, 3.8),
    lip=0.06,
    glass_top=(0.93, 0.89, 0.86),
    rear_glass=0.08,
    lamps=(0.55, 1.9, 0.72, 0.83, 0.8, 0.93),
    tails=(0.55, -2.27, 0.86, 1.02, 0.86, 1.02),
    grille=(0.52, 0.56, 0.73),
    intake=(0.66, 0.245, 0.42),
    plates=(0.485, 0.76),
    mirror=(0.13, 0.1, 0.09),
)
PICKUP = Car(
    long=5.89,
    wide=2.03,
    axles=(1.99, -1.69),
    wheel=0.41,
    sill=0.44,
    gap=0.06,
    deck=[
        (2.945, 1.2),
        (2.7, 1.27),
        (2.0, 1.32),
        (1.4, 1.36),
        (0.8, 1.31),
        (-1.1, 1.31),
        (-1.24, 1.42),
        (-2.945, 1.42),
    ],
    roof=[(0.85, 1.83), (0.55, 1.91), (0, 1.955), (-0.7, 1.94), (-1.2, 1.88)],
    screen=(1.36, 0.68),
    rear=(-1.19, -1.1),
    side=[
        (1.12, 0.5, "g", 2),
        (0.6, 0.3, "g", 0),
        (0.09, 0.06, "post", 1),
        (0, -0.03, "g", 1),
        (-0.5, -0.5, "g", 0),
        (-0.98, -0.9, "body", 2),
        (-1.1, -1.01, "body", 2),
    ],
    base=0.885,
    top=0.7,
    doors=[1.13, 0.05, -0.92, -1.22],
    handles=[0.27, -0.72],
    drop=0.05,
    nose=(0.42, 4.0),
    tail=(0.12, 5.0),
    glass_top=(0.93, 0.88, 0.88),
    rear_glass=0.05,
    lamps=(0.66, 2.66, 0.92, 1.15, 0.94, 1.16),
    tails=(0.82, -2.8, 0.92, 1.265, 0.92, 1.265),
    grille=(0.63, 0.82, 1.15),
    intake=(0.7, 0.475, 0.6),
    plates=(0.7, 0.64),
    crown=0.045,
    bed=(-1.26, -2.86, 0.83, 0.92),
    mirror=(0.14, 0.1, 0.12),
)
VAN = Car(
    long=5.98,
    wide=2.06,
    axles=(1.99, -1.76),
    wheel=0.35,
    sill=0.27,
    clad=0.03,
    deck=[(2.99, 0.98), (2.8, 1.08), (2.45, 1.2), (2.1, 1.27), (1.2, 1.27), (-2.99, 1.27)],
    roof=[(1.5, 2.17), (1.25, 2.33), (0.85, 2.49), (0.3, 2.55), (-2.7, 2.55), (-2.95, 2.52)],
    screen=(2.32, 1.4),
    rear=(-2.89, -2.83),
    side=[
        (2.02, 1.16, "g", 2),
        (1.55, 0.95, "g", 0),
        (0.92, 0.75, "body", 2),
        (0.86, 0.72, "seam", 0),
        (0.852, 0.712, "body", 0),
        (-0.44, -0.44, "seam", 0),
        (-0.448, -0.448, "body", 0),
        (-2.74, -2.68, "body", 2),
    ],
    base=0.975,
    top=0.875,
    doors=[1.8, 0.86, -0.44],
    handles=[1.02, 0.7],
    drop=0.045,
    crown=0.09,
    bend=5,
    nose=(0.6, 2.8),
    tail=(0.16, 5.0),
    glass_top=(0.88, 0.67, 0.9),
    blind=True,
    steel=True,
    lamps=(0.66, 2.42, 0.86, 1.02, 0.94, 1.16),
    tails=(0.88, -2.85, 0.85, 1.25, 0.85, 1.25),
    grille=(0.6, 0.72, 0.95),
    intake=(0.72, 0.36, 0.52),
    plates=(0.61, 0.78),
    mirror=(0.12, 0.1, 0.17),
)


@prop("car_sedan", most=MOST, solid=solid(SEDAN), reach=320)
def car_sedan(s, lod):
    """A midsize sedan, 4.90 x 1.84 x 1.45 m on a wheelbase of 2.825 m, the class of the Camry."""
    car(s, lod, SEDAN)


@prop("car_hatch", most=MOST, solid=solid(HATCH), reach=320)
def car_hatch(s, lod):
    """A compact hatchback, 4.35 x 1.79 x 1.47 m on a wheelbase of 2.64 m, the class of the Golf."""
    car(s, lod, HATCH)


@prop("car_crossover", most=MOST, solid=solid(CROSSOVER), reach=320)
def car_crossover(s, lod):
    """A compact crossover, 4.60 x 1.86 x 1.68 m on a wheelbase of 2.69 m, the class of the RAV4."""
    car(s, lod, CROSSOVER)


@prop("car_suv", most=MOST, solid=solid(SUV), reach=320)
def car_suv(s, lod):
    """A three row SUV, 5.00 x 2.00 x 1.78 m on a wheelbase of 2.95 m, the class of the Explorer."""
    car(s, lod, SUV)


@prop("car_minivan", most=MOST, solid=solid(MINIVAN), reach=320)
def car_minivan(s, lod):
    """A minivan, 5.15 x 1.99 x 1.74 m on a wheelbase of 3.05 m, the class of the Sienna."""
    car(s, lod, MINIVAN)


@prop("car_pickup", most=MOST, solid=solid(PICKUP), reach=320)
def car_pickup(s, lod):
    """A crew cab pickup with a short bed, 5.89 x 2.03 x 1.96 m on a wheelbase of 3.68 m,
    the class of the F-150."""
    car(s, lod, PICKUP)


@prop("car_van", most=MOST, solid=solid(VAN), reach=320)
def car_van(s, lod):
    """A delivery van with a raised roof, 5.98 x 2.06 x 2.55 m on a wheelbase of 3.75 m,
    the class of the Transit."""
    car(s, lod, VAN)
