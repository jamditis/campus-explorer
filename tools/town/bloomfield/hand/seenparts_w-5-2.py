"""Six houses west of the park that the kit builds from their looks (looks/-5_-2.json), each with
what a look cannot say, seen in the street and from the air in October 2026: the colours of their
chimneys; the white boards along the gables of three dormers and a door above its garage's floor;
flower boxes under three windows; the closed part of a corner porch; the slopes at both ends of a
gambrel roof whose long dormers stand flush with the walls, and skylights; and from a photograph
of 1978-79 the house with the turret: the open recess with its post beside the turret, the
turret's one wide arched window between two narrow ones, its steep roof, and the porch roof that
climbs to the turret's sill. Also the paved court and drive before the two garages in the south of
the square, as the aerial of 2020 shows them.
UNVERIFIED: all sizes, the flowers, which part of the corner porch is closed and with what
windows, how deep the recess is and what its back wall holds, where the skylights of the shingled
house lie, how high the bands of pointed shingles run, the pattern of the lattice
in the attic window."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from shapes import cdt, faces_of

CAPE, BOXES, CORNER, TURRET = "s-713_-181", "s-689_-198", "s-663_-215", "s-654_-162"
GAMBREL, SHINGLED = "s-651_-222", "s-677_-207"
IDS = (CAPE, BOXES, CORNER, TURRET, GAMBREL, SHINGLED)
STACKS = {CAPE: "#7d5644", BOXES: "#8a4a3a", CORNER: "#7b6a5f", GAMBREL: "#94735c"}

GARAGE = "s-687_-316"
COURT = ((-698.8, -304.6), (-695.6, -307.7), (-689.6, -311.2), (-687.6, -311.3), (-691.0, -316.6),
         (-689.6, -318.4), (-692.0, -320.5), (-697.0, -324.0), (-703.0, -327.5), (-707.0, -332.0),
         (-710.5, -335.5), (-712.5, -333.0), (-708.5, -328.0), (-703.0, -324.0), (-699.6, -320.6),
         (-698.1, -317.5), (-698.9, -314.0), (-701.4, -310.6), (-700.9, -309.4))  # fmt: skip


def plaza():
    """The ground under the court and its drive: paved, no lawn."""
    return Polygon(COURT)


def court(m, p):
    """Its grey paving, a sheet over the ground."""
    built = unary_union([Polygon(b["body"][0][0]).buffer(0) for b in p.d["buildings"]])
    shape = plaza().intersection(p.window).difference(built)
    if shape.is_empty:
        return
    grey = looks.paint("#7f878b")
    for face, name in faces_of({"court": shape}, shape.bounds, 5.0):
        if name == "court":
            for t in cdt(face):
                m.poly([(x, y, p.z(x, y) + 0.03) for x, y in t], grey)


def line(h, a, b, mats=None):
    return Wall(h.m, h.xy(*a), h.xy(*b), mats or h.mats)


class Cape(houses.House):
    """White boards along the gable of each dormer, under a little eaves of its roof; the door lies
    above the garage's floor, so its landing and steps are drawn here."""

    def __init__(self, m, row, *more):
        super().__init__(m, row, *more)
        self.landing = self.look["porches"][0]
        self.look = self.look | {"porches": [{"kind": "none"}]}

    def steps(self):
        rows = sides.row_of(self.look, "front", 1)
        up = next(more["sill"] for _, kind, more in rows if kind == "door")
        self.base += up
        with self.painted(self.landing):
            fore.stoop(self, self.landing, self.head)
        self.base -= up
        s = self.head  # and white boards round the garage door
        lo, hi = self.extent[s]
        at = next(at for at, kind, _ in rows if kind == "garage")
        t = lo + (hi - lo) * at
        p = self.owner(s, t, 1)
        t, w = t - self.line(p, s)[0], line(self, *p.side(s))
        wide, tall = (k / d for k, d in zip(sides.KINDS["garage"][:2], (2, 1), strict=True))
        z = self.low + self.base
        for a, b, c, d in ((-wide - 0.14, -wide, 0, tall), (wide, wide + 0.14, 0, tall),
                           (-wide - 0.14, wide + 0.14, tall, tall + 0.14)):  # fmt: skip
            w.slab(t + a, t + b, z + c, z + d, 0.05, "trim")
        pale, wide, far = looks.paint("#b8b1a3"), wide + 0.4, 3.4  # the apron rises to its sill
        near = [w.at(t + a, z - 0.02, 0) for a in (-wide, wide)]
        away = [w.at(t + a, 0, far)[:2] for a in (wide, -wide)]
        away = [(*q, self.ground(*q) + 0.03) for q in away]
        self.m.poly(fore.outward([*near, *away], (0, 0, 1)), pale)
        for (a, b), way in (((near[0], away[1]), -1), ((near[1], away[0]), 1)):
            face = [a, b, (*b[:2], b[2] - 0.4), (*a[:2], a[2] - 0.9)]
            self.m.poly(fore.outward(face, (w.u[0] * way, w.u[1] * way, 0)), pale)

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


