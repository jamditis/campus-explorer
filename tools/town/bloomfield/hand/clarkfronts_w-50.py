"""Two houses and a church that the kit builds from their looks (looks/-5_0.json), each with what a
look cannot say, seen in the street and from the air in October 2026: the turret that hangs at the
corner of a stucco house and the open terrace beside its porch; the porch with crossed laths, the
open balcony cut out of the corner of the upper floor and the eight-sided dormer of a house of
1891; the pointed stone arch, the cross, the buttresses and the stone bands of a brick church, and
the parish house of two floors beside it, whose outline the plan's edge cuts.
UNVERIFIED: all sizes, how deep the balcony is, what the parish house has on its other sides."""

import json
import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from forms import openings, turned
from shapely.geometry import Polygon, box

STUCCO, CROSSED, CHURCH = "s-641_71", "s-687_108", "s-709_133"
IDS = (STUCCO, CROSSED, CHURCH)
GLAZED = 6  # the low part behind the house of 1891 in its look
STACKS = {CROSSED: "#7d463a"}
TABLE = looks.table(Path(__file__).parents[1])
AT, TURN = (-702.2, 119.2), (0.65, 0.76)  # the church: a corner and the direction of x (aerial)
HALL = [(-716.0, 146.0), (-704.2, 135.2), (-711.5, 126.8), (-720.4, 118.0), (-720.4, 141.5)]


def row(b):
    """A plan row, the church's in the aerial's frame: the plan's edge has bent it."""
    if b["id"] == CHURCH:
        k = math.hypot(*TURN)
        return b | {"at": AT, "turn": [t / k for t in TURN]}
    return b


def footprint():
    k = math.hypot(*TURN)
    ux, uy = (t / k for t in TURN)
    out = Polygon(HALL).buffer(-0.2)
    for x0, x1, y0, y1, *_ in TABLE[CHURCH]["parts"]:
        r = box(x0, y0, x1, y1).buffer(-0.45, join_style="mitre").exterior.coords
        out |= Polygon([(AT[0] + ux * s - uy * t, AT[1] + uy * s + ux * t) for s, t in r])
    return out


def green():
    """The outline of the plan, which the church does not fill to the edge, is lawn."""
    plan = houses_of_the_plan()
    return Polygon(plan[CHURCH]["body"][0][0]).buffer(0.6)


def houses_of_the_plan():
    rows = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
    return {b["id"]: b for b in rows if b["id"] in IDS}


def line(h, a, b, mats=None):
    return Wall(h.m, h.xy(*a), h.xy(*b), mats or h.mats)


def laths(w, a, b, z0, z1, thick=0.045, mat="trim", proud=0.015):
    """A cross of two laths in the field from a to b, z0 to z1, seen from both sides."""
    long = math.hypot(b - a, z1 - z0)
    s, z = (z1 - z0) / long * thick / 2, (b - a) / long * thick / 2
    for p, q, t in (((a, z0), (b, z1), 1), ((a, z1), (b, z0), -1)):
        ring = [(p[0] + s * t, p[1] - z), (q[0] + s * t, q[1] - z), (q[0] - s * t, q[1] + z),
                (p[0] - s * t, p[1] + z)]  # fmt: skip
        for out in (proud, -proud):
            face = [w.at(x, y, out) for x, y in ring]
            w.m.poly(fore.outward(face, (*(k * out for k in w.n), 0)), w.mats[mat])


def crossed_rail(h, a, b, z):
    """A rail from a to b on the floor `z` (over the ground), filled with crosses."""
    w = line(h, a, b)
    if w.len < 0.3:
        return
    z += h.low
    for lo, hi in ((0.84, 0.92), (0.08, 0.14)):
        w.slab(0, w.len, z + lo, z + hi, 0.03, "trim", back=-0.03)
        w.flat(0, w.len, z + lo, z + hi, "trim", -0.03)
        back = line(h, b, a)
        back.flat(0, w.len, z + lo, z + hi, "trim", 0.03)
    n = max(1, round(w.len / 0.8))
    for k in range(n):
        laths(w, w.len * k / n, w.len * (k + 1) / n, z + 0.14, z + 0.84)
        if k:
            t = w.len * k / n
            h.m.box(w.at(t, 0)[:2], w.u, (0.02, 0.02), z + 0.14, z + 0.84, h.mats["trim"])


