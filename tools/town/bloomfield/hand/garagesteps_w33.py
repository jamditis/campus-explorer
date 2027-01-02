"""Sixteen houses that the kit builds from their looks (looks/-3_-3.json), each with what a look
cannot say: garage doors in the high base under the first floor (two houses), a small gable over the
steps of a porch, a small eight-sided window in a white frame beside a large round evergreen, two
cone-shaped bushes at the steps of a porch and a wooden deck behind the house, a thick chimney, a
black fire stair in the inner corner of a wing, a red awning over the way into a closed porch, a low
wing in colours of its own, a white roof on a back part, a dark edge round the flat roof of a porch
with white posts, a small window that stands on its corner, brick piers from the ground up under the
round posts of three porches, a dark pent roof and a dark roof edge over two ground floors, a white
rail round a flat roof, black rails at the steps of a porch with white ones, a chimney with a pale
upper half, shutters at an attic window. And on the brick block of flats over shops, which
the kit builds: the two walls of its light courts that look to the street are of the dark brick of
its sides, not of the pale brick of its front.
Seen in the street, view of 2025 and
October 2026, and from above in Google Earth, by eye, December 2026;
the place of the two bushes from the aerial of 2020.
UNVERIFIED: all sizes, where the evergreen stands."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon

GARAGES, TAN, GABLE, EIGHT = "s-437_-365", "s-434_-346", "s-386_-330", "s-391_-466"
CONES, CHIMNEY, STAIR, EDGE = "s-391_-450", "1531423304", "s-437_-452", "s-456_-444"
DIAMOND, WHITE = "s-467_-397", "s-394_-361"
PENT, SHOPFRONT, CREAM, DECK = "s-393_-477", "s-392_-345", "1531423302", "1531423303"
LEAVES = {"s-473_-447": (0.39, 1.5, 1.15)}  # at, wide, tall
IDS = (GARAGES, TAN, GABLE, EIGHT, CONES, CHIMNEY, STAIR, EDGE, DIAMOND, WHITE, PENT, SHOPFRONT,
       CREAM, DECK, *LEAVES)  # fmt: skip
PIERS = (CONES, CREAM, DECK)
BLOCK = "1531423289"
COURTS = (((-349.04, -403.53), (-351.04, -404.72)), ((-332.96, -395.13), (-334.63, -396.05)))
SCANNED = (-400.2, -463.3)  # the plan's tree there, 5.2 m high: taken for the evergreen
EVERGREEN = ("grass", "BF_shrub_mass_25361f", "#25361f")
DARK = looks.paint("#3a3634")
LOW_WING = {"wall": looks.material("siding", "#e6dfca"),
            "roof": ("shingle", "roof_6f7a6e", "#6f7a6e")}  # fmt: skip
CHARCOAL = {"roof": ("shingle", "roof_46494c", "#46494c")}
PALE = {"roof": ("shingle", "roof_e2e3e0", "#e2e3e0")}


class House(houses.House):
    """A house of the kit whose chimney or porch roof is not the usual one."""

    def before_a_door(self, q):
        """Every post of an open porch comes past here: on three houses it stands on a pier."""
        way = super().before_a_door(q)
        if self.row["id"] in PIERS and not way:
            self.feet = getattr(self, "feet", set()) | {q}
        return way

    def piers(self):
        for q in getattr(self, "feet", ()):
            c = self.xy(*q)
            self.m.box(c, self.u, (0.23, 0.23), self.ground(*c) - 0.2, self.low + self.base + 0.04,
                       self.mats["pier"])  # fmt: skip

    def chimney(self, x, y, top, mat=None):
        if self.row["id"] != CHIMNEY:
            super().chimney(x, y, top, mat)
            if self.row["id"] == EDGE and y < 8:  # the slim one: its upper half is pale
                self.m.box(self.xy(x, y), self.u, (0.44, 0.32), self.low + top - 0.9,
                           self.low + top + 0.03, looks.paint("#c9c6bf"), bottom=True)  # fmt: skip
            return
        foot = self.main.z(x, y) - 0.7
        self.m.box(self.xy(x, y), self.u, (0.45, 0.62), self.low + foot, self.low + top,
                   self.mats["chimney"])  # fmt: skip
        self.m.box(self.xy(x, y), self.u, (0.52, 0.69), self.low + top - 0.35,
                   self.low + top - 0.15, self.mats["chimney"], bottom=True)  # fmt: skip

    def low_wing(self, p):
        return self.row["id"] == STAIR and p in self.solids and p.x1 < 10.5

    def walls(self, p, *more):
        old = self.mats
        if self.low_wing(p):
            self.mats = old | LOW_WING
        super().walls(p, *more)
        self.mats = old

    def roof(self, p):
        old = self.mats
        if self.low_wing(p):
            self.mats = old | LOW_WING
        if self.row["id"] == WHITE and p in self.solids and p.kind == "flat":
            self.mats = old | PALE
        if self.row["id"] == EDGE and p not in self.solids:
            self.mats = old | {"trim": DARK}
        if self.row["id"] == PENT and p.kind == "shed_w":
            self.mats = old | CHARCOAL
        if self.row["id"] == SHOPFRONT and p.kind == "shed_w":
            self.mats = old | CHARCOAL | {"trim": DARK}
        super().roof(p)
        self.mats = old


def front(h):
    """The front wall, its place in the front's own metres."""
    p = h.main
    a, b = p.side(h.head)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), h.line(p, h.head)[0]


