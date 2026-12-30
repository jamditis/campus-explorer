"""Six houses that the kit builds from their looks (looks/-4_-2.json), each with what a look cannot
say: two whose gambrel roof runs down over the porch in one slope (record of 1978-80, the scan, the
aerial of 2020), with a small gabled dormer low in it, one of them with a polygonal dormer over the
closed half of its porch; a chimney of brick outside a side wall from the ground up, a hood with a
round arch cut into its gable, fretwork under the beam of a porch and stick work in the gable of a
dormer, all four seen in the street in 2025 and 2026.
UNVERIFIED: all sizes, the pattern of the fretwork and of the sticks, the windows of the dormers,
the shape of the polygonal dormer and of the closed half of the porch under it."""

import math
from contextlib import contextmanager
from pathlib import Path

import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon

HALF, TURRET = "s-604_-249", "s-589_-257"
CHIMNEY, HOOD, FRET, STICKS = "s-520_-238", "s-489_-301", "s-515_-290", "s-504_-186"
IDS = (HALF, TURRET, CHIMNEY, HOOD, FRET, STICKS)


def line(h, a, b, mats=None):
    return Wall(h.m, h.xy(*a), h.xy(*b), mats or h.mats)


def bar(w, p, q, wide, out, mat="trim"):
    """A flat board on a wall from p to q (metres along it, height)."""
    long = math.dist(p, q)
    s, z = -(q[1] - p[1]) / long * wide / 2, (q[0] - p[0]) / long * wide / 2
    ring = [(p[0] - s, p[1] - z), (q[0] - s, q[1] - z), (q[0] + s, q[1] + z), (p[0] + s, p[1] + z)]
    w.m.poly(fore.outward([w.at(*e, out) for e in ring], (*w.n, 0)), w.mats[mat])


class Long(houses.House):
    """A house whose front looks along x of its frame and whose main roof goes on over the porch
    before it: the part that has the main roof's lower edge as its upper one."""

    def lean(self):
        return next(p for p in self.parts if p.kind == "shed_w" and p.x1 > self.main.x1 + 1)

    def slope(self, x):
        """The height of the long slope over the ground."""
        p = self.lean()
        return p.z(x, 0) if x >= p.x0 else self.main.z(x, (self.main.y0 + self.main.y1) / 2)

    def roof(self, p):
        """The board along the gable goes on down the porch, over what stands beside it too."""
        old = dict(p.over)
        if p.kind == "shed_w" and p.x1 > self.main.x1 + 1:
            for s, edge in (("s", "y0"), ("n", "y1")):
                if abs(getattr(p, edge) - getattr(self.main, edge)) < 0.05:
                    p.over[s] = houses.OVER
        super().roof(p)
        p.over = old

    def cheek(self, p, y, way):
        """The end of the porch under the slope, in the plane of the gable, with a board below."""
        x0, x1 = self.main.x1, p.x1 - 0.25
        a, b = ((x1, y), (x0, y)) if way > 0 else ((x0, y), (x1, y))
        w, z = line(self, a, b), self.low + p.low - houses.EDGE
        tops = [self.low + p.z(*q) - 0.02 for q in (a, b)]
        self.m.poly([w.at(0, z), w.at(w.len, z), w.at(w.len, tops[1]), w.at(0, tops[0])],
                    self.mats["wall"])  # fmt: skip
        self.m.poly([w.at(w.len, z, -0.02), w.at(0, z, -0.02), w.at(0, tops[0], -0.02),
                     w.at(w.len, tops[1], -0.02)], self.mats["wall"])  # fmt: skip
        w.slab(0, w.len, z - 0.02, z + 0.2, 0.04, "trim", back=-0.2)

    def dormer_row(self, d):
        if d.get("side", "front") != "front" or d.get("back", 0) >= 0:
            return super().dormer_row(d)
        lo, hi = self.extent["e"]
        y, half, x = lo + (hi - lo) * d["at"], d["wide"] / 2, self.main.x1 - d["back"]
        return [x - 1, x, y - half, y + half, "e", self.slope(x) + d["high"] + half]

    def dormer(self, d, spec=None):
        """A steep gabled dormer that stands in the porch's part of the slope (`back` under 0)."""
        if not spec or spec.get("back", 0) >= 0:
            super().dormer(d, spec)
            return
        _, x, y0, y1, _, top = d
        eaves, mid, out = top - (y1 - y0) / 2, (y0 + y1) / 2, 0.16

        def meets(z):
            """Where the slope is so high."""
            q = x
            while self.slope(q) < z and q > (self.main.x0 + self.main.x1) / 2:
                q -= 0.02
            return q

        foot, back, kink = self.slope(x) - 0.05, meets(eaves), self.main.x1
        for y, way in ((y0, -1), (y1, 1)):
            ring = [(back, y, eaves), (x, y, eaves), (x, y, foot), (kink, y, self.slope(kink))]
            ring = [self.pt(*q) for q in ring]
            self.m.poly(fore.outward(ring, (self.v[0] * way, self.v[1] * way, 0)),
                        self.mats["wall"])  # fmt: skip
            low = eaves - out
            near, far, side = x + out, meets(top) - 0.1, y + way * out
            face = [(near, side, low), (near, mid, top), (far, mid, top),
                    (meets(low) - 0.1, side, low)]  # fmt: skip
            face = [self.pt(*q) for q in face]
            self.m.poly(fore.outward(face, (0, 0, 1)), self.mats["roof"])
            self.m.poly(fore.outward([(a, b, z - 0.05) for a, b, z in face], (0, 0, -1)),
                        self.mats["trim"])  # fmt: skip
        w = line(self, (x, y0), (x, y1))
        z, white = self.low, self.look["id"] == HALF  # a pediment, or boards along a gable
        w.flat(0, w.len, z + foot, z + eaves, "wall")
        gable = [w.at(0, z + eaves), w.at(w.len, z + eaves), w.at(w.len / 2, z + top)]
        self.m.poly(gable, self.mats["trim" if white else "wall"])
        if white:
            w.slab(-out, w.len + out, z + eaves - 0.1, z + eaves + 0.04, 0.12, "trim")
        for e in (-1, 1):
            tip = w.len / 2 + e * (w.len / 2 + out)
            bar(w, (tip, z + eaves - out - 0.07), (w.len / 2, z + top - 0.07), 0.16, out + 0.01)
        for s in (0.06, w.len - 0.06):
            w.flat(s - 0.06, s + 0.06, z + foot, z + eaves, "trim", 0.02)
        high = min(1.25, eaves - foot - 0.75)
        with self.m.inferred():
            houses.sides.flat_window(w, w.len / 2, z + eaves - 0.3 - high, min(0.95, w.len - 0.9),
                                     high, self.look)  # fmt: skip


