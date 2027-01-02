"""Houses and garages that the kit builds from their looks (looks/-3_0.json), with what was seen in
the street, 2020 to October 2026, and a look cannot say: on the yellow house pointed windows in
the two dormers and sawn brackets at the posts; on the house behind the oak a fan window, a small
balcony and a black square window; the glazed entry room of the blue house; cross-bucks on one
garage's barn doors, fan panes on another's; clipped round bushes and flower pots. UNVERIFIED:
the sizes of all these, the number and places of the bushes, the sizes and colours of the pots."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

DORMERS, POTS = "s-470_6", "s-467_112"
ENTRY, BARN, COACH, WIDE = "s-456_3", "s-463_86", "s-477_66", "s-449_36"
IDS = (DORMERS, POTS, ENTRY, BARN, COACH, WIDE)
BUSHES = {  # metres from the left end of the porch, radius, height; none before the steps
    DORMERS: [(0.6, 0.5, 0.85), (1.75, 0.55, 0.95), (2.95, 0.5, 0.8), (6.9, 0.5, 0.85),
              (8.0, 0.55, 0.95)],
    POTS: [(0.5, 0.6, 1.0), (1.75, 0.55, 0.85), (2.95, 0.5, 0.8), (6.4, 0.5, 0.85),
           (7.6, 0.6, 0.95), (8.9, 0.55, 0.9)],
}  # fmt: skip
CLAY, BLOOM = looks.paint("#a65f43"), looks.paint("#c4506a")


class House(houses.House):
    def dormer(self, d, spec=None):
        if self.row["id"] not in (DORMERS, POTS):
            super().dormer(d, spec)
            return
        super().dormer(d, spec | {"windows": 9})  # so many find no room: the kit draws none
        x0, x1, y0, y1, s, top = d
        a, b = houses.Part([x0, x1, y0, y1, "flat", 0, 0]).side(s, inset=False)
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        p = max((q for q in self.solids if q.x0 <= (x0 + x1) / 2 <= q.x1
                 and q.y0 <= (y0 + y1) / 2 <= q.y1), key=houses.Part.top)  # fmt: skip
        foot = self.low + max(p.z(*a), p.z(*b)) + 0.2
        if self.row["id"] == POTS:  # a half round fan
            fan(w, w.len / 2, foot + 0.25, 0.48)
            return
        wide, tall = 0.72, self.low + top - 0.34 - foot
        sides.flat_window(w, w.len / 2, foot, wide, tall, self.look, "lancet")
        z = foot + (tall - wide * 0.866) * 0.62
        w.flat((w.len - wide) / 2, (w.len + wide) / 2, z - 0.03, z + 0.03, "frame", 0.035)


def fan(w, s, z, r, out=0.0):
    n = 12
    arc = lambda r, o: [w.at(s + r * math.cos(math.pi * k / n),  # noqa: E731
                             z + r * math.sin(math.pi * k / n), o)
                        for k in range(n + 1)]  # fmt: skip
    w.m.poly(arc(r + 0.09, 0.03 + out), w.mats["trim"])
    w.m.poly(arc(r, 0.04 + out), w.mats["glass"])
    for a in (0.25, 0.5, 0.75):
        c, d = math.cos(math.pi * a), math.sin(math.pi * a)
        o = 0.02
        bar(w, (s, z), (s + c * r, z + d * r), o, "trim", 0.05 + out)


def bar(w, a, b, half, mat, o):
    """A flat bar on the wall from `a` to `b`, (along, height)."""
    long = math.dist(a, b)
    x, y = -(b[1] - a[1]) / long * half, (b[0] - a[0]) / long * half
    w.m.poly([w.at(a[0] - x, a[1] - y, o), w.at(b[0] - x, b[1] - y, o),
              w.at(b[0] + x, b[1] + y, o), w.at(a[0] + x, a[1] + y, o)], w.mats[mat])  # fmt: skip


def front_wall(h, at, floor=1):
    """The front's wall at the share `at` of the whole front, and how far along it that is."""
    s = h.head
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * at
    p = h.owner(s, t, floor)
    a, b = p.side(s)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, s)[0]


