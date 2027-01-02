"""Sacred Heart Rectory: two storeys and a half under a gambrel whose gables are clipped (a
jerkinhead). The nomination of the Green (1977) tells the roof's form, the storeys and the bays; the
aerial shows the break in the slope with the clipped end over it. The rest is in its look.
The pale stones beside the windows and the band over the basement were seen in the street in October
2026. UNVERIFIED: the height of the eaves and of the break, the size of the stones."""

from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

ID = "1126027210"


class Clipped(houses.Part):
    """A gambrel along x; over the break the roof slopes to the ends too."""

    def upper(self):
        """The run of the lower slope, the height of the break, the slope over it."""
        half = (self.y1 - self.y0) / 2
        (a, h), high = houses.BREAK, self.rise * half
        return a * half, high * h, high * (1 - h) / (half * (1 - a))

    def z(self, x, y):
        _, knee, slope = self.upper()
        return min(super().z(x, y), self.low + knee + slope * min(x - self.x0, self.x1 - x))

    def ridge(self, a, b):
        return None if abs(b[1] - a[1]) < 0.05 else (a[0], (self.y0 + self.y1) / 2)

    def planes(self):
        k, my = self.upper()[0], (self.y0 + self.y1) / 2
        x0, x1, s, n = self.x0, self.x1, self.y0 + k, self.y1 - k
        e, f = (x0 + my - s, my), (x1 - my + s, my)
        return [[(x0, self.y0), (x1, self.y0), (x1, s), (x0, s)],
                [(x0, n), (x1, n), (x1, self.y1), (x0, self.y1)],
                [(x0, s), (x1, s), f, e], [(x1, n), (x0, n), e, f],
                [(x0, n), (x0, s), e], [(x1, s), (x1, n), f]]  # fmt: skip


def stones(kit):
    """The kit's frame of a window, and stones long and short by turns up both its sides."""

    def casing(w, a, b, c, d, arch, kind, *rest):
        kit(w, a, b, c, d, arch, kind, *rest)
        if kind in sides.DOORS:
            return
        n = max(3, round((d - c + 0.3) / 0.3))
        for k in range(n):
            z0, z1 = (c - 0.12 + (d - c + 0.32) * j / n for j in (k, k + 1))
            wide = 0.2 if k % 2 else 0.36
            for s0, s1 in ((a - wide, a), (b, b + wide)):
                w.flat(s0, s1, z0 + 0.01, z1 - 0.01, "sill", 0.02)

    return casing


def gable_stones(kit):
    """The same stones for the windows laid on a gable, which the kit draws without `casing`; the
    dormers (narrow walls) have none."""

    def flat_window(w, s, z0, wide, tall, look, kind="sash", *rest, **more):
        kit(w, s, z0, wide, tall, look, kind, *rest, **more)
        if w.len > 5:
            a, b = s - wide / 2 - 0.1, s + wide / 2 + 0.1
            stones(lambda *_: None)(w, a, b, z0, z0 + tall, False, kind)

    return flat_window


def build(m, p):
    known = looks.table(Path(__file__).parents[1])[ID]
    row = next(q for q in p.d["buildings"] if q["id"] == ID)
    if "says" not in row:
        row = looks.shaped(row, known, 1902)
    road = p.shape("road")
    home = houses.House(
        m, row, looks.home_mats(row, known), p.z, lambda x, y: road.distance(Point(x, y))
    )
    home.main.__class__ = Clipped
    with m.inferred(looks.guessed(row, known).__contains__):
        kit = sides.casing, sides.flat_window
        sides.casing, sides.flat_window = stones(kit[0]), gable_stones(kit[1])
        try:
            home.build(2)
        finally:
            sides.casing, sides.flat_window = kit
    for s in houses.SIDES:
        a, b = home.main.side(s)
        w = Wall(m, home.xy(*a), home.xy(*b), home.mats)
        z = home.low + home.base
        w.slab(0, w.len, z - 0.22, z, 0.06, "sill")
        if s == "w":  # six small windows of the basement in a light band
            w.slab(0, w.len, z - 1.05, z - 0.95, 0.05, "sill")
            for k in range(6):
                at = w.len * (0.09 + 0.86 * k / 5)
                if abs(at / w.len - 0.62) > 0.08:  # the stair stands before the door
                    w.slab(at - 0.52, at + 0.52, z - 0.98, z - 0.22, 0.04, "sill")
                    w.flat(at - 0.4, at + 0.4, z - 0.9, z - 0.3, "glass", 0.045)
