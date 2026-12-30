"""Eight houses and a garage that the kit builds from their looks (looks/-3_1.json), each with what
a look cannot say. Seen in the street, October 2026: a large front gable with an arched window between
two small ones and an oval window beside the door; steep pointed front gables; a wide shed dormer
over a white portico with an arch in it; a chimney, white with red brick at its top and two clay
pots, up the middle of a front gable between two half-round windows, over a sun porch glazed all
round; a porch closed with cream lattice; beam ends and a low wall of round field stones at a
recessed porch; half timbers in a front gable; a lawn behind a retaining wall of old concrete with
stairs at its left end; a green pipe rail along the pavement; small windows in garage doors.
Seen from above in Google Earth, by eye, December 2026: the clipped front gables, the flat roofs at
the back in their own colours, the colours of the chimneys, the decks behind two houses.
UNVERIFIED: all sizes, how many rafters, slats, posts and stones; where the two white stacks and the
decks stand; that the lawn is level behind the retaining wall, how many steps it has."""

import math
import random
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

PALLADIAN, POINTED, HOOD = "s-425_178", "s-405_201", "s-460_216"
CHIMNEY, PERGOLA = "s-451_231", "s-434_251"
SWEEP, STAIRS = "s-397_215", "s-432_167"
LATTICE, GARAGE = "s-416_191", "s-465_249"
IDS = (PALLADIAN, POINTED, HOOD, CHIMNEY, PERGOLA, SWEEP, STAIRS, LATTICE, GARAGE)
STACKS = {PALLADIAN: "#e8e6df", POINTED: "#4a3f3a", SWEEP: "#6a4636", PERGOLA: "#8e5142"}
CLIPPED = {STAIRS: "w", SWEEP: "e"}  # the end of the main roof that leans in at the top
KNEE = 0.72  # the clip begins at this share of the way from the eaves to the ridge
BACKS = {STAIRS: "#dedcd4", SWEEP: "#5a544e", PERGOLA: "#55585b"}  # roofs that are not the main one
CONCRETE = looks.material("concrete", "#a7a196")
LAWN = ("grass", "city_lawn", "#4b5d2c")
STONES = ("#a89f8e", "#b5ab98", "#968e80", "#bdb5a6", "#a39480")
BLIND = {"windows": 40}  # so many windows that the kit finds room for none


class Clipped(houses.Part):
    """A ridge along x of which one end, `clip`, leans in at the top."""

    def ends(self):
        half = (self.y1 - self.y0) / 2
        return half * KNEE, half * (1 - KNEE)  # in from the eaves, back from the gable

    def z(self, x, y):
        run = max(x - self.x0 if self.clip == "w" else self.x1 - x, 0.0)
        return self.low + self.rise * min(y - self.y0, self.y1 - y, self.ends()[0] + run)

    def knees(self, a, b):
        edge = self.x0 if self.clip == "w" else self.x1
        if abs(b[1] - a[1]) < 0.05 or abs(a[0] - edge) > 1.0:
            return []
        knee = self.ends()[0] + min(abs(a[0] - edge), self.ends()[1] - 0.05)
        ts = sorted((k - a[1]) / (b[1] - a[1]) for k in (self.y0 + knee, self.y1 - knee))
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts if 0 < t < 1]

    def planes(self):
        (knee, back), mid = self.ends(), (self.y0 + self.y1) / 2
        s0, s1 = self.y0 + knee, self.y1 - knee
        a, b, c, d = (self.x0, self.y0), (self.x1, self.y0), (self.x1, self.y1), (self.x0, self.y1)
        if self.clip == "w":
            e, f, p, q = (self.x0 + back, mid), (self.x1, mid), (self.x0, s0), (self.x0, s1)
            return [[a, b, f, e, p], [c, d, q, e, f], [q, p, e]]
        e, f, p, q = (self.x0, mid), (self.x1 - back, mid), (self.x1, s0), (self.x1, s1)
        return [[a, b, p, f, e], [c, d, e, f, q], [p, q, f]]


