"""The towers of Bloomfield, which the plan's roofs cannot hold. Where each stands, how wide it is
at each height and how high it goes is from the 2023 scan; the forms and colours are from
photographs (looks.json `src`), and what they do not show is marked UNVERIFIED."""

import math

from forms import front, mansard, openings, ring, turned
from franklin import sides

GLASS = ("glass", "window", "#2b3640")
DARK = ("metal", "louvre", "#3b3f40")


def stone(colour):
    return ("limestone", "stone_" + colour[1:], colour)


class Tower:
    """Heights over the ground at the foot of one building, places in the frame of its plan."""

    def __init__(self, m, row, at):
        self.m, self.low = m, row["low"]
        (ux, uy), (x, y) = row["turn"], row["at"]
        self.c = (x + ux * at[0] - uy * at[1], y + uy * at[0] + ux * at[1])
        self.turn = math.atan2(uy, ux)

    def square(self, profile, mat):
        """`profile`: (half the width, height), from below to above."""
        rows = [(h * math.sqrt(2), z + self.low) for h, z in profile]
        turned(self.m, self.c, rows, mat, 4, self.turn + math.pi / 4)

    def round(self, profile, mat, n=24):
        turned(self.m, self.c, [(r, z + self.low) for r, z in profile], mat, n, self.turn)

    def louvres(self, half, z0, z1, share, mat=DARK):
        openings(self.m, self.c, half * math.sqrt(2), 4, z0 + self.low, z1 + self.low, share, mat,
                 self.turn + math.pi / 4)  # fmt: skip

    def holes(self, r, z0, z1, share, mat=DARK, n=24, every=1):
        openings(self.m, self.c, r, n, z0 + self.low, z1 + self.low, share, mat, self.turn,
                 every=every)  # fmt: skip

    def posts(self, r, n, half, z0, z1, mat, turn=0.0):
        for x, y in ring(self.c, r, n, self.turn + turn):
            d = math.dist((x, y), self.c)
            u = ((x - self.c[0]) / d, (y - self.c[1]) / d)
            self.m.box((x, y), u, half, z0 + self.low, z1 + self.low, mat, bottom=True)


def presbyterian(m, row):
    """The church at the head of the green: a stone tower and a white steeple in three stages."""
    t, white = Tower(m, row, (13.2, 2.9)), ("", "steeple_white", "#ece9e0")
    t.square([(3.25, -0.6), (3.25, 23.4)], stone("#7e4a3c"))
    t.square([(3.25, 23.4), (3.55, 23.6), (3.55, 24.1), (3.3, 24.1), (3.3, 24.9), (2.6, 24.9),
              (2.6, 29.4), (2.9, 29.6), (2.9, 30.0), (2.2, 30.2)], white)  # fmt: skip
    with m.inferred():
        t.louvres(3.25, 18.6, 21.8, 0.32)
        t.louvres(3.25, 7.6, 10.4, 0.28, GLASS)
        t.louvres(2.6, 25.6, 28.8, 0.4)
        high = [(2.25, 30.1), (2.25, 33.9), (2.5, 34.1), (2.5, 34.4), (1.7, 35.4), (0.55, 36.6),
                (0.12, 38.0), (0.0, 38.0)]  # fmt: skip
        eighth = t.turn + math.pi / 8
        turned(m, t.c, [(r, t.low + z) for r, z in high], white, 8, eighth)
        openings(m, t.c, 2.25, 8, t.low + 30.8, t.low + 33.3, 0.5, DARK, eighth)


def arts(m, row):
    """Westminster Arts Center: a round tower with an open belfry under a red cone."""
    t, wall, trim = Tower(m, row, (4.2, 7.5)), stone("#9a7358"), stone("#8a6a52")
    t.round([(2.9, -0.6), (2.8, 15.8)], wall)
    t.round([(2.8, 15.8), (3.0, 16.0), (3.0, 16.5), (0.0, 16.5)], trim)
    t.round([(1.5, 16.5), (1.5, 20.4)], ("limestone", "belfry_shade", "#4a3a30"), 16)
    t.posts(2.6, 12, (0.2, 0.2), 16.5, 20.4, trim)
    t.round([(0.0, 20.4), (2.95, 20.4), (2.95, 21.6), (3.1, 21.8), (3.1, 22.1)], wall)
    t.round([(3.1, 22.1), (2.05, 24.4), (1.4, 27.0), (0.75, 29.6), (0.1, 32.6), (0.0, 32.6)],
            ("rooftile", "roof_7a483e", "#7a483e"))  # fmt: skip
    with m.inferred():
        for z in (4.0, 8.2, 12.4):
            t.holes(2.86, z, z + 1.7, 0.6, GLASS, every=6)


