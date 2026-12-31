"""Eight houses, a club house and a coach house that the kit builds from their looks
(looks/-4_1.json), each with what a look cannot say. All of it was seen in the street or from the
air, 2020 to 2026: arched panels and small shutters in gables, a round window in half, white bands
and crossed boards on a gable, small gables on a porch, a dormer with a pyramid for its roof, one
with six sides, louvres before the windows of a dormer, a porch under the main roof, beam ends,
wall dormers with arched windows and iron balconies, a fan window over a door, a flat dark deck
between slate slopes, clipped gables, a garage door with crossed boards, chimneys that are not of
red brick. The dentils and the brackets of one dormer and an arched board stand in the nomination
of 1978-80. UNVERIFIED: the sizes of all these parts, the place and the columns of the club house's
white wing, on which slope of the rear wing the dormer of the bell-shaped roof stands."""

import math
from contextlib import contextmanager
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

BUNGALOW, REDSHUT, PORCHED, WINE = "s-500_211", "s-517_229", "s-553_186", "s-534_244"
DIAMOND, BLUE, BELL, PYRAMID = "s-572_202", "s-555_263", "s-579_284", "s-614_235"
COACH, CLUB = "s-566_312", "1427130807"
IDS = (BUNGALOW, REDSHUT, PORCHED, WINE, DIAMOND, BLUE, BELL, PYRAMID, COACH, CLUB)
RECESS = 2.2  # how far the ground floor of the bell-shaped roof stands back
OPEN = 8.6  # the metres of it from the left that are a porch
FORE = 1.0  # how far the closed part right of the porch stands back
WAY = (11.4, 14.6)  # from where to where the bungalow's front is open before its door
DEEP = 1.4  # how far that door stands back
FRAMED = (BUNGALOW, CLUB)  # their windows show their sashes from across the street
WHITE = {"colors": {"wall": ["siding", "#eeece5"]}}  # the club house's low part with columns
CLIP = 0.6  # a clipped gable leans in from this share of the way to the ridge
# the chimneys in the order of the look that are not of the kit's red brick
STACKS = {
    BUNGALOW: [("stucco", "#8b8d8e")],
    REDSHUT: [("brick", "#c2ab93"), None],
    DIAMOND: [("brick", "#2f2b29")],
    BLUE: [("stucco", "#9b9c9b")],
    CLUB: [("brick", "#5b3a32")] * 3,
    PYRAMID: [("brick", "#9a7a5e")],
}
TINTS = {CLUB: {"flat": "#4a5053"}}  # the colour of a kind of roof that is not the main one's
PALE = {CLUB: (7, "#a3b39c")}  # a part of the look with a roof of its own colour


class Clipped(houses.Part):
    """A ridge along y whose two ends lean in at the top."""

    def ends(self):
        half = (self.x1 - self.x0) / 2
        return half * CLIP, half * (1 - CLIP)

    def z(self, x, y):
        knee, _ = self.ends()
        end = knee + max(min(y - self.y0, self.y1 - y), 0.0)
        return self.low + self.rise * min(x - self.x0, self.x1 - x, end)

    def knees(self, a, b):
        knee, _ = self.ends()
        if abs(b[0] - a[0]) < 0.05:
            return []
        ts = sorted((k - a[0]) / (b[0] - a[0]) for k in (self.x0 + knee, self.x1 - knee))
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts if 0 < t < 1]

    def planes(self):
        (knee, back), mid = self.ends(), (self.x0 + self.x1) / 2
        (x0, x1), (y0, y1) = (self.x0, self.x1), (self.y0, self.y1)
        e, f, s0, s1 = (mid, y0 + back), (mid, y1 - back), x0 + knee, x1 - knee
        return [[(x1, y0), (x1, y1), (s1, y1), f, e, (s1, y0)],
                [(x0, y1), (x0, y0), (s0, y0), e, f, (s0, y1)],
                [(s0, y0), (s1, y0), e], [(s1, y1), (s0, y1), f]]  # fmt: skip


