"""Three houses whose looks (looks/-5_1.json, -5_3.json) draw them; here what the kit cannot say.
Hipped
dormers; dormers of half a hexagon with faceted roofs, and a front porch under the main roof's slope
whose
north end is half a hexagon (Glen Ridge nomination 1978-80); a pale flat roof beside a dark steep
one (the
aerial of 2020). The walk on the aerial gives the place of the porch's steps. UNVERIFIED: the sizes
of the
dormers, the porch's posts and rails."""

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

HIPPED, PORCH, PALE = "s-691_230", "s-655_276", "s-717_496"
IDS = (HIPPED, PORCH, PALE)
OUT = 0.22  # the eaves of a dormer
EAVES, CEIL = 3.7, 3.5  # of the porch
TOP = [(6.6, 13.5), (4.95, 16.4), (1.65, 16.4), (0.0, 13.5), (0.0, 4.0)]  # the edge of its roof
DECK = [(6.35, 13.15), (4.8, 16.15), (1.8, 16.15), (0.25, 13.5), (0.25, 4.25), (3.85, 4.25)]
WALK = 9.5  # where the walk meets the front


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
        eaves = top - 0.85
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
        for (t, u), (v, w_) in zip(front, front[1:], strict=False):
            foot = p.low + p.climb(min(u, w_)) - 0.1
            q, r = at(t, u, foot), at(v, w_, foot)
            self.face([q, r, at(v, w_, eaves), at(t, u, eaves)], "wall")
            w = Wall(self.m, self.xy(*q[:2]), self.xy(*r[:2]), self.mats)
            n = 1 if self.canted else (spec or {}).get("windows", 1)
            each = min(0.85, (w.len - 0.35) / n - 0.15)
            sill = p.low + p.climb(max(u, w_)) + 0.12
            for j in range(n):
                m = w.len / 2 + (j - (n - 1) / 2) * (each + 0.28)
                sides.flat_window(w, m, self.low + sill, each, eaves - 0.16 - sill, self.look)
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


class Pale(Home):
    def roof(self, p):
        dark = self.mats["roof"]
        if p.kind == "flat":
            self.mats["roof"] = looks.paint("#d6d1c2")
        super().roof(p)
        self.mats["roof"] = dark


class Canted(Home):
    canted = True

    def sill_steps(self, groups):
        """The porch has the steps."""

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
        gate = (WALK - fore.FREE, WALK + fore.FREE)
        for a, b in zip(DECK, DECK[1:], strict=False):
            self.side_of_porch(
                a, b, [DECK[3][1] - gate[1], DECK[3][1] - gate[0]] if a == DECK[3] else None
            )
        fore.steps(self, (0.25, WALK), "w")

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
    """What the plan has of the three houses: {id: outline}, and the porch's canted end with its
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
    for name, kind in ((HIPPED, Home), (PORCH, Canted), (PALE, Pale)):
        b = next((q for q in p.d["buildings"] if q["id"] == name), None)
        if b is None:
            continue
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        if kind is Canted:  # the porch is this module's
            b = b | {"says": b["says"] | {"porches": [{"kind": "none"}]}}
        h = kind(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0]).buffer(0)))
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
