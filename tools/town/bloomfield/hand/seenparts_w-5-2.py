"""Four houses west of the park that the kit builds from their looks (looks/-5_-2.json), each with
what a look cannot say, seen in the street in October 2026: the white boards along the gables of
three dormers, flower boxes under three windows, the closed part of a corner porch; and from a
photograph of 1978-79 the house with the turret: the open recess with its post beside the turret,
the turret's one wide arched window between two narrow ones, its steep roof, and the glazed porch
whose roof climbs to the turret's sill.
UNVERIFIED: all sizes, the flowers, which part of the corner porch is closed and with what
windows, how deep the recess is and what its back wall holds."""

from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

CAPE, BOXES, CORNER, TURRET = "s-713_-181", "s-689_-198", "s-663_-215", "s-654_-162"
IDS = (CAPE, BOXES, CORNER, TURRET)


def line(h, a, b, mats=None):
    return Wall(h.m, h.xy(*a), h.xy(*b), mats or h.mats)


class Cape(houses.House):
    """White boards along the gable of each dormer, under a little eaves of its roof."""

    def dormer(self, d, spec=None):
        super().dormer(d, spec)
        x0, x1, y0, y1, s, top = d
        ends = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
                "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip
        w = line(self, *ends)
        z, foot, out, deep, over = self.low + top, 0.3 * w.len, 0.14, 0.17, 0.12
        mid, low = w.len / 2, z - foot - over * 0.6
        for e in (-1, 1):
            tip = mid + e * (mid + over)
            ring = [(tip, low), (mid, z), (mid, z - deep), (tip, low - deep)]
            front = [w.at(t, k + 0.02, out) for t, k in ring]
            way = (*w.n, 0)
            self.m.poly(fore.outward(front, way), w.mats["trim"])
            for (a, za), (b, zb), up, mat in ((*ring[:2], 1, "roof"), (*ring[2:], -1, "trim")):
                face = [w.at(a, za + 0.02, out), w.at(b, zb + 0.02, out), w.at(b, zb + 0.02, 0),
                        w.at(a, za + 0.02, 0)]  # fmt: skip
                self.m.poly(fore.outward(face, (0, 0, up)), w.mats[mat])


def flower_boxes(h):
    """A white box with plants under each window of the front's upper floor."""
    s = h.head
    lo, hi = h.extent[s]
    p = h.main
    w = line(h, *p.side(s))
    z = h.low + h.base + h.storey(p) + sides.KINDS["sash"][2] - 0.12
    w.mats = h.mats | {"green": ("grass", "fence_hedge_4d6a35", "#4d6a35"),
                       "bloom": looks.paint("#c4566a")}  # fmt: skip
    for at, _, _ in sides.row_of(h.look, "front", 2):
        t = lo + (hi - lo) * at - h.line(p, s)[0]
        w.slab(t - 0.52, t + 0.52, z - 0.24, z, 0.24, "trim")
        w.slab(t - 0.47, t + 0.47, z, z + 0.13, 0.21, "green", back=0.03)
        for k in range(5):
            q = t - 0.4 + 0.2 * k
            up = z + 0.08 + 0.05 * (k % 2)
            w.slab(q - 0.045, q + 0.045, up, up + 0.09, 0.24, "bloom", back=0.1)


def closed_end(h, long=2.4):
    """The rear end of the porch's arm along the right side, with walls and windows."""
    p = next(q for q in h.parts if q not in h.solids and q.kind == "shed_n")
    x1, y0, y1 = p.x1 - 0.25, p.y0 + 0.25, p.y1
    x0, z0, z1 = x1 - long, h.low + h.base, h.low + p.low - 0.12
    pair, one = {"w": 1.7, "h": 1.4, "sill": 0.85}, {"w": 0.85, "h": 1.4, "sill": 0.85}
    for a, b, kind, more in (((x0, y0), (x1, y0), "pair", pair), ((x1, y0), (x1, y1), "sash", one),
                             ((x0, y1), (x0, y0), "sash", one)):  # fmt: skip
        w = line(h, a, b)
        sides.strip(w, z0, z1, [(w.len / 2, kind, more)], h.look, h.fine)
        tops = [h.low + p.z(*q) - 0.02 for q in (a, b)]
        h.m.poly([w.at(0, z1), w.at(w.len, z1), w.at(w.len, tops[1]), w.at(0, tops[0])],
                 h.mats["wall"])  # fmt: skip