class Seen(houses.House):
    """A house with stacks and low roofs in colours of their own; a door with a stoop of its own
    has no second one, a garage none."""

    count = 0

    def __init__(self, *row):
        super().__init__(*row)
        self.posts = []  # where the posts of its porches stand

    def before_a_door(self, q):
        """The kit asks this of every post before it draws it."""
        there = super().before_a_door(q)
        if not there:
            self.posts.append(q)
        return there

    def set_doors(self, porches):
        """One porch has a second way up, at its left end."""
        super().set_doors(porches)
        if self.row["id"] == PORCHED:
            deep = self.look["porches"][0]["deep"]
            self.groups.append((self.extent[self.head][0] - deep / 2, fore.FREE))

    @contextmanager
    def back(self, p, s, deep):
        """The wall of a part on one side `deep` metres behind its roof's edge."""
        old, p.over[s] = p.over[s], deep
        try:
            yield
        finally:
            p.over[s] = old

    def bay(self, spec):
        if self.row["id"] != BELL:
            super().bay(spec)
            return
        with self.back(self.main, "s", FORE):
            super().bay(spec)

    def wall(self, p, s, ends, against, detail):
        key, front = self.row["id"], p is self.main and s == self.head
        if key == BUNGALOW and front:
            self.entry(p, s, ends, against, detail)
        elif key == BELL and front:  # the porch on the left, a wall farther out on the right
            (a, y), (b, _) = ends
            self.piece(p, s, [(a, y), (OPEN, y)], against, detail)
            with self.back(p, s, FORE):
                y = self.wall_line(p, s)
                self.piece(p, s, [(OPEN, y), (b, y)], against, detail)
        elif key == CLUB and p is self.numbered[10] and s == self.head:
            with self.painted(WHITE):
                self.piece(p, s, ends, against, detail)
        else:
            self.piece(p, s, ends, against, detail)

    def piece(self, p, s, ends, against, detail):
        super().wall(p, s, ends, against, detail)
        if self.row["id"] in FRAMED and not against and self.floors(p):
            self.frames(p, s, ends)

    def frames(self, p, s, ends):
        """The sashes of the ground floor, and the wide flat boards round those in stucco."""
        w = Wall(self.m, self.xy(*ends[0]), self.xy(*ends[1]), self.mats)
        t0 = self.line(p, s)[0] + math.dist(p.side(s)[0], ends[0])
        stucco, z0 = self.row["id"] == BUNGALOW, self.low + self.base
        out = 0.03 if self.mats["wall"][0] == "siding" else -0.125
        for t, kind, more in self.row_on(p, s, self.name_of(s), 1, t0, w.len):
            wide, tall, sill, n = sides.size(kind, more)
            a, b, c, d = t - wide / 2, t + wide / 2, z0 + sill, z0 + sill + tall
            if kind == "french":
                n, sill = 2, 0.0
            elif kind in sides.DOORS:
                continue
            for k in range(n):
                e, f = a + wide * k / n, a + wide * (k + 1) / n
                if tall > 2:  # a leaf of a french door
                    grid(w, e, f, c, d, 2, 4, out, 0.08)
                    continue
                mid, cols, rows = (c + d) / 2, 4, 2
                if stucco:
                    cols, rows = (3, 2) if n == 3 and k == 1 else (1, 1)
                grid(w, e, f, mid, d, cols, rows, out)
                grid(w, e, f, c, mid, *((1, 1) if stucco else (cols, rows)), out)
            if stucco and wide > 0.5:
                for r in (
                    (a - 0.15, a, c, d),
                    (b, b + 0.15, c, d),
                    (a - 0.15, b + 0.15, d, d + 0.17),
                    (a - 0.15, b + 0.15, c - 0.15, c),
                ):
                    w.flat(*r, "casing", 0.07)

    def entry(self, p, s, ends, against, detail):
        """The door of the bungalow, back in the wall under the main roof: a floor, two dark posts
        in the line of the front, a beam, steps."""
        ((x0, y), (x1, _)), (a, b), high = ends, WAY, 3.75
        self.piece(p, s, [(x0, y), (a, y)], against, detail)
        self.piece(p, s, [(b, y), (x1, y)], against, detail)
        with self.back(p, s, p.over[s] + DEEP):
            self.piece(p, s, [(a, y + DEEP), (b, y + DEEP)], against, detail)
        for x in (a, b):
            cheek(self, x, y, y + DEEP, high)
        ring = [(a, y), (b, y), (b, y + DEEP), (a, y + DEEP)]
        self.face([(*q, self.base) for q in ring], "floor")
        self.face([(*q, high) for q in ring[::-1]], "wall")
        w = Wall(self.m, self.xy(a, y), self.xy(b, y), self.mats)
        w.flat(0, w.len, min(self.ground(*self.xy(*q)) for q in ring) - 0.3, self.low + self.base,
               "base")  # fmt: skip
        with self.painted(self.said[0]):
            w.mats = self.mats
            w.slab(0, w.len, self.low + high, self.low + p.z(a, y), 0.02, "trim")
            for x in (a + 0.22, b - 0.22):
                fore.post(self, (x, y + 0.14), "box", self.base, high)
            fore.steps(self, ((a + b) / 2, y), s, 1.0)

    def tinted(self, kind, colour):
        cat, name, _ = self.mats[kind]
        return self.mats | {kind: (cat, name.rsplit("_", 1)[0] + "_" + colour[1:], colour)}

    def chimney(self, x, y, top, mat=None):
        old, own = self.mats, STACKS.get(self.row["id"], [])
        if self.count < len(own) and own[self.count]:
            self.mats = old | {"chimney": looks.material(*own[self.count])}
        self.count += 1
        if self.row["id"] == BUNGALOW:  # low and wide along the ridge
            foot = self.low + self.main.z(x, y) - 0.5
            self.m.box(self.xy(x, y), self.u, (0.65, 0.36), foot, self.low + top,
                       mat or self.mats["chimney"])  # fmt: skip
        else:
            super().chimney(x, y, top, mat)
        self.mats = old

    def roof(self, p):
        old, key = self.mats, self.row["id"]
        colour = TINTS.get(key, {}).get(p.kind)
        if key in PALE and p is self.numbered[PALE[key][0]]:
            colour = PALE[key][1]
        if colour:
            self.mats = self.tinted("roof", colour)
        if key == DIAMOND and p is self.main and p.over["w"]:  # one slope down to the porch's edge
            p.x0, p.over["w"] = p.x0 + p.over["w"], 0.0
        if key == DIAMOND:  # only what stands under the porch's roof is dark, its edge is white
            self.mats = self.tinted("trim", self.look["trim"])
        super().roof(p)
        self.mats = old

    def sill_steps(self, groups):
        own = self.row["id"] in (BUNGALOW, BELL)
        if not own and not any(q["kind"] == "stoop" for q in self.look.get("porches", [])):
            super().sill_steps(groups)


