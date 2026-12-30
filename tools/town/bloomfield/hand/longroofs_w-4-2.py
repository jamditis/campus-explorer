"""Twelve houses and two garages that the kit builds from their looks (looks/-4_-2.json), each with
what a look cannot say: two whose gambrel roof runs down over the porch in one slope (record of
1978-80, the scan, the aerial of 2020), with a small gabled dormer low in it, one of them with a
polygonal dormer over the closed half of its porch; chimneys of brick outside an end wall from the
ground up; a hood with a round arch cut into its gable, on two columns; fretwork under the beam of
a porch; stick work in the gable of a dormer; a red door with a round head between rough stones;
low roofs of another colour than the main one; steps with solid white sides or in the gap of a
garden wall; laths under a porch and the closed end of it; a window box and a pane over a door;
windows of many small panes; a row of panes in a garage door. All seen in the street or from the
air, 2013 to 2026. UNVERIFIED: all sizes, the pattern of the fretwork and of the sticks, the
windows of the dormers, the shape of the polygonal dormer and of the closed half of the porch under
it."""

import math
from contextlib import contextmanager
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

HALF, TURRET = "s-604_-249", "s-589_-257"
CHIMNEY, HOOD, FRET, STICKS = "s-520_-238", "s-489_-301", "s-515_-290", "s-504_-186"
ROUND_DOOR = "s-548_-226"
OUTSIDE = "s-503_-296"
CHEEKS = ("s-572_-209", TURRET)  # steps with solid white sides
MANY, GATED, GARAGE = "s-502_-173", "s-625_-296", "s-511_-213"
# the colour of a low roof that is not the main one's: {the kind of the part: colour}
TINTS = {
    "s-502_-173": {"flat": "#d8cfb4"},
    "s-552_-199": {"flat": "#6b5648"},
    HOOD: {"hip": "#a88f6f"},
}
IDS = (HALF, *CHEEKS, CHIMNEY, FRET, STICKS, ROUND_DOOR, OUTSIDE, GATED, GARAGE, *TINTS)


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
            sides.flat_window(w, w.len / 2, z + eaves - 0.3 - high, min(0.95, w.len - 0.9),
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


class Tinted(houses.House):
    """A house with a low roof of another colour."""

    def roof(self, p):
        own = TINTS.get(self.look["id"], {}).get(p.kind)
        with self.painted({"colors": {"roof": own}} if own else None):
            super().roof(p)


class Shaft(Tinted):
    """The chimney outside an end wall, wide up to a shoulder."""

    def chimney(self, x, y, top, mat=None):
        p = self.main
        gap = {"s": y - p.y0, "n": p.y1 - y, "w": x - p.x0, "e": p.x1 - x}
        s = min((k for k in houses.GABLED.get(p.kind, "senw") if k != self.head), key=gap.get)
        wall, way = self.wall_line(p, s), sum(fore.OUT[s])
        x, y = (x, wall + way * 0.28) if s in "sn" else (wall + way * 0.28, y)
        along = self.u if s in "sn" else self.v
        spots = [(x + d, y) if s in "sn" else (x, y + d) for d in (-0.6, 0.6)]
        low = min(self.ground(*self.xy(*q)) for q in spots) - 0.3
        shoulder, mat = self.low + p.low - 0.4, mat or self.mats["chimney"]
        c = self.xy(x, y)
        self.m.box(c, along, (0.62, 0.32), low, shoulder, mat)
        self.m.box(c, along, (0.4, 0.32), shoulder, self.low + top, mat)
        self.m.box(c, along, (0.46, 0.38), self.low + top - 0.3, self.low + top - 0.12, mat,
                   bottom=True)  # fmt: skip


class Tudor(Shaft):
    """A house whose small front gables are of brick on every side."""

    def walls(self, p, *more):
        old = self.look
        if p is not self.main and p.kind == "ridge_x":
            brick = old["walls"]["front.1"]
            self.look = old | {"walls": dict.fromkeys(("front", "left", "right"), brick)}
        super().walls(p, *more)
        self.look = old


def round_head(h):
    """The half circle over the front door: its boards in an arch of rough stones on two piers."""
    s, t = h.head, h.groups[0][0]
    p = h.owner(s, t, 1)
    stone = h.paint(["fieldstone", "#cfccc3"])
    w = Wall(h.m, *(h.xy(*q) for q in p.side(s)), h.mats | {"stone": stone})
    mid, base = t - h.line(p, s)[0], h.low + h.base
    sides.ring(w, mid, base + 2.1, 0.5, 0.3, "stone", out=0.08)
    for a, b in ((mid - 0.8, mid - 0.5), (mid + 0.5, mid + 0.8)):
        w.slab(a, b, base, base + 2.1, 0.08, "stone")
    ring = [(mid + 0.5 * math.cos(math.pi * k / 12), base + 2.1 + 0.5 * math.sin(math.pi * k / 12))
            for k in range(13)]  # fmt: skip
    h.m.poly([w.at(*q, 0.06) for q in ring], h.mats["door"])


def arched(w, a, b, deep, z, _kind, rise):
    """What takes the place of porches.house_roof for a gabled hood with a round arch in it."""
    m, foot = (a + b) / 2, z - 0.12
    r, n, white, roof = (b - a) / 2 - 0.32, 12, w.mats["trim"], w.mats["roof"]
    arc = [(m + r * math.cos(math.pi * k / n), foot + r * math.sin(math.pi * k / n))
           for k in range(n + 1)]  # fmt: skip
    for e in (a + 0.1, b - 0.1):  # a slender column under each corner
        w.slab(e - 0.06, e + 0.06, z - 2.45, foot, deep - 0.03, "trim", back=deep - 0.15)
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


def cheeks(steps):
    """porches.steps with a solid white side on both hands, sloping down with them."""

    def own(house, mid, out, wide=0.75, foot=0.0, flight=None):
        steps(house, mid, out, wide, foot, flight)
        away, along = fore.OUT[out], house.u if out in "sn" else house.v
        spot = lambda d, e: house.xy(mid[0] + away[0] * d + abs(away[1]) * e,  # noqa: E731
                                     mid[1] + away[1] * d + abs(away[0]) * e)  # fmt: skip
        floor = house.low + house.base
        drop = floor - house.ground(*spot(foot + 0.9, 0))
        n = max(0, min(9, math.ceil(drop / 0.19) - 1))
        far, white = foot + 0.28 * n + 0.1, house.mats["trim"]
        if n < 2:
            return
        line = [(foot - 0.02, floor + 0.62), (far, floor - drop * n / (n + 1) + 0.5)]
        low = min(house.ground(*spot(d, 0)) for d, _ in line) - 0.25
        for e in (-wide - 0.08, wide + 0.08):
            for t in (-0.08, 0.08):
                ring = [(*spot(d, e + t), z) for d, z in line]
                ring += [(*q[:2], low) for q in ring[::-1]]
                look = (along[0] * t, along[1] * t, 0)
                house.m.poly(fore.outward(ring, look), white)
            top = [(*spot(d, e + t), z) for (d, z), t in
                   zip([*line, *line[::-1]], (-0.08, -0.08, 0.08, 0.08), strict=True)]  # fmt: skip
            house.m.poly(fore.outward(top, (0, 0, 1)), white)
            a, b = (spot(far, e + t) for t in (-0.08, 0.08))
            end = [(*a, low), (*b, low), (*b, line[1][1]), (*a, line[1][1])]
            way = [p - q for p, q in zip(spot(1, 0), spot(0, 0), strict=True)]
            house.m.poly(fore.outward(end, (*way, 0)), white)

    return own


def turned_rail(bay):
    """porches.bay with the bars of its rail, however plain the rest of the house is drawn."""

    def own(house, *more):
        fine, house.fine = house.fine, 2
        bay(house, *more)
        house.fine = fine

    return own


def lattice(h, ring):
    """Crossed laths before the dark under a porch, on its free sides, in panels that go down with
    the ground."""
    dark, lath = looks.paint("#34322f"), h.mats["trim"]
    for p, q in zip(ring, ring[1:] + ring[:1], strict=True):
        w = Wall(h.m, p, q, h.mats)
        x, y, _ = w.at(w.len / 2, 0, 0.3)
        x, y = x - h.at[0], y - h.at[1]
        x, y = x * h.u[0] + y * h.u[1], x * h.v[0] + y * h.v[1]
        if any(k.x0 < x < k.x1 and k.y0 < y < k.y1 for k in h.parts):
            continue
        n, z1 = max(1, round(w.len / 1.2)), h.low + h.base - 0.16
        for k in range(n):
            a, b = w.len * k / n + 0.05, w.len * (k + 1) / n - 0.05
            z0 = max(h.ground(*w.at(s, 0)[:2]) for s in (a, b)) + 0.03
            high = z1 - z0
            if high < 0.12:
                continue
            w.m.poly([w.at(a, z0, 0.015), w.at(b, z0, 0.015), w.at(b, z1, 0.015),
                      w.at(a, z1, 0.015)], dark)  # fmt: skip
            for j in range(-int(high / 0.2), int((b - a) / 0.2) + 1):
                c, e = max(0.0, 0.2 * j), min(b - a - 0.03, 0.2 * j + high)
                if e - c < 0.05:
                    continue
                za, zb = z0 + c - 0.2 * j, z0 + e - 0.2 * j
                for s, t, out in ((a + c, a + e, 0.025), (b - c - 0.03, b - e - 0.03, 0.03)):
                    w.m.poly([w.at(s, za, out), w.at(s + 0.03, za, out), w.at(t + 0.03, zb, out),
                              w.at(t, zb, out)], lath)  # fmt: skip


def closed_end(porch):
    """porches.porch, the piece round the corner closed: a band of six windows, a wall across."""

    def band(house, p, spec, line, open_, _out, _ways, _cuts):
        low, head = house.low + house.base, house.low + p.low
        ends = [*open_, *p.joined]
        for s in ends:
            a, b = line[s]
            w = Wall(house.m, house.xy(*a), house.xy(*b), house.mats)
            n = 6 if w.len > 2.8 else 3
            more = {"w": w.len - 0.4, "h": 1.4, "sill": 0.8, "leaves": n}
            sides.strip(w, low, head, [(w.len / 2, "ribbon", more)], house.look, 2)
            za, zb = p.z(*a), p.z(*b)
            if max(za, zb) > p.low + 0.05:
                house.face([(*a, p.low), (*b, p.low), (*b, zb), (*a, za)], "wall")

    def own(house, p, spec, shut):
        if p.piece != "side":
            porch(house, p, spec, shut)
            return
        with instead("walls", band):
            porch(house, p, spec | {"kind": "enclosed"}, shut)

    return own


def small_panes(sashes):
    """sides.sashes; a wide window gets 4 by 3 panes over all, a stouter bar in its middle."""

    def own(w, a, b, c, d, arch, kind, more, look, depth, detail):
        if kind != "pair" or b - a < 1.8:
            sashes(w, a, b, c, d, arch, kind, more, look, depth, detail)
            return
        o = -depth + 0.03
        for k in range(5):
            s, e = a + (b - a) * k / 4, 0.045 if k == 2 else 0.022
            w.flat(max(a, s - e), min(b, s + e), c, d, "frame", o)
        for k in range(4):
            z = c + (d - c) * k / 3
            w.flat(a, b, max(c, z - 0.022), min(d, z + 0.022), "frame", o)

    return own


def front_wall(h, t):
    """The front's wall at t, and how far along it that is."""
    p = h.owner(h.head, t, 1)
    w = Wall(h.m, *(h.xy(*q) for q in p.side(h.head)), h.mats)
    return w, t - h.line(p, h.head)[0]


def over_the_door(h):
    """A pane over the front door and its side windows, in a white frame."""
    w, s = front_wall(h, h.groups[0][0])
    z = h.low + h.base + 2.1
    w.flat(s - 1.02, s + 1.02, z + 0.12, z + 0.5, "trim", 0.045)
    for a, b in ((-0.94, -0.52), (-0.46, 0.46), (0.52, 0.94)):
        w.flat(s + a, s + b, z + 0.18, z + 0.44, "glass", 0.055)


def window_box(h):
    """A white box with plants under the pair at the left."""
    lo, hi = h.extent[h.head]
    w, s = front_wall(h, lo + (hi - lo) * h.look["windows"]["front"]["1"][0][0])
    z = h.low + h.base + 0.68
    w.slab(s - 0.95, s + 0.95, z - 0.24, z, 0.26, "trim")
    w.mats = w.mats | {"green": h.solid("#4c6638", "hedge")}
    w.slab(s - 0.9, s + 0.9, z, z + 0.13, 0.22, "green", back=0.05)


def gate_steps(h):
    """Low steps in the gap of the garden wall, as high as the ground there lets them be."""
    spec, s = h.look["fences"][0], h.head
    (lo, hi), way, sign = h.extent[s], sum(fore.OUT[s]), h.sign(s)
    t, face = lo + (hi - lo) * spec["gate"], h.wall_line(h.owner(s, (lo + hi) / 2, 1), s)
    spot = lambda d: h.xy(*((sign * t, face + way * d) if s in "sn" else  # noqa: E731
                            (face + way * d, sign * t)))  # fmt: skip
    along, a, tread, n = h.u if s in "sn" else h.v, spec["out"] - 0.55, 0.36, 3
    top, foot = h.ground(*spot(a)) + 0.12, h.ground(*spot(a + n * tread)) + 0.05
    for k in range(n):
        c = spot(a + tread * (k + 0.5))
        h.m.box(c, along, (0.68, tread / 2), h.ground(*c) - 0.25, top + (foot - top) * k / (n - 1),
                h.mats["floor"])  # fmt: skip


def door_panes(h, wide=4.9, n=8):
    """A row of square panes along the top of the wide door."""
    lo, hi = h.extent[h.head]
    w, s = front_wall(h, (lo + hi) / 2)
    z, step = h.low + h.base + 2.15 * 0.75 + 0.09, (wide - 0.2) / n
    out = 0.06 if h.fine < 2 else -0.03
    for k in range(n):
        m = s - wide / 2 + 0.1 + step * (k + 0.5)
        w.flat(m - 0.22, m + 0.22, z - 0.03, z + 0.4, "garage", out)
        w.flat(m - 0.18, m + 0.18, z, z + 0.36, "glass", out + 0.01)


@contextmanager
def instead(name, own, of=fore):
    """One function of the kit replaced while a house is built."""
    old = getattr(of, name)
    setattr(of, name, own)
    try:
        yield
    finally:
        setattr(of, name, old)


def lower(house, q, kind, z, top, *more, post=fore.post):
    """porches.post, its head within the beam and not through the steep roof over it."""
    post(house, q, kind, z, top - 0.16, *more)


KIND = {HALF: Half, TURRET: Long, STICKS: Sticks, ROUND_DOOR: Tudor} | dict.fromkeys(
    (CHIMNEY, HOOD, OUTSIDE), Shaft
)


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        h = KIND.get(name, Tinted)(
            m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        h.look = h.look | {"id": name}
        detail = p.own.detail(Polygon(b["body"][0][0]).buffer(0))
        own = {HOOD: ("house_roof", arched), FRET: ("bay", fretwork(fore.bay))}
        own |= dict.fromkeys((HALF, TURRET), ("post", lower))
        own |= {OUTSIDE: ("porch", closed_end(fore.porch))}
        own |= {MANY: ("sashes", small_panes(sides.sashes), sides)}
        steps = cheeks(fore.steps) if name in CHEEKS else fore.steps
        rail = {HALF: turned_rail(fore.bay), OUTSIDE: turned_rail(fore.bay)}.get(name)
        with m.inferred(looks.guessed(b, known).__contains__):
            with instead("steps", steps), instead("bay", rail or fore.bay):
                with instead(*own.get(name, ("bay", rail or fore.bay))):
                    h.build(detail)
            if name in (HALF, TURRET):
                q = h.lean()
                if name == TURRET:
                    h.cheek(q, q.y0 + houses.OVER, -1)
                h.cheek(q, h.main.y1 - houses.OVER, 1)
            if name == ROUND_DOOR and h.groups:
                round_head(h)
            if name == OUTSIDE:
                for ring in h.fronts[: sum(q not in h.solids for q in h.parts)]:
                    lattice(h, ring)
        with m.inferred():
            if name == HALF:
                window_box(h)
                over_the_door(h)
            elif name == GATED:
                gate_steps(h)
            elif name == GARAGE:
                door_panes(h)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