def garage_doors(h):
    """White cross-buck lines and a black window on each yellow barn door; or a row of small fan
    panes over the white panel doors, or square ones in the one wide door."""
    barn = h.row["id"] == BARN
    for at, kind, *_ in h.look["windows"]["front"]["1"]:
        w, s = front_wall(h, at)
        w.mats = w.mats | {"black": looks.paint("#1c1e20")}
        z, half = h.low + h.base, 1.3
        if kind == "wide_garage":
            for k in range(8):
                c = s + (k - 3.5) * 0.58
                w.flat(c - 0.22, c + 0.22, z + 1.66, z + 2.02, "black", 0.075)
            continue
        if not barn:
            for k in range(4):
                fan(w, s + (k - 1.5) * 0.62, z + 1.72, 0.22, 0.05)
            continue
        for c in (s - half / 2, s + half / 2):  # two leaves
            a, b = c - half / 2 + 0.04, c + half / 2 - 0.04
            for q in ((a, z + 0.05), (a, z + 1.1), (a, z + 2.05)):
                bar(w, q, (b, q[1]), 0.05, "trim", 0.08)
            for x in (a + 0.05, b - 0.05):
                bar(w, (x, z + 0.05), (x, z + 2.05), 0.05, "trim", 0.08)
            bar(w, (a, z + 0.05), (b, z + 1.1), 0.045, "trim", 0.085)
            bar(w, (b, z + 0.05), (a, z + 1.1), 0.045, "trim", 0.085)
            w.flat(a + 0.18, b - 0.18, z + 1.25, z + 1.92, "black", 0.075)
            for k in (1, 2):
                x = a + 0.18 + (b - a - 0.36) * k / 3
                bar(w, (x, z + 1.25), (x, z + 1.92), 0.012, "frame", 0.085)
            bar(w, (a + 0.18, z + 1.58), (b - 0.18, z + 1.58), 0.012, "frame", 0.085)


def porch_wall(h):
    """The line of the front porch's posts, as a wall."""
    s = h.head
    a, b = next(q for q in h.parts if q not in h.solids).side(s, inset=False)
    u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
    out = fore.OUT[s]
    a, b = ((q[0] + k * 0.25 * u[0] - 0.25 * out[0], q[1] + k * 0.25 * u[1] - 0.25 * out[1])
            for q, k in ((a, 1), (b, -1)))  # fmt: skip
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), h.sign(s) * a[0 if s in "sn" else 1]


def scrolls(h):
    """Small sawn brackets on both sides of the head of each post: a curl with a stepped foot."""
    w, begin = porch_wall(h)
    doors = [(t - begin, half) for t, half in h.groups]
    spec = h.look["porches"][0]
    cuts, _ = fore.spaced(w.len, doors, doors, w.len / spec["bays"])
    top = h.low + next(q for q in h.parts if q not in h.solids).low - 0.2
    shape = [(0, 0), (0, -0.42), (0.07, -0.42), (0.07, -0.33), (0.13, -0.31), (0.15, -0.2),
             (0.24, -0.13), (0.34, -0.1), (0.36, 0)]  # fmt: skip
    for t in fore.middles(cuts, w.len, spec):
        for way in (1, -1):
            if not 0 < t + way * 0.45 < w.len:
                continue
            for o, turn in ((-0.09, 1), (-0.15, -1)):
                ring = [w.at(t + way * (0.08 + x), top + z, o) for x, z in shape]
                w.m.poly(ring[:: way * turn], w.mats["trim"])


def entry_room(h):
    """The glazed doors of the entry room in small panes; the red brick band at the top of the white
    foot and three cellar windows on the right side. UNVERIFIED: where these are."""
    w, begin = porch_wall(h)
    s, z = h.groups[0][0] - begin, h.low + h.base
    e = h.side_named("right")
    p = h.owner(e, sum(h.extent[e]) / 2, 1)
    right = Wall(h.m, *(h.xy(*q) for q in p.side(e)), h.mats)
    for q in (front_wall(h, 0.2)[0], front_wall(h, 0.95)[0], right):
        q.mats = q.mats | {"band": looks.material("brick", "#94473a")}
        q.flat(0, q.len, z - 0.24, z - 0.02, "band", 0.05)
    for k in (0.17, 0.48, 0.8):
        c = right.len * k
        right.flat(c - 0.46, c + 0.46, z - 0.78, z - 0.27, "trim", 0.05)
        right.flat(c - 0.38, c + 0.38, z - 0.7, z - 0.35, "glass", 0.06)
    w.flat(s - 0.75, s + 0.75, z, z + 2.2, "trim", 0.03)
    for c in (s - 0.36, s + 0.36):
        a, b, lo, hi = c - 0.27, c + 0.27, z + 0.45, z + 2.0
        w.flat(a, b, lo, hi, "glass", 0.04)
        bar(w, (c, lo), (c, hi), 0.015, "trim", 0.05)
        for k in range(1, 5):
            y = lo + (hi - lo) * k / 5
            bar(w, (a, y), (b, y), 0.015, "trim", 0.05)