class Stucco(houses.House):
    """Its turret begins at the upper floor and hangs over the corner; its porch has a flat gable,
    whose ridge ends under the windows of that floor."""

    def roof(self, p):
        if p not in self.solids:
            p.rise = 0.3
        super().roof(p)

    def turret(self, x, y, r=1.45, high=6.55, peak=1.25):
        n, z1 = 8, self.low + high
        z0 = self.low + self.base + self.storey(self.main) - 0.15
        turn = [math.tau * (k + 0.5) / n for k in range(n)]
        pts = [(x + r * math.cos(t), y + r * math.sin(t)) for t in turn]
        mats = self.mats | {"wall": self.paint(self.look["walls"]["2+"])}
        for a, b in zip(pts, [*pts[1:], pts[0]], strict=True):
            w = line(self, a, b, mats)
            ends = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in (0.2, 0.8)]
            hidden = any(self.within(e, high - 1.0) for e in ends)
            each = [] if hidden else [(w.len / 2, "sash", {"w": 0.62, "h": 1.5, "sill": 0.85})]
            sides.strip(w, z0, z1, each, self.look, self.fine)
        c, turn0 = self.xy(x, y), math.atan2(self.u[1], self.u[0]) + math.pi / n
        out = r / 0.98
        turned(self.m, c, [(0, z0 - 0.12), (out, z0)], mats["wall"], n,
               turn0)  # fmt: skip
        turned(self.m, c, [(out, z1 - 0.18), (out * 1.18, z1 - 0.18), (out * 1.18, z1)],
               mats["trim"], n, turn0)  # fmt: skip
        turned(self.m, c, [(out * 1.18, z1), (0, z1 + peak)], mats["roof"], n, turn0)

    def terrace(self, y1):
        """The open floor that goes on from the porch to the end of the front, with a rail between
        two brick piers."""
        y0 = next(p for p in self.parts if p not in self.solids).y1 - 0.27
        x0 = self.wall_line(self.main, "e")
        x1 = max(p.x1 for p in self.parts) - 0.25
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        ground = min(self.ground(*self.xy(*q)) for q in ring) - 0.3
        plan = [self.xy(*q) for q in ring]
        top = self.low + self.base - 0.01
        self.m.prism(plan, ground, top - 0.12, self.mats["base"], top=False)
        self.m.prism(plan, top - 0.12, top, self.mats["floor"], bottom=True)
        self.fronts.append(plan)
        spec, near = {"posts": "none"}, 0.12
        cuts = [0.0, y1 - y0]
        fore.bay(self, ((x1, y0), (x1, y1)), "e", cuts, (), self.base, lambda *_: 0.95, spec)
        fore.bay(self, ((x1, y1), (x0, y1)), "n", [0.0, x1 - x0], (), self.base, lambda *_: 0.95,
                 spec)  # fmt: skip
        c = self.xy(x1 - near, y1 - near)
        for q in (c, self.xy(x1 - near, y0 - near)):
            brick, cap = looks.material("brick", "#84503f"), top + 1.1
            self.m.box(q, self.u, (0.25, 0.25), ground, cap, brick)
            self.m.box(q, self.u, (0.3, 0.3), cap, cap + 0.1, self.mats["sill"], bottom=True)


