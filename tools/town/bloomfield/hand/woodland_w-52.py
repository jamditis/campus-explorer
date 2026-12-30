"""Three houses that the kit builds from their looks (looks/-5_2.json), with what a look cannot say.
Seen in the street in views of 2025: the white chimney at the end wall of the hipped house, its dark
rafter ends and the glazed white entry; the brick chimney outside the end wall of the low house, the
lanterns at its door and the garage in its wing; the bell-shaped front gable of the yellow house
with a white panel in its top, its door in a small recess, the lantern and the small sign there.
That gable's outline, the third floor behind it and the places of the chimneys: scan of 2023, aerial
of 2020, which also shows the curved walk to the hipped house.
UNVERIFIED: the sizes of the entry, the recess, lanterns and sign, the doors of the garage."""

import math
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import LineString, Point

WHITE, LOW, YELLOW = "s-690_454", "s-706_471", "s-668_439"
STACKS = {WHITE: "#efeee8", LOW: "#86503f", YELLOW: "#7d4f42"}
IDS = tuple(STACKS)
GABLE = [(7.9, 7.8), (10.5, 11.85), (11.7, 10.3), (13.3, 9.99)]  # y and height of its roof
DARK = "#2b2d30"
# the middle of the walk from the door of the hipped house to the sidewalk, on the aerial
WALK = [(-695.9, 450.0), (-696.9, 449.0), (-697.3, 447.8), (-696.9, 446.7), (-696.1, 445.6),
        (-694.9, 443.6), (-694.2, 441.4), (-693.95, 439.2), (-694.1, 437.2), (-694.6, 435.4),
        (-695.4, 433.6), (-696.5, 431.9), (-697.9, 430.0)]  # fmt: skip
NICHE, SET_BACK, HEAD = 0.72, 0.5, 2.42  # the recess of the door: half its width, depth, height
SINK = 0.15  # a wall ends this far under roofs with eaves, or its top edge shows through


class Bell(houses.Part):
    """The front gable: steep to the ridge from the left, on the right with a flared foot."""

    def z(self, x, y):
        y = min(max(y, GABLE[0][0]), GABLE[-1][0])
        for (a, za), (b, zb) in zip(GABLE, GABLE[1:], strict=False):
            if y <= b:
                return za + (zb - za) * (y - a) / (b - a)
        return GABLE[-1][1]

    def top(self):
        return max(z for _, z in GABLE)

    def ridge(self, a, b):
        return None  # the ridge is one of the knees

    def knees(self, a, b):
        if abs(b[1] - a[1]) < 0.05:
            return []
        ts = sorted((y - a[1]) / (b[1] - a[1]) for y, _ in GABLE[1:-1])
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts if 0 < t < 1]

    def planes(self):
        ys = [y for y, _ in GABLE]
        return [
            [(self.x0, a), (self.x1, a), (self.x1, b), (self.x0, b)]
            for a, b in zip(ys, ys[1:], strict=False)
        ]


class Known(houses.House):
    """A house whose chimney may stand outside its end wall, from the ground up."""

    name, tall = "", None

    def chimney(self, x, y, top, mat=None):
        if self.name == YELLOW:
            super().chimney(x, y, top, mat)
            return
        foot = self.ground(*self.xy(x, y)) - self.low - 0.3
        half = (0.42, 0.42) if self.name == WHITE else (0.45, 0.4)
        c, mat = self.xy(x, y), mat or self.mats["chimney"]
        self.m.box(c, self.u, half, self.low + foot, self.low + top, mat)
        cap = (half[0] + 0.06, half[1] + 0.06)
        self.m.box(c, self.u, cap, self.low + top - 0.22, self.low + top - 0.08, mat, bottom=True)

    def edge_work(self, p, s, a, b):
        level = abs(p.z(*a) - p.low) < 0.05 and abs(p.z(*b) - p.low) < 0.05
        if isinstance(p, Bell) or not level:  # no rafter ends along a slope
            return
        old = self.mats
        if self.name == WHITE:  # its rafter ends are dark under white eaves
            self.mats = old | {"trim": looks.paint(DARK, "wood")}
        super().edge_work(p, s, a, b)
        self.mats = old

    def floors(self, p):
        high = p is self.tall if isinstance(p, Bell) else p.low > 9.4
        return 3 if self.name == YELLOW and high else super().floors(p)

    def wall(self, p, s, ends, against, detail):
        self.tall = p if s == "n" else None  # the flared side of the gable has a floor more
        kind, door = p.kind, next(iter(self.doors.values()))
        sink = SINK if p.over[s] else 0.0
        p.z = lambda x, y: type(p).z(p, x, y) - sink
        if isinstance(p, Bell) and s == "e":  # its floors end at the foot of the gable, all along
            p.kind = "flat"
        if self.name == YELLOW and s == self.head and p is self.owner(s, door, 1):
            self.niche(p, s, ends, door, detail)
        else:
            super().wall(p, s, ends, against, detail)
        p.kind, self.tall = kind, None
        del p.z

    def niche(self, p, s, ends, door, detail):
        """The front wall with its door set back; on both sides of it the wall is the kit's."""
        a, b = ends
        t, long = door - self.line(p, s)[0], math.dist(a, b)
        spot = lambda k: tuple(q + (r - q) * k / long for q, r in zip(a, b, strict=True))  # noqa: E731
        lo, hi = t - NICHE, t + NICHE
        for c, d in ((0.0, lo), (hi, long)):
            super().wall(p, s, [spot(c), spot(d)], None, detail)
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        z, top = self.low + self.base, self.low + self.base + HEAD
        foot = min(self.ground(*w.at(k, 0)[:2]) for k in (lo, hi)) - 0.3
        w.flat(lo, hi, foot, z, "base")
        w.flat(lo, hi, top, self.low + p.low - 0.05, "wall")
        at, put = w.at, lambda mat, *q: self.m.poly(list(q), self.mats[mat])
        put("floor", at(lo, z), at(hi, z), at(hi, z, -SET_BACK), at(lo, z, -SET_BACK))
        put("trim", at(lo, top, -SET_BACK), at(hi, top, -SET_BACK), at(hi, top), at(lo, top))
        put("wall", at(lo, z), at(lo, z, -SET_BACK), at(lo, top, -SET_BACK), at(lo, top))
        put("wall", at(hi, z, -SET_BACK), at(hi, z), at(hi, top), at(hi, top, -SET_BACK))
        back = Wall(self.m, at(lo, 0, -SET_BACK)[:2], at(hi, 0, -SET_BACK)[:2], self.mats)
        row = next(q for q in sides.row_of(self.look, "front", 1) if q[1] == "door")
        sides.strip(back, z, top, [(NICHE, "door", row[2])], self.look, detail)
        for c, d in ((lo - 0.12, lo), (hi, hi + 0.12)):
            w.flat(c, d, z, top + 0.12, "trim", 0.035)
        w.flat(lo, hi, top, top + 0.12, "trim", 0.035)
        self.doorway = [w.at(k, 0)[:2] for k in (0, w.len, t)]