class House(houses.House):
    """A house of the kit whose front dormer, porch, roofs or chimneys are its own."""

    def __init__(self, m, row, *more):
        super().__init__(m, row, *more)
        if row["id"] == CHIMNEY:  # its sun porch is drawn here (sun_porch)
            self.porch = next(q for q in self.look["porches"] if q["kind"] == "enclosed")
            self.look = self.look | {
                "porches": [q for q in self.look["porches"] if q is not self.porch]
            }
        if row["id"] in CLIPPED:
            self.main.__class__, self.main.clip = Clipped, CLIPPED[row["id"]]

    def chimney(self, *spot):
        colour = STACKS.get(self.row["id"])
        with self.painted({"colors": {"chimney": colour}} if colour else None):
            super().chimney(*spot)

    def walls(self, p, *more):
        smooth = self.row["id"] == PERGOLA and p.kind == "ridge_y"  # the front gable is stucco
        with self.painted({"colors": {"wall": ["stucco", "#dfe0db"]}} if smooth else None):
            super().walls(p, *more)

    def wall(self, p, s, ends, against, detail):
        super().wall(p, s, ends, against, detail)
        if self.row["id"] == SWEEP and p is self.main and s == self.head and detail:
            half_timbers(self, p, ends)

    def roof(self, p):
        if self.row["id"] == SWEEP and p is self.main:  # one slope from the ridge to the low eaves
            q = next(q for q in self.parts if q.kind == "shed_s")
            p.y1, p.over["n"] = q.y0, 0.0
        own = p in self.solids and p is not self.main and p.kind in ("flat", "hip")
        colour = BACKS.get(self.row["id"]) if own else None
        with self.painted({"colors": {"roof": colour}} if colour else None):
            super().roof(p)

    def dormer(self, d, spec=None):
        key, front = self.row["id"], (spec or {}).get("side", "front") == "front"
        if spec and front and key == POINTED:
            pointed(self, d)
        elif spec and front and key == PERGOLA:
            pointed(self, d, 1.7, (0.6, 0.95, "sash"))
        elif spec and front and key in (PALLADIAN, HOOD):
            super().dormer(d, spec | BLIND)
            (palladian if key == PALLADIAN else three)(self, d)
        else:
            super().dormer(d, spec)


def half_timbers(h, p, ends):
    """White boards in the front gable, between them its window."""
    a, b = ends
    w, z0 = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), p.z(*a) + 0.1
    top = lambda s: p.z(a[0], a[1] + (b[1] - a[1]) * s / w.len) - 0.12  # noqa: E731
    mid, free, z1 = w.len / 2, 0.85, z0 + 1.55
    at = lambda s, z: w.at(s, h.low + z, 0.028)  # noqa: E731
    run = (z1 - z0) / p.rise
    w.flat(0.3, w.len - 0.3, h.low + z0, h.low + z0 + 0.14, "trim", 0.028)
    w.flat(run + 0.15, w.len - run - 0.15, h.low + z1, h.low + z1 + 0.14, "trim", 0.028)
    n = round(w.len / 0.85)
    for k in range(1, n):
        s = w.len * k / n
        low = z1 + 0.14 if abs(s - mid) < free else z0 + 0.14
        if min(top(s - 0.07), top(s + 0.07)) > low + 0.15:
            ring = [(s - 0.07, low), (s + 0.07, low), (s + 0.07, top(s + 0.07)),
                    (s - 0.07, top(s - 0.07))]  # fmt: skip
            h.m.poly([at(*q) for q in ring], h.mats["trim"])


def before(h, d):
    """The front of a dormer as a wall, and the height of its foot over the ground at `h.low`."""
    x0, x1, y0, y1, s, _ = d
    a, b = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)),
            "n": ((x1, y1), (x0, y1)), "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    p = max((q for q in h.solids if q.x0 <= mid[0] <= q.x1 and q.y0 <= mid[1] <= q.y1),
            key=houses.Part.top)  # fmt: skip
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), p.z(*mid), p


def palladian(h, d):
    """A round-headed window between two lower ones, under one trim."""
    w, foot, _ = before(h, d)
    z, mid = h.low + foot + 0.45, w.len / 2
    for t in (mid - 0.87, mid + 0.87):
        sides.flat_window(w, t, z, 0.55, 1.05, h.look)
    sides.flat_window(w, mid, z, 0.85, 1.6, h.look, "arch")