def balcony(h):
    """The small open balcony at the right end of the upper floor. UNVERIFIED: its size."""
    w, s = front_wall(h, 0.999, 2)
    z, a, b, deep = h.low + h.base + h.storey(None) + 0.05, s - 1.35, s, 1.0
    w.slab(a, b, z - 0.35, z, deep, "trim")
    ring = [(a + 0.05, 0.06), (a + 0.05, deep - 0.06), (b - 0.05, deep - 0.06), (b - 0.05, 0.06)]
    for c, d in zip(ring, ring[1:], strict=False):
        e = Wall(h.m, w.at(*[c[0], 0, c[1]])[:2], w.at(*[d[0], 0, d[1]])[:2], h.mats)
        n = max(2, round(e.len / 0.15))
        for k in range(n + 1):
            q = e.at(e.len * k / n, 0)[:2]
            half = 0.045 if k in (0, n) else 0.015
            h.m.box(q, h.u, (half, half), z, z + 0.9, h.mats["trim"])
        e.slab(0, e.len, z + 0.86, z + 0.93, 0.03, "trim", back=-0.03)
    q, t = front_wall(h, 0.5, 2)  # the small square window has a black frame
    q.mats = q.mats | {"black": looks.paint("#1c1e20")}
    y = h.low + h.base + h.storey(None) + 1.2
    for r in ((-0.45, 0.45, -0.08, 0), (-0.45, 0.45, 0.75, 0.83), (-0.45, -0.37, 0, 0.75),
              (0.37, 0.45, 0, 0.75)):  # fmt: skip
        q.flat(t + r[0], t + r[1], y + r[2], y + r[3], "black", 0.05)


MORE = {
    DORMERS: scrolls,
    POTS: balcony,
    ENTRY: entry_room,
    BARN: garage_doors,
    COACH: garage_doors,
    WIDE: garage_doors,
}


def before_the_porch(h):
    """A place before the porch as a point of the plan: `t` along the front, `d` out from the
    porch's edge; and the two ends of the porch along the front."""
    s, away = h.head, fore.OUT[h.head]
    porch = [q for q in h.parts if q not in h.solids]
    k = 1 if s in "sn" else 0
    edge = max(away[k] * z for q in porch for z in ((q.y0, q.y1) if k else (q.x0, q.x1)))
    ends = [h.sign(s) * z for q in porch for z in ((q.x0, q.x1) if k else (q.y0, q.y1))]

    def spot(t, d):
        u, v = h.sign(s) * t, away[k] * (edge + d)
        return h.xy(*((u, v) if k else (v, u)))

    return spot, min(ends), max(ends)


def yard(h):
    spot, lo, hi = before_the_porch(h)
    way = h.groups[0][0]  # the steps
    for t, r, high in BUSHES[h.row["id"]]:
        t += lo
        if t < hi and abs(t - way) > 1.35 + r:
            c = spot(t, r + 0.1)
            garden.bush(h.m, c, h.ground(*c) - 0.05, r, high)
    for t in (way - 1.02, way + 1.02) if h.row["id"] == POTS else ():
        c = spot(t, 0.45)
        z = h.ground(*c)
        h.m.box(c, h.u, (0.17, 0.17), z - 0.1, z + 0.32, CLAY)
        garden.bush(h.m, c, z + 0.28, 0.24, 0.36)
        for a, b in ((0.1, 0.1), (-0.12, 0.05), (0.02, -0.13)):
            h.m.box((c[0] + a, c[1] + b), h.u, (0.05, 0.05), z + 0.5, z + 0.68, BLOOM)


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
        if detail:
            with m.inferred():
                MORE[b["id"]](h)
                if b["id"] in BUSHES:
                    yard(h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
