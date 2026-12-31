"""Two houses whose looks (looks/-5_1.json) draw them; here what the kit cannot say.
The first: a gable that stands forward on the paired columns of a portico two floors high, with
three windows, a lantern under it, and slim chimneys (seen in the street and from the air, October
2026; the aerial of 2020 shows its roof out over the columns). The second, after the photograph of
1978-79 and the street of October 2026: a front porch under the main roof's slope whose north end is
half a hexagon, one dormer of half a hexagon with a high pointed roof, a broad chimney, a window of
three corners in the front gable and quarter-round ones beside those of the side gable.
The photograph gives the bay of the porch's steps, over which the dormer stands, and the door in it.
UNVERIFIED: all sizes, and the hips of the first one's dormers."""

import json
import math
from functools import cache
from pathlib import Path

import build as town
import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

HIPPED, PORCH = "s-691_230", "s-655_276"
IDS = (HIPPED, PORCH)
BRICK = {HIPPED: "#9a5744", PORCH: "#7f4b3c"}
OUT = 0.22  # the eaves of a dormer
EAVES, CEIL = 3.7, 3.5  # of the porch
TOP = [(6.6, 13.5), (4.95, 16.4), (1.65, 16.4), (0.0, 13.5), (0.0, 4.0)]  # the edge of its roof
DECK = [(6.35, 13.15), (4.8, 16.15), (1.8, 16.15), (0.25, 13.5), (0.25, 4.25), (3.85, 4.25)]
GATE = (8.9, 1.55)  # the open bay with the steps: its middle and half its width


def small_panes(w, s, z, wide, tall):
    """The bars of six small panes in the upper sash of a window that lies on the wall."""
    a, low, high = s - wide / 2, z + tall / 2, z + tall
    for k in (1, 2):
        w.flat(a + wide * k / 3 - 0.012, a + wide * k / 3 + 0.012, low, high, "frame", 0.032)
    w.flat(a, a + wide, (low + high) / 2 - 0.012, (low + high) / 2 + 0.012, "frame", 0.032)


class Home(houses.House):
    canted = False

    def dormer(self, d, spec=None):
        x0, x1, y0, y1, s, top = d
        p = next(
            q for q in self.parts if q.x0 <= (x0 + x1) / 2 <= q.x1 and q.y0 <= (y0 + y1) / 2 <= q.y1
        )
        edge, way = self.face_of(p, s), 1 if s in "sw" else -1
        a, b, near = (
            (x0, x1, y0 if s == "s" else y1) if s in "sn" else (y0, y1, x0 if s == "w" else x1)
        )
        mid, half, d0, sign = (a + b) / 2, (b - a) / 2, way * (near - edge), self.sign(s)

        def at(t, deep, z):  # t: to the right, seen from outside; deep: in from the eaves
            along, across = mid + sign * t, edge + way * deep
            return (along, across, z) if s in "sn" else (across, along, z)

        run = lambda z: (z - p.low) / p.rise  # noqa: E731
        eaves = top - (2.0 if self.canted else 0.85)
        k, c = 0.3 * half * 2, 0.75  # a canted corner: along the front and into the roof
        front, over = [(-half, d0), (half, d0)], [(-half - OUT, d0 - OUT), (half + OUT, d0 - OUT)]
        if self.canted:
            front = [(-half, d0 + c), (-half + k, d0), (half - k, d0), (half, d0 + c)]
            over = [
                (-half - OUT, d0 + c - 0.08),
                (-half + k - 0.1, d0 - OUT),
                (half - k + 0.1, d0 - OUT),
                (half + OUT, d0 + c - 0.08),
            ]
        apex, ridge = at(0, min(d0 + half, run(top) - 0.1), top), at(0, run(top), top)
        skin = "trim" if self.canted else "wall"
        for (t, u), (v, w_) in zip(front, front[1:], strict=False):
            foot = p.low + p.climb(min(u, w_)) - 0.1
            q, r = at(t, u, foot), at(v, w_, foot)
            self.face([q, r, at(v, w_, eaves), at(t, u, eaves)], skin)
            w = Wall(self.m, self.xy(*q[:2]), self.xy(*r[:2]), self.mats)
            n = 1 if self.canted else (spec or {}).get("windows", 1)
            each = min(0.85, (w.len - 0.35) / n - 0.15)
            sill = p.low + p.climb(d0 + c if self.canted else max(u, w_)) + 0.12
            for j in range(n):
                m = w.len / 2 + (j - (n - 1) / 2) * (each + 0.28)
                sides.flat_window(w, m, self.low + sill, each, eaves - 0.16 - sill, self.look)
                if self.canted:
                    small_panes(w, m, self.low + sill, each, eaves - 0.16 - sill)
        for end, side in ((front[0], -1), (front[-1], 1)):
            q = [
                at(end[0], end[1], p.low + p.climb(end[1]) - 0.1),
                at(end[0], end[1], eaves),
                at(end[0], run(eaves), eaves),
            ]
            self.face(q if side < 0 else q[::-1], "wall")
        backs = [(over[0][0], run(eaves)), (over[-1][0], run(eaves))]
        for e, f in zip(over, over[1:], strict=False):
            self.face([at(*e, eaves), at(*f, eaves), apex], "roof")
        self.face([at(*backs[0], eaves), at(*over[0], eaves), apex, ridge], "roof")
        self.face([at(*over[-1], eaves), at(*backs[1], eaves), ridge, apex], "roof")
        ring = [backs[0], *over, backs[1]]
        for e, f in zip(ring, ring[1:], strict=False):
            self.face(
                [at(*e, eaves - 0.14), at(*f, eaves - 0.14), at(*f, eaves), at(*e, eaves)], "trim"
            )
        self.face([at(*e, eaves - 0.14) for e in ring[::-1]], "trim")


