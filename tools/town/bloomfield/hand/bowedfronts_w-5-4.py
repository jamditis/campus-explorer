"""Six houses that the kit builds from their looks (looks/-5_-4.json), each with what a look
cannot say. Two houses of the 1960s and 70s with two floors over garages: the front door one floor
up at the head of a stair, low walls beside the drive, and at one of them a bow window. A house with
a rail on its flat porch and white sheets on its four flat roof corners. A large hipped house with
bows at both ends of its front, white boards up its corners and round heads on the three windows of
its dormer. A house with a green edge to its porch, and a cottage with a thick chimney of rough
stone before its front and a drive beside it. All of it was seen in the street in views of 2024 or
from the air in October 2026; one stair and the white corners show on the aerial of 2020.
UNVERIFIED: all sizes, how many faces the bows have, that they go through both floors, what the
stairs are made of, how wide the cottage's drive is, and where the skylight lies."""

import math
from functools import partial
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

LOW_BROWN, BOW, CORNERS = "s-691_-543", "s-648_-556", "s-687_-530"
ARCHED, GREEN, COTTAGE = "s-679_-513", "s-666_-496", "s-658_-483"
IDS = (LOW_BROWN, BOW, CORNERS, ARCHED, GREEN, COTTAGE)
# id: the stair's place on the front and its flight in metres, the two edges of the drive
STAIRS = {LOW_BROWN: (0.13, 3.0, (0.28, 0.98)), BOW: (0.88, 3.0, (0.03, 0.75))}
# id: the bows, (place on the front, width, depth, floors, sill, height of the glass)
BOWS = {
    BOW: [(0.36, 2.9, 0.5, (2,), 0.7, 1.35)],
    ARCHED: [(0.16, 3.1, 0.8, (1, 2), 0.7, 1.75), (0.84, 3.1, 0.8, (1, 2), 0.7, 1.75)],
}
# id: the drive: the plan's corner and turn of the house, its four corners in that frame (from the
# garages or the back to the sidewalk), its colour
DRIVES = {
    LOW_BROWN: ((-682.35, -543.83), (-0.85915, 0.51172),
                ((0.4, 6.35), (0.4, 0.55), (-5.1, 0.55), (-4.62, 6.35)), "#d0ccc0"),
    COTTAGE: ((-659.16, -475.62), (-0.51627, -0.85643),
              ((-0.7, 1.0), (-3.3, 1.0), (-3.3, 20.75), (-0.7, 20.85)), "#6f6d69"),
}  # fmt: skip


def framed(at, u, q):
    return at[0] + u[0] * q[0] - u[1] * q[1], at[1] + u[1] * q[0] + u[0] * q[1]


def plaza():
    """The ground under the drives: paved, no lawn."""
    return unary_union([Polygon([framed(at, u, q) for q in ring])
                        for at, u, ring, _ in DRIVES.values()])  # fmt: skip