def garages(h, wide=2.5, high=1.98):
    w, _ = front(h)
    w.mats = w.mats | {"line": looks.paint("#8f918f", "metal")}
    for at in (0.47, 0.8):
        s = w.len * at
        a, b = s - wide / 2, s + wide / 2
        z = max(h.ground(*w.at(t, 0, 0.3)[:2]) for t in (a, b)) + 0.02
        top = min(z + high, h.low + h.base - 0.06)
        w.slab(a - 0.1, b + 0.1, z - 0.3, top + 0.1, 0.06, "trim")
        w.flat(a, b, z, top, "garage", 0.075)
        for k in (1, 2, 3):
            y = z + (top - z) * k / 4
            w.flat(a, b, y - 0.012, y + 0.012, "line", 0.08)


def gable(h, half=1.15, rise=0.85):
    """Over the way in, from the porch's edge back to the wall."""
    p = next(q for q in h.parts if q not in h.solids)
    w, begin = front(h)
    t = min(g[0] for g in h.groups) - begin
    deep = abs(h.face_of(p, h.head) - h.wall_line(h.main, h.head)) + 0.12
    fore.house_roof(w, t - half, t + half, deep, h.low + p.low + 0.02, "gable", rise)


def pane(h, at, up, r, n=8, turn=0.5, floor=0):
    """A small window of `n` sides in a white frame, `up` metres over a floor of the front."""
    s = h.head
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * at
    p = h.owner(s, t, floor + 1)
    a, b = p.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    for size, mat, out in ((r + 0.1, "trim", 0.03), (r, "glass", 0.045)):
        ring = [math.tau * (k + turn) / n for k in range(n)]
        x, z = t - h.line(p, s)[0], h.low + h.base + h.storey(h.main) * floor + up
        h.m.poly(
            [w.at(x + size * math.cos(q), z + size * math.sin(q), out) for q in ring], h.mats[mat]
        )


def before(h, t, d):
    """The place `d` metres before the front wall at `t` of the front, and the ground there."""
    s, away = h.head, fore.OUT[h.head]
    face = max(((away[0] + away[1]) * h.face_of(p, s), h.face_of(p, s)) for p in h.parts)[1]
    q = face + (away[0] + away[1]) * d
    at = h.xy(*((h.sign(s) * t, q) if s in "sn" else (q, h.sign(s) * t)))
    return at, h.ground(*at)


def crown(m, at, z, r, high, around=26, rows=13):
    """A large round evergreen down to the ground, uneven all round."""
    pts, normals, faces = [], [], []
    for j in range(rows + 1):
        a = -0.9 + (math.pi / 2 + 0.9) * j / rows
        for i in range(around):
            t = math.tau * (i + 0.5 * (j % 2)) / around
            n = (math.cos(a) * math.cos(t), math.cos(a) * math.sin(t), math.sin(a))
            k = 1 + 0.05 * math.sin(5 * t + 2.1 * j) + 0.03 * math.sin(9 * t - 3.7 * j)
            q = r * k if j < rows else 0.0
            pts.append((at[0] + q * n[0], at[1] + q * n[1], z + high * (0.44 + 0.56 * n[2])))
            normals.append(n)
    for j in range(rows):
        for i in range(around):
            a, b = j * around + i, j * around + (i + 1) % around
            c, d = a + around, b + around
            faces += [(a, b, d), (a, d, c)] if j % 2 else [(a, b, c), (b, d, c)]
    m.tris(pts, faces, EVERGREEN, normals)


