"""The pictures on the leaf cards of the bed plants, drawn by code: a twig of broad leaves and a
flat conifer spray. Each is a tone picture (the plant's material gives the colour) and a coverage
picture, square, their first row at the foot of the twig, as Blender keeps its pixels.
"""

import math

import numpy as np

SIZE = 512
CARDS = ("twig", "spray")


class _Sheet:
    """A picture in the unit square: `tone` (n, n, 3) and `cover` (n, n), row 0 at y = 0."""

    def __init__(self, n):
        self.n = n
        self.tone, self.cover = np.full((n, n, 3), 0.72, "f4"), np.zeros((n, n), "f4")

    def patch(self, x0, y0, x1, y1):
        """The pixels in a box: their slices and the coordinates of their middles."""
        n = self.n
        i0, i1 = max(0, int(y0 * n) - 1), min(n, int(y1 * n) + 2)
        j0, j1 = max(0, int(x0 * n) - 1), min(n, int(x1 * n) + 2)
        y, x = np.mgrid[i0:i1, j0:j1].astype("f4")
        return (slice(i0, i1), slice(j0, j1)), (x + 0.5) / n, (y + 0.5) / n

    def lay(self, at, mask, tone):
        """Paint `tone` (broadcast to rgb) over the pixels `at` where `mask` is."""
        k = mask[..., None]
        self.tone[at] = self.tone[at] * (1 - k) + tone * k
        self.cover[at] = np.maximum(self.cover[at], mask)

    def shade(self, at, mask):
        self.tone[at] *= 1 - mask[..., None]

    def leaf(self, x, y, angle, long, wide, light, warm):
        """One pointed leaf from its foot (x, y) toward `angle`, `light` its tone; it shades what
        lies under it."""
        c, s = math.cos(angle), math.sin(angle)
        tx, ty, r = x + long * c, y + long * s, 0.7 * wide
        at, X, Y = self.patch(min(x, tx) - r, min(y, ty) - r, max(x, tx) + r, max(y, ty) + r)
        u, v = ((X - x) * c + (Y - y) * s) / long, (-(X - x) * s + (Y - y) * c)
        inside = np.clip(u, 0.0, 1.0)
        half = wide / 2 * np.clip(np.sin(math.pi * inside**0.8), 0, 1) ** 0.85
        off = np.where((u < 0) | (u > 1), 1.0, np.abs(v) - half)
        px = 1.0 / self.n
        self.shade(at, 0.5 * np.clip(1 - np.maximum(off, 0.0) / 0.03, 0, 1) * (self.cover[at] > 0))
        vein = np.clip(1 - np.abs(v) / (0.010 * (1.2 - inside)), 0, 1)
        side = np.clip(1 - np.abs(((inside * 7 - np.abs(v) / wide * 3) % 1.0) - 0.5) / 0.09, 0, 1)
        tone = light * (1 + 0.1 * np.sign(v) * 0.6 + 0.16 * vein + 0.06 * side - 0.1 * (1 - inside))
        rgb = tone[..., None] * np.array([1 + 0.09 * warm, 1.0, 1 - 0.12 * warm], "f4")
        self.lay(at, np.clip(0.5 - off / px, 0, 1), rgb)

    def line(self, x0, y0, x1, y1, wide, light, warm=0.0):
        """A round-ended stroke: a stem, a needle."""
        r = wide / 2
        box = min(x0, x1) - r, min(y0, y1) - r, max(x0, x1) + r, max(y0, y1) + r
        at, X, Y = self.patch(*box)
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((X - x0) * dx + (Y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        off = np.hypot(X - x0 - t * dx, Y - y0 - t * dy) - r * (1 - 0.45 * t)
        rgb = (light * (0.86 + 0.28 * t))[..., None] * np.array([1 + warm, 1.0, 1 - warm], "f4")
        self.lay(at, np.clip(0.5 - off * self.n, 0, 1), rgb)


def twig(n=SIZE):
    """A stem with some twenty broad leaves in two layers."""
    s, rnd = _Sheet(n), np.random.default_rng(11)

    def stem(t):
        return 0.5 + 0.03 * math.sin(3.0 * t), 0.13 + 0.63 * t

    for layer, count, light in ((0, 9, 0.62), (1, 12, 0.95)):
        for i in range(count):
            t = 0.02 + 0.93 * i / (count - 1)
            x, y = stem(t)
            turn = math.radians(74 - 34 * t + (16 if layer == 0 else 0) + rnd.uniform(-9, 9))
            side = 1 if (i + layer) % 2 else -1
            long = (0.42 - 0.12 * t) * rnd.uniform(0.92, 1.06)
            tone = light * rnd.uniform(0.86, 1.06)
            s.leaf(x, y, math.pi / 2 + side * turn, long, 0.5 * long, tone, rnd.uniform(-0.4, 1))
    s.line(0.5, 0.0, *stem(0), 0.013, 0.5, 0.1)
    for k in range(12):
        s.line(*stem(k / 12), *stem((k + 1) / 12), 0.011 * (1.2 - k / 12), 0.5, 0.1)
    x, y = stem(0.94)
    s.leaf(x, y, math.radians(94), 0.27, 0.13, 1.02, 0.6)
    return s.tone, s.cover


def spray(n=SIZE):
    """A flat conifer spray: side shoots off one stem, needles on both sides of each."""
    s, rnd = _Sheet(n), np.random.default_rng(5)

    def needles(x0, y0, x1, y1, long, light):
        run, a = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
        for k in range(int(run / 0.01)):
            t = k * 0.01 / run
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for side in (1, -1):
                b = a + side * math.radians(rnd.uniform(38, 60))
                r = long * rnd.uniform(0.8, 1.1) * (1 - 0.35 * t)
                tone, warm = light * rnd.uniform(0.75, 1.08), rnd.uniform(-0.04, 0.05)
                s.line(x, y, x + r * math.cos(b), y + r * math.sin(b), 0.013, tone, warm)

    for i in range(20):
        t, side = 0.04 + 0.86 * i / 19, 1 if i % 2 else -1
        y, a = 0.1 + 0.74 * t, math.pi / 2 + side * math.radians(62 - 24 * t)
        long = 0.50 * (1 - 0.68 * t) * rnd.uniform(0.9, 1.05)
        x1, y1 = 0.5 + long * math.cos(a), y + long * math.sin(a)
        needles(0.5, y, x1, y1, 0.062, 0.92)
        s.line(0.5, y, x1, y1, 0.008, 0.5, 0.12)
    needles(0.5, 0.06, 0.5, 0.9, 0.066, 1.0)
    s.line(0.5, 0.0, 0.5, 0.9, 0.014, 0.45, 0.15)
    return s.tone, s.cover


def card(kind, n=SIZE):
    """(tone, cover) of one card, the tone under the gaps filled with the mean tone of what is
    covered, so that a smaller copy of the picture gets no dark rims."""
    tone, cover = {"twig": twig, "spray": spray}[kind](n)
    mean = (tone * cover[..., None]).sum((0, 1)) / cover.sum()
    tone = np.where(cover[..., None] > 0.02, tone, mean)
    return np.clip(tone, 0, 1.0), np.clip(cover, 0, 1)