def wall(h, s, p, out=0.0):
    """The wall of a part on a side, and where it begins in t."""
    away = fore.OUT[s]
    a, b = ((q[0] + away[0] * out, q[1] + away[1] * out) for q in p.side(s))
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), h.line(p, s)[0]


def face_of(h, spec):
    """The front of a dormer as a wall, with its foot and its eaves over the ground."""
    x0, x1, y0, y1, s, top = h.dormer_row(spec)
    p = houses.Part([x0, x1, y0, y1, "flat", top, 0])
    p.over = dict.fromkeys(houses.SIDES, 0.0)
    w, _ = wall(h, s, p)
    roof = max((q for q in h.solids if q.x0 <= (x0 + x1) / 2 <= q.x1
                and q.y0 <= (y0 + y1) / 2 <= q.y1), key=houses.Part.top)  # fmt: skip
    line = p.side(s)
    return w, min(roof.z(*q) for q in line) - 0.1, top - 0.3 * w.len


def paint(w, name, colour, cat="wood"):
    w.mats = w.mats | {name: looks.paint(colour, cat)}


def bar(w, p, q, wide, out, mat):
    """A flat board on a wall from p to q (metres along it, height)."""
    long = math.dist(p, q)
    s, z = -(q[1] - p[1]) / long * wide / 2, (q[0] - p[0]) / long * wide / 2
    ring = [(p[0] - s, p[1] - z), (q[0] - s, q[1] - z), (q[0] + s, q[1] + z), (p[0] + s, p[1] + z)]
    w.m.poly(fore.outward([w.at(*e, out) for e in ring], (*w.n, 0)), w.mats[mat])


def grid(w, a, b, c, d, cols, rows, out, edge=0.05):
    """A white sash or a leaf with its bars."""
    for r in ((a, a + edge, c, d), (b - edge, b, c, d), (a, b, c, c + edge), (a, b, d - edge, d)):
        w.flat(*r, "frame", out)
    for k in range(1, cols):
        s = a + (b - a) * k / cols
        w.flat(s - 0.014, s + 0.014, c, d, "frame", out)
    for k in range(1, rows):
        z = c + (d - c) * k / rows
        w.flat(a, b, z - 0.014, z + 0.014, "frame", out)


def cheek(h, x, y0, y1, top):
    """A piece of wall that runs back from the front, seen from both sides."""
    foot = min(h.ground(*h.xy(x, y)) for y in (y0, y1)) - h.low - 0.3
    for z0, z1, mat in ((foot, h.base, "base"), (h.base, top, "wall")):
        pts = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
        for r in (pts, pts[::-1]):
            h.face(r, mat)


def foot_of_gable(h, s, p):
    """The height from which the kit counts the windows of a gable."""
    return h.low + min(p.z(*q) for q in p.side(s))


def brackets(h, mat, r=0.5):
    """A curved bracket at both sides of every post of a porch, under its beam."""
    porches = [p for p in h.parts if p not in h.solids]
    for q in h.posts:
        p = next((p for p in porches if p.x0 <= q[0] <= p.x1 and p.y0 <= q[1] <= p.y1), None)
        for axis in (0, 1) if p else ():
            line = [e[axis] - q[axis] for e in h.posts if abs(e[1 - axis] - q[1 - axis]) < 0.03]
            for way in (1, -1):
                far = min((d * way for d in line if d * way > 0.05), default=0.0)
                step = (way, 0) if axis == 0 else (0, way)
                end = (q[0] + step[0] * 0.5, q[1] + step[1] * 0.5)
                if far < 1.3 or abs(p.z(*end) - p.z(*q)) > 0.02:  # no beam where the edge slopes
                    continue
                w = Wall(h.m, h.xy(*q), h.xy(*end), h.mats | {"bracket": mat})
                top = h.low + min(p.z(*q) - 0.3, p.low - houses.EDGE)  # under the ceiling too
                arc = [(math.pi * k / 8, math.pi * (k + 1) / 8) for k in range(4)]
                for u, v in arc:
                    ring = [(r - e * math.cos(g), top - r + e * math.sin(g))
                            for e, g in ((r, u), (r, v), (r - 0.09, v), (r - 0.09, u))]  # fmt: skip
                    for out in (0.03, -0.03):
                        face = [w.at(*e, out) for e in ring]
                        h.m.poly(fore.outward(face, (w.n[0] * out, w.n[1] * out, 0)),
                                 w.mats["bracket"])  # fmt: skip


def half(w, s, z, r, mat, out=0.03, rays=0):
    """A half round field on a wall with a board round it."""
    arc = [(s + r * math.cos(math.pi * k / 10), z + r * math.sin(math.pi * k / 10))
           for k in range(11)]  # fmt: skip
    w.m.poly([w.at(*q, out) for q in arc], w.mats[mat])
    sides.ring(w, s, z, r, 0.09, "trim", out=out + 0.02)
    w.flat(s - r - 0.09, s + r + 0.09, z - 0.09, z, "trim", out + 0.02)
    for k in range(1, rays + 1):
        t = math.pi * k / (rays + 1)
        bar(w, (s, z), (s + r * math.cos(t), z + r * math.sin(t)), 0.035, out + 0.015, "trim")