def front_wall(h, s, p):
    a, b = p.side(s)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), h.line(p, s)[0]


def lantern(w, s, z):
    w.mats = w.mats | {"black": looks.paint("#1c1d1e", "metal")}
    w.slab(s - 0.07, s + 0.07, z, z + 0.3, 0.14, "black")


def entry(h):
    """The white boards round the door's glazing and the three small panes over it."""
    w, t0 = front_wall(h, "n", h.main)
    s, z = next(iter(h.doors.values())) - t0, h.low + h.base
    w.flat(s - 1.42, s + 1.42, z + 2.22, z + 2.72, "trim", 0.03)
    for k in (-1, 0, 1):
        w.flat(s + 0.42 * k - 0.17, s + 0.42 * k + 0.17, z + 2.32, z + 2.6, "glass", 0.04)
    for side in (-1, 1):  # the panels of the door
        for low, high in ((0.2, 0.75), (0.9, 1.5), (1.65, 1.92)):
            q = s + 0.22 * side
            w.flat(q - 0.14, q + 0.14, z + low, z + high, "panel", -0.045)


def cape(h):
    w, t0 = front_wall(h, "s", h.main)
    s, z = next(iter(h.doors.values())) - t0, h.low + h.base
    for side in (-1, 1):
        lantern(w, s + 0.85 * side, z + 1.55)
        for low, high, mat in ((0.2, 0.75, "panel"), (0.9, 1.5, "panel"), (1.68, 1.9, "glass")):
            q = s + 0.22 * side
            w.flat(q - 0.14, q + 0.14, z + low, z + high, mat, -0.045)
    wing = min(h.solids, key=lambda p: p.x0)  # its front beside the house: the garage
    w, _ = front_wall(h, "s", wing)
    a, b = 0.28, 2.88
    foot = max(h.ground(*w.at(k, 0)[:2]) for k in (a, b)) + 0.02
    top = h.low + min(wing.low - 0.3, 2.75)
    w.flat(a, b, foot, top, "garage", 0.03)
    for k in range(1, 4):
        q = foot + (top - foot) * k / 4
        w.flat(a, b, q - 0.012, q + 0.012, "iron", 0.04)
    for c, d in ((a - 0.11, a), (b, b + 0.11)):
        w.flat(c, d, foot, top, "trim", 0.05)
    w.flat(a - 0.11, b + 0.11, top, top + 0.14, "trim", 0.05)


def gable(h):
    """The white panel in the top of the front gable; lantern and sign over the door."""
    p = next(q for q in h.parts if isinstance(q, Bell))
    w, t0 = front_wall(h, "e", p)
    z, (left, tip, knee) = 10.42, GABLE[:3]
    a = left[0] + (z - left[1]) * (tip[0] - left[0]) / (tip[1] - left[1])
    b = tip[0] + (tip[1] - z) * (knee[0] - tip[0]) / (tip[1] - knee[1])
    ring = [(a, z), (b, z), (tip[0], tip[1] - 0.05)]
    h.m.poly([w.at(y - t0, h.low + q, 0.03) for y, q in ring], h.mats["trim"])
    door = next(iter(h.doors.values()))
    w, t0 = front_wall(h, "e", h.owner("e", door, 1))
    s, z = door - t0, h.low + h.base
    lantern(w, s, z + HEAD + 0.18)
    w.slab(s - NICHE - 0.45, s - NICHE - 0.17, z + 1.5, z + 1.7, 0.03, "black")


def plaza():
    """The curved walk to the hipped house."""
    return LineString(WALK).buffer(0.55, cap_style="flat")


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        mats = looks.home_mats(b, known) | {"chimney": looks.material("brick", STACKS[name])}
        if name == WHITE:  # painted: no courses to see from the street
            mats["chimney"] = looks.material("stucco", STACKS[name])
        mats["panel"] = looks.paint("#363a40", "metal")
        h = Known(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        h.name = name
        if name == YELLOW:
            next(q for q in h.parts if math.isclose(q.y0, GABLE[0][0])).__class__ = Bell
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
            {WHITE: entry, LOW: cape, YELLOW: gable}[name](h)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