class Portico(Home):
    def is_porch(self, p, main):
        return p.x0 >= main.x1 - 0.1

    def chimney(self, x, y, top, mat=None):
        p = max((q for q in self.solids if q.x0 <= x <= q.x1), key=lambda q: q.z(x, y))
        foot, mat = self.low + p.z(x, y) - 0.6, mat or self.mats["chimney"]
        self.m.box(self.xy(x, y), self.u, (0.28, 0.28), foot, self.low + top, mat)

    def build(self, detail=2):
        super().build(detail)
        p, z, trim = max(self.parts, key=lambda q: q.x1), self.low, self.mats["trim"]
        x, y0, y1 = p.x1 - 0.2, p.y0 + 0.3, p.y1 - 0.3
        mid = (y0 + y1) / 2
        w = Wall(self.m, self.xy(x, y0), self.xy(x, y1), self.mats)
        top = [(0, p.z(x, y0)), (w.len / 2, p.top()), (w.len, p.z(x, y1))]
        ring = [(0, p.low), (w.len, p.low), top[2], top[1], top[0]]
        self.m.poly([w.at(s, z + h) for s, h in ring], self.mats["wall"])
        for k in (-1, 0, 1):
            s, foot = w.len / 2 + k * 1.95, z + p.low + 0.85
            sides.flat_window(w, s, foot, 0.8, 1.45, self.look)
            for e in (-0.72, 0.72):
                w.slab(s + e - 0.18, s + e + 0.18, foot - 0.05, foot + 1.5, 0.05, "shutter")
        half, deep = (y1 - y0) / 2 + 0.05, (x - p.x0) / 2
        self.m.box(self.xy(x, mid), self.u, (0.16, half), z + 6.25, z + 6.9, trim, bottom=True)
        self.m.box(self.xy(x + 0.1, mid), self.u, (0.3, half + 0.2), z + 6.88, z + 7.03, trim,
                   bottom=True)  # fmt: skip
        for y in (y0 + 0.08, y1 - 0.08):
            self.m.box(self.xy(p.x0 + deep, y), self.u, (deep, 0.16), z + 6.25, z + 6.85, trim,
                       bottom=True)  # fmt: skip
        black, c = looks.paint("#1c1d1e", "metal"), self.xy(p.x0 + deep, self.groups[0][0])
        self.m.box(c, self.u, (0.015, 0.015), z + 4.6, z + p.low - 0.2, black)
        self.m.box(c, self.u, (0.17, 0.17), z + 4.0, z + 4.6, black, bottom=True)


