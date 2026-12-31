"""The Victorian house at the west edge of the town, south of Winsor Place. The plan stops at the
edge and holds only its flat rear wing; the scan of 2023 goes on and shows the whole house: two
ridges that cross, a gable to each side and the porch along its front. The look
(looks/-5_-2.json) has all its roofs; this module says how much ground they cover, so that the
plain body of the far country stays out. It also draws what a look cannot say: the wall under the
eaves of the higher wing on the right, the white fretwork in the gables, two slim chimneys of
orange-brown brick and the wooden deck on two levels behind it (seen from the air, October 2026).
UNVERIFIED: the ground west of the edge, on which the front stands; the pattern of the fretwork;
the size of the deck."""

import math
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

ID = "s-716_-197"
AT, TURN = (-709.34, -195.82), (-0.80571, 0.59231)  # as in the plan
GROUND = ((1.4, 1.4), (10.8, 1.4), (10.8, 0.8), (19, 0.8), (19, 14.8), (7.4, 14.8), (7.4, 9),
          (1.4, 9))  # fmt: skip


def footprint():
    (x, y), (u, v) = AT, TURN
    return Polygon([(x + u * a - v * b, y + v * a + u * b) for a, b in GROUND])


class House(houses.House):
    """The wing on the right has two floors like the house, though its eaves are higher."""

    def wing(self, p):
        return p.y0 > self.main.y0 and p is not self.main and p.kind == "ridge_y"

    def floors(self, p):
        return 2 if self.wing(p) else super().floors(p)

    def storey(self, p):
        return super().storey(None if p and self.wing(p) else p)

    def chimney(self, x, y, top, mat=None):
        """Slim: 0.6 by 0.5 m."""
        p = max((p for p in self.solids if p.x0 <= x <= p.x1 and p.y0 <= y <= p.y1),
                key=lambda p: p.z(x, y))  # fmt: skip
        self.m.box(self.xy(x, y), self.u, (0.3, 0.25), self.low + p.z(x, y) - 0.5, self.low + top,
                   mat or self.mats["chimney"])  # fmt: skip


def deck(h):
    """Two platforms of boards behind the flat wing, the lower one a step out into the yard."""
    wood = looks.paint("#8a7862", "wood")
    x, high = min(p.side("w")[0][0] for p in h.solids), h.low + h.base - 0.15
    ground = h.ground(*h.xy(x - 1.5, 4.0))
    for x0, x1, y0, y1, z in ((x - 1.9, x, 1.6, 8.6, high),
                              (x - 3.3, x - 1.9, 2.6, 7.6, (high + ground) / 2)):  # fmt: skip
        ring = [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        h.m.prism(ring, ground - 0.3, z, wood)
    for k in range(1, 3):  # steps from the one to the other and down to the yard
        for far, top, low in ((x - 1.9, high, (high + ground) / 2),
                              (x - 3.3, (high + ground) / 2, ground)):  # fmt: skip
            c = h.xy(far - 0.28 * (k - 0.5), 5.1)
            h.m.box(c, h.v, (0.7, 0.14), ground - 0.3, top - (top - low) * k / 3, wood)


def side_walls(h, wing):
    """From the slope of the main roof up to the higher eaves of the wing, on both sides."""
    q = h.main
    y0, y1 = q.y1 - (wing.low - q.low) / q.rise - 0.2, q.y1
    for x, way in ((wing.x0 + wing.over["w"], -1), (wing.x1 - wing.over["e"], 1)):
        ring = [(x, y0, q.z(x, y0) - 0.1), (x, y1, q.low - 0.1), (x, y1, wing.low),
                (x, y0, wing.low)]  # fmt: skip
        h.face(ring if way > 0 else ring[::-1], "wall")


def fretwork(h, p, s):
    """A tie across the top of a gable with a ring and thin bars over it, white."""
    a, b = p.side(s, inset=False)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    c, half, top = w.len / 2, min(1.35, 0.3 * w.len), h.low + p.top() - 0.4
    z = top - half * p.rise
    w.slab(c - half - 0.1, c + half + 0.1, z - 0.1, z, -0.02, "trim", back=-0.09)
    r = min(0.24, half * p.rise * 0.3)
    sides.ring(w, c, z + r + 0.05, r, 0.05, "trim", math.tau, 12, -0.03)
    n = round(half / 0.17)
    for k in range(-n + 1, n):
        t = half * k / n
        if abs(t) > r + 0.08:
            w.slab(c + t - 0.022, c + t + 0.022, z, top - abs(t) * p.rise + 0.05, -0.03, "trim",
                   back=-0.07)  # fmt: skip
        w.slab(c + t - 0.03, c + t + 0.03, z - 0.2, z - 0.1, -0.03, "trim", back=-0.08)


def build(m, p):
    b = next((b for b in p.d["buildings"] if b["id"] == ID), None)
    if b is None or math.dist(b["at"], AT) > 0.1:
        return
    look = looks.table(Path(__file__).parents[1])[ID]
    road = p.shape("road")
    row = looks.shaped({k: v for k, v in b.items() if k != "dormers"}, look)
    mats = looks.home_mats(row, look) | {"chimney": looks.material("brick", "#a5654a")}
    home = House(m, row, mats, p.z,
                 lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, look).__contains__):
        home.build(2)
    wing = next(q for q in home.solids if home.wing(q))
    side_walls(home, wing)
    with m.inferred():
        deck(home)
        fretwork(home, home.main, "e")
        fretwork(home, wing, "n")
        fretwork(home, next(q for q in home.solids if q.kind == "ridge_y" and q is not wing), "s")