def leaves(w, s, wide, z0, z1, mat, leaf=0.34, out=0.05):
    """A shutter at each side of a window that is laid on the wall."""
    for a in (s - wide / 2 - 0.12 - leaf, s + wide / 2 + 0.12):
        w.slab(a, a + leaf, z0, z1, out, mat)


def louvres(w, s, wide, z0, z1):
    """Closed white shutters over a window."""
    paint(w, "gap", "#a9aaa6")
    w.slab(s - wide / 2 - 0.02, s + wide / 2 + 0.02, z0, z1, 0.07, "trim")
    for k in range(1, int((z1 - z0) / 0.1)):
        w.flat(s - wide / 2 + 0.06, s + wide / 2 - 0.06, z0 + 0.1 * k, z0 + 0.1 * k + 0.02, "gap",
               0.08)  # fmt: skip
    w.flat(s - 0.012, s + 0.012, z0, z1, "gap", 0.082)


def gable(h, s, p, t, wide, z, out, rise):
    """A small gable on the edge of a porch before the wall of a part."""
    w, t0 = wall(h, s, p)
    fore.house_roof(w, t - t0 - wide / 2, t - t0 + wide / 2, out, h.low + z, "gable", rise)


def bungalow(h):
    """Two garage doors down to the drive, each with two small panes."""
    p = h.numbered[1]
    w, t0 = wall(h, "s", p)
    paint(w, "leaf", "#3f4a45", "metal")
    for t in (1.45, 3.7):
        s = t - t0
        foot = h.ground(*w.at(s, 0, 0.2)[:2])
        top = min(foot + 2.15, h.low + p.low - 0.25)
        w.flat(s - 1.12, s + 1.12, foot - 0.3, top + 0.1, "casing", 0.03)
        w.flat(s - 1.0, s + 1.0, foot - 0.3, top, "leaf", 0.04)
        for k in range(1, 4):
            z = foot + (top - foot) * k / 4
            w.flat(s - 1.0, s + 1.0, z - 0.012, z + 0.012, "iron", 0.05)
        for d in (-0.5, 0.5):
            w.flat(s + d - 0.22, s + d + 0.22, top - 0.46, top - 0.14, "glass", 0.05)


def redshut(h):
    """A gable as wide as the left bay on its hipped roof, with a half round window."""
    q = h.numbered[1]
    p = houses.Part([q.x0 - 0.2, q.x0 + 3.0, q.y0, q.y1, "ridge_x", q.low, 0.98])
    p.over = dict.fromkeys(houses.SIDES, 0.0) | {"w": houses.OVER}
    h.roof(p)
    w, _ = wall(h, "w", p)
    h.m.poly([w.at(0, h.low + p.low), w.at(w.len, h.low + p.low), w.at(w.len / 2, h.low + p.top())],
             h.mats["wall"])  # fmt: skip
    half(w, w.len / 2, h.low + p.low + 0.5, 0.42, "glass", rays=3)


def porched(h):
    """A low point of the porch's roof over the way in; the narrow roof under the front gable;
    lattice between short piers under the porch; two small skylights on the left slope."""
    gable(h, "e", h.main, 9.7, 2.3, h.base + 2.75, 2.85, 0.75)
    w, _ = wall(h, "e", h.main)
    fore.house_roof(w, -0.3, w.len + 0.3, 0.5, h.low + h.main.low - 0.1, "shed", 0.35)
    for x in (5.4, 7.0):
        skylight(h, h.main, x, 4.2)
    shut = {"front": "w", "side": "n", "corner": ""}
    for p in h.parts:
        for s in "senw" if p.piece else "":
            if s not in p.joined + shut[p.piece]:
                lattice(h, p, s, p.joined + shut[p.piece])


def lattice(h, p, s, shut):
    """Slanting white laths before the dark under one side of a porch, and a pier at each post."""
    q = houses.Part([p.x0, p.x1, p.y0, p.y1, "flat", p.low, 0])
    q.over = {k: 0.0 if k in shut else 0.25 for k in houses.SIDES}
    ends = q.side(s)
    w = Wall(h.m, h.xy(*ends[0]), h.xy(*ends[1]), h.mats)
    paint(w, "dark", "#33322f")
    z1 = h.low + h.base - 0.14
    z0 = min(h.ground(*h.xy(*e)) for e in ends) - 0.1
    w.flat(0, w.len, z0, z1, "dark", 0.015)
    high = z1 - z0
    for k in range(int((w.len + high) / 0.2) + 1):
        a = 0.2 * k - high  # where a lath starts at the foot
        lo, hi = max(0.0, -a), min(high, w.len - a)
        if hi - lo > 0.1:
            bar(w, (a + lo, z0 + lo), (a + hi, z0 + hi), 0.045, 0.025, "trim")
            bar(w, (w.len - a - lo, z0 + lo), (w.len - a - hi, z0 + hi), 0.045, 0.03, "trim")
    w.slab(0, w.len, z1 - 0.02, z1 + 0.14, 0.05, "trim")
    axis = 0 if s in "sn" else 1
    for e in h.posts:
        t = abs(e[axis] - ends[0][axis])
        if abs(e[1 - axis] - ends[0][1 - axis]) < 0.2 and min(
            q.side(s)[0][axis], q.side(s)[1][axis]
        ) <= e[axis] <= max(ends[0][axis], ends[1][axis]):
            t = min(max(t, 0.17), w.len - 0.17)
            w.slab(t - 0.17, t + 0.17, z0, z1, 0.05, "base")