class Canted(Home):
    canted = True

    def sill_steps(self, groups):
        """The porch has the steps."""

    def chimney(self, x, y, top, mat=None):
        """The broad one on the front slope, and the darker one behind the ridge."""
        p, front = self.main, x < self.main.x1 - 5
        half = (0.4, 0.6) if front else (0.3, 0.42)
        mat = (mat or self.mats["chimney"]) if front else looks.material("brick", "#4f3c36")
        foot = self.low + p.z(x, y) - 0.8
        self.m.box(self.xy(x, y), self.u, half, foot, self.low + top, mat)

    def gable_windows(self):
        """Three corners and timbers in the front gable; quarter circles at both side ends."""
        p = next(q for q in self.solids if q is not self.main and q.x0 < 3.5)
        q, r = p.side("w")
        w = Wall(self.m, self.xy(*q), self.xy(*r), self.mats)
        for half, high, foot, mat, out in ((0.72, 1.25, 1.2, "trim", 0.03),
                                           (0.45, 0.8, 1.32, "glass", 0.05)):  # fmt: skip
            z, s = self.low + p.low + foot, w.len / 2
            ring = [(s - half, z), (s + half, z), (s, z + high)]
            self.m.poly([w.at(*e, out) for e in ring], self.mats[mat])
        z, s, slope = self.low + p.low, w.len / 2, p.rise
        w.flat(0.25, w.len - 0.25, z + 0.1, z + 0.24, "trim", 0.025)
        reach = s - 1.2 / slope  # the rail under the window, from slope to slope
        w.flat(s - reach, s + reach, z + 1.06, z + 1.18, "trim", 0.025)
        for t in (-1.9, -1.0, 1.0, 1.9):  # the uprights of its timber pattern
            top = z + slope * (s - abs(t)) - 0.02
            if s - abs(t) > 0.3 and top > z + 0.5:
                w.flat(s + t - 0.06, s + t + 0.06, z + 0.24, top, "trim", 0.025)
        q, r = self.main.side("n")
        w = Wall(self.m, self.xy(*q), self.xy(*r), self.mats)
        z = self.low + self.main.low + 0.7
        for way in (-1, 1):
            for size, mat, out in ((0.85, "trim", 0.03), (0.68, "glass", 0.05)):
                s, turn = w.len / 2 + way * 1.7, [math.pi / 2 * k / 6 for k in range(7)]
                arc = [(s + way * size * math.cos(t), z + size * math.sin(t)) for t in turn]
                ring = [w.at(*e, out) for e in ((s, z), *arc)]
                self.m.poly(ring if way > 0 else ring[::-1], self.mats[mat])

    def build(self, detail=2):
        super().build(detail)
        z, f, ends = (
            self.low,
            self.face,
            {
                "rect": [DECK[4], DECK[5], (3.85, 13.15), (0.25, 13.15)],
                "end": [(0.25, 13.15), *DECK[:4]],
            },
        )
        for ring in ends.values():
            r = [self.xy(*q) for q in ring]
            self.fronts.append(r)
            self.m.prism(
                r,
                min(self.ground(*q) for q in r) - 0.3,
                z + self.base - 0.12,
                self.mats["base"],
                top=False,
            )
            self.m.prism(r, z + self.base - 0.12, z + self.base, self.mats["floor"], bottom=True)
        apex = (3.3, 13.5, EAVES + 0.97 * 3.3)
        f([(0, 4, EAVES), (3.5, 4, 7.1), (3.5, 13.5, 7.1), (0, 13.5, EAVES)], "roof")
        for a, b in zip(TOP[:4], TOP[1:4], strict=False):
            f([(*a, EAVES), (*b, EAVES), apex], "roof")
        f([(6.6, 13.15, EAVES), (6.6, 13.5, EAVES), apex, (3.3, 13.15, apex[2])], "roof")
        for a, b in zip([(6.6, 13.15), *TOP], [*TOP, (3.85, 4.0)], strict=True):
            f([(*a, CEIL), (*b, CEIL), (*b, EAVES), (*a, EAVES)], "trim")
        for ring in (
            [(0, 4), (0, 13.15), (3.85, 13.15), (3.85, 4)],
            [(6.6, 13.15), (0, 13.15), *TOP[3::-1]],
        ):
            f([(*q, CEIL) for q in ring], "trim")
        cheek = [(0, 4, EAVES), (3.85, 4, EAVES), (3.85, 4, 7.4), (3.5, 4, 7.08), (0, 4, EAVES)][:4]
        self.m.poly([self.pt(*q) for q in cheek], self.paint(self.look["walls"]["gable"]))
        gate = (GATE[0] - GATE[1], GATE[0] + GATE[1])
        for a, b in zip(DECK, DECK[1:], strict=False):
            self.side_of_porch(
                a, b, [DECK[3][1] - gate[1], DECK[3][1] - gate[0]] if a == DECK[3] else None
            )
        fore.steps(self, (0.25, GATE[0]), "w", GATE[1] - 0.1)
        self.gable_windows()

    def side_of_porch(self, a, b, gate):
        """Beam, posts and rail from a to b, the outside to the right; `gate`: where the steps
        are."""
        length = math.dist(a, b)
        u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
        at = lambda t: (a[0] + u[0] * t - u[1] * 0.12, a[1] + u[1] * t + u[0] * 0.12)  # noqa: E731
        q, r = self.xy(0, 0), self.xy(*u)
        along, z, trim = (r[0] - q[0], r[1] - q[1]), self.low + self.base, self.mats["trim"]
        self.m.box(
            self.xy(*at(length / 2)),
            along,
            (length / 2, 0.07),
            self.low + CEIL - 0.22,
            self.low + CEIL,
            trim,
            bottom=True,
        )
        cuts = [0.0]
        for c in [*(gate or []), length]:
            if gate and c == gate[1]:
                cuts.append(c)
                continue
            n, c0 = max(1, round((c - cuts[-1]) / 2.4)), cuts[-1]
            cuts += [c0 + (c - c0) * (k + 1) / n for k in range(n)]
        for t in cuts:
            fore.post(self, at(min(max(t, 0.1), length - 0.1)), "turned", self.base, CEIL)
        fore.braces(self, at, cuts, length, lambda *_: CEIL, trim)
        for c, d in zip(cuts, cuts[1:], strict=False):
            if gate and abs(c - gate[0]) < 0.01:
                continue
            c, d = c + 0.08, d - 0.08
            for low, high in ((0.82, 0.9), (0.1, 0.16)):
                self.m.box(
                    self.xy(*at((c + d) / 2)),
                    along,
                    ((d - c) / 2, 0.03),
                    z + low,
                    z + high,
                    trim,
                    bottom=True,
                )
            n = max(2, round((d - c) / 0.17)) if self.fine > 1 else 0
            for j in range(1, n):
                self.m.box(
                    self.xy(*at(c + (d - c) * j / n)),
                    along,
                    (0.02, 0.015),
                    z + 0.16,
                    z + 0.82,
                    trim,
                    top=False,
                )