def three(h, d):
    """Three windows across a wide dormer, the middle one small, shutters at the others."""
    w, foot, _ = before(h, d)
    z, top = h.low + foot + 0.3, h.low + d[5] - 0.47
    for k in range(3):
        t = w.len * (2 * k + 1) / 6
        wide, foot_ = (0.65, z + 0.45) if k == 1 else (0.95, z)
        sides.flat_window(w, t, foot_, wide, top - foot_, h.look)
        for a in () if k == 1 else (t - 0.6 - 0.42, t + 0.6):
            w.slab(a, a + 0.42, z - 0.05, top + 0.05, 0.05, "shutter")


def pointed(h, d, rise=1.25, window=(1.5, 1.2, "pair")):
    """A dormer with a steep gable to the street and one window."""
    w, foot, p = before(h, d)
    x0, x1, y0, y1, s, top = d
    way, along = 1 if s in "sw" else -1, s in "ew"
    half = ((y1 - y0) if along else (x1 - x0)) / 2
    eaves = top - half * rise
    edge = h.face_of(p, s)
    far = edge + way * p.run_to(top - p.low)
    box = {"s": (x0, x1, y0, far), "n": (x0, x1, far, y1), "w": (x0, far, y0, y1),
           "e": (far, x1, y0, y1)}[s]  # fmt: skip
    q = houses.Part([*box, "ridge_x" if along else "ridge_y", eaves, rise])
    q.over = dict.fromkeys(houses.SIDES, 0.0)
    for f in q.planes():
        h.face([(x, y, q.z(x, y) + 0.04) for x, y in f], "roof")
    for side in houses.SIDES:
        a, b = q.side(side)
        if side == {"s": "n", "n": "s", "e": "w", "w": "e"}[s]:
            continue
        if side != s:
            low = [min(p.z(*e) - 0.05, eaves) for e in (a, b)]
            h.face([(*a, low[0]), (*b, low[1]), (*b, eaves), (*a, eaves)], "wall")
            continue
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        h.face([(*a, foot - 0.1), (*b, foot - 0.1), (*b, eaves), (*mid, top), (*a, eaves)], "wall")
    z, m, deep = h.low + eaves, half, 0.2
    for t, way_ in ((0.0, 1), (2 * half, -1)):  # the white boards along the gable
        ring = [(t, z - deep), (m, z + half * rise - deep), (m, z + half * rise + 0.06),
                (t, z + 0.06)]  # fmt: skip
        h.m.poly([w.at(i, k, 0.06) for i, k in ring[::way_]], h.mats["trim"])
    sides.flat_window(w, m, h.low + foot + 0.35, *window[:2], h.look, window[2])


def front(h, t=None):
    """The front wall that shows at `t` of the front, and `t` along it."""
    lo, hi = h.extent[h.head]
    t = (lo + hi) / 2 if t is None else t
    p = h.owner(h.head, t, 1)
    a, b = p.side(h.head)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, h.head)[0]


def oval(h, away=1.6, edge=0.09):
    """Left of the door, in a white frame."""
    w, t = front(h, h.groups[0][0] - away)
    for more, mat, out in ((edge, "trim", 0.03), (0.0, "glass", 0.045)):
        ring = [math.tau * k / 16 for k in range(16)]
        h.m.poly([w.at(t + (0.26 + more) * math.cos(q),
                       h.low + h.base + 1.55 + (0.42 + more) * math.sin(q), out) for q in ring],
                 h.mats[mat])  # fmt: skip