def skylight(h, p, x, y, wide=0.6, long=0.9):
    """A small window in a slope that rises along y."""
    for grow, up, mat in ((0.09, 0.07, "frame"), (0.0, 0.09, "glass")):
        a, b, c, d = x - wide / 2 - grow, x + wide / 2 + grow, y - grow, y + long * 0.7 + grow
        ring = [(q, r, p.z(q, r) + up) for q, r in ((a, c), (b, c), (b, d), (a, d))]
        h.face(ring, mat)
        for e, f in zip(ring, [*ring[1:], ring[0]], strict=True) if grow else ():
            h.face([(*e[:2], e[2] - 0.12), (*f[:2], f[2] - 0.12), f, e], mat)


def wine(h):
    """Dark red panels and shutters in both gables, and the arched board of the front one."""
    red = "#6d1f27"
    p = h.numbered[1]
    w, _ = wall(h, "w", p)
    paint(w, "red", red)
    z, mid = foot_of_gable(h, "w", p), w.len / 2
    more = h.look["windows"]["front"]["attic"][0][2]
    head = z + more.get("sill", 0.0) + more["h"]
    leaves(w, mid, more["w"], z + more["sill"], head, "red", 0.3)
    half(w, mid, head + 0.19, 0.45, "red")
    w, _ = wall(h, "w", p, houses.OVER + 0.02)
    sides.ring(w, w.len / 2, h.low + p.low, w.len * 0.38, 0.2, "trim", n=12)
    p = h.numbered[3]
    w, _ = wall(h, "s", p)
    more = h.look["windows"]["right"]["attic"][0][2]
    z = foot_of_gable(h, "s", p) + more["sill"] + more["h"] + 0.19
    half(w, w.len / 2, z, 0.45, "glass", rays=2)


def six(h, x, y, r, z0, z1, peak):
    """A dormer with six sides: walls with a window each, a board and a pointed roof."""
    pts = [(x + r * math.cos(math.tau * (k + 0.5) / 6), y + r * math.sin(math.tau * (k + 0.5) / 6))
           for k in range(6)]  # fmt: skip
    for a, b in zip(pts, [*pts[1:], pts[0]], strict=True):
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        w.flat(0, w.len, h.low + z0, h.low + z1, "wall")
        sides.flat_window(w, w.len / 2, h.low + z1 - 1.2, 0.7, 1.0, h.look)
        w.slab(-0.1, w.len + 0.1, h.low + z1 - 0.12, h.low + z1, 0.16, "trim")
        o = [(x + (q[0] - x) * 1.2, y + (q[1] - y) * 1.2) for q in (a, b)]
        h.face([(*o[0], z1), (*o[1], z1), (x, y, peak)], "roof")


def diamond(h):
    """The diamond window in the left gable, the dormer with six sides, the posts' brackets."""
    brackets(h, looks.paint("#2e2724"))
    for s, share in (("n", 0.5),):
        w, _ = wall(h, s, h.main)
        c, z = w.len * share, h.low + h.main.low + 2.2
        for r, mat, out in ((0.78, "trim", 0.03), (0.6, "frame", 0.04), (0.54, "glass", 0.05)):
            ring = [(c, z - r), (c + r, z), (c, z + r), (c - r, z)]
            w.m.poly([w.at(*q, out) for q in ring], w.mats[mat])
        for k in (-1, 1):
            bar(w, (c - 0.27, z - 0.27 * k), (c + 0.27, z + 0.27 * k), 0.04, 0.06, "frame")
    x, y0, y1, low, top = h.numbered[3].x1, 0.6, 3.35, 3.65, 6.2  # the end of the porch's roof
    for q in (
        [(x, y0, low), (x, y1, low), (x, y1, top)],
        [(x, y1, top), (x, y1, low), (x, y0, low)],
    ):
        h.face([(a - 0.04, b, c) for a, b, c in q], "wall")
    p = h.numbered[2]  # the left end of it, before the head of the last post
    y, z = p.y1 - 0.12, p.low - houses.EDGE
    end = [(p.x0, y, z), (p.x0, y, p.low), (p.x1, y, p.z(p.x1, y)), (p.x1, y, z)]
    for q in (end, end[::-1]):
        h.face(q, "wall")
    six(h, 5.2, 5.6, 1.35, 7.3, 9.7, 11.4)