class Hipped(houses.Part):
    """A low roof against the house with a slope to each of its three free sides."""

    def z(self, x, y):
        return self.low + self.rise * min(x - self.x0, y - self.y0, self.y1 - y)

    def top(self):
        return self.low + self.rise * min(self.x1 - self.x0, (self.y1 - self.y0) / 2)

    def planes(self):
        x0, x1, y0, y1 = self.x0, self.x1, self.y0, self.y1
        run = min(x1 - x0, (y1 - y0) / 2)
        a, b, c, d = (x0, y0), (x1, y0), (x1, y1), (x0, y1)
        e, f = (x0 + run, y0 + run), (x0 + run, y1 - run)
        g, h = (x1, y0 + run), (x1, y1 - run)
        return [[d, a, e, f], [a, b, g, e], [c, d, f, h], [e, g, h, f]]


class Boxes(houses.House):
    """Its chimney stands outside the gable wall, from the ground up; the roof of the glazed porch
    behind is hipped."""

    def __init__(self, m, row, *more):
        super().__init__(m, row, *more)
        k = next(k for k, r in enumerate(row["parts"]) if r[4] == "shed_e")
        self.parts[k] = Hipped(row["parts"][k])

    def chimney(self, x, y, top, mat=None):
        y = self.main.side("s")[0][1] - 0.28
        c = self.xy(x, y)
        self.m.box(c, self.u, (0.45, 0.3), self.ground(*c) - 0.3, self.low + top,
                   mat or self.mats["chimney"])  # fmt: skip


def back_stair(h):
    """White steps with rails before the back door."""
    with h.painted({"colors": {"steps": ["wood", "#ebe9e3"]}}):
        spec = {"at": 0.7, "wide": 1.5, "deep": 1.0, "rail": True, "flight": 1.6}
        fore.stoop(h, spec, h.side_named("back"))


def flower_boxes(h):
    """A white box with plants under each window of the front's upper floor."""
    s = h.head
    lo, hi = h.extent[s]
    p = h.main
    w = line(h, *p.side(s))
    z = h.low + h.base + h.storey(p) + sides.KINDS["sash"][2] - 0.12
    w.mats = h.mats | {"green": ("grass", "fence_hedge_4d6a35", "#4d6a35"),
                       "bloom": looks.paint("#c4566a")}  # fmt: skip
    for at, _, _ in sides.row_of(h.look, "front", 2)[:3]:  # none over the garage
        t = lo + (hi - lo) * at - h.line(p, s)[0]
        w.slab(t - 0.52, t + 0.52, z - 0.24, z, 0.24, "trim")
        w.slab(t - 0.47, t + 0.47, z, z + 0.13, 0.21, "green", back=0.03)
        for k in range(5):
            q = t - 0.4 + 0.2 * k
            up = z + 0.08 + 0.05 * (k % 2)
            w.slab(q - 0.045, q + 0.045, up, up + 0.09, 0.24, "bloom", back=0.1)


def skylights(h, p, s, spots, size=0.8):
    """Square skylights on the slope over the side `s`: [(along the side, in from the eaves)]."""
    axis, way = (0 if s in "sn" else 1), 1 if s in "sw" else -1
    edge, lie = h.face_of(p, s), math.hypot(1, p.rise)
    for t, run in spots:
        for half, up, mat in ((size / 2 + 0.07, 0.05, "trim"), (size / 2, 0.08, "glass")):
            ring = []
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                along, out = t + i * half, run + j * half / lie
                q = edge + way * out
                z = p.low + p.rise * out + up * lie
                ring.append(h.pt(*((along, q) if axis == 0 else (q, along)), z))
            h.m.poly(fore.outward(ring, (0, 0, 1)), h.mats[mat])


class Gambrel(houses.House):
    """The windows of a gable stand in the outer walls only, not in the higher wall behind. The
    walls end a little under the steep slopes: in one plane with them their edges showed through."""

    def wall(self, p, s, ends, against, detail):
        low = p.low
        p.low -= 0.05 if p.kind == "gambrel_y" else 0.0
        super().wall(p, s, ends, against, detail)
        p.low = low

    def attic(self, w, name, t0, z, eaves, peak, s):
        if eaves < self.main.low - 0.5:
            super().attic(w, name, t0, z, eaves, peak, s)