@cache
def outlines():
    """What the plan has of the two houses: {id: outline}, and the porch's canted end with its
    lost corners."""
    rows = json.loads((Path(__file__).parent.parent / "plan.json").read_text())["buildings"]
    table = looks.table(Path(__file__).parent.parent)
    mine = {b["id"]: looks.shaped(b, table[b["id"]]) for b in rows if b["id"] in IDS}
    h = houses.House(None, mine[PORCH], {}, None)
    deck = Polygon([h.xy(*q) for q in [*DECK, (3.85, 13.15)]])
    end = Polygon([h.xy(*q) for q in ((-1, 13.3), (9.0, 13.3), (9.0, 18), (-1, 18))])
    return {k: town.footprint(b) for k, b in mine.items()}, deck, end


def footprint():
    plan, deck, end = outlines()
    return unary_union([*plan.values()]).difference(end) | deck


def green():
    """The lawn at the corners that the canted end leaves free."""
    plan, deck, end = outlines()
    return plan[PORCH].buffer(1.2, join_style="mitre").intersection(end).difference(deck)


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    for name, kind in ((HIPPED, Portico), (PORCH, Canted)):
        b = next((q for q in p.d["buildings"] if q["id"] == name), None)
        if b is None:
            continue
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        if kind is Canted:  # the porch is this module's
            b = b | {"says": b["says"] | {"porches": [{"kind": "none"}]}}
        mats = looks.home_mats(b, known)
        if name in BRICK:
            mats["chimney"] = looks.material("brick", BRICK[name])
        if kind is Canted:
            mats["steps"] = looks.paint("#eeeeea")
        h = kind(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