def blue(h):
    """White bands and crossed boards on the front gable; a small gable over each way in; brackets
    at the posts; the small panes over the middle window of the gable."""
    brackets(h, h.mats["trim"])
    w, t0 = wall(h, "e", h.main)
    more = h.look["windows"]["front"]["attic"][1][2]
    a, z = w.len / 2 - more["w"] / 2, foot_of_gable(h, "e", h.main) + more["sill"]
    paint(w, "frame", h.look["trim"])
    grid(w, a, a + more["w"], z + more["h"] / 2, z + more["h"], 5, 3, 0.036, 0.01)
    slope, z0 = h.main.rise, h.low + h.main.low
    for z in (0.0, 0.42):
        cut = max(z - 0.1, 0.0) / slope
        w.slab(cut, w.len - cut, z0 + z - 0.1, z0 + z + 0.08, 0.05, "trim")
    top = z0 + h.main.top() - h.main.low
    for z, wide in ((top - 1.45, 1.5),):  # a collar under the ridge, and an X over it
        a, b = w.len / 2 - wide, w.len / 2 + wide
        w.slab(a, b, z - 0.08, z + 0.08, 0.07, "trim")
        for q in (-1, 1):
            bar(w, (w.len / 2 - 0.55 * q, z), (w.len / 2 + 0.55 * q, z + 0.85), 0.1, 0.06, "trim")
    t = next(iter(h.doors.values()))
    low = h.look["porches"][0]["height"]
    gable(h, "e", h.main, t, 2.6, low, 2.95, 0.75)
    gable(h, "s", h.main, 12.2, 2.4, low, 2.95, 0.85)


def recessed(h):
    """The porch under the lower slope of the main roof, on the left; the ends of the slope."""
    p, spec = h.main, h.said[0]
    q = houses.Part([p.x0, OPEN, p.y0, p.y0 + RECESS, "flat", p.low - houses.EDGE + 0.1, 0.0])
    q.piece, q.joined = "front", "e"  # against the closed part
    with h.painted(spec):
        fore.porch(h, q, spec, "n")
    closed = p.y0 + FORE
    for x in (OPEN, p.side("s")[1][0]):
        cheek(h, x, closed, p.y0 + RECESS, p.low)
    edge, back = p.y0, h.wall_line(p, "s")
    for x, _ in p.side("s"):
        z = p.low - houses.EDGE
        pts = [(x, edge, z), (x, back, z), (x, back, p.z(x, back)), (x, edge, p.low)]
        for r in (pts, pts[::-1]):
            h.face(r, "wall")


def cornice(w, z):
    """The cornice of the large dormer with dentils and a bracket at each end, and its rakes."""
    n = round(w.len / 0.24)
    w.slab(-0.25, w.len + 0.25, z + 0.06, z + 0.24, 0.34, "trim")
    w.slab(-0.1, w.len + 0.1, z - 0.08, z + 0.06, 0.08, "trim")
    for k in range(n):
        t = w.len * (k + 0.5) / n
        w.slab(t - 0.065, t + 0.065, z - 0.08, z + 0.06, 0.2, "trim")
    for t in (0.0, w.len - 0.2):
        w.slab(t, t + 0.2, z - 0.35, z + 0.06, 0.3, "trim")
        w.slab(t + 0.02, t + 0.18, z - 0.62, z - 0.35, 0.16, "trim")
    m, up = w.len / 2, 0.3 * w.len
    for a, sign in ((-0.25, 1), (w.len + 0.25, -1)):  # the rakes, in front of the gable
        q = [(a, z + 0.09), (m, z + up - 0.02), (m, z + up + 0.2), (a, z + 0.31)]
        r = q[::sign]
        w.m.poly([w.at(*e, 0.3) for e in r], w.mats["trim"])
        over = [w.at(*q[3], 0.3), w.at(*q[2], 0.3), w.at(*q[2], -0.3), w.at(*q[3], -0.3)]
        w.m.poly(over[::sign], w.mats["roof"])
        under = [w.at(*q[0], -0.05), w.at(*q[1], -0.05), w.at(*q[1], 0.3), w.at(*q[0], 0.3)]
        w.m.poly(under[::sign], w.mats["trim"])


def bell(h):
    recessed(h)
    big, left, right = h.look["dormers"][:3]
    w, foot, eaves = face_of(h, big)
    paint(w, "beam", "#7d4334")
    cornice(w, h.low + eaves)
    each = min(0.9, (w.len - 0.4) / 2 - 0.2)
    for k in (-0.5, 0.5):
        s, head = w.len / 2 + k * (each + 0.25), h.low + eaves - 0.12
        louvres(w, s, each, max(h.low + foot + 0.3, head - 1.3), head)
    sides.flat_window(w, w.len / 2, h.low + eaves + 0.35, 0.6, 0.7, h.look)
    for k in range(round(w.len / 0.45) + 1):  # beam ends under it
        t = w.len * k / round(w.len / 0.45)
        w.slab(t - 0.07, t + 0.07, h.low + foot - 0.12, h.low + foot + 0.06, 0.24, "beam")
    w, foot, eaves = face_of(h, left)
    paint(w, "red", "#8e3a32")
    half(w, w.len / 2, h.low + eaves + 0.02, 0.36, "red", 0.03, 3)
    w, foot, eaves = face_of(h, right)
    head = h.low + eaves - 0.12
    louvres(w, w.len / 2, 0.9, max(h.low + foot + 0.3, head - 1.3), head)