class Half(Long):
    """The porch is closed at its left end, with a polygonal dormer in the slope over it."""

    def is_porch(self, p, main):
        return p.x1 > main.x1 + 1 and not self.closed_end(p)

    def closed_end(self, p):
        return p.x1 > self.main.x1 + 1 and p.y0 < self.main.y0 + 0.1

    def draw(self, main, rest, porches, detail):
        for p in porches:
            if p.y0 > main.y1 - 0.1:  # the end beyond the gable, under a hip of its own
                p.piece, p.joined = "corner", "ws"
            else:
                p.joined = "n"
        super().draw(main, rest, porches, detail)

    def tower(self, q):
        base, ground, mats = self.base, self.ground, self.mats
        self.base, self.mats = q["foot"], mats | {"base": mats["wall"]}
        self.ground = lambda x, y: self.low + q["foot"] - 0.7
        super().tower(q)
        self.base, self.ground, self.mats = base, ground, mats


class Shaft(houses.House):
    """The chimney outside a side wall, wide up to a shoulder."""

    def chimney(self, x, y, top, mat=None):
        low = min(self.ground(*self.xy(x + d, y)) for d in (-0.6, 0.6)) - 0.3
        shoulder = self.low + self.main.low - 0.4
        mat = self.mats["chimney"]
        self.m.box(self.xy(x, y), self.u, (0.62, 0.32), low, shoulder, mat)
        self.m.box(self.xy(x, y), self.u, (0.4, 0.32), shoulder, self.low + top, mat)
        self.m.box(self.xy(x, y), self.u, (0.46, 0.38), self.low + top - 0.3,
                   self.low + top - 0.12, mat, bottom=True)  # fmt: skip


def arched(w, a, b, deep, z, _kind, rise):
    """What takes the place of porches.house_roof for a gabled hood with a round arch in it."""
    m, foot = (a + b) / 2, z - 0.12
    r, n, white, roof = (b - a) / 2 - 0.32, 12, w.mats["trim"], w.mats["roof"]
    arc = [(m + r * math.cos(math.pi * k / n), foot + r * math.sin(math.pi * k / n))
           for k in range(n + 1)]  # fmt: skip
    slope = lambda s: z + rise * (1 - abs(s - m) / ((b - a) / 2))  # noqa: E731
    for out, way in ((deep, 1), (deep - 0.08, -1)):  # the front of it, seen from both sides
        look = (w.n[0] * way, w.n[1] * way, 0)
        for s, e in ((a, m - r), (m + r, b)):
            ring = [(s, foot), (e, foot), (e, slope(e)), (s, slope(s))]
            w.m.poly(fore.outward([w.at(*q, out) for q in ring], look), white)
        for p, q in zip(arc, arc[1:], strict=False):
            ring = [p, q, (q[0], slope(q[0])), (p[0], slope(p[0]))]
            w.m.poly(fore.outward([w.at(*e, out) for e in ring], look), white)
    for p, q in zip(arc, arc[1:], strict=False):  # the round underside back to the wall
        ring = [w.at(*p, deep), w.at(*q, deep), w.at(*q, 0), w.at(*p, 0)]
        w.m.poly(fore.outward(ring, (0, 0, -1)), white)
    for s, e in ((a, m - r), (m + r, b)):
        w.flat(s, e, foot, foot + 0.02, "trim", deep)
        w.m.poly([w.at(s, foot, 0), w.at(e, foot, 0), w.at(e, foot, deep), w.at(s, foot, deep)],
                 white)  # fmt: skip
    for e in (a, b):
        side = [w.at(e, foot, 0), w.at(e, foot, deep), w.at(e, z, deep), w.at(e, z, 0)]
        way = 1 if e == b else -1
        w.m.poly(fore.outward(side, (w.u[0] * way, w.u[1] * way, 0)), white)
        x, low = e + 0.08 * way, z - 0.08 * rise / ((b - a) / 2)
        top = [w.at(x, low + 0.03, deep + 0.08), w.at(m, z + rise + 0.03, deep + 0.08),
               w.at(m, z + rise + 0.03, 0), w.at(x, low + 0.03, 0)]  # fmt: skip
        w.m.poly(fore.outward(top, (0, 0, 1)), roof)
        bar(w, (x, low - 0.03), (m, z + rise - 0.03), 0.12, deep + 0.08)