def methodist(m, row):
    """Park United Methodist Church: a square tower with a pinnacle on each corner."""
    t, wall = Tower(m, row, (53.05, 18.0)), stone("#a39a8a")
    t.square([(3.05, -0.6), (3.05, 22.6), (2.75, 22.6), (2.75, 21.9), (0.0, 21.9)], wall)
    t.posts(2.95 * math.sqrt(2), 4, (0.55, 0.55), -0.6, 23.4, wall, math.pi / 4)
    for x, y in ring(t.c, 2.95 * math.sqrt(2), 4, t.turn + math.pi / 4):
        turned(m, (x, y), [(0.6, t.low + 23.4), (0.0, t.low + 25.4)], wall, 4, t.turn)
    with m.inferred():
        t.louvres(3.05, 14.6, 20.4, 0.36)
        t.louvres(3.05, 6.2, 10.2, 0.24, GLASS)


def franklin(m, row):
    """The round corner of the residence hall at the green: shops, three floors of glass between
    brick piers, and a wide cream disc on brackets."""
    t = Tower(m, row | {"turn": [1, 0], "at": [24.2, -191.4]}, (0, 0))
    cream, brick, n, r = stone("#e6dcc0"), ("brick", "wall_a65b45", "#a65b45"), 20, 6.5
    t.round([(r, -0.6), (r, 4.3), (r + 0.3, 4.4), (r + 0.3, 4.8), (r, 4.9)], cream, n)
    t.round([(r, 4.9), (r, 11.3)], brick, n)
    t.round([(r, 11.3), (r + 0.35, 11.35), (r + 0.35, 11.7), (r, 11.75)], cream, n)
    t.round([(r, 11.75), (r, 14.0)], brick, n)
    t.round([(r, 14.0), (r, 14.6), (r + 1.2, 15.5), (r + 1.2, 16.0), (r + 0.9, 16.0), (0.0, 15.7)],
            cream, n)  # fmt: skip
    for z0, z1, share in ((0.5, 3.7, 0.72), (5.3, 11.1, 0.7), (11.9, 13.4, 0.7)):
        t.holes(r, z0, z1, share, GLASS, n)
    for z in (7.2, 9.2):  # the frames between the panes
        t.holes(r + 0.03, z, z + 0.16, 0.7, ("metal", "trim_f0efe9", "#f0efe9"), n)
    t.posts(r + 0.45, 14, (0.45, 0.12), 14.2, 15.05, cream)
    sides(m, row)


def wall_of(row, west, at, wide):
    """A stretch `wide` metres long of the building's west wall, its middle `at` along it."""
    a, b = west
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    s = at * d - wide / 2
    return (a[0] + u[0] * s, a[1] + u[1] * s), (a[0] + u[0] * (s + wide), a[1] + u[1] * (s + wide))


def knox(m, row):
    """Six columns two floors high, under the cornice. UNVERIFIED: how far they stand out."""
    a, b = wall_of(row, row["body"][0][0][:2], 0.5, 15.0)
    pale, low = stone("#d8d2c4"), row["low"]
    m.prism([a, (a[0] - 2.1, a[1] + 0.2), (b[0] - 2.1, b[1] + 0.2), b], low - 0.8, low + 1.5, pale,
            False, True)  # fmt: skip
    front(m, a, b, 1.9, low + 1.5, low + 10.6, 0, 6, 0.42, (pale, pale, pale, pale))


def seibert(m, row):
    """The slate roof storey with its white dormers, and the iron porch before the west door."""
    ring_, low = row["body"][0][0], row["low"]
    white, iron = ("wood", "trim_ece8dc", "#ece8dc"), ("metal", "trim_2e3331", "#2e3331")
    slate = ("shingle", "roof_4a4d52", "#4a4d52")
    d = 0.35  # the cornice under the slates
    (x0, y0), (x1, y1) = ring_[0], ring_[2]
    c = ((x0 + x1) / 2, (y0 + y1) / 2)
    wide = [(c[0] + (x - c[0]) * (1 + d / 8), c[1] + (y - c[1]) * (1 + d / 10)) for x, y in ring_]
    m.prism(wide, low + SEIBERT - 0.1, low + SEIBERT + 0.35, white, True, True)
    mansard(m, ring_, low + SEIBERT + 0.35, low + 15.4, 1.5, (7, 4, 7, 4),
            (slate, white, GLASS, ("roof", "roof_8e8c86", "#8e8c86")))  # fmt: skip
    a, b = wall_of(row, ring_[:2], 0.5, 4.6)
    front(m, a, b, 2.2, low, low + 3.9, 0, 4, 0.08, (iron, iron, iron, iron))


def library(m, row):
    """The four columns of the way in from Broad Street."""
    a, b = wall_of(row, row["body"][0][0][:2], 0.5, 9.0)
    pale, low = stone("#eeeae0"), row["low"]
    front(m, a, b, 1.6, low + 0.3, low + 6.6, 0, 4, 0.36, (pale, pale, pale, pale))


SEIBERT = 11.4  # looks.json `top`: where Seibert Hall's slates begin
TOWERS = {"1071175226": presbyterian, "1288160285": arts, "1289161184": methodist,
          "786595789": franklin, "786595795": knox, "786595794": seibert,
          "1071175227": library}  # fmt: skip


def build(m, p):
    for row in p.d["buildings"]:
        if row["id"] in TOWERS:
            TOWERS[row["id"]](m, {"turn": [1, 0], "at": [0, 0]} | row)
