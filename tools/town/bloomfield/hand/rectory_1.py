"""Sacred Heart Rectory: two storeys and a half under a gambrel whose gables are clipped (a
jerkinhead). The nomination of the Green (1977) tells the roof's form, the storeys and the bays; the
aerial shows the break in the slope with the clipped end over it. The rest is in its look.
UNVERIFIED: the height of the eaves and of the break."""

from pathlib import Path

import houses
import looks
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
        home.build(2)