class House(houses.House):
    """A house of the kit; the dormer at the front of one has windows with round heads, the gables
    of another lie in one plane with the walls beside them, a low part of two has its own colour."""

    def walls(self, p, rest, detail, porches):
        name, old = self.row["id"], (self.mats, p.next)
        if name == CORNERS and p.kind == "shed_w":
            self.mats = self.mats | {"wall": looks.material("siding", "#a3a6a6")}
        if name == GREEN and p in self.solids[:3]:  # one wall on each side, none inside the house
            hip, gable = self.main, self.gables()
            beside = {s: gable[s] if p is hip else hip for s in "senw" if gable[s] is not p}
            p.next = p.next | {s: [(0.0, 0.0, q), *p.next[s]] for s, q in beside.items()}
        super().walls(p, rest, detail, porches)
        self.mats, p.next = old

    def gables(self):
        """{side: the part whose gable stands there}."""
        return {k: q for q in self.solids for k in houses.GABLED.get(q.kind, "")}

    def corners_only(self, p):
        """A hipped roof whose eaves end at the gable in the middle of each side."""
        deep, low = houses.OVER, p.low - houses.EDGE
        for s, (a, b, *top) in zip("senw", p.planes(), strict=True):
            q, out, long = self.gables()[s], fore.OUT[s], math.dist(a, b)
            u = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
            ends = [(q.x0, q.y0), (q.x1, q.y1)]
            c, d = sorted((x - a[0]) * u[0] + (y - a[1]) * u[1] for x, y in ends)
            at = lambda t, i, z=None, a=a, u=u, out=out: (  # noqa: E731
                *(e := (a[0] + u[0] * t - out[0] * i, a[1] + u[1] * t - out[1] * i)),
                p.z(*e) if z is None else z,
            )
            high = [(x, y, p.z(x, y)) for x, y in top]
            self.face([at(deep, deep), at(long - deep, deep), *high], "roof")
            for t0, t1, i0, i1 in ((0, c, deep, c), (d, long, d, long - deep)):
                self.face([at(t0, 0), at(t1, 0), at(i1, deep), at(i0, deep)], "roof")
                self.face([at(t0, 0, low), at(t1, 0, low), at(t1, 0), at(t0, 0)], "trim")
                self.face([at(t0, deep, low), at(t1, deep, low), at(t1, 0, low), at(t0, 0, low)],
                          "trim")  # fmt: skip

    def roof(self, p):
        if self.row["id"] == GREEN and p.kind == "hip":
            self.corners_only(p)
            return
        old, low = self.mats, p.low
        if self.row["id"] == GREEN and p in self.solids:  # clear of the tops of the gables' walls
            p.low += 0.015
        if self.row["id"] == ARCHED and p.kind == "shed_e":
            self.mats = old | {"roof": ("shingle", "roof_4a4744", "#4a4744")}
        super().roof(p)
        self.mats, p.low = old, low

    def dormer(self, d, spec=None):
        if self.row["id"] != ARCHED or d[4] != self.head:
            super().dormer(d, spec)
            return
        kept, sides.flat_window = sides.flat_window, partial(sides.flat_window, kind="arch")
        try:
            super().dormer(d, spec)
        finally:
            sides.flat_window = kept


def front(h, at, floor=1):
    """The wall that shows at the share `at` of the front, and the metres along it."""
    lo, hi = h.extent[h.head]
    t = lo + (hi - lo) * at
    p = h.owner(h.head, t, floor)
    a, b = p.side(h.head)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, h.head)[0], p


def stair(h, at, flight, drive, deep=1.2, half=0.75):
    """A landing before the door on the second floor and a straight flight with rails; the low walls
    beside the drive."""
    w, s, p = front(h, at, 2)
    old, h.base = h.base, h.base + h.storey(p)
    spec = {"at": at, "wide": 2 * half, "deep": deep, "flight": flight, "rail": True}
    fore.stoop(h, spec, h.head)
    z, h.base = h.low + h.base, old
    rail = h.mats.get("rail", h.mats["trim"])
    for e in (s - half + 0.05, s + half - 0.05):  # as high as the post at the head of the flight
        for z0, z1 in ((0.12, 0.18), (0.7, 0.78)):
            h.m.box(w.at(e, 0, deep / 2 + 0.02)[:2], w.u, (0.03, deep / 2 + 0.02), z + z0, z + z1,
                    rail, bottom=True)  # fmt: skip
        h.m.box(w.at(e, 0, 0.05)[:2], w.u, (0.05, 0.05), z - 0.02, z + 0.79, rail)
        for k in range(1, 8):
            c = w.at(e, 0, deep * k / 8)[:2]
            h.m.box(c, w.u, (0.015, 0.015), z + 0.18, z + 0.7, rail)
    h.doorway = [w.at(e, 0)[:2] for e in (0, w.len, s)]
    for e in drive:
        c = w.at(w.len * e, 0, 2.2)[:2]
        g = h.ground(*c)
        h.m.box(c, w.u, (0.1, 2.2), g - 0.4, g + 0.4, looks.paint("#dcd8cd"))


