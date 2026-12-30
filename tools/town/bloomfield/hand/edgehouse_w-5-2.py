"""The Victorian house at the west edge of the town, south of Winsor Place. The plan stops at the
edge and holds only its flat rear wing; the scan of 2023 goes on and shows the whole house: two
ridges that cross, a gable to each side and the porch along its front. The look
(looks/-5_-2.json) has all its roofs; this module says how much ground they cover, so that the
plain body of the far country stays out. It also draws what a look cannot say: the wall under the
eaves of the higher wing on the right, and the white fretwork in the gables.
UNVERIFIED: the ground west of the edge, on which the front stands; the pattern of the fretwork."""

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
    home = House(m, row, looks.home_mats(row, look), p.z,
                 lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(row, look).__contains__):
        home.build(2)
    wing = next(q for q in home.solids if home.wing(q))
    side_walls(home, wing)
    with m.inferred():
        fretwork(home, home.main, "e")
        fretwork(home, wing, "n")
        fretwork(home, next(q for q in home.solids if q.kind == "ridge_y" and q is not wing), "s")