def deck(h, at, wide, deep, floor, rail):
    """A raised deck of boards at the back, with a rail round it."""
    s = h.side_named("back")
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * at
    p = h.owner(s, t, 1)
    a, b = p.side(s)
    w, t = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, s)[0]
    c, z = t - wide / 2, h.low + h.base - 0.05
    h.m.box(w.at(t, 0, deep / 2)[:2], w.u, (wide / 2, deep / 2), z - 0.22, z, floor, bottom=True)
    round_ = [(c, 0.1), (c, deep - 0.06), (c + wide, deep - 0.06), (c + wide, 0.1)]
    for (s0, o0), (s1, o1) in zip(round_, round_[1:], strict=False):
        g = Wall(h.m, w.at(s0, 0, o0)[:2], w.at(s1, 0, o1)[:2], h.mats)
        for high in (0.12, 0.9):
            h.m.box(g.at(g.len / 2, 0)[:2], g.u, (g.len / 2, 0.035), z + high, z + high + 0.07,
                    rail, bottom=True)  # fmt: skip
        n = round(g.len / 0.2)
        for k in range(n + 1):
            post = k % 9 == 0 or k == n
            q, half = g.at(g.len * k / n, 0)[:2], 0.05 if post else 0.016
            foot = h.ground(*q) - 0.2 if post else z + 0.12
            h.m.box(q, g.u, (half, half), foot, z + (1.02 if post else 0.9), rail)


def gable_house(h):
    oval(h)
    deck(h, 0.5, 6.0, 3.2, looks.paint("#8a4a36", "wood"), h.mats["trim"])


def portico(h, half=0.98, out=0.88, rise=0.42):
    """Two round columns under the outer edge of the hood and an arch between them."""
    w, t = front(h, h.groups[0][0])
    z, top, r, trim = h.low + h.base - 0.05, h.low + h.base + 2.34, 0.09, h.mats["trim"]
    for k in (t - half, t + half):
        c = w.at(k, 0, out)[:2]
        ring = [(c[0] + r * math.cos(math.tau * j / 10), c[1] + r * math.sin(math.tau * j / 10))
                for j in range(10)]  # fmt: skip
        h.m.prism(ring, z, top, trim)
    n, wide = 12, half - r
    line = [(t - wide * math.cos(math.pi * k / n), top - rise + rise * math.sin(math.pi * k / n))
            for k in range(n + 1)]  # fmt: skip
    for (a, za), (b, zb) in zip(line, line[1:], strict=False):
        for o, way in ((out + 0.08, 1), (out - 0.08, -1)):
            h.m.poly([w.at(*q, o) for q in ((a, za), (b, zb), (b, top), (a, top))][::way], trim)


def screens(h):
    """Cream lattice between the posts of the front porch, two brown screen doors in it."""
    w, _ = front(h)
    q, cream = h.look["porches"][0], looks.paint("#e0d3ae")
    lo, hi = h.extent[h.head]
    mid = (lo + hi) / 2 - h.line(h.owner(h.head, (lo + hi) / 2, 1), h.head)[0]
    door = h.groups[0][0] - h.line(h.owner(h.head, (lo + hi) / 2, 1), h.head)[0]
    a, b, line = mid - q["wide"] / 2 + 0.25, mid + q["wide"] / 2 - 0.25, q["deep"] - 0.27
    z0, z1, half = h.low + h.base, h.low + q["height"] - 0.12, 0.85
    mats = h.mats | {"lath": cream}

    def panel(e, f):
        g = Wall(h.m, w.at(e[0], 0, e[1])[:2], w.at(f[0], 0, f[1])[:2], mats)
        g.flat(0, g.len, z0, z1, "glass")
        for z in (z0, z0 + 0.8, z1 - 0.12):
            g.slab(0, g.len, z, z + 0.12, 0.05, "lath")
        n, tall = max(1, round(g.len / 1.2)), z1 - z0
        for k in range(n + 1):
            s = min(max(g.len * k / n, 0.05), g.len - 0.05)
            g.slab(s - 0.05, s + 0.05, z0, z1, 0.05, "lath")
        s = -tall
        while s < g.len:  # the slats, cut at both ends of the panel, one way and the other
            c, d = max(s, 0.0), min(s + tall, g.len)
            if d - c > 0.1:
                for turn, out in ((1, 0.02), (-1, 0.03)):
                    x = (c, d) if turn > 0 else (g.len - c, g.len - d)
                    ring = [(x[0], z0 + c - s), (x[1], z0 + d - s), (x[1], z0 + d - s + 0.06),
                            (x[0], z0 + c - s + 0.06)]  # fmt: skip
                    h.m.poly([g.at(*p, out) for p in ring[::turn]], cream)
            s += 0.24

    panel((a, 0), (a, line))
    panel((a, line), (door - half, line))
    if b - door - half > 0.2:
        panel((door + half, line), (b, line))
    panel((b, line), (b, 0))
    g = Wall(h.m, w.at(door - half, 0, line)[:2], w.at(door + half, 0, line)[:2], mats)
    g.flat(0, g.len, z0, z1, "glass")
    g.flat(0, g.len, z0 + 2.15, z1, "lath", 0.03)
    for s in (0.05, half):
        g.flat(s, s + half - 0.05, z0, z0 + 0.75, "door", 0.03)
        g.flat(s, s + half - 0.05, z0 + 2.03, z0 + 2.15, "door", 0.03)
        for e in (s, s + half - 0.17):
            g.flat(e, e + 0.12, z0 + 0.75, z0 + 2.03, "door", 0.03)