def fretwork(bay):
    """porches.bay with a pierced band under its beam and a small bracket at every post."""

    def own(house, ends, s, cuts, gates, z, head, spec):
        bay(house, ends, s, cuts, gates, z, head, spec)
        inner = [-0.12 * k for k in fore.OUT[s]]
        w = line(house, *((q[0] + inner[0], q[1] + inner[1]) for q in ends))
        top = house.low + head(*ends[0]) - 0.22
        with house.m.inferred():
            for a, b in ((0.0, 0.05), (0.33, 0.39)):
                w.slab(0, w.len, top - b, top - a, 0.025, "trim", back=-0.025)
            n = max(2, round(w.len / 0.15))
            for k in range(1, n):
                t = w.len * k / n
                w.slab(t - 0.022, t + 0.022, top - 0.33, top - 0.05, 0.015, "trim", back=-0.015)
            mids = fore.middles(cuts, w.len, spec)
            for t, way in [(t, 1) for t in mids[:-1]] + [(t, -1) for t in mids[1:]]:
                ring = [(t, top - 0.39), (t + way * 0.45, top - 0.39), (t + way * 0.2, top - 0.5),
                        (t + way * 0.08, top - 0.85), (t, top - 0.85)]  # fmt: skip
                for e in (1, -1):
                    face = [w.at(*q, 0.02 * e) for q in ring]
                    house.m.poly(fore.outward(face, (w.n[0] * e, w.n[1] * e, 0)), w.mats["trim"])

    return own


class Sticks(houses.House):
    """White boards in the gable of the front dormer: along the slopes, a collar, an upright."""

    def dormer(self, d, spec=None):
        super().dormer(d, spec)
        x0, x1, y0, y1, s, top = d
        ends = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
                "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip
        w = line(self, *ends)
        z, foot, mid = self.low + top, 0.3 * w.len, w.len / 2
        with self.m.inferred():
            for e in (-1, 1):
                tip, low, up = mid + e * (mid + 0.14), z - foot * (1 + 0.14 / mid), 0.03
                bar(w, (tip, low - 0.06), (mid, z - 0.06), 0.15, 0.16)
                for h, way, mat in ((up, 1, "roof"), (-0.13, -1, "trim")):
                    face = [w.at(tip, low + h, 0.16), w.at(mid, z + h, 0.16), w.at(mid, z + h, 0),
                            w.at(tip, low + h, 0)]  # fmt: skip
                    self.m.poly(fore.outward(face, (0, 0, way)), w.mats[mat])
            bar(w, (mid * 0.42, z - foot * 0.62), (w.len - mid * 0.42, z - foot * 0.62), 0.09, 0.15)
            bar(w, (mid, z - foot - 0.02), (mid, z - 0.1), 0.09, 0.155)
            bar(w, (-0.05, z - foot - 0.02), (w.len + 0.05, z - foot - 0.02), 0.09, 0.05)


@contextmanager
def instead(name, own):
    """One function of the kit's porches replaced while a house is built."""
    old = getattr(fore, name)
    setattr(fore, name, own)
    try:
        yield
    finally:
        setattr(fore, name, old)


def lower(house, q, kind, z, top, *more, post=fore.post):
    """porches.post, its head within the beam and not through the steep roof over it."""
    post(house, q, kind, z, top - 0.16, *more)


KIND = {HALF: Half, TURRET: Long, CHIMNEY: Shaft, STICKS: Sticks}


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        h = KIND.get(name, houses.House)(
            m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        h.look = h.look | {"id": name}
        detail = p.own.detail(Polygon(b["body"][0][0]).buffer(0))
        own = {HOOD: ("house_roof", arched), FRET: ("bay", fretwork(fore.bay))}
        own |= dict.fromkeys((HALF, TURRET), ("post", lower))
        with m.inferred(looks.guessed(b, known).__contains__):
            with instead(*own.get(name, ("bay", fore.bay))):
                h.build(detail)
            if name in (HALF, TURRET):
                q = h.lean()
                if name == TURRET:
                    h.cheek(q, q.y0 + houses.OVER, -1)
                h.cheek(q, h.main.y1 - houses.OVER, 1)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