def evergreen(h):
    """The window in the closed front, and the evergreen that covers much of it."""
    pane(h, 0.7, 1.6, 0.34)  # in the closed front part, left of the door
    lo, hi = h.extent[h.head]
    at, z = before(h, lo + (hi - lo) * 0.2, 2.6)
    crown(h.m, at, z - 0.1, 1.6, 4.0)


def bars(h, a, b, z, high=0.94, half=0.025, mat="iron"):
    """A level rail from a to b (in the frame of the house) at the height z of a floor."""
    (ax, ay), (bx, by) = a, b
    far = math.dist(a, b)
    along = h.u if abs(bx - ax) > abs(by - ay) else h.v
    box = lambda x, y, size, z0, z1: h.m.box(  # noqa: E731
        h.xy(x, y), along, size, z0, z1, h.mats[mat], bottom=True
    )
    for up in (high * 0.53, high):
        box((ax + bx) / 2, (ay + by) / 2, (far / 2, half), z + up - 0.05, z + up)
    n = max(1, round(far / 0.24))
    for k in range(n + 1):
        box(ax + (bx - ax) * k / n, ay + (by - ay) * k / n, (0.015, 0.015), z, z + high)


def cones(h, aside=1.3):
    """The bushes at the steps, and the wooden deck behind the house."""
    for t in (h.groups[0][0] - aside, h.groups[0][0] + aside):
        at, z = before(h, t, 1.0)
        garden.cypress(h.m, at, z - 0.05, 0.55, 1.7, EVERGREEN)
    wood = looks.paint("#7d4a38", "wood")
    old, h.mats = h.mats, h.mats | {"deck": wood}
    x0, x1, y0, y1, z = h.main.side("e")[0][0], 19.6, 1.2, 7.2, h.low + h.base - 0.05
    mid, half = ((x0 + x1) / 2, (y0 + y1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2)
    h.m.box(h.xy(*mid), h.u, half, z - 0.2, z, wood, bottom=True)
    for x in (x0 + 0.3, x1 - 0.1):
        for y in (y0 + 0.1, mid[1], y1 - 0.1):
            h.m.box(h.xy(x, y), h.u, (0.07, 0.07), h.ground(*h.xy(x, y)) - 0.2, z - 0.1, wood)
    bars(h, (x0, y0), (x1, y0), z, mat="deck")
    bars(h, (x1, y0), (x1, y1), z, mat="deck")
    bars(h, (x0 + 1.2, y1), (x1, y1), z, mat="deck")
    n = max(2, math.ceil((z - h.ground(*h.xy(x0 + 0.6, y1 + 1.5))) / 0.19))
    for k in range(1, n):  # the stair at the left, beside the house
        c = h.xy(x0 + 0.6, y1 + 0.28 * (k - 0.5))
        h.m.box(c, h.u, (0.55, 0.14), h.ground(*c) - 0.2, z - 0.19 * k, wood)
    h.mats = old


def stair(h, wide=1.05):
    """On the wall of the wing, at its right end: a landing at a door of the second floor, a flight
    up to the left to a landing at the roof's edge, a ladder that hangs down. And the awning over
    the way in."""
    awning(h)
    iron = h.mats["iron"]
    part = next(p for p in h.parts if (p.x0, p.x1) == (9.5, 17.8) or p.y0 == 8)
    face, z0 = part.side("s")[0][1], h.low + h.base + h.storey(h.main)
    z1 = h.low + part.low - 0.35
    out, mid = face - wide - 0.05, face - wide / 2 - 0.05
    right, foot, head, left = 14.5, 12.6, 10.9, 9.9  # x of the landings' and the flight's ends
    box = lambda x, y, a, b, lo, hi: h.m.box(  # noqa: E731
        h.xy(x, y), h.u, (a, b), lo, hi, iron, bottom=True
    )
    for a, b, z in ((foot, right, z0), (left, head, z1)):
        box((a + b) / 2, mid, (b - a) / 2, wide / 2 + 0.05, z - 0.08, z)
        bars(h, (a, out), (b, out), z)
        for x in (a + 0.1, b - 0.1):  # the brackets under it
            box(x, mid, 0.03, wide / 2 + 0.05, z - 0.2, z - 0.08)
    bars(h, (right, out), (right, face), z0)
    bars(h, (left, out), (left, face), z1)
    n = max(2, math.ceil((z1 - z0) / 0.22))
    line = lambda x: z0 + (z1 - z0) * (foot - x) / (foot - head)  # noqa: E731
    for k in range(1, n):
        x = foot - (foot - head) * k / n
        box(x, mid, 0.13, wide / 2 - 0.1, line(x) - 0.03, line(x))
    for y in (out + 0.05, face - 0.1):
        for lo, hi in ((-0.2, 0.0), (0.88, 0.94)):
            ring = [(foot, z0 + lo), (head, z1 + lo), (head, z1 + hi), (foot, z0 + hi)]
            for e, way in ((-0.02, 1), (0.02, -1)):
                h.m.poly([(*h.xy(x, y + e), z) for x, z in ring[::way]], iron)
    for x in (foot + 0.15, foot + 0.55):  # the ladder
        box(x, out + 0.02, 0.02, 0.02, z0 - 2.4, z0)
    for k in range(1, 9):
        box(foot + 0.35, out + 0.02, 0.2, 0.015, z0 - 0.28 * k, z0 - 0.28 * k + 0.03)


def awning(h):
    """Of red cloth, at the closed porch, over its door."""
    p = max((q for q in h.parts if q not in h.solids), key=lambda q: h.face_of(q, h.head))
    a, b = p.side(h.head)
    red = looks.paint("#a02f2b")
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"roof": red, "trim": red})
    t = h.groups[0][0] - h.line(p, h.head)[0]
    fore.house_roof(w, t - 1.15, t + 1.15, 1.2, h.low + h.base + 2.3, "shed", 0.65)