class Crossed(houses.House):
    """The house of 1891 (its front looks along -x of its frame, its right side along -y)."""

    BESIDE, BACK, HEAD = 4.7, 5.0, 6.55  # the balcony: its inner side, back wall and lintel

    def roof(self, p):
        old = self.mats
        if p is self.parts[GLAZED]:
            self.mats = old | {"roof": looks.paint("#d3d5d3")}
        super().roof(p)
        self.mats = old

    def glazed(self, p, ends):
        """A wall of the low part behind: white posts and large panes from the knee to the eaves."""
        w = line(self, *ends, self.mats | {"wall": self.mats["trim"]})
        z0, z1 = self.low + self.base, self.low + p.low
        foot = min(self.ground(*self.xy(*q)) for q in ends) - 0.3
        w.flat(0, w.len, foot, z0, "base")
        n = max(1, round(w.len / 1.1))
        each = w.len / n
        row_ = [(each * (k + 0.5), "picture", {"w": each - 0.24, "h": 1.75, "sill": 0.5})
                for k in range(n)]  # fmt: skip
        sides.strip(w, z0, z1, row_, self.look, self.fine)
        ridge = p.ridge(*ends)
        if ridge:
            a, b = ends
            self.face([(*a, p.low), (*b, p.low), (*b, p.z(*b)), (*ridge, p.z(*ridge)),
                       (*a, p.z(*a))], "trim")  # fmt: skip

    def back_stair(self):
        """The white wooden terrace beside the glazed part, with its stair to the garden."""
        p, q = self.parts[GLAZED], self.parts[GLAZED - 1]
        x0, x1, y0, y1 = self.wall_line(q, "e"), p.x1 - 0.6, self.wall_line(p, "n"), 8.8
        white, top = looks.paint("#eeeeea", "wood"), self.low + self.base - 0.02
        deck = [self.xy(*e) for e in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        self.m.prism(deck, top - 0.2, top, white, bottom=True)
        for x, y in ((x1 - 0.1, y0 + 0.1), (x1 - 0.1, y1 - 0.1), (x0 + 0.1, y1 - 0.1)):
            c = self.xy(x, y)
            self.m.box(c, self.u, (0.07, 0.07), self.ground(*c) - 0.2, top, white)
        rail, z = {"posts": "square"}, self.base
        fore.bay(self, ((x1, y0), (x1, y1)), "e", [0.0, 0.2, 1.5, y1 - y0], {1}, z,
                 lambda *_: z + 1.0, rail)  # fmt: skip
        fore.bay(self, ((x1, y1), (x0, y1)), "n", [0.0, x1 - x0], (), z, lambda *_: z + 1.0,
                 rail)  # fmt: skip
        old, self.mats = self.mats, self.mats | {"steps": white}
        fore.steps(self, (x1, y0 + 0.85), "e", 0.6, 0.0, 1.8)
        self.mats = old

    def attic(self, w, name, t0, z, eaves, peak, s):
        """The gable windows with a net of slanting bars in the upper sash."""
        super().attic(w, name, t0, z, eaves, peak, s)
        (lo, hi), rows = self.extent[s], self.look["windows"].get(name)
        if not isinstance(rows, dict) or peak - eaves < 1.3 or w.len < 2.5:
            return
        for at, _, _ in sides.items(rows.get("attic") or []):  # sizes: houses.House.attic, a pair
            m, tall, leaf = lo + (hi - lo) * at - t0, min(1.15, peak - eaves - 0.5), 0.75
            z1 = z + eaves + 0.4 + tall
            if not 0.75 < m < w.len - 0.75:
                continue
            for a in (m - leaf, m):
                for k in range(2):
                    for j in range(2):
                        q = a + 0.06 + k * 0.315
                        h = z1 - tall / 2 + 0.03 + j * (tall / 2 - 0.03) / 2
                        laths(w, q, q + 0.315, h, h + (tall / 2 - 0.03) / 2, 0.022, "bars", 0.045)

    def front_details(self):
        """The small panes of the door and the white inside shutters of the window left of it."""
        a, b, door = self.doorway[:3]
        w, z = Wall(self.m, a, b, self.mats), self.low + self.base
        s = math.dist(a, door)
        x0, x1, z0, z1 = s - 0.36, s + 0.36, z + 0.84, z + 1.97  # its glass: sides.leaves
        for k in (1, 2):
            t = x0 + (x1 - x0) * k / 3
            w.flat(t - 0.015, t + 0.015, z0, z1, "door", -0.045)
        for k in (1, 2, 3):
            h = z0 + (z1 - z0) * k / 4
            w.flat(x0, x1, h - 0.015, h + 0.015, "door", -0.045)
        lo, hi = self.extent[self.head]
        q = self.xy(0, -(lo + (hi - lo) * self.look["windows"]["front"]["1"][0][0]))
        s = (q[0] - a[0]) * w.u[0] + (q[1] - a[1]) * w.u[1]
        z0 = z + 0.5
        for t0, t1 in ((s - 0.42, s - 0.2), (s + 0.2, s + 0.42)):
            w.flat(t0, t1, z0 + 0.04, z0 + 1.9, "trim", -0.05)

    def wall(self, p, s, ends, against, detail):
        a, b = ends
        if p is self.parts[GLAZED] and not against:
            self.glazed(p, ends)
            return
        cut = {"w": (a[0], self.BESIDE), "s": (self.BACK, a[1])}.get(s)
        if p is not self.main or against or not cut or min(a[1], b[1]) > self.BESIDE - 0.1:
            super().wall(p, s, ends, against, detail)
            return
        whole, open_ = ((a, cut), (cut, b)) if s == "w" else ((cut, b), (a, cut))
        super().wall(p, s, whole, against, detail)
        floor = self.base + self.storey(p)
        under = houses.Part([p.x0, p.x1, p.y0, p.y1, "flat", floor, 0])
        under.over = p.over
        super().wall(under, s, open_, against, detail)
        w = line(self, *open_)
        tops = [self.low + p.z(*q) for q in open_]
        z = self.low + self.HEAD
        self.m.poly([w.at(0, z), w.at(w.len, z), w.at(w.len, tops[1]), w.at(0, tops[0])],
                    self.mats["wall"])  # fmt: skip
        w.slab(0, w.len, z, z + 0.16, 0.04, "trim")
        w.slab(0, w.len, self.low + floor - 0.16, self.low + floor + 0.01, 0.05, "trim")

    def balcony(self):
        """Its floor, its two inner walls, its ceiling, the corner post and the crossed rails."""
        x, y = self.main.side("s")[0]
        z0, z1 = self.base + self.storey(self.main), self.HEAD
        inner = self.mats | {"wall": self.paint(["siding", "#7a4a3d"])}
        ring = [(x, y), (self.BACK, y), (self.BACK, self.BESIDE), (x, self.BESIDE)]
        self.face([(*q, z0) for q in ring], "floor")
        self.face([(*q, z1) for q in ring[::-1]], "trim")
        for (a, b), row_ in (((ring[3], ring[2]), []), ((ring[2], ring[1]), [(1.0, "door", {})])):
            w = line(self, a, b, inner)
            if w.n[0] * (self.xy(x, y)[0] - w.a[0]) + w.n[1] * (self.xy(x, y)[1] - w.a[1]) < 0:
                w = line(self, b, a, inner)
            sides.strip(w, self.low + z0, self.low + z1, row_, self.look, self.fine)
        self.m.box(self.xy(x + 0.12, y + 0.12), self.u, (0.1, 0.1), self.low + z0, self.low + z1,
                   self.mats["trim"])  # fmt: skip
        crossed_rail(self, (x + 0.12, self.BESIDE), (x + 0.12, y + 0.12), z0)
        crossed_rail(self, (x + 0.12, y + 0.12), (self.BACK, y + 0.12), z0)

    def lattice(self):
        """The porch's posts of two laths with crosses between, its crossed rails, and the low
        gable over the steps."""
        p = min(self.parts, key=lambda q: q.x0)  # the porch's roof
        x, back, y0, y1 = p.x0 + 0.37, p.x1, p.y0 + 0.37, p.y1 - 0.37
        door = -self.groups[0][0]
        spots = [y0, *(y0 + (door - 1.05 - y0) * k / 3 for k in (1, 2)), door - 1.05, door + 1.05,
                 y1]  # fmt: skip
        head = self.low + p.z(x, y0) - 0.08
        for y in spots:
            for t in (-0.15, 0.15):
                q = min(max(y + t, y0 - 0.1), y1 + 0.1)
                self.m.box(self.xy(x, q), self.u, (0.035, 0.035), self.low + self.base, head,
                           self.mats["trim"])  # fmt: skip
            w = line(self, (x, y - 0.15), (x, y + 0.15))
            n = 8
            for k in range(n):
                step = (head - self.low - self.base) / n
                foot = self.low + self.base + step * k
                laths(w, 0.03, 0.27, foot, foot + step, 0.035)
        for a, b in (((x, y0), (x, y1)), ((x, y1), (x, y0))):
            w = line(self, a, b)
            w.slab(-0.15, w.len + 0.15, head - 0.2, head + 0.04, 0.05, "trim")
        for a, b in zip(spots, spots[1:], strict=False):
            if not a < door < b:
                crossed_rail(self, (x, a + 0.18), (x, b - 0.18), self.base)
        for y in (y0, y1):
            crossed_rail(self, (x + 0.05, y), (back, y), self.base)
        t = y1 - door
        fore.house_roof(line(self, (p.x0 + 0.5, y1), (p.x0 + 0.5, y0)), t - 1.6, t + 1.6, 0.6,
                        self.low + p.low + 0.02, "gable", 0.85)  # fmt: skip

    def turret_dormer(self, x, y, r=1.05, foot=7.6, high=10.2):
        """An eight-sided dormer on the front slope: a wide window and two narrow ones."""
        n, c, low = 8, self.xy(x, y), self.low
        turn = math.atan2(self.u[1], self.u[0]) + math.pi / n
        turned(self.m, c, [(r, low + foot), (r, low + high)], self.mats["wall"], n, turn)
        openings(self.m, c, r, n, low + high - 1.4, low + high - 0.25, 0.86, self.mats["trim"],
                 turn, 0.02)  # fmt: skip
        openings(self.m, c, r, n, low + high - 1.32, low + high - 0.33, 0.62, self.mats["glass"],
                 turn, 0.045)  # fmt: skip
        turned(self.m, c, [(r, low + high - 0.15), (r * 1.18, low + high - 0.15),
                           (r * 1.18, low + high)], self.mats["trim"], n, turn)  # fmt: skip
        turned(self.m, c, [(r * 1.18, low + high), (0, low + high + 1.35)], self.mats["roof"], n,
               turn)  # fmt: skip


class Church(houses.House):
    """A nave with low wings beside it and a gabled entrance before it (its front looks along x)."""

    def is_porch(self, p, main):
        return False

    def roof(self, p):
        old = self.mats
        if p.kind == "flat":  # the low parts beside the nave
            self.mats = old | {"roof": looks.paint("#e8e8e4")}
        super().roof(p)
        self.mats = old

    def stones(self):
        """What is of pale stone: copings, the arch, the cross, bands and the caps of buttresses."""
        nave, entry = self.main, next(p for p in self.parts if p.x1 > 16)
        z = self.low + self.base
        for p, wide in ((nave, 0.34), (entry, 0.26)):  # copings along both gables
            w = line(self, (p.x1, p.y0), (p.x1, p.y1))
            for a, b in ((0.0, w.len / 2), (w.len, w.len / 2)):
                za, zb = self.low + p.low, self.low + p.top()
                front = [(a, za - wide), (b, zb - wide), (b, zb + 0.1), (a, za + 0.1)]
                self.m.poly(fore.outward([w.at(*q, 0.03) for q in front], (*w.n, 0)),
                            self.mats["trim"])  # fmt: skip
                top = [w.at(a, za + 0.1, 0.03), w.at(b, zb + 0.1, 0.03), w.at(b, zb + 0.1, -0.35),
                       w.at(a, za + 0.1, -0.35)]  # fmt: skip
                self.m.poly(fore.outward(top, (0, 0, 1)), self.mats["trim"])
        a, b = entry.side("e")
        w, half, spring = line(self, a, b), 1.0, 1.9
        mid = w.len / 2
        curve = lambda r: [(mid + half - r * math.cos(k * math.pi / 24), spring + r *  # noqa: E731
                            math.sin(k * math.pi / 24)) for k in range(17)]  # fmt: skip

        def rim(wide):  # the left half of a pointed arch, up from the floor, to its tip
            half_ = [(s, y) for s, y in curve(2 * half + wide) if s < mid]
            r = 2 * half + wide
            return [(mid - half - wide, 0.0), *half_,
                    (mid, spring + math.sqrt(r * r - half * half))]  # fmt: skip

        flip = lambda pts: [(2 * mid - s, y) for s, y in pts]  # noqa: E731
        put = lambda pts, mat, out: self.m.poly(  # noqa: E731
            fore.outward([w.at(s, z + y, out) for s, y in pts], (*w.n, 0)), mat)  # fmt: skip
        inner = rim(0.0)
        over = [q for q in inner if q[1] > 2.3]
        put([(over[0][0], 2.3), *over, *flip(over[:-1])[::-1], (2 * mid - over[0][0], 2.3)],
            self.mats["door"], 0.02)  # fmt: skip
        for near, far, out, mat in ((0.0, 0.2, 0.05, "sill"), (0.2, 0.48, 0.1, "trim")):
            p, q = rim(near), rim(far)
            for turn in (lambda pts: pts, flip):
                i, o = turn(p), turn(q)
                for k in range(len(i) - 1):
                    put([i[k], i[k + 1], o[k + 1], o[k]], self.mats[mat], out)
        w = line(self, *nave.side("e"))  # the cross in the gable, set in a tall slot
        c = w.len / 2
        for wide, z0, z1, mat, out in ((0.62, 5.95, 8.0, "trim", 0.03),
                                       (0.42, 6.05, 7.9, "dark", 0.045)):  # fmt: skip
            mats = self.mats | {"dark": looks.paint("#5f3a30")}
            w.mats = mats
            w.flat(c - wide, c + wide, self.low + z0, self.low + z1, mat, out)
        w.slab(c - 0.09, c + 0.09, self.low + 6.05, self.low + 7.9, 0.1, "trim")
        w.slab(c - 0.42, c + 0.42, self.low + 7.2, self.low + 7.38, 0.1, "trim")
        tip = self.xy(nave.x1 - 0.2, (nave.y0 + nave.y1) / 2)  # and the one on the gable's point
        top = self.low + nave.top()
        self.m.box(tip, self.v, (0.07, 0.07), top - 0.1, top + 1.0, self.mats["trim"])
        self.m.box(tip, self.v, (0.3, 0.07), top + 0.58, top + 0.72, self.mats["trim"], bottom=True)
        for p in self.parts:  # bands on the low wings
            if p.kind == "flat":
                w = line(self, *p.side("e"))
                for lo, hi in ((p.low - 0.28, p.low + 0.02), (p.low - 0.95, p.low - 0.78)):
                    w.slab(0, w.len, self.low + lo, self.low + hi, 0.05, "trim")
        for y in (entry.y0 + 0.2, entry.y1 - 0.2):  # buttresses at the entrance
            foot = self.ground(*self.xy(entry.x1 + 0.3, y)) - 0.3
            for x, high in ((0.12, 3.1), (0.42, 2.0)):
                q = self.xy(entry.x1 - 0.35 + x, y)
                self.m.box(q, self.u, (0.32, 0.3), foot, self.low + high, self.mats["wall"])
                self.m.box(q, self.u, (0.37, 0.35), self.low + high, self.low + high + 0.14,
                           self.mats["trim"], bottom=True)  # fmt: skip

    def board(self):
        """The blue board on two posts left of the entrance."""
        x, y = 15.0, 0.2
        q, blue = self.xy(x, y), looks.paint("#2f5f9c")
        g = self.ground(*q)
        for k in (-0.75, 0.75):
            self.m.box(self.xy(x, y + k), self.v, (0.05, 0.05), g - 0.2, g + 1.7,
                       self.mats["trim"])  # fmt: skip
        self.m.box(q, self.v, (0.7, 0.04), g + 0.6, g + 1.6, blue, bottom=True)

    def parish(self):
        """The house of two floors beside the church as far as the plan goes: a flat pale roof, a
        stone band, windows in pale stone, blue lower panes on the ground floor."""
        m, low = self.m, self.low
        mats = self.mats | {"wall": looks.material("brick", "#7f4637"),
                            "blue": looks.paint("#6f93b5", "metal")}  # fmt: skip
        top = low + 7.1
        ring = HALL[::-1]
        m.prism(ring, low - 0.8, top, mats["wall"], top=False)
        m.prism(ring, top, top + 0.15, looks.paint("#d9d9d6"))
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            Wall(m, a, b, mats).slab(0, math.dist(a, b), top - 0.12, top + 0.2, 0.05, "trim")
        w = Wall(m, HALL[1], HALL[0], mats)
        w.slab(0, w.len, low + 3.65, low + 3.9, 0.05, "trim")

        def window(s, z, wide, tall, n, lower=False):
            w.flat(s - wide / 2 - 0.2, s + wide / 2 + 0.2, z - 0.2, z + tall + 0.2, "trim", 0.015)
            kind = {2: "pair", 3: "triple"}[n]
            sides.flat_window(w, s, z, wide, tall, self.look, kind)
            if lower:
                w.flat(s - wide / 2 + 0.03, s + wide / 2 - 0.03, z + 0.03, z + tall / 2 - 0.04,
                       "blue", 0.028)  # fmt: skip
                return
            for k in range(1, n * 3):  # leaded: a net of thin bars
                if k % 3:
                    t = s - wide / 2 + wide * k / (n * 3)
                    w.flat(t - 0.012, t + 0.012, z, z + tall, "frame", 0.03)
            for k in range(1, 6):
                w.flat(s - wide / 2, s + wide / 2, z + tall * k / 6 - 0.012,
                       z + tall * k / 6 + 0.012, "frame", 0.03)  # fmt: skip

        for k in range(5):
            window(w.len * (k + 0.5) / 5, low + 4.6, 2.3 if not k else 1.7, 1.6, 2 if k else 3)
        window(w.len * 0.3, low + 1.5, 1.2, 1.3, 2)
        for k in (0.54, 0.83):
            window(w.len * k, low + 1.1, 2.4, 2.0, 2, True)
        s = w.len * 0.12  # the door, level with the ground before it
        foot = self.ground(*w.at(s, 0, 0.4)[:2])
        w.flat(s - 0.8, s + 0.8, foot - 0.2, foot + 2.5, "trim", 0.02)
        w.flat(s - 0.55, s + 0.55, foot - 0.1, foot + 2.2, "door", 0.04)
        w.flat(s - 0.35, s + 0.35, foot + 1.1, foot + 1.95, "glass", 0.055)
        c, stone = w.at(s + 2.0, 0, 0.7)[:2], self.mats["trim"]  # three small crosses beside it
        g = self.ground(*c)
        m.box(c, w.u, (0.85, 0.25), g - 0.2, g + 0.35, stone)
        for t, high in ((-0.55, 1.35), (0.0, 1.8), (0.55, 1.35)):
            q = w.at(s + 2.0 + t, 0, 0.7)[:2]
            m.box(q, w.u, (0.06, 0.06), g + 0.35, g + high, stone)
            m.box(q, w.u, (0.21, 0.06), g + high - 0.42, g + high - 0.3, stone, bottom=True)


KIND = {STUCCO: Stucco, CROSSED: Crossed, CHURCH: Church}


def build(m, p):
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = TABLE[name]
        b = looks.shaped(row(b), known, known.get("year"))
        mats = looks.home_mats(b, known)
        if name == CROSSED:
            mats["bars"] = looks.paint("#8f9496", "metal")
        if name in STACKS:
            mats["chimney"] = looks.material("brick", STACKS[name])
        fx, fy = sides.compass(known["front"])
        near = lambda x, y, fx=fx, fy=fy: -x * fx - y * fy  # noqa: E731  (smaller: nearer)
        h = KIND[name](m, b, mats, p.z, near)
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
            if name == STUCCO:
                h.turret(h.main.x1 - 0.75, h.main.y0 + 0.75)
                h.terrace(h.main.y1 - 0.35)
            elif name == CROSSED:
                h.balcony()
                h.back_stair()
                h.front_details()
                h.lattice()
                h.turret_dormer(4.3, 6.4)
            else:
                h.stones()
                h.board()
                h.parish()
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