def small_panes(h):
    """A row of small windows in each door of the garage."""
    for at, kind, more in sides.row_of(h.look, "front", 1):
        lo, hi = h.extent[h.head]
        w, t = front(h, lo + (hi - lo) * at)
        wide, z = sides.size(kind, more)[0] - 0.3, h.low + h.base + 1.68
        print("DBG g",at,w.len,t,z,h.low,h.base)
        for k in range(4):
            s = t - wide / 2 + wide * k / 4
            w.flat(s + 0.05, s + wide / 4 - 0.05, z, z + 0.32, "glass", 0.03)


def whole(h):
    """The line of the whole front, from its left end to its right one, and where it begins."""
    lo, hi = h.extent[h.head]
    sign, d = h.sign(h.head), h.wall_line(h.owner(h.head, (lo + hi) / 2, 1), h.head)
    a, b = (((sign * t, d) if h.head in "sn" else (d, sign * t)) for t in (lo, hi))
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), lo


def sun_porch(h):
    """A low porch glazed all round: tall windows of two panes with white curtains between flat
    white pilasters, a flat roof with white eaves."""
    w, _ = whole(h)
    m, q, trim = h.m, h.porch, h.mats["trim"]
    a, b = w.len / 2 - q["wide"] / 2, w.len / 2 + q["wide"] / 2
    deep, floor, top = q["deep"], h.low - 0.1, h.low + q["height"]
    ring = [w.at(*e)[:2] for e in ((a, 0, 0), (a, 0, deep), (b, 0, deep), (b, 0, 0))]
    h.fronts.append(ring)
    m.prism(ring, min(h.ground(*e) for e in ring) - 0.3, floor, h.mats["base"])
    eaves = [(a - 0.2, 0), (a - 0.2, deep + 0.2), (b + 0.2, deep + 0.2), (b + 0.2, 0)]
    eaves = [w.at(s, 0, o)[:2] for s, o in eaves]
    m.prism(eaves, top, top + 0.16, trim, bottom=True)
    m.prism(eaves, top + 0.16, top + 0.19, h.mats["roof"])
    for e, f, n in (((a, 0), (a, deep), 2), ((a, deep), (b, deep), 6), ((b, deep), (b, 0), 2)):
        g = Wall(m, w.at(e[0], 0, e[1])[:2], w.at(f[0], 0, f[1])[:2], h.mats)
        g.flat(0, g.len, floor, floor + 0.4, "trim")
        g.flat(0, g.len, floor + 0.4, top, "glass")
        g.slab(0, g.len, floor + 0.36, floor + 0.44, 0.05, "trim")
        g.slab(0, g.len, top - 0.3, top, 0.04, "trim")
        middle = (floor + 0.44 + top - 0.3) / 2
        g.flat(0, g.len, middle - 0.03, middle + 0.03, "trim", 0.03)
        for k in range(n + 1):
            s = min(max(g.len * k / n, 0.11), g.len - 0.11)
            g.slab(s - 0.11, s + 0.11, floor, top, 0.06, "trim")
        for k in range(n):  # the curtains, drawn to both sides
            c, d = g.len * k / n + 0.11, g.len * (k + 1) / n - 0.11
            for s in (c, d - 0.2):
                g.flat(s, s + 0.2, floor + 0.44, top - 0.3, "curtain", 0.012)