def pyramid(h):
    """A broad dormer in the middle of the front slope with a tall pointed roof of four sides."""
    skirt(h, 3.65, 4.15, 0.26)
    x0, y0, wide, eaves, peak = 4.9, 4.2, 4.6, 9.95, 14.7
    p = houses.Part([x0, x0 + wide, y0, y0 + wide, "flat", eaves, 0])
    p.over = dict.fromkeys(houses.SIDES, 0.0)
    for s in "wsn":
        w, _ = wall(h, s, p)
        w.flat(0, w.len, h.low + 7.0, h.low + eaves, "wall")
        w.slab(-0.25, w.len + 0.25, h.low + eaves - 0.14, h.low + eaves, 0.25, "trim")
        for k in (-1, 0, 1) if s == "w" else ():
            sides.flat_window(w, w.len / 2 + 1.3 * k, h.low + eaves - 1.3, 0.95, 0.98, h.look)
    a, b, c, d, m = x0 - 0.25, x0 + wide + 0.25, y0 - 0.25, y0 + wide + 0.25, x0 + wide / 2
    tip, ring = (m, y0 + wide / 2, peak), [(a, c), (b, c), (b, d), (a, d)]
    for q, r in zip(ring, [*ring[1:], ring[0]], strict=True):
        h.face([(*q, eaves), (*r, eaves), tip], "roof")


def skirt(h, z0, z1, deep):
    """The shingles of the upper floor flare out over the ground floor: along the left, round the
    bay there, the front and the right in one piece."""
    n, w, s = (h.main.side(k) for k in "nws")
    q, (lo, hi) = h.look["bays"][0], h.extent["n"]
    mid = -(lo + (hi - lo) * q["at"])
    bay_ = [(mid - a, n[0][1] + o) for a, o in fore.outline("canted", q["wide"], q["deep"])]
    line = [n[0], *bay_, w[0], s[0], s[1]]
    ways = []
    for a, b in zip(line, line[1:], strict=False):
        long = math.dist(a, b)
        ways.append(((b[1] - a[1]) / long, -(b[0] - a[0]) / long))
    edge = []
    for p, u, v in zip(line, [ways[0], *ways], [*ways, ways[-1]], strict=True):
        k = deep / (1 + u[0] * v[0] + u[1] * v[1])
        edge.append((p[0] + (u[0] + v[0]) * k, p[1] + (u[1] + v[1]) * k))
    mats, h.mats = h.mats, h.mats | {"skirt": looks.material("shingles", "#eceae4")}
    for a, b, c, d in zip(line, line[1:], edge, edge[1:], strict=False):
        h.face([(*c, z0), (*d, z0), (*b, z1), (*a, z1)], "skirt")
        h.face([(*a, z0), (*b, z0), (*d, z0), (*c, z0)], "skirt")
    for a, c in ((line[0], edge[0]), (line[-1], edge[-1])):
        for r in ([(*a, z0), (*c, z0), (*a, z1)], [(*a, z1), (*c, z0), (*a, z0)]):
            h.face(r, "skirt")
    h.mats = mats


def coach(h):
    """The crossed boards of the wide door."""
    w, t0 = wall(h, "s", h.main)
    paint(w, "cross", "#c0c6c6")
    lo, hi = h.extent["s"]
    row = h.look["windows"]["front"]["1"][0]
    s, wide, high = lo + (hi - lo) * row[0] - t0, row[2]["w"], row[2]["h"]
    z = h.low + h.base
    for k in range(3):
        a, b = s - wide / 2 + wide * k / 3, s - wide / 2 + wide * (k + 1) / 3
        for u, v in (((a, z + 0.05), (b, z + high - 0.05)), ((a, z + high - 0.05), (b, z + 0.05))):
            bar(w, u, v, 0.12, 0.05, "cross")
        w.flat(a - 0.05, a + 0.05, z, z + high, "cross", 0.045)


def wall_dormer(h, y):
    """A gable of brick through the eaves with an arched window and a small iron balcony."""
    x0, z0, eaves = h.numbered[3].x0 - 0.02, 2.95, 5.3
    p = houses.Part([x0, 4.4, y - 0.95, y + 0.95, "ridge_x", eaves, 1.25])
    p.over = dict.fromkeys(houses.SIDES, 0.0)
    h.roof(p)
    for s in "wsn":
        w, _ = wall(h, s, p)
        ring = [w.at(0, h.low + z0), w.at(w.len, h.low + z0), w.at(w.len, h.low + eaves)]
        peak = [w.at(w.len / 2, h.low + p.top())] if s == "w" else []
        h.m.poly([*ring, *peak, w.at(0, h.low + eaves)], h.mats["wall"])
        if s != "w":
            continue
        h.m.poly([w.at(0, h.low + z0, -0.6), w.at(w.len, h.low + z0, -0.6),
                  w.at(w.len, h.low + z0), w.at(0, h.low + z0)], h.mats["trim"])  # fmt: skip
        m, z = w.len / 2, h.low + 3.2
        sides.flat_window(w, m, z, 1.15, 2.25, h.look, "arch")
        w.flat(m - 0.02, m + 0.02, z, z + 2.2, "frame", 0.045)
        for k in (0.55, 1.1, 1.65):
            w.flat(m - 0.57, m + 0.57, z + k - 0.012, z + k + 0.012, "frame", 0.045)
        for a in (0.0, w.len):  # white boards along the gable
            bar(w, (a, h.low + eaves), (m, h.low + p.top()), 0.14, 0.04, "trim")
        w.slab(m - 0.8, m + 0.8, z - 0.12, z - 0.05, 0.5, "iron")
        w.slab(m - 0.8, m + 0.8, z + 0.8, z + 0.85, 0.5, "iron", back=0.46)
        for e in (m - 0.8, m + 0.77):
            w.slab(e, e + 0.03, z + 0.8, z + 0.85, 0.5, "iron")
        for k in range(13):
            e = m - 0.8 + 1.57 * k / 12
            w.slab(e, e + 0.025, z - 0.05, z + 0.8, 0.5, "iron", back=0.475)


