"""The towers of Bloomfield, which the plan's roofs cannot hold. Where each stands, how wide it is
at each height and how high it goes is from the 2023 scan; the forms and colours are from
photographs (looks.json `src`), and what they do not show is marked UNVERIFIED."""

import math

from facade import Wall
from forms import column, front, mansard, openings, ring, turned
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
    """Knox Hall's front to Broad Street: six columns two storeys high in a recess between two solid
    corners, pairs of windows behind them, and an attic storey over a deep cornice. Its shares are
    read from a photograph of the 1970s, its height is the scan's. UNVERIFIED: the recess' depth."""
    ring_, low = row["body"][0][0], row["low"]
    pale, wall = stone("#d8d2c4"), ("limestone", "wall_d3ccbc", "#d3ccbc")
    mats = {"wall": wall, "trim": pale, "glass": GLASS, "frame": ("wood", "trim_f0eee6", "#f0eee6"),
            "door": ("wood", "door", "#3a2f28")}  # fmt: skip
    f = Wall(m, *ring_[:2], mats)
    floor, beam, cornice, attic, top = (low + z for z in (1.5, 8.4, 9.7, 10.15, 13.53))
    side, deep, n = 2.6, 1.6, 5
    wide = (f.len - 2 * side) / n
    for s0 in (0.0, f.len - side):
        f.flat(s0, s0 + side, low - 0.5, beam, "wall")
        f.slab(s0 + 0.6, s0 + side - 0.6, beam - 2.6, beam - 0.7, 0.06, "trim")
        f.slab(s0, s0 + side, low - 0.5, floor, 0.1, "trim")
    for s, back in ((side, False), (f.len - side, True)):
        q = [f.at(s, floor, -deep), f.at(s, floor), f.at(s, beam), f.at(s, beam, -deep)]
        m.poly(q if not back else q[::-1], wall)
    f.slab(side - 0.3, f.len - side + 0.3, low - 0.8, floor, 0.45, "trim", back=-deep)
    inner = Wall(m, f.at(side, 0, -deep)[:2], f.at(f.len - side, 0, -deep)[:2], mats)
    high = Wall(m, f.at(side, 0)[:2], f.at(f.len - side, 0)[:2], mats)
    for k in range(n):
        s = wide * (k + 0.5)
        pair = [(s - 1.15, s - 0.05), (s + 0.05, s + 1.15)]
        bay = lambda w, k=k: Wall(  # noqa: E731
            m, w.at(wide * k, 0)[:2], w.at(wide * (k + 1), 0)[:2], mats)  # fmt: skip
        off = wide * k
        hole = lambda z0, z1, pair=pair, off=off: [  # noqa: E731
            (a - off, b - off, z0, z1) for a, b in pair]  # fmt: skip
        w = bay(inner)
        if k == n // 2:
            w.flat(0, wide, floor, floor + 3.3, "wall")
            w.slab(wide / 2 - 1.35, wide / 2 + 1.35, floor, floor + 3.2, 0.12, "trim")
            w.flat(wide / 2 - 1.0, wide / 2 + 1.0, floor, floor + 2.3, "door", 0.14)
            w.flat(wide / 2 - 1.0, wide / 2 + 1.0, floor + 2.4, floor + 2.95, "glass", 0.14)
        else:
            w.row(floor, floor + 3.3, hole(floor + 0.3, floor + 3.1), 2, 0.14, "sash")
            w.slab(wide / 2 - 1.2, wide / 2 + 1.2, floor + 2.3, floor + 2.45, 0.0, "frame", -0.1)
        w.slab(wide / 2 - 1.3, wide / 2 + 1.3, floor + 3.3, floor + 3.5, 0.18, "trim")
        w.row(floor + 3.3, beam, hole(floor + 4.3, floor + 6.35), 2, 0.14, "sash")
        w.slab(wide / 2 - 1.25, wide / 2 + 1.25, floor + 4.15, floor + 4.3, 0.1, "trim")
        w = bay(high)
        w.row(attic, top - 0.85, hole(attic + 0.4, attic + 2.05), 2, 0.14, "sash")
        w.slab(wide / 2 - 1.25, wide / 2 + 1.25, attic + 0.28, attic + 0.4, 0.08, "trim")
    for s0 in (0.0, f.len - side):
        f.flat(s0, s0 + side, attic, top - 0.85, "wall")
        f.slab(s0 + 0.35, s0 + side - 0.35, attic + 0.35, attic + 2.1, 0.05, "trim")
        f.slab(s0 - 0.05, s0 + side, top - 0.6, top + 0.35, 0.12, "trim", back=-1.4)
    for k in range(n + 1):
        c = f.at(side + 0.42 + (f.len - 2 * side - 0.84) * k / n, 0, -0.05)[:2]
        column(m, c, 0.33, floor, beam - 0.12, pale, 16)
        m.box(c, f.u, (0.52, 0.36), beam - 0.42, beam - 0.12, pale, True)  # the scrolls
        m.box(c, f.u, (0.42, 0.42), beam - 0.12, beam, pale, True)
    f.slab(0, f.len, beam, cornice, 0.12, "trim", back=-deep)
    f.flat(0, f.len, top - 0.85, top, "wall")
    for i, j in ((11, 0), (0, 1), (1, 2)):  # the cornices go round to the sides
        w = Wall(m, ring_[i], ring_[j], mats)
        w.slab(-0.45, w.len + 0.45, cornice, attic - 0.2, 0.45, "trim")
        w.slab(-0.7, w.len + 0.7, attic - 0.2, attic, 0.7, "trim")
        w.slab(-0.35, w.len + 0.35, top - 0.85, top - 0.6, 0.35, "trim")
    mid = f.len / 2
    for k in range(8):
        f.slab(mid - 2.0, mid + 2.0, low - 0.5, floor - 0.17 * (k + 1), 0.45 + 0.3 * (k + 1),
               "trim", back=0.45 + 0.3 * k)  # fmt: skip