def chimney(h):
    """A chimney on the front, from the porch's roof up past the peak, white, with red brick at its
    top and two clay pots, a half-round window at each side of it; the walk goes to the door on
    the right side."""
    h.mats["curtain"] = looks.paint("#d9d8d2")
    sun_porch(h)
    w, t = front(h)
    top, white = h.low + h.main.top() + 0.9, looks.material("brick", "#f3f1eb")
    red, pot = looks.material("brick", "#8a5446"), looks.paint("#b8694a", "stone")
    foot, c = h.low + h.porch["height"] + 0.1, w.at(t, 0, 0.22)[:2]
    h.m.box(c, w.u, (0.55, 0.42), foot, top - 0.55, white)
    h.m.box(c, w.u, (0.55, 0.42), top - 0.55, top, red)
    h.m.box(c, w.u, (0.62, 0.49), top - 0.3, top - 0.12, red, bottom=True)
    for s in (t - 0.26, t + 0.26):
        h.m.box(w.at(s, 0, 0.22)[:2], w.u, (0.13, 0.13), top, top + 0.42, pot)
    z = h.low + h.main.low + 1.15
    for s in (t - 1.45, t + 1.45):
        for r, mat, out in ((0.6, "trim", 0.03), (0.5, "glass", 0.045)):
            arc = [(s + r * math.cos(math.pi * k / 12), z + r * math.sin(math.pi * k / 12))
                   for k in range(13)]  # fmt: skip
            h.m.poly([w.at(*q, out) for q in arc], h.mats[mat])
        w.flat(s - 0.6, s + 0.6, z - 0.1, z, "trim", 0.05)
        for turn in (0.25, 0.5, 0.75):
            e = (math.cos(math.pi * turn), math.sin(math.pi * turn))
            ring = [(s + e[1] * 0.02, z - e[0] * 0.02), (s + e[0] * 0.5 + e[1] * 0.02,
                    z + e[1] * 0.5 - e[0] * 0.02), (s + e[0] * 0.5 - e[1] * 0.02,
                    z + e[1] * 0.5 + e[0] * 0.02), (s - e[1] * 0.02, z + e[0] * 0.02)]  # fmt: skip
            h.m.poly([w.at(*q, 0.055) for q in ring], h.mats["trim"])


def side_door(h):
    s = h.side_named("right")
    a, b = h.main.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    lo, hi = h.extent[s]
    at = next(k for k, kind, _ in sides.row_of(h.look, "right", 1) if kind == "door")
    t = lo + (hi - lo) * at - h.line(h.main, s)[0]
    return [w.at(q, 0)[:2] for q in (0, w.len, t)]


def beams(h):
    """Over the recessed porch white beam ends, in it a hanging lantern, before it a low wall of
    round field stones, open at the steps."""
    q = h.look["porches"][0]
    w, lo = whole(h)
    p = h.owner(h.head, h.groups[0][0], 1)
    face = h.wall_line(p, h.head) - h.wall_line(h.owner(h.head, lo + w.len / 2, 1), h.head)
    back = -abs(face)  # its wall stands behind that of the gable
    mid, door = w.len * q["at"], h.groups[0][0] - lo
    a, b = mid - q["wide"] / 2, mid + q["wide"] / 2
    edge, z = back + q["deep"], h.low + q["height"]
    n = round(q["wide"] / 0.5)
    for k in range(n + 1):
        c = w.at(a + 0.05 + (q["wide"] - 0.1) * k / n, 0, edge + 0.05)[:2]
        h.m.box(c, w.u, (0.045, 0.4), z + 0.02, z + 0.2, h.mats["trim"], bottom=True)
    floor = h.low + h.base
    for s0, s1 in ((a + 0.15, door - 0.8), (door + 0.8, b - 0.15)):
        if s1 - s0 > 0.4:
            stones(h, w, s0, s1, edge - 0.25, lambda s: floor, 3)
    c = w.at(door, 0, back + 1.2)[:2]
    h.m.box(c, w.u, (0.012, 0.012), z - 0.6, z - 0.1, h.mats["iron"])
    h.m.box(c, w.u, (0.1, 0.1), z - 0.9, z - 0.6, h.mats["iron"], bottom=True)


