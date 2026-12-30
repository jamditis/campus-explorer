"""Seven houses that the kit builds from their looks (looks/-3_-3.json), each with what a look
cannot say: two white garage doors in the high base under the first floor, a small gable over the
steps of a porch, a small eight-sided window in a white frame behind a large round evergreen, two
cone-shaped bushes at the steps of a porch, a thick chimney, an outside stair on a long back part, a
dark edge round the flat roof of a porch with white posts. Seen in the street, view of 2025 and
October 2026; the place of the two bushes from the aerial of 2020. UNVERIFIED: all sizes, where the
evergreen stands, the side of the outside stair and what it is made of."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon

GARAGES, GABLE, EIGHT = "s-437_-365", "s-386_-330", "s-391_-466"
CONES, CHIMNEY, STAIR, EDGE = "s-391_-450", "1531423304", "s-437_-452", "s-456_-444"
IDS = (GARAGES, GABLE, EIGHT, CONES, CHIMNEY, STAIR, EDGE)
SCANNED = (-400.2, -463.3)  # the plan's tree there, 5.2 m high: taken for the evergreen
EVERGREEN = ("grass", "BF_shrub_mass_25361f", "#25361f")
DARK = looks.paint("#3a3634")


class House(houses.House):
    """A house of the kit whose chimney or porch roof is not the usual one."""

    def chimney(self, x, y, top, mat=None):
        if self.row["id"] != CHIMNEY:
            super().chimney(x, y, top, mat)
            return
        foot = self.main.z(x, y) - 0.7
        self.m.box(self.xy(x, y), self.u, (0.45, 0.62), self.low + foot, self.low + top,
                   self.mats["chimney"])  # fmt: skip
        self.m.box(self.xy(x, y), self.u, (0.52, 0.69), self.low + top - 0.35,
                   self.low + top - 0.15, self.mats["chimney"], bottom=True)  # fmt: skip

    def roof(self, p):
        old = self.mats
        if self.row["id"] == EDGE and p not in self.solids:
            self.mats = old | {"trim": DARK}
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


def eight(h, at=0.36, up=1.6, r=0.36):
    """In the closed front part, left of the door."""
    s = h.head
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * at
    p = h.owner(s, t, 1)
    a, b = p.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    for size, mat, out in ((r + 0.1, "trim", 0.03), (r, "glass", 0.045)):
        ring = [math.tau * (k + 0.5) / 8 for k in range(8)]
        x, z = t - h.line(p, s)[0], h.low + h.base + up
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
    eight(h)
    lo, hi = h.extent[h.head]
    at, z = before(h, lo + (hi - lo) * 0.3, 1.75)
    crown(h.m, at, z - 0.1, 1.6, 4.0)


def cones(h, aside=1.3):
    for t in (h.groups[0][0] - aside, h.groups[0][0] + aside):
        at, z = before(h, t, 1.0)
        garden.cypress(h.m, at, z - 0.05, 0.55, 1.7, EVERGREEN)


def stair(h, run=4.6, wide=1.1):
    """From a door on the second floor of the back part down along its left side to the ground."""
    m, iron = h.m, h.mats["iron"]
    part = next(p for p in h.parts if (p.x0, p.y0) == (14.6, 3.5))
    face, top = part.y0, h.low + h.base + h.storey(h.main)
    x0, x1, out = part.x0 + 0.1, part.x0 + 3.1, face - wide - 0.1
    mid = (face + out) / 2
    box = lambda x, y, a, b, z0, z1: m.box(  # noqa: E731
        h.xy(x, y), h.u, (a, b), z0, z1, iron, bottom=True
    )
    w = Wall(m, h.xy(part.x0, face), h.xy(part.x1, face), h.mats)
    c = 1.9  # it takes the place of a window there
    w.slab(c - 0.6, c + 0.6, top, top + 2.6, 0.08, "trim")
    w.flat(c - 0.48, c + 0.48, top + 0.02, top + 2.08, "door", 0.09)
    w.flat(c - 0.48, c + 0.48, top + 2.16, top + 2.48, "glass", 0.09)
    box((x0 + x1) / 2, mid, (x1 - x0) / 2, wide / 2 + 0.05, top - 0.12, top)
    low = h.ground(*h.xy(x0 - run, mid))
    n = math.ceil((top - low) / 0.2)
    line = lambda x: top + (low - top) * (x0 - x) / run  # noqa: E731
    for k in range(1, n):
        box(x0 - run * (k - 0.5) / n, mid, run / n / 2 + 0.01, wide / 2, top - (top - low) * k / n
            - 0.05, top - (top - low) * k / n)  # fmt: skip
    for y in (out + 0.03, face - 0.08):
        for lo, hi in ((-0.28, 0.02), (0.9, 0.96), (0.5, 0.54)):
            ring = [(x0 - run, low + lo), (x0, top + lo), (x0, top + hi), (x0 - run, low + hi)]
            for e, way in ((-0.025, 1), (0.025, -1)):
                m.poly([(*h.xy(x, y + e), z) for x, z in ring[::way]], iron)
            upper = [(x0 - run, -0.025), (x0, -0.025), (x0, 0.025), (x0 - run, 0.025)]
            m.poly([(*h.xy(x, y + e), line(x) + hi) for x, e in upper], iron)
        for k in range(12):
            x = x0 - run * k / 11
            box(x, y, 0.02, 0.02, line(x), line(x) + 0.94)
    for z in (0.5, 0.92):  # the rails of the landing
        box((x0 + x1) / 2, out + 0.03, (x1 - x0) / 2, 0.025, top + z, top + z + 0.05)
        box(x1 - 0.03, mid, 0.025, wide / 2, top + z, top + z + 0.05)
    for k in range(1, 13):
        box(x0 + (x1 - x0 - 0.03) * k / 12, out + 0.03, 0.012, 0.012, top, top + 0.94)
    for k in range(6):
        box(x1 - 0.03, out + 0.03 + (wide - 0.05) * k / 5, 0.012, 0.012, top, top + 0.94)
    for x, z in ((x0 + 0.05, top), (x1 - 0.05, top), (x0 - run / 2, line(x0 - run / 2) - 0.2)):
        box(x, out + 0.04, 0.05, 0.05, h.ground(*h.xy(x, out)) - 0.2, z)


MADE = {GARAGES: garages, GABLE: gable, EIGHT: evergreen, CONES: cones, STAIR: stair}
GUESS = (EIGHT, CONES, STAIR)  # their places or their sizes are


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if detail and b["id"] in MADE:
            with m.inferred(lambda mat, key=b["id"]: key in GUESS):
                MADE[b["id"]](h)
        if b["id"] == EIGHT:
            p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], SCANNED) > 0.5]
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
