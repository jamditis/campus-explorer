"""The towers of Bloomfield, which the plan's roofs cannot hold. Where each stands, how wide it is
at each height and how high it goes is from the 2023 scan; the forms and colours are from
photographs (looks.json `src`), and what they do not show is marked UNVERIFIED."""

import math

from facade import Wall
from forms import front, openings, ring, turned
from franklin import sides
from shapely.geometry import Point, Polygon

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


def arts(m, row):
    """Westminster Arts Center: a round tower with an open belfry under a red cone."""
    t, wall, trim = (
        Tower(m, row, (4.2, 7.5)),
        ("square_block", "wall_limestone_8e705b", "#8e705b"),
        stone("#7c6250"),
    )
    t.round([(2.9, -0.6), (2.8, 15.8)], wall)
    t.round([(2.8, 15.8), (3.0, 16.0), (3.0, 16.5), (0.0, 16.5)], trim)
    t.round([(1.5, 16.5), (1.5, 20.4)], ("limestone", "belfry_shade", "#4a3a30"), 16)
    t.posts(2.6, 12, (0.2, 0.2), 16.5, 20.4, trim)
    for z in (17.5, 19.0):  # the stone lattice of the belfry
        t.round([(2.42, z), (2.78, z), (2.78, z + 0.18), (2.42, z + 0.18)], trim)
    t.round([(0.0, 20.4), (2.95, 20.4), (2.95, 21.6), (3.1, 21.8), (3.1, 22.1)], wall)
    t.round([(3.1, 22.1), (2.05, 24.4), (1.4, 27.0), (0.75, 29.6), (0.1, 32.6), (0.0, 32.6)],
            ("shingle", "roof_8a5246", "#8a5246"))  # fmt: skip
    with m.inferred():
        t.holes(2.9, 7.2, 10.2, 0.75, GLASS, every=6)
        t.holes(2.86, 11.6, 14.6, 0.5, GLASS, every=3)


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


def portico(m, row, y0, y1, eaves, rise, count, wall=0.35):
    """A white pillared porch with a gable before a house's west door, in the frame of its parts.
    UNVERIFIED: how far it stands out. Returns the ground before the door."""
    (x, y), (ux, uy), low = row["at"], row["turn"], row["low"]
    at = lambda a, b: (x + ux * a - uy * b, y + uy * a + ux * b)  # noqa: E731
    white, step = ("wood", "trim_f2efe6", "#f2efe6"), stone("#b5afa2")
    wide, out = y1 - y0, 1.25
    m.prism([at(-out, y0), at(wall, y0), at(wall, y1), at(-out, y1)], low - 0.3, low + 0.55, step)
    for k in range(3):
        c = at(-out - 0.15 - 0.3 * k, (y0 + y1) / 2)
        m.box(c, (-uy, ux), (0.9, 0.15), low - 0.3, low + 0.41 - 0.14 * k, step)
    a, b = at(wall, y1), at(wall, y0)
    front(m, a, b, wall + out + 0.15, low + 0.55, low + eaves, rise, count, 0.13,
          (white, white, white, ("shingle", "roof_7d7a74", "#7d7a74")))  # fmt: skip
    w = Wall(m, a, b, {"trim": white, "door": ("wood", "door", "#3a2f28"), "glass": GLASS})
    s = wide / 2
    w.slab(s - 1.0, s + 1.0, low + 0.55, low + 3.0, 0.08, "trim")
    w.flat(s - 0.45, s + 0.45, low + 0.55, low + 2.65, "door", 0.1)
    for k in (s - 0.9, s + 0.52):
        w.flat(k, k + 0.38, low + 1.2, low + 2.65, "glass", 0.1)
    return Polygon([at(-out - 2.5, y0), at(wall, y0), at(wall, y1), at(-out - 2.5, y1)])


def jarvie(m, row):
    return portico(m, row, 9.0, 12.0, 3.35, 0.95, 2)


def richards(m, row):
    """The pillared porch, and the arched window in the gable over it. UNVERIFIED: its size."""
    (x, y), (ux, uy), low = row["at"], row["turn"], row["low"]
    at = lambda a, b: (x + ux * a - uy * b, y + uy * a + ux * b)  # noqa: E731
    trim = ("wood", "trim_f2efe6", "#f2efe6")
    w = Wall(m, at(0.8, 8.4), at(0.8, 6.8), {"trim": trim, "glass": GLASS})
    for grow, out, mat in ((0.12, 0.05, "trim"), (0.0, 0.08, "glass")):
        r, foot, head = 0.38 + grow, low + 8.9 - grow, low + 9.7
        arch = [(math.cos(k * math.pi / 8), math.sin(k * math.pi / 8)) for k in range(9)]
        pts = [(-r, foot), (r, foot), *((r * c, head + r * s) for c, s in arch)]
        m.poly([w.at(0.8 + s, z, out) for s, z in pts], w.mats[mat])
    return portico(m, row, 5.9, 9.7, 4.4, 1.0, 4, 1.15)


TOWERS = {
    "1288160285": arts,
    "786595789": franklin,
    "786595798": jarvie,
    "786595796": richards,
}


def build(m, p):
    for row in p.d["buildings"]:
        if row["id"] in TOWERS:
            door = TOWERS[row["id"]](m, {"turn": [1, 0], "at": [0, 0]} | row)
            if door:  # no tree on the steps
                p.d["trees"] = [t for t in p.d["trees"] if not door.contains(Point(t[0], t[1]))]