def stone(m, c, u, half, z, mat):
    """A round field stone: rings of ten sides, the widest at the height `z`; it fills a little more
    of its place than an egg would."""
    fat = lambda q: math.copysign(abs(q) ** 0.75, q)  # noqa: E731
    rings = []
    for lat in (-1.25, -0.8, -0.3, 0.3, 0.8, 1.25):
        r, ring = fat(math.cos(lat)), []
        for k in range(10):
            q = math.tau * k / 10
            s, o = half[0] * r * fat(math.cos(q)), half[1] * r * fat(math.sin(q))
            x, y = c[0] + u[0] * s - u[1] * o, c[1] + u[1] * s + u[0] * o
            ring.append((x, y, z + half[2] * fat(math.sin(lat))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:], strict=False):
        for k in range(10):
            m.poly([low[k], low[(k + 1) % 10], high[(k + 1) % 10], high[k]], mat)
    m.poly(rings[-1], mat)


def stones(h, w, a, b, out, ground, seed):
    """A low wall of round field stones along `w` from a to b, its top uneven."""
    rand = random.Random(seed)
    mats, mortar = [looks.paint(c, "stone") for c in STONES], looks.paint("#9a9181", "stone")
    n = max(1, round((b - a) / 1.0))
    for k in range(n):
        s = a + (b - a) * (k + 0.5) / n
        half = ((b - a) / n / 2 - (0.1 if k in (0, n - 1) else 0), 0.17)
        h.m.box(w.at(s, 0, out)[:2], w.u, half, ground(s) - 0.3, ground(s) + 0.52, mortar)
    for z in (0.08, 0.31, 0.53):
        s = a - rand.uniform(0.0, 0.2)
        while s < b - 0.12:
            wide = min(rand.uniform(0.3, 0.54), b - s)
            if z < 0.5 or rand.random() < 0.85:
                size = (wide / 2 + 0.01, rand.uniform(0.22, 0.27), rand.uniform(0.115, 0.15))
                c = w.at(s + wide / 2, 0, out + rand.uniform(-0.03, 0.03))[:2]
                high = ground(s + wide / 2) + z + rand.uniform(-0.04, 0.04)
                stone(h.m, c, w.u, size, high, rand.choice(mats))
            s += wide


def stone_wall(h, out=14.2, ends=(-0.1, 1.03)):
    """The low wall along the street, open for the walk."""
    w, lo = whole(h)
    door = h.groups[0][0] - lo
    ground = lambda s: h.ground(*w.at(s, 0, out)[:2])  # noqa: E731
    stones(h, w, ends[0] * w.len, door - 0.85, out, ground, 434)
    stones(h, w, door + 0.85, ends[1] * w.len, out, ground, 435)


def pipe_rail(h, road, more=2.0):
    """A green rail of pipes along the edge of the pavement over the roadway."""
    w, _ = whole(h)
    mat, line = looks.paint("#3f6a4c", "metal"), []
    n = round((w.len + 2 * more) / 1.8)
    for k in range(n + 1):
        s = -more + (w.len + 2 * more) * k / n
        spot = lambda o, s=s: w.at(s, 0, o)[:2]  # noqa: E731
        out = next((o / 10 for o in range(80, 300) if road.distance(Point(spot(o / 10))) < 0.35), 0)
        if out:
            line.append((*spot(out), h.ground(*spot(out))))
    print("DBG rail",len(line),n,line[:2],[w.at(0,0,14)[:2]])
    for x, y, z in line:
        h.m.box((x, y), w.u, (0.03, 0.03), z - 0.2, z + 1.0, mat)
    for a, b in zip(line, line[1:], strict=False):
        g = Wall(h.m, a[:2], b[:2], h.mats)
        for high in (0.5, 0.96):
            for o in (0.025, -0.025):
                ring = [(0, a[2] + high), (g.len, b[2] + high), (g.len, b[2] + high + 0.05),
                        (0, a[2] + high + 0.05)]  # fmt: skip
                h.m.poly([g.at(*q, o) for q in ring][:: 1 if o > 0 else -1], mat)
            top = [(a, 0.025), (a, -0.025), (b, -0.025), (b, 0.025)]
            h.m.poly([(*g.at(0 if q is a else g.len, 0, o)[:2], q[2] + high + 0.05)
                      for q, o in top][::-1], mat)  # fmt: skip