def diamond(h):
    pane(h, 0.14, 1.75, 0.34, 4, 0.0, 1)


def deck(h):
    """A white rail round the flat roof of the back part."""
    p = min(h.solids, key=lambda q: q.y0)
    z, x0, x1, y0, y1 = h.low + p.low, p.x0 + 0.2, p.x1 - 0.2, p.y0 + 0.2, p.y1
    for a, b in (((x0, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1))):
        bars(h, a, b, z, mat="trim")


def black_rails(h):
    """At both sides of the steps to the porch."""
    p, out = next(q for q in h.parts if q not in h.solids), h.head
    away = fore.OUT[out]
    mid = (h.face_of(p, out) - 0.25 * away[0], h.sign(out) * h.groups[0][0])
    drop = h.low + h.base - h.ground(*h.xy(mid[0] + 0.9 * away[0], mid[1]))
    n = max(1, min(9, math.ceil(drop / 0.19) - 1))
    old, h.mats = h.mats, h.mats | {"rail": h.mats["iron"]}
    for side in (-1, 1):
        fore.hand_rail(h, mid, out, side * (h.groups[0][1] - 0.15), (0.05, 0.28 * n), drop, n)
    h.mats = old


def leaves(h):
    """Shutters at the window in the front gable."""
    at, wide, tall = LEAVES[h.row["id"]]
    w, begin = front(h)
    lo, hi = h.extent[h.head]
    t, z, leaf = lo + (hi - lo) * at - begin, h.low + h.main.low + 0.4, 0.36
    for s in (t - wide / 2 - 0.12 - leaf, t + wide / 2 + 0.12):
        w.slab(s, s + leaf, z - 0.03, z + tall + 0.03, 0.05, "shutter")


MADE = {GARAGES: garages, TAN: garages, GABLE: gable, EIGHT: evergreen, CONES: cones,
        STAIR: stair, DIAMOND: diamond, DECK: deck, WHITE: black_rails,
        **dict.fromkeys(LEAVES, leaves)}  # fmt: skip
GUESS = (EIGHT, CONES)  # their places or their sizes are


def courts(m, p):
    """The walls of the block's light courts that look to the street, in the brick of its sides."""
    row = next((b for b in p.d["buildings"] if b["id"] == BLOCK), None)
    if row is None:
        return
    top = row["body"][0][1]
    for a, b in COURTS:
        w = Wall(m, a, b, {"wall": looks.material("brick", "#6f3f34")})
        w.flat(0, w.len, min(p.z(*a), p.z(*b)) - 0.2, top - 0.02, "wall", 0.02)


def build(m, p):
    courts(m, p)
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        h.piers()
        if detail and b["id"] in MADE:
            with m.inferred(lambda mat, key=b["id"]: key in GUESS):
                MADE[b["id"]](h)
        if b["id"] == EIGHT:
            p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], SCANNED) > 0.5]
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