def drive(h, ring, colour):
    """A sheet of paving over the ground, from the first two corners of `ring` to the last two."""
    a, b, c, d = (h.xy(*q) for q in ring)
    n, k = max(1, round(math.dist(b, c))), max(1, round(math.dist(a, b)))
    mat, pts = looks.paint(colour), []
    for i in range(n + 1):
        for j in range(k + 1):
            s, t = i / n, j / k
            x, y = ((1 - s) * ((1 - t) * a[e] + t * b[e]) + s * ((1 - t) * d[e] + t * c[e])
                    for e in (0, 1))  # fmt: skip
            pts.append((x, y, h.ground(x, y) + (0.04 if i < n else 0.01)))
    at = lambda i, j: i * (k + 1) + j  # noqa: E731
    faces = []
    for i in range(n):
        for j in range(k):
            q = [at(i, j), at(i, j + 1), at(i + 1, j + 1), at(i + 1, j)]
            (ax, ay, _), (bx, by, _), (cx, cy, _) = (pts[e] for e in q[:3])
            if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) < 0:
                q = q[::-1]
            faces += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    h.m.tris(pts, faces, mat)
    for j in (0, k):  # its edges
        for i in range(n):
            f = [pts[at(i, j)], pts[at(i + 1, j)]]
            f += [(x, y, z - 0.12) for x, y, z in f[::-1]]
            h.m.poly(f, mat)
            h.m.poly(f[::-1], mat)


def pipe(h):
    """The small dark pipe at the peak of the roof."""
    p = h.main
    c = h.xy((p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2)
    top = h.low + p.top()
    h.m.box(c, h.u, (0.05, 0.05), top - 0.1, top + 0.5, looks.paint("#3b3a39", "metal"))


def bow(h, at, wide, deep, floors, sill, tall, n=5):
    """A window in a shallow curve of `n` faces before the front, a pane in each."""
    w, s, p = front(h, at, max(floors))
    line = [(s - wide / 2 * math.cos(math.pi * k / n), deep * math.sin(math.pi * k / n))
            for k in range(n + 1)]  # fmt: skip
    high = h.storey(p)
    z0 = h.low + h.base + high * (min(floors) - 1)
    z1 = min(h.low + h.base + high * max(floors), h.low + p.low - 0.02)
    hangs = min(floors) > 1
    z0, z1 = (z0 + 0.35, z1 - 0.12) if hangs else (z0, z1)
    white = "trim" if hangs else "wall"
    for (a, oa), (b, ob) in zip(line, line[1:], strict=False):
        q = Wall(h.m, w.at(a, 0, oa)[:2], w.at(b, 0, ob)[:2], h.mats)
        q.flat(0, q.len, z0, z1, white)
        for f in floors:
            z = h.low + h.base + high * (f - 1) + sill
            side = 0.07 if hangs else 0.16
            sides.flat_window(q, q.len / 2, z, q.len - 2 * side, tall, h.look, panes=not hangs)
        if hangs:
            h.m.poly([w.at(a, z1, oa), w.at(b, z1, ob), w.at(s, z1 + 0.22, 0)], h.mats["roof"])
        else:
            q.flat(0, q.len, h.ground(*q.at(q.len / 2, 0)[:2]) - 0.3, z0, "base")
            q.slab(0, q.len, z1 - 0.2, z1, 0.05, "trim")
    ring = [w.at(a, z0, o) for a, o in line]
    if hangs:
        h.m.poly(ring[::-1], h.mats["trim"])


def before_porch(h):
    """The front edge of the porch's roof as a wall, and the porch."""
    p = next(q for q in h.parts if q not in h.solids)
    a, b = p.side(h.head, inset=False)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), p