def terrace(h, out=10.2, right=2.9, left=0.5, rise=0.17):
    """The lawn before the house, level behind a retaining wall, with a flight of steps between
    side walls through it, before the front door."""
    w, lo = whole(h)
    m, door, a, b = h.m, h.groups[0][0] - lo, -left, w.len + right
    lawn, near, head, half = h.low - 0.08, 2.3, out - 1.35, 0.75
    top, wall = h.low + 0.25, CONCRETE
    cap, step = looks.paint("#b9b4a8", "stone"), looks.paint("#b3aea3")
    ground = lambda s, d: h.ground(*w.at(s, 0, d)[:2])  # noqa: E731
    level = lambda s, d: w.at(s, max(lawn, ground(s, d) + 0.03), d)  # noqa: E731

    def cuts(*e):
        """About a metre from one to the next, with a cut at each of `e`."""
        out_ = []
        for p, q in zip(e, e[1:], strict=False):
            n = max(1, round(q - p))
            out_ += [p + (q - p) * k / n for k in range(n)]
        return [*out_, e[-1]]

    along, away = cuts(a, door - half, door + half, b), cuts(near, head, out)
    for s, t in zip(along, along[1:], strict=False):
        for d, e in zip(away, away[1:], strict=False):
            if not (abs((s + t) / 2 - door) < half and d > head - 0.01):
                m.poly([level(s, e), level(t, e), level(t, d), level(s, d)], LAWN)
    for s, t in ((a, door - half), (door + half, b)):  # the wall along the street
        c, foot = w.at((s + t) / 2, 0, out)[:2], min(ground(q, out + 0.2) for q in (s, t)) - 0.4
        m.box(c, w.u, ((t - s) / 2, 0.15), foot, top, wall)
        m.box(c, w.u, ((t - s) / 2, 0.2), top, top + 0.07, cap, bottom=True)
    for s, d in (
        (a, near + 1.5),
        (b, near),
        (door - half - 0.12, head),
        (door + half + 0.12, head),
    ):
        c = w.at(s, 0, (d + out) / 2)[:2]  # back to the house at both ends, and beside the steps
        high = top if d == head else lawn + 0.12
        m.box(c, w.n, ((out - d) / 2, 0.12), ground(s, out) - 0.4, high, wall)
    foot = ground(door, out + 0.2)
    n = max(3, round((lawn - foot) / rise))
    tread = (out + 0.05 - head) / (n - 1)
    for k in range(1, n):
        c = w.at(door, 0, head + tread * (n - k - 0.5))[:2]
        m.box(c, w.u, (half, tread / 2), foot - 0.3, foot + (lawn - foot) * k / n, step)
    c = w.at(door, 0, head)[:2]
    m.box(c, w.u, (half, 0.05), foot - 0.3, lawn + 0.02, step)
    c = w.at(door, 0, (near + 1.0 + head) / 2)[:2]
    m.box(c, w.u, (0.6, (head - near - 1.0) / 2), lawn - 0.1, lawn + 0.02, step)


def garden(h):
    beams(h)
    stone_wall(h)
    deck(h, 0.45, 4.0, 2.2, looks.paint("#8f8a80", "wood"), h.mats["trim"])


MADE = {PALLADIAN: gable_house, POINTED: lambda h: oval(h, 1.5, 0.16), HOOD: portico,
        CHIMNEY: chimney, PERGOLA: garden, STAIRS: terrace, LATTICE: screens,
        GARAGE: small_panes}  # fmt: skip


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
        if b["id"] in MADE:
            with m.inferred(lambda mat, k=b["id"]: k == STAIRS and mat != CONCRETE):
                MADE[b["id"]](h)
        if b["id"] in (STAIRS, PALLADIAN):
            pipe_rail(h, road)
        door = side_door(h) if b["id"] == CHIMNEY else h.doorway
        if door:
            p.homes.append((b["id"], *door))
        p.fronts += h.fronts