def club(h):
    """What the club house has at its two streets and on its deck."""
    for y in (20.0, 17.0, 14.0):
        wall_dormer(h, y)
    front = h.numbered[0]
    w, t0 = wall(h, "s", front)
    lo, hi = h.extent["s"]
    look = h.look["windows"]["front"]
    for at, _, more in look["attic"]:
        s = lo + (hi - lo) * at - t0
        if 0 < s < w.len:
            z = foot_of_gable(h, "s", front) + more["sill"]
            leaves(w, s, more["w"], z - 0.05, z + more["h"] + 0.05, "shutter")
    door = next(q for q in look["1"] if q[1] == "french")
    s, high = lo + (hi - lo) * door[0] - t0, h.low + h.base + door[2]["h"]
    half(w, s, high + 0.16, door[2]["w"] / 2, "glass", rays=5)
    for k in (1, 2):  # the gables to the street: a big chimney on the top of each, two windows
        w, _ = wall(h, "w", h.numbered[k])
        mid = w.len / 2
        for e in (-1.45, 1.45):
            z = h.low + 3.65
            sides.flat_window(w, mid + e, z, 0.95, 1.4, h.look, "sash")
            w.slab(mid + e - 0.6, mid + e + 0.6, z - 0.12, z, 0.07, "trim")
        p = h.numbered[k]
        y, top = (p.y0 + p.y1) / 2, p.top()
        h.m.box(h.xy(p.x0 + 0.5, y), h.u, (0.52, 0.8), h.low + top - 1.6, h.low + top + 1.9,
                h.mats["wall"])  # fmt: skip
        h.m.box(h.xy(p.x0 + 0.5, y), h.u, (0.57, 0.85), h.low + top + 1.75, h.low + top + 1.98,
                h.mats["wall"], bottom=True)  # fmt: skip
        if k == 2:  # the pale square stone between them
            paint(w, "plaque", "#d3ccbb", "concrete")
            w.slab(mid - 0.45, mid + 0.45, h.low + 2.7, h.low + 3.5, 0.05, "plaque")
    w, t0 = wall(h, "w", h.numbered[3])
    w.slab(0, w.len, h.low + 4.62, h.low + 4.85, 0.16, "trim")
    lo, hi = h.extent["w"]
    for at, kind, more in h.look["windows"]["left"]["1"]:  # keystones of the three under the arches
        if kind == "french":
            s, z = lo + (hi - lo) * at - t0, h.low + h.base + more.get("sill", 0.0) + more["h"]
            w.slab(s - 0.1, s + 0.1, z, z + 0.28, 0.06, "trim")
    colonnade(h, h.numbered[10])
    copper = looks.paint("#7fa596", "metal")
    top = h.low + h.numbered[4].low
    for x, y in ((9.5, 15.5), (27.5, 16.5)):
        h.m.box(h.xy(x, y), h.u, (0.6, 0.6), top, top + 0.7, copper)
    for x, y in ((5.6, 11.0), (12.5, 17.5), (20.5, 16.5)):
        h.m.box(h.xy(x, y), h.u, (0.55, 0.55), top, top + 0.25, h.mats["trim"])


def colonnade(h, p):
    """Round white columns and a cornice before the low white part between the gables."""
    w, t0 = wall(h, "s", p)
    lo, hi = h.extent["s"]
    row = h.look["windows"]["front"]["1"]
    row = [lo + (hi - lo) * q[0] - t0 for q in row if q[1] == "pair"]
    top, y = p.low - 0.42, p.side("s")[0][1] - 0.45
    foot = min(h.ground(*w.at(s, 0, 0.7)[:2]) for s in (0, w.len)) - 0.3
    w.slab(0, w.len, foot, h.low + h.base, 0.75, "base")
    w.slab(0, w.len, h.low + top, h.low + p.low + 0.02, 0.75, "trim")
    for s in (0.3, *((a + b) / 2 for a, b in zip(row, row[1:], strict=False)), w.len - 0.3):
        fore.post(h, (p.side("s")[0][0] + s, y), "round", h.base, top, 0.16)


MADE = {
    BUNGALOW: bungalow,
    REDSHUT: redshut,
    PORCHED: porched,
    WINE: wine,
    DIAMOND: diamond,
    BLUE: blue,
    BELL: bell,
    PYRAMID: pyramid,
    COACH: coach,
    CLUB: club,
}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        key, known, said = b["id"], table[b["id"]], b["says"].get("porches")
        if key in (BELL, BUNGALOW):  # its porch lies under the main roof and is drawn here
            b = b | {"says": b["says"] | {"porches": [{"kind": "none"}]}}
        h = Seen(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        h.said, h.numbered = said, list(h.parts)
        if key == BELL:
            h.main.over["s"] = RECESS
        elif key == COACH:
            h.main.__class__ = Clipped
        elif key == DIAMOND:  # the porch goes on round the right corner
            for q, name, on in zip(h.numbered[2:], ("front", "side", "corner"), "sw", strict=False):
                q.piece, q.joined = name, on
            h.numbered[4].piece, h.numbered[4].joined = "corner", "en"
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        with m.inferred():
            MADE[key](h)
        if h.doorway:
            p.homes.append((key, *h.doorway))
        p.fronts += h.fronts