def corners(h):
    """White sheets on the flat corners of the roof, and white balusters round the porch's."""
    white = looks.paint("#eceae4")
    for p in h.solids:
        if p.kind == "flat":
            c = h.xy((p.x0 + p.x1) / 2, (p.y0 + p.y1) / 2)
            half = ((p.x1 - p.x0) / 2, (p.y1 - p.y0) / 2)
            h.m.box(c, h.u, half, h.low + p.low - 0.02, h.low + p.low + 0.04, white)
    p = next(q for q in h.solids if q.kind == "ridge_x")  # a small white skylight by the crossing
    ring = [(x, y, p.z(x, y)) for x, y in ((4.05, 5.35), (4.55, 5.35), (4.55, 5.9), (4.05, 5.9))]
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        h.m.poly([h.pt(*b), h.pt(*a), h.pt(*a[:2], a[2] + 0.1), h.pt(*b[:2], b[2] + 0.1)], white)
    h.m.poly([h.pt(x, y, z + 0.1) for x, y, z in ring], white)
    w, p = before_porch(h)
    deep = (p.y1 - p.y0) if h.head in "sn" else (p.x1 - p.x0)
    z, high, e = h.low + p.low, 0.75, 0.15
    runs = [
        ((e, -e), (w.len - e, -e)),
        ((e, -e), (e, -deep)),
        ((w.len - e, -e), (w.len - e, -deep)),
    ]
    for a, b in runs:
        long, n = math.dist(a, b), max(2, round(math.dist(a, b) / (0.16 if h.fine > 1 else 0.3)))
        p0, p1 = w.at(a[0], 0, a[1])[:2], w.at(b[0], 0, b[1])[:2]
        u = ((p1[0] - p0[0]) / long, (p1[1] - p0[1]) / long)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        for z0, z1 in ((0.06, 0.12), (high - 0.08, high)):
            h.m.box(mid, u, (long / 2, 0.04), z + z0, z + z1, h.mats["trim"], bottom=True)
        for k in range(n + 1):
            r = 0.06 if k in (0, n) else 0.02
            q = (p0[0] + u[0] * long * k / n, p0[1] + u[1] * long * k / n)
            h.m.box(q, u, (r, r), z, z + high - (0 if r > 0.02 else 0.08), h.mats["trim"])


def boards(h):
    """White boards up the corners of the front."""
    w, _, p = front(h, 0.02)
    for a, b in ((0.0, 0.32), (w.len - 0.32, w.len)):
        w.slab(a, b, h.low + h.base, h.low + p.low - 0.1, 0.06, "trim")
        w.slab(a, b, h.low + p.low - 0.4, h.low + p.low - 0.1, 0.1, "trim")


def green_edge(h):
    """A green board at the edge of the porch's roof, along its front and round both ends."""
    _, p = before_porch(h)
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}[h.head]
    for s in "senw":
        if s != back:
            a, b = p.side(s, inset=False)
            w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
            e = 0.03 if s == h.head else 0.0  # the front one covers the ends of the others
            w.slab(-e, w.len + e, h.low + p.low - 0.2, h.low + p.low + 0.02, 0.03, "green")


def stone(h):
    """The chimney of rough stones between the two gables, narrower over its shoulders."""
    w, s, _ = front(h, 0.43)
    rock, cap = looks.material("fieldstone", "#8a7663"), looks.paint("#b9b2a4")
    c = w.at(s, 0, 0.3)[:2]
    foot, low = h.ground(*c) - 0.4, h.low
    for half, z0, z1 in ((0.72, foot, low + 4.0), (0.6, low + 4.0, low + 4.35),
                         (0.47, low + 4.35, low + 10.5)):  # fmt: skip
        h.m.box(c, w.u, (half, 0.45), z0, z1, rock)
    h.m.box(c, w.u, (0.55, 0.53), low + 10.5, low + 10.65, cap, bottom=True)


MORE = {CORNERS: corners, ARCHED: boards, GREEN: green_edge}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        mats = looks.home_mats(b, known) | {"green": looks.paint("#5f8c62")}
        h = House(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0]).buffer(0)))
        with m.inferred():
            if name in STAIRS:
                stair(h, *STAIRS[name])
            if name in DRIVES:
                drive(h, *DRIVES[name][2:])
            if name == LOW_BROWN:
                pipe(h)
            if name == COTTAGE:
                stone(h)
            for q in BOWS.get(name, ()):
                bow(h, *q)
            if h.fine:
                MORE.get(name, lambda _: None)(h)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