def lean_to_ends(h):
    """At the ends of the gambrel: a low roof runs back to the steep slope beside it."""
    ends = [p for p in h.solids if p.kind == "gambrel_y"]
    lows = [(q, q.x1, 1) for q in h.parts if q.kind == "shed_e"]
    lows += [(q, q.x0, -1) for q in h.parts if q.kind == "shed_w"]
    for p in ends:
        for q, x, way in lows:
            y0, y1 = max(p.y0, q.y0), min(p.y1, q.y1)
            if y1 - y0 < 0.3:
                continue
            z = q.top()
            far = x + way * p.run_to(z - p.low)
            ring = [(x, y0, z), (far, y0, z), (far, y1, z), (x, y1, z)]
            h.m.poly(fore.outward([h.pt(*c) for c in ring], (0, 0, 1)), h.mats["roof"])
            for y, side in ((y0, -1), (y1, 1)):
                face = [h.pt(x, y, z), h.pt(far, y, z), h.pt(x, y, p.z(x, y))]
                h.m.poly(fore.outward(face, (h.v[0] * side, h.v[1] * side, 0)), h.mats["trim"])


def closed_end(h, long=2.4):
    """The rear end of the porch's arm along the right side, with walls and windows."""
    p = next(q for q in h.parts if q not in h.solids and q.kind == "shed_n")
    x1, y0, y1 = p.x1 - 0.25, p.y0 + 0.25, p.y1
    x0, z0, z1 = x1 - long, h.low + h.base, h.low + p.low - 0.12
    one = {"w": 0.85, "h": 1.4, "sill": 0.85, "shutters": False}
    pair = one | {"w": 1.7}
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

    def attic(self, w, name, t0, *more):
        """The window in the front gable has a lattice in its upper sash."""
        super().attic(w, name, t0, *more)
        if name != "front" or w.len < 2.5 or more[2] - more[1] < 1.3:
            return
        z, eaves, _, s = more
        at, _, size = sides.items(self.look["windows"]["front"]["attic"])[0]
        lo, hi = self.extent[s]
        a, foot = lo + (hi - lo) * at - t0 - size["w"] / 2, z + eaves + size["sill"]
        if not 0 < a < w.len - size["w"]:
            return
        wide, low, top = size["w"], foot + size["h"] / 2, foot + size["h"]
        n, high = 5, top - low
        for k in range(-n, n + 1):  # bars that lean to the right, and their mirror images
            t = wide * k / n
            p, q = max(t, 0.0), min(t + high, wide)
            if q - p < 0.03:
                continue
            for flip in (False, True):
                ends = [(p, low + p - t), (q, low + q - t)]
                ends = [(wide - x, y) for x, y in ends[::-1]] if flip else ends
                (b, y0), (c, y1) = ends
                ring = [(b, y0 - 0.014), (c, y1 - 0.014), (c, y1 + 0.014), (b, y0 + 0.014)]
                self.m.poly([w.at(a + x, y, 0.032) for x, y in ring], w.mats["trim"])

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

    def points(self):
        """Two bands of pointed shingles across the front gable, a shade darker than its wall."""
        p = next(q for q in self.solids if q.kind == "ridge_x" and q.y0 < 1 and q.x0 < 2)
        w = line(self, *p.side("w"), self.mats | {"dark": self.paint(["shingles", "#94a49b"])})
        half = w.len / 2
        for z, high in ((p.low + 0.12, 0.2), (p.low + 1.85, 0.2)):
            room = min(half, (p.top() - z - high) / p.rise) - 0.15
            n = round(2 * room / 0.24)
            for k in range(n):
                a, b = (half - room + 2 * room * j / n for j in (k, k + 1))
                top = self.low + z + high
                self.m.poly([w.at((a + b) / 2, self.low + z, 0.02), w.at(b, top, 0.02),
                             w.at(a, top, 0.02)], w.mats["dark"])  # fmt: skip


FINE = (GAMBREL, BOXES, CORNER)  # small panes, a turned rail: drawn with all their bars
KIND = {CAPE: Cape, TURRET: Turret, GAMBREL: Gambrel, BOXES: Boxes}


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    if any(b["id"] == GARAGE for b in p.d["buildings"]):
        court(m, p)
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        mats = looks.home_mats(b, known)
        if name in STACKS:
            mats["chimney"] = looks.material("brick", STACKS[name])
        h = KIND.get(name, houses.House)(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        detail = 2 if name in FINE else p.own.detail(Polygon(b["body"][0][0]).buffer(0))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
            if name == TURRET:
                h.recess()
            elif name == CAPE:
                h.steps()
            elif name == GAMBREL:
                lean_to_ends(h)
                skylights(h, h.main, "e", ((3.9, 2.6), (6.3, 2.6)))
        with m.inferred():
            if name == BOXES and detail:
                flower_boxes(h)
            elif name == CORNER:
                closed_end(h)
                back_stair(h)
            elif name == SHINGLED:
                skylights(h, h.main, "s", ((7.0, 2.3), (8.1, 2.3)))
            elif name == TURRET:
                h.points()
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