class Turret(houses.House):
    """The house with the turret (its front looks along -x of its frame)."""

    BESIDE, BACK, HEAD = 9.0, 5.2, 6.6  # the recess: its inner side, its back wall, its lintel
    SLOPE = 0.5  # of the porch's roof

    def __init__(self, m, row, *more):
        super().__init__(m, row, *more)
        self.shut = self.look["porches"][0]  # its walls are drawn here, with larger windows
        bare = self.shut | {"kind": "open", "posts": "none", "rail": False}
        self.look = self.look | {"porches": [bare]}

    def set_doors(self, porches):
        super().set_doors(porches)
        for p in porches:
            p.rise = self.SLOPE

    def wall(self, p, s, ends, against, detail):
        a, b = ends
        cut = {"w": (a[0], self.BESIDE), "n": (self.BACK, a[1])}.get(s)
        if p is not self.main or against or not cut or max(a[1], b[1]) < self.BESIDE + 0.1:
            super().wall(p, s, ends, against, detail)
            return
        whole, open_ = ((cut, b), (a, cut)) if s == "w" else ((a, cut), (cut, b))
        super().wall(p, s, whole, against, detail)
        floor = self.base + self.storey(p)
        under = houses.Part([p.x0, p.x1, p.y0, p.y1, "flat", floor, 0])
        under.over = p.over
        super().wall(under, s, open_, against, detail)
        w = line(self, *open_)
        tops = [self.low + p.z(*q) for q in open_]
        z = self.low + self.HEAD
        self.m.poly([w.at(0, z), w.at(w.len, z), w.at(w.len, tops[1]), w.at(0, tops[0])],
                    self.pale)  # fmt: skip
        w.slab(0, w.len, z, z + 0.16, 0.04, "trim")
        w.slab(0, w.len, self.low + floor - 0.16, self.low + floor + 0.01, 0.05, "trim")

    @property
    def pale(self):
        return self.paint(self.look["walls"]["2+"])

    def recess(self):
        """The floor, the two inner walls and the ceiling of the recess, and the post."""
        x, y = self.main.side("w")[0]
        z0, z1 = self.base + self.storey(self.main), self.HEAD
        ring = [(x, self.BESIDE), (self.BACK, self.BESIDE), (self.BACK, y), (x, y)]
        self.face([(*q, z0) for q in ring], "floor")
        self.face([(*q, z1) for q in ring[::-1]], "trim")
        for a, b in ((ring[2], ring[1]), (ring[1], ring[0])):
            w = line(self, a, b, self.mats | {"wall": self.pale})
            w.flat(0, w.len, self.low + z0, self.low + z1, "wall")
        c = self.xy(x + 0.13, y - 0.13)
        for half, a, b in ((0.09, z0, z1), (0.13, z0, z0 + 0.16), (0.14, z1 - 0.2, z1)):
            self.m.box(c, self.u, (half, half), self.low + a, self.low + b, self.mats["trim"])

    def tower(self, q):
        """A wide front, two slanting sides, and a steep roof that flares at its foot."""
        s = self.head
        lo, hi = self.extent[s]
        t = lo + (hi - lo) * q["at"]
        x, y = self.wall_line(self.main, s) - q["out"], -t
        half, front, tip = q["wide"] / 2, 0.72, 1.2
        side = tip - (half - front)
        plan = [(-half, -0.7), (-half, side), (-front, tip), (front, tip), (half, side),
                (half, -0.7)]  # fmt: skip
        pts = [(x - out, y - a) for a, out in plan]
        mats = self.mats | {"wall": self.paint(q["wall"])}
        z0, z1 = self.low + 3.3, self.low + q["high"]
        floor = self.low + self.base + self.storey(self.main) - z0
        rows = {1: ("sash", {"w": 0.5, "h": 1.45, "sill": 0.95}),
                2: ("arch", {"w": 1.12, "h": 1.75, "sill": 0.95}),
                3: ("sash", {"w": 0.5, "h": 1.45, "sill": 0.95})}  # fmt: skip
        for k, (a, b) in enumerate(zip(pts, pts[1:], strict=False)):
            w = line(self, a, b, mats)
            row = [(w.len / 2, *rows[k])] if k in rows else []
            sides.strip(w, z0, z1, row, self.look | {"heads": "none"}, self.fine, floor)
        rings = [[self.xy(x + (c - x) * k, y + (d - y) * k) for c, d in pts]
                 for k in (1.16, 0.55)]  # fmt: skip
        self.m.prism(rings[0], z1 - 0.18, z1 + 0.02, mats["trim"], bottom=True)
        peak, knee, top = self.xy(x, y), z1 + q["peak"] * 0.36, z1 + q["peak"]
        for k in range(len(pts)):
            j = (k + 1) % len(pts)
            a, b, c, d = rings[0][k], rings[0][j], rings[1][j], rings[1][k]
            self.m.poly([(*a, z1), (*b, z1), (*c, knee), (*d, knee)], mats["roof"])
            self.m.poly([(*d, knee), (*c, knee), (*peak, top)], mats["roof"])
        self.m.box(peak, self.u, (0.05, 0.05), top - 0.15, top + 0.35, mats["trim"])

    def glazing(self):
        """The porch's walls: large pairs of sashes, a door with a light over it."""
        p = next(q for q in self.parts if q not in self.solids)
        x0, x1, y0, y1 = p.x0 + 0.25, p.x1, p.y0 + 0.25, p.y1 - 0.25
        mats = self.mats | {"wall": self.paint(self.shut["wall"])}
        z0, z1 = self.low + self.base, self.low + p.low - 0.02
        high = {"h": 1.6, "sill": 0.72, "panes": [3, 2, 1, 1]}
        front = line(self, (x0, y1), (x0, y0), mats)
        door = self.groups[0][0] + y1
        a, b = door - 0.62, door + 0.62
        row = [(door, "door", {"light": 0.65, "h": 2.0}),
               (a / 2 + 0.03, "pair", high | {"w": a - 0.3}),
               ((b + front.len) / 2 - 0.03, "pair", high | {"w": front.len - b - 0.3})]  # fmt: skip
        sides.strip(front, z0, z1, row, self.look, self.fine)
        sides.flat_window(front, door, z0 + 2.12, 0.96, 0.28, self.look, "triple", panes=False)
        for ends in (((x1, y1), (x0, y1)), ((x0, y0), (x1, y0))):
            w = line(self, *ends, mats)
            row = [(w.len / 2, "pair", high | {"w": 1.8})]
            sides.strip(w, z0, z1, row, self.look, self.fine)
            tops = [self.low + p.z(*q) - 0.02 for q in ends]
            self.m.poly([w.at(0, z1), w.at(w.len, z1), w.at(w.len, tops[1]), w.at(0, tops[0])],
                        mats["wall"])  # fmt: skip


KIND = {CAPE: Cape, TURRET: Turret}


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        h = KIND.get(name, houses.House)(
            m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        detail = p.own.detail(Polygon(b["body"][0][0]).buffer(0))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
            if name == TURRET:
                h.glazing()
                h.recess()
        with m.inferred():
            if name == BOXES and detail:
                flower_boxes(h)
            elif name == CORNER:
                closed_end(h)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