def porch(m, wall, low, iron, white):
    """Seibert Hall's porch: four pairs of iron lace posts under a flat roof, a floor over the
    lawn with a railing, and steps in its middle. UNVERIFIED: its depth."""
    a, b = wall
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    at = lambda s, t: (a[0] + u[0] * s + u[1] * t, a[1] + u[1] * s - u[0] * t)  # noqa: E731
    box = lambda s0, s1, t0, t1, z0, z1, mat, under=False: m.box(  # noqa: E731
        at((s0 + s1) / 2, (t0 + t1) / 2), u, ((s1 - s0) / 2, (t1 - t0) / 2), z0, z1, mat, under
    )
    floor, top, out = low + 1.15, low + 4.35, 2.4
    box(0, d, 0, out, low - 0.5, floor, stone("#a39c8e"))
    box(-0.35, d + 0.35, 0, out + 0.35, top, top + 0.3, iron, True)
    box(-0.15, d + 0.15, 0, out + 0.15, top - 0.35, top, iron, True)
    mid = d / 2
    posts = [0.12, 0.72, mid - 1.75, mid - 1.15, mid + 1.15, mid + 1.75, d - 0.72, d - 0.12]
    for s in posts:
        box(s - 0.05, s + 0.05, out - 0.15, out - 0.05, floor, top, iron)
    for s in posts[::2]:  # the lace between the two posts of a pair, and its bracket on top
        for k in range(9):
            z = floor + 0.2 + k * 0.33
            box(s, s + 0.6, out - 0.115, out - 0.085, z, z + 0.05, iron, True)
        box(s - 0.35, s + 0.95, out - 0.115, out - 0.085, top - 0.7, top - 0.35, iron, True)
    for s0, s1 in ((0.72, mid - 1.75), (mid + 1.75, d - 0.72)):
        box(s0, s1, out - 0.13, out - 0.07, floor + 0.85, floor + 0.92, iron, True)
        for k in range(1, round((s1 - s0) / 0.16)):
            s = s0 + 0.16 * k
            box(s - 0.012, s + 0.012, out - 0.112, out - 0.088, floor, floor + 0.85, iron)
    for k in range(7):
        t = out + 0.3 * k
        box(mid - 1.1, mid + 1.1, t, t + 0.3, low - 0.5, floor - 0.16 * k, stone("#b5afa2"))
    box(mid - 0.75, mid + 0.75, 0, 0.08, floor, floor + 2.7, white)
    box(mid - 0.5, mid + 0.5, 0.08, 0.1, floor + 0.05, floor + 2.1, ("wood", "door", "#3a2f28"))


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
    mansard(m, ring_, low + SEIBERT + 0.35, low + 15.4, 1.5, (4, 3, 4, 3),
            (slate, white, GLASS, ("roof", "roof_8e8c86", "#8e8c86")), True)  # fmt: skip
    m.box((c[0] + 1.5, c[1] - 4.5), (0.09, 1.0), (1.6, 0.7), low + 15.3, low + 17.0,
          ("brick", "wall_7e4034", "#7e4034"))  # fmt: skip
    porch(m, wall_of(row, ring_[:2], 0.5, 9.4), low, iron, white)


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


def library(m, row):
    """The four columns of the way in from Broad Street."""
    a, b = wall_of(row, row["body"][0][0][:2], 0.5, 9.0)
    pale, low = stone("#eeeae0"), row["low"]
    front(m, a, b, 1.6, low + 0.3, low + 6.6, 0, 4, 0.36, (pale, pale, pale, pale))


SEIBERT = 11.4  # looks.json `top`: where Seibert Hall's slates begin
TOWERS = {
    "1071175226": presbyterian,
    "1288160285": arts,
    "1289161184": methodist,
    "786595789": franklin,
    "786595795": knox,
    "786595794": seibert,
    "786595798": jarvie,
    "786595796": richards,
    "1071175227": library,
}


def build(m, p):
    for row in p.d["buildings"]:
        if row["id"] in TOWERS:
            door = TOWERS[row["id"]](m, {"turn": [1, 0], "at": [0, 0]} | row)
            if door:  # no tree on the steps
                p.d["trees"] = [t for t in p.d["trees"] if not door.contains(Point(t[0], t[1]))]
