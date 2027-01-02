"""Houses with pitched roofs, from the parts that roofs.py finds in the scan. Pure: no numpy, no
shapely (tests/py/test_town_houses.py).

A house has a frame of its own: `at` (a corner) and `turn` (the direction of its x). A part is
[x0, x1, y0, y1, kind, eaves, rise], in metres of that frame, the eaves over the ground at `low`.
The outline and the slope of each roof are measured. UNVERIFIED: windows, doors, casings, posts and
rails of porches, how far the eaves stand out, the height of the foundation; a look (looks.json,
row["says"]) can say windows, walls, porches, bays and dormers, and what it does not say follows
the year and the width (looks.usual).
"""

import math
from contextlib import contextmanager

import fittings
import fronts
import porches as fore
import roofparts
import sides
from facade import Wall, bays_of
from looks import material, paint, recolored, swaps

OVER = 0.35  # how far the eaves stand out from the wall
EDGE = 0.2  # the depth of the eaves' board
PROUD = (
    1.2  # how far a dormer may stand over the ridge (a cupola); what is higher is something else
)
BASE = 0.55  # the foundation over the ground
LOW = 0.12  # that of a garage or a shop
SIDES = ("s", "e", "n", "w")
DOORS = ("door", "double", "french")
RISES = {"ridge_x": "sn", "ridge_y": "ew", "hip": "senw", "shed_n": "s", "shed_s": "n",
         "shed_e": "w", "shed_w": "e", "flat": "", "gambrel_x": "sn", "gambrel_y": "ew",
         "mansard": "senw",
         **dict.fromkeys(("jerkin_x", "jerkin_w", "jerkin_e"), "sn"),
         **dict.fromkeys(("jerkin_y", "jerkin_s", "jerkin_n"), "ew"),
         **{f"hip_{a}{b}": a + b for a in "sn" for b in "ew"},
         **{f"hip_{b}{a}": a + b for a in "sn" for b in "ew"}}  # fmt: skip
GABLED = {
    "ridge_x": "we",
    "ridge_y": "sn",
    "gambrel_x": "we",
    "gambrel_y": "sn",
    **dict.fromkeys(("jerkin_x", "jerkin_w", "jerkin_e"), "we"),
    **dict.fromkeys(("jerkin_y", "jerkin_s", "jerkin_n"), "sn"),
}
CLIP = 0.36  # how much of a gable's height the small hip at its peak takes away
BREAK = (0.42, 0.7)  # a gambrel's knee: its share of the way to the ridge and of the height
STEEP = 0.75  # how far a mansard's steep slope runs in


class Part:
    """One roof with the walls under it."""

    def __init__(self, row):
        self.x0, self.x1, self.y0, self.y1, self.kind, self.low, self.rise = row
        self.over = dict.fromkeys(SIDES, OVER if self.kind != "flat" else 0.12)
        self.next = {s: [] for s in SIDES}  # what stands against each side: (from, to, part)
        self.piece, self.joined = "", ""  # of a porch round a corner (porches.wrapped)

    def z(self, x, y):
        """The roof's height over the ground, inside the part or a little outside."""
        d = {"s": y - self.y0, "n": self.y1 - y, "w": x - self.x0, "e": self.x1 - x}
        run = [d[s] for s in RISES[self.kind]]
        if ends := self.clipped():
            run = [min(run), *((1 - CLIP) * self.half() + d[s] for s in ends)]
        return self.low + self.climb(min(run)) if run else self.low

    def clipped(self):
        """The ends of a ridge whose gable has a small hip at its peak."""
        end = self.kind[7:] if self.kind.startswith("jerkin_") else ""
        return {"x": "we", "y": "sn"}.get(end, end)

    def half(self):
        """From the eaves to under the ridge of a gable."""
        return (self.y1 - self.y0 if GABLED[self.kind] == "we" else self.x1 - self.x0) / 2

    def climb(self, run):
        """How high the roof is over its eaves, `run` metres in from them."""
        if self.kind == "mansard":  # `rise`: the height of the steep slope, over a flat cornice
            return self.rise * min(max(run - OVER, 0.0) / STEEP, 1.0)
        if self.kind.startswith("gambrel"):
            half = (self.y1 - self.y0 if self.kind == "gambrel_x" else self.x1 - self.x0) / 2
            (a, h), t = BREAK, run / max(half, 0.1)
            high = self.rise * half
            return high * (t / a * h if t < a else h + (t - a) / (1 - a) * (1 - h))
        return self.rise * run

    def run_to(self, high):
        """How far in from the eaves the roof is `high` metres over them."""
        most = min(self.x1 - self.x0, self.y1 - self.y0) / 2
        return next((k / 20 for k in range(int(most * 20)) if self.climb(k / 20) >= high), most)

    def top(self):
        w, h = self.x1 - self.x0, self.y1 - self.y0
        if self.kind.startswith("jerkin_"):
            return self.low + self.climb(self.half())
        run = {"flat": 0, "ridge_x": h / 2, "ridge_y": w / 2, "hip": min(w, h) / 2,
               "shed_n": h, "shed_s": h, "shed_e": w, "shed_w": w, "gambrel_x": h / 2,
               "gambrel_y": w / 2, "mansard": min(w, h) / 2}.get(self.kind, min(w, h))  # fmt: skip
        return self.low + self.climb(run)

    def ridge(self, a, b):
        """Where the wall from `a` to `b` passes under the ridge, or None."""
        axis = {"we": 1, "sn": 0}.get(GABLED.get(self.kind))
        if axis is None or abs(b[axis] - a[axis]) < 0.05:
            return None
        middle = (self.x0 + self.x1, self.y0 + self.y1)[axis] / 2
        t = (middle - a[axis]) / (b[axis] - a[axis])
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) if 0 < t < 1 else None

    def knees(self, a, b):
        """Where the wall from `a` to `b` passes under the knees of a gambrel, or under the foot of
        a clipped gable's small hip, on the way."""
        axis = {"we": 1, "sn": 0}.get(GABLED.get(self.kind))
        bent = self.kind.startswith(("gambrel", "jerkin"))
        if not bent or axis is None or abs(b[axis] - a[axis]) < 0.05:
            return []
        lo, hi = ((self.x0, self.x1), (self.y0, self.y1))[axis]
        far = BREAK[0] * (hi - lo) / 2
        if self.kind.startswith("jerkin"):
            c = a[1 - axis]
            inset = {"s": c - self.y0, "n": self.y1 - c, "w": c - self.x0, "e": self.x1 - c}
            far = min((inset[s] for s in self.clipped()), default=self.half())
            far += (1 - CLIP) * self.half()
            if far >= self.half() - 0.02:
                return []
        ts = sorted((k - a[axis]) / (b[axis] - a[axis]) for k in (lo + far, hi - far))
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts if 0 < t < 1]

    def side(self, s, inset=True):
        """The two ends of the wall on a side, anticlockwise round the part."""
        o = self.over if inset else dict.fromkeys(SIDES, 0.0)
        x0, x1 = self.x0 + o["w"], self.x1 - o["e"]
        y0, y1 = self.y0 + o["s"], self.y1 - o["n"]
        return {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)),
                "n": ((x1, y1), (x0, y1)), "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip

    def planes(self):
        """The faces of the roof, anticlockwise from above."""
        a, b, c, d = ((self.x0, self.y0), (self.x1, self.y0), (self.x1, self.y1),
                      (self.x0, self.y1))  # fmt: skip
        w, h = self.x1 - self.x0, self.y1 - self.y0
        mx, my = self.x0 + w / 2, self.y0 + h / 2
        if self.kind == "ridge_x":
            e, f = (self.x0, my), (self.x1, my)
            return [[a, b, f, e], [c, d, e, f]]
        if self.kind == "ridge_y":
            e, f = (mx, self.y0), (mx, self.y1)
            return [[b, c, f, e], [d, a, e, f]]
        if self.kind.startswith("jerkin_"):
            return self.hipped_gable()
        if self.kind.startswith("gambrel"):
            if self.kind == "gambrel_x":
                k = BREAK[0] * h / 2
                y = [self.y0, self.y0 + k, my, self.y1 - k, self.y1]
                return [[(self.x0, p), (self.x1, p), (self.x1, q), (self.x0, q)]
                        for p, q in zip(y, y[1:], strict=False)]  # fmt: skip
            k = BREAK[0] * w / 2
            x = [self.x0, self.x0 + k, mx, self.x1 - k, self.x1]
            return [[(p, self.y0), (q, self.y0), (q, self.y1), (p, self.y1)]
                    for p, q in zip(x, x[1:], strict=False)]  # fmt: skip
        if self.kind == "mansard":
            rings = [[(self.x0 + i, self.y0 + i), (self.x1 - i, self.y0 + i),
                      (self.x1 - i, self.y1 - i), (self.x0 + i, self.y1 - i)]
                     for i in (0.0, OVER, OVER + STEEP)]  # fmt: skip
            return [rings[2]] + [[o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]]
                                 for o, i in zip(rings, rings[1:], strict=False)
                                 for k in range(4)]  # fmt: skip
        if self.kind.startswith("hip_"):  # the corner of a porch: two slopes up to the house
            peak = (self.x0 if "e" in self.kind[4:] else self.x1,
                    self.y0 if "n" in self.kind[4:] else self.y1)  # fmt: skip
            ring = [a, b, c, d]
            k = ring.index(peak)
            q = [ring[(k + i) % 4] for i in range(4)]
            return [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        if self.kind == "hip":
            if abs(w - h) < 0.3:
                return [[a, b, (mx, my)], [b, c, (mx, my)], [c, d, (mx, my)], [d, a, (mx, my)]]
            if w > h:
                e, f = (self.x0 + h / 2, my), (self.x1 - h / 2, my)
                return [[a, b, f, e], [b, c, f], [c, d, e, f], [d, a, e]]
            e, f = (mx, self.y0 + w / 2), (mx, self.y1 - w / 2)
            return [[a, b, e], [b, c, f, e], [c, d, f], [d, a, e, f]]
        return [[a, b, c, d]]

    def hipped_gable(self):
        """The faces of a gable roof with a small hip at one end of its ridge or at both."""
        x_way, ends = GABLED[self.kind] == "we", self.clipped()
        (l0, l1), (c0, c1) = ((self.x0, self.x1), (self.y0, self.y1))[:: 1 if x_way else -1]
        mid, far, back = (c0 + c1) / 2, (1 - CLIP) * self.half(), CLIP * self.half()
        spot = (lambda t, c: (t, c)) if x_way else (lambda t, c: (c, t))
        first, last = "we" if x_way else "sn"
        cut0, cut1 = first in ends, last in ends
        near = [spot(l0, c0), spot(l1, c0), *([spot(l1, c0 + far)] if cut1 else []),
                spot(l1 - back * cut1, mid), spot(l0 + back * cut0, mid),
                *([spot(l0, c0 + far)] if cut0 else [])]  # fmt: skip
        away = [spot(l1, c1), spot(l0, c1), *([spot(l0, c1 - far)] if cut0 else []),
                spot(l0 + back * cut0, mid), spot(l1 - back * cut1, mid),
                *([spot(l1, c1 - far)] if cut1 else [])]  # fmt: skip
        out = [near, away]
        if cut0:
            out.append([spot(l0, c1 - far), spot(l0, c0 + far), spot(l0 + back, mid)])
        if cut1:
            out.append([spot(l1, c0 + far), spot(l1, c1 - far), spot(l1 - back, mid)])
        return out if x_way else [f[::-1] for f in out]


def meet(parts):
    """What stands against each side of each part; a wing's gable runs into the roof behind it."""
    for p in parts:
        spans = {"s": (p.x0, p.x1), "n": (p.x0, p.x1), "e": (p.y0, p.y1), "w": (p.y0, p.y1)}
        for q in parts:
            if q is p:
                continue
            for s, (a, b) in spans.items():
                c, d = (q.x0, q.x1) if s in "sn" else (q.y0, q.y1)
                gap = {"s": p.y0 - q.y1, "n": q.y0 - p.y1, "w": p.x0 - q.x1, "e": q.x0 - p.x1}[s]
                if abs(gap) < 0.8 and min(b, d) - max(a, c) > 0.6:
                    p.next[s].append((max(a, c), min(b, d), q))
        for s, (a, b) in spans.items():
            if sum(d - c for c, d, _ in p.next[s]) > 0.5 * (b - a):
                p.over[s] = 0.0
                if p.kind != "flat" and all(
                    q.top() < p.low + 0.1 for _, _, q in p.next[s]
                ):  # a roof over a porch or a low wing keeps its eaves
                    edge = {"s": "y0", "n": "y1", "w": "x0", "e": "x1"}[s]
                    setattr(p, edge, getattr(p, edge) + (OVER if s in "ne" else -OVER))
                    p.over[s] = OVER
    for p in parts:
        ends = GABLED.get(p.kind, "")
        for s in ends:
            q = max((n[2] for n in p.next[s]), key=Part.top, default=None)
            if not q or q.top() < p.top() - 0.3 or s not in _against(q):
                continue
            # as far as the slope behind reaches the ridge
            run = min((p.top() - q.low) / max(q.rise, 0.05), _half(q, s))
            if run > 0.3:
                edge = {"s": "y0", "n": "y1", "w": "x0", "e": "x1"}[s]
                setattr(p, edge, getattr(p, edge) + (run if s in "ne" else -run))
                p.over[s] = run if p.over[s] == 0 else p.over[s]


def common(p, q, s):
    """How far the walls of two parts stand face to face on the side `s` of the first, or None."""
    axis = 0 if s in "sn" else 1
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}[s]
    a, b = (sorted(e[axis] for e in part.side(k)) for part, k in ((p, s), (q, back)))
    low, high = max(a[0], b[0]), min(a[1], b[1])
    return (low, high) if high - low > 0.05 else None


def _against(q):
    """The sides of a wing on which the slope of `q` rises away from it."""
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}
    return "".join(back[s] for s in RISES[q.kind])


def _half(q, s):
    return (q.y1 - q.y0 if s in "sn" else q.x1 - q.x0) / 2


class Spots:
    """The walls of a house for fittings.draw."""

    def __init__(self, house):
        self.house, self.mesh = house, house.m

    def long(self, name):
        lo, hi = self.house.extent[self.house.side_named(name)]
        return hi - lo

    def __call__(self, name, at, floor):
        h = self.house
        s = h.side_named(name)
        lo, hi = h.extent[s]
        t = lo + (hi - lo) * at
        p = h.owner(s, t, floor)
        a, b = p.side(s)
        return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, s)[0]


class House:
    over = None  # while the windows of a gable are drawn: the height of the roof over its wall

    def __init__(self, m, row, mats, ground, street=None):
        self.m, self.mats, self.low = m, mats, row["low"]
        self.at, self.u = row["at"], row["turn"]
        self.v = (-self.u[1], self.u[0])
        self.ground = ground
        self.parts = [Part(r) for r in row["parts"]]
        self.street = street or (lambda x, y: 0.0)  # metres from a point to the street
        self.row, self.look = row, row.get("says", {})
        self.usual = row.get("usual", frozenset())  # the keys of the look that are only usual ones
        self.given = row.get("given", frozenset())  # the keys of the look that the table has
        self.base = self.look.get("base_high") or (LOW if self.on_the_ground() else BASE)
        self.main = max(self.parts, key=lambda p: (p.x1 - p.x0) * (p.y1 - p.y0) * p.top())
        self.fine = 2
        self.doorway = None  # the wall at the street: its ends and its doors (props.py)
        self.fronts = []  # outlines of what stands out at the ground: porches, bays

    def on_the_ground(self):
        """Whether one drives or walks in without a step: a garage, a shop."""
        rows = {k: sides.row_of(self.look, k, 1) for k in ("front", "right", "back", "left")}
        kinds = {k: [kind for _, kind, _ in row or []] for k, row in rows.items()}
        return bool(self.look.get("shops")) or (
            rows["front"] is not None  # a row that the look leaves out has a front door
            and any("garage" in kind for row in kinds.values() for kind in row)
            and not any(kind in ("door", "double") for kind in kinds["front"])
            and all(q["kind"] == "none" for q in self.look.get("porches", []))
        )

    def xy(self, x, y):
        a, u, v = self.at, self.u, self.v
        return (a[0] + u[0] * x + v[0] * y, a[1] + u[1] * x + v[1] * y)

    def pt(self, x, y, z):
        return (*self.xy(x, y), self.low + z)

    def face(self, pts, mat):
        self.m.poly([self.pt(*q) for q in pts], self.mats[mat])

    def build(self, detail=2):
        main, self.fine = self.main, detail
        self.m.houses.append(self)
        wings = self.look.get("wings") or self.bare()  # low parts at the street are rooms
        porches = [p for p in self.parts if p is not main and not wings and self.is_porch(p, main)]
        rest = [p for p in self.parts if p not in porches]
        self.solids = rest
        self.head = self.front(main)
        self.extent = {s: self.span(s) for s in SIDES}
        zones = self.look.get("split")  # houses side by side in one outline
        if not zones:
            self.draw(main, rest, porches, detail)
            return
        lo, hi = self.extent[self.head]
        way, sign = self.u if self.head in "sn" else self.v, self.sign(self.head)
        way = (way[0] * sign, way[1] * sign)
        lo += way[0] * self.at[0] + way[1] * self.at[1]
        hi += way[0] * self.at[0] + way[1] * self.at[1]
        cuts = [lo + (hi - lo) * q["to"] for q in zones[:-1]]
        with self.m.parted(way, cuts, swaps(self.mats, zones), "split" not in self.usual):
            self.draw(main, rest, porches, detail)

    @contextmanager
    def painted(self, spec):
        """One thing in colours of its own: `colors` {roof, trim, wall ...} of a porch, a stoop, a
        bay, a tower, a dormer, a pent roof."""
        old = self.mats
        if spec and spec.get("colors"):
            self.mats = recolored(old, spec["colors"])
        try:
            yield
        finally:
            self.mats = old

    def draw(self, main, rest, porches, detail):
        """The house once its parts, its front and its colours are known."""
        specs = self.look.get("porches")
        known = specs is not None and not self.guesses("porches")
        said = specs is not None and "porches" in self.given
        if said and any("wide" in q or q["kind"] in ("none", "stoop") for q in specs):
            porches = []  # the look says where they stand, not the scan
        self.parts = rest + porches
        drawn, invented = [], []  # (roof, what the look says of it); roofs that no source shows
        for q in specs or []:
            s = self.side_named(q.get("side", "front"))
            if q["kind"] in ("stoop", "none") or (porches and not said):
                continue
            if porches:
                drawn += [(p, q) for p in porches if p not in [d[0] for d in drawn]]
                continue
            row = fore.rect(self, q, s)
            rows = fore.wrapped(self, q, s, row) if "wrap" in q else [(row, "", "")]
            for r, piece, joined in rows:
                p = Part(r)
                p.piece, p.joined = piece, joined
                drawn.append((p, q))
                self.parts.append(p)
                invented += [] if known else [p]
        plain = next(
            (q for q in specs or [] if q["kind"] not in ("stoop", "none")), {"kind": "open"}
        )
        drawn += [(p, plain) for p in porches if p not in [d[0] for d in drawn]]
        porches = [p for p, _ in drawn]
        meet(self.parts)
        self.set_doors(porches)
        for p in self.parts:
            own = next((q for r, q in drawn if r is p), None)
            with self.m.inferred(lambda mat, p=p: p in invented), self.painted(own):
                self.roof(p)  # a guess whatever the tone of the house's own roof is known from
            if p not in porches:
                self.walls(p, rest, detail, porches)
                self.joints(p, porches)
        self.closed = [p for p, q in drawn if q["kind"] == "enclosed"]
        for p, spec in drawn:
            shut = max(SIDES, key=lambda s, p=p: sum(b - a for a, b, _ in p.next[s]))
            if p.joined and shut in p.joined:  # a narrow strip: the longest side is the corner's
                shut = next((s for s in SIDES if s not in p.joined and p.next[s]), shut)
            with self.m.inferred(lambda mat: not known), self.painted(spec):
                fore.porch(self, p, spec, shut)
                if detail:  # the ceiling: without it the sky shows through from the street
                    z = p.low - EDGE
                    self.face([(p.x0, p.y0, z), (p.x0, p.y1, z), (p.x1, p.y1, z), (p.x1, p.y0, z)],
                              "trim")  # fmt: skip
        with self.m.inferred(lambda mat: not known):
            for q in specs or []:
                if q["kind"] == "stoop" and (said or not porches):
                    with self.painted(q):
                        fore.stoop(self, q, self.side_named(q.get("side", "front")))
            if not porches and all(q["kind"] == "none" for q in specs or []):
                self.sill_steps(self.groups)
            elif porches:  # a door that none of the porches covers
                self.sill_steps([g for g in self.groups if not any(
                    a - 0.3 < g[0] < b + 0.3 for a, b in map(self.before, porches))])  # fmt: skip
        for q in self.look.get("towers", []):
            with self.m.inferred(lambda mat: self.guesses("towers")), self.painted(q):
                self.tower(q)
        for q in self.look.get("bays", []):
            with self.m.inferred(lambda mat: self.guesses("bays")), self.painted(q):
                self.bay(q)
        for q in self.look.get("pents", []):
            with self.m.inferred(lambda mat: self.guesses("pents")), self.painted(q):
                fore.pent(self, q)
        for q in self.look.get("decks", []):
            with self.m.inferred(lambda mat: self.guesses("decks")), self.painted(q):
                fore.deck(self, q)
        for q in self.look.get("fences", []):
            with self.m.inferred(lambda mat: self.guesses("fences")):
                fore.fence(self, q, self.side_named(q.get("side", "front")))
        fittings.draw(self.look, sides.ORDER, Spots(self), self.low + self.base,
                      [self.storey(main) * k for k in range(self.floors(main))],
                      self.low + main.low, self.usual, detail)  # fmt: skip
        for q in self.look.get("solar", []):
            with self.m.inferred(lambda mat: self.guesses("solar")):
                fittings.solar(self, q)
        with self.m.inferred():
            for x, y, top, *own in self.row.get("chimneys", []):
                self.chimney(x, y, top, self.paint(own[0]) if own else None)
        with self.m.inferred(lambda mat: "gutters" not in self.given or self.guesses("gutters")):
            with self.m.nearby():
                roofparts.gutters(self, RISES, OVER, EDGE)
        for q in self.look.get("skylights", []):
            with self.m.inferred(lambda mat: self.guesses("skylights")):
                roofparts.skylight(self, q)
        for q in self.look.get("lanterns", []):
            with self.m.inferred(lambda mat: self.guesses("lanterns")), self.painted(q):
                roofparts.lantern(self, q, sides.flat_window)
        ridge = max(p.top() for p in self.parts)
        for d in self.row.get("dormers", []) if "dormers" not in self.look else []:
            if d[5] < ridge + PROUD:  # higher than that it is a tree or a steeple
                self.dormer(d)
        for d in self.look.get("dormers", []):
            side = d.get("side", "front")
            with self.painted(d), self.m.inferred(lambda mat, s=side: self.guesses("dormers", s)):
                self.dormer(self.dormer_row(d), d)

    # the sides of the whole house: along each the coordinate `t` runs from left to right, seen
    # from outside; it is x or y, turned round on two of them

    @staticmethod
    def sign(s):
        return 1 if s in "se" else -1

    def line(self, p, s):
        """From where to where a part's wall runs on a side, in t."""
        axis = 0 if s in "sn" else 1
        return sorted(self.sign(s) * e[axis] for e in p.side(s))

    def span(self, s):
        ends = [k for p in self.solids for k in self.line(p, s)]
        return min(ends), max(ends)

    def guesses(self, key, side=None, floor=None):
        """Whether the look calls `key` a guess: all of it, or (`side`) on that side
        ("windows.left") or that floor of it ("windows.front.1", "+" for all over the first).
        Without a side any part of it that is a guess makes it one."""
        if side is None:
            return any(k.split(".")[0] == key for k in self.usual)
        names = {key, f"{key}.{side}"}
        if floor is not None:
            floors = [str(floor)] + ["+"] * (floor != "gable" and floor != "attic" and floor > 1)
            names |= {f"{q}.{f}" for q in (key, f"{key}.{side}") for f in floors}
        return not names.isdisjoint(self.usual)

    def odd_wall(self, side, floor):
        """Whether only this piece of the walls is a guess (looks.guessed knows all of `walls`)."""
        return "walls" not in self.usual and self.guesses("walls", side, floor)

    def face_of(self, p, s):
        """Where the edge of a part's roof lies on a side; for a wall with eaves a little nearer."""
        return {"s": p.y0, "n": p.y1, "w": p.x0, "e": p.x1}[s]

    def wall_line(self, p, s):
        return p.side(s)[0][1 if s in "sn" else 0]

    def owner(self, s, t, floor):
        """The part whose wall one sees at `t` on a floor: the outermost that is so high."""
        way = 1 if s in "ne" else -1
        high = [p for p in self.solids if self.floors(p) >= floor or p is self.main]
        there = [p for p in high if self.line(p, s)[0] - 0.05 <= t <= self.line(p, s)[1] + 0.05]
        return max(there or [self.main], key=lambda p: way * self.face_of(p, s))

    def side_named(self, name):
        k = sides.ORDER.index(name)
        return SIDES[(SIDES.index(self.head) + k) % 4]

    def name_of(self, s):
        return sides.turned(SIDES.index(s) - SIDES.index(self.head))

    def floors(self, p):
        eaves = p.low if p.kind != "flat" else p.low - 0.05
        n = max(1, round((eaves - self.base) / 2.85)) if eaves - self.base > 1.7 else 0
        return self.row.get("storeys", n) if n > 1 else n

    def storey(self, p):
        p = p or self.main
        return (p.low - self.base) / max(1, self.floors(p))

    def paint(self, wall):
        return material(*wall)

    def solid(self, colour, kind):
        return fore.fence_paint(colour, kind)

    def sill_steps(self, groups):
        """A step under each front door without a porch, stoop or deck; none before a garage."""
        lo, hi = self.extent[self.head]
        decks = [(lo + (hi - lo) * q.get("at", 0.5), q.get("wide", 3.5) / 2)
                 for q in self.look.get("decks", [])
                 if q.get("side", "front") == "front"]  # fmt: skip
        for t, half in groups if self.base > 0.3 else []:
            if any(abs(t - c) < wide for c, wide in decks):
                continue
            fore.stoop(self, {"at": (t - lo) / (hi - lo), "deep": 0.9, "wide": 2 * half}, self.head)

    def before(self, p):
        """From where to where a porch stands before the front, in t: between its corner posts."""
        s = self.head
        a, b = (p.x0, p.x1) if s in "sn" else (p.y0, p.y1)
        lo, hi = sorted((self.sign(s) * a, self.sign(s) * b))
        way = 1 if s in "ne" else -1
        front = max(way * self.wall_line(q, s) for q in self.solids)
        out = way * self.face_of(p, s) > front - 0.3 and any(
            q[2] is not p for q in p.next[{"s": "n", "n": "s", "e": "w", "w": "e"}[s]]
        )
        return (lo + 0.25, hi - 0.25) if out else (0.0, -9.0)

    def before_front(self, q):
        """Whether a point of the house's own frame lies before its front wall."""
        s = self.head
        way, axis = 1 if s in "ne" else -1, 1 if s in "sn" else 0
        return way * q[axis] > max(way * self.wall_line(p, s) for p in self.solids)

    def before_a_door(self, q):
        """Whether a post at `q` would stand in the way to a front door."""
        t = self.sign(self.head) * q[0 if self.head in "sn" else 1]
        return self.before_front(q) and any(abs(t - k) < 0.7 for k in self.doors.values())

    def on_a_wall(self, t, half, span):
        """The place nearest to `t` where one wall of the front is wide enough for a door, not the
        joint of two wings; under the porch (`span`) if it can be; None
        where all are too low or too narrow (a shed)."""
        lo, hi = self.extent[self.head]
        tried = sorted((lo + 0.1 * k for k in range(int((hi - lo) * 10) + 1)),
                       key=lambda q: abs(q - t))  # fmt: skip

        def whole(q):
            """Whether one wall shows from a door's one side to the other."""
            there = [self.wall_at(q + d) for d in (-half, 0.0, half)]
            return there[0] is not None and there[0] is there[1] is there[2]

        under = [q for q in tried if span[0] - 0.01 <= q <= span[1] + 0.01]
        return next((q for q in [t, *under, *tried] if whole(q)), None)

    def wall_at(self, t):
        """The part whose ground floor shows at `t` of the front, or None."""
        p = self.owner(self.head, t, 1)
        a, b = self.line(p, self.head)
        sign = self.sign(self.head)
        for q in (q for _, _, q in p.next[self.head] if q in self.solids):
            shared = common(p, q, self.head)
            c, d = sorted(sign * k for k in shared) if shared else (0, 0)
            if c < t < d:  # another wing stands before it
                return None
        return p if a <= t <= b and self.floors(p) else None

    def set_doors(self, porches):
        """Where the front doors are, once for the wall, the posts, the steps and the walk: `doors`
        {place in the look's row: place}, in t, and `groups` [(middle, half)], doors side by side as
        one. A door behind the corner post of a porch moves in between the posts; one that no look
        tells of goes under the porch."""
        row, (lo, hi) = sides.row_of(self.look, "front", 1), self.extent[self.head]
        told = row is not None and "windows" in self.given
        if row is not None:
            at = sorted(lo + (hi - lo) * k for k, kind, _ in row if kind in DOORS)
        else:
            a, b = self.line(self.main, self.head)
            mids, bw = bays_of(b - a, self.row.get("bay", 2.9), 0.4)
            two = len(mids) == 2 and bw > 2.6
            at = [a + (sum(mids) / 2 if two else mids[len(mids) // 2] if mids else (b - a) / 2)]
        self.doors, self.groups, runs = {}, [], []
        for t in at:
            if runs and t - runs[-1][-1] < 2.2:
                runs[-1].append(t)
            else:
                runs.append([t])
        spans = [s for s in map(self.before, porches) if s[1] - s[0] > 1.2]
        for q in self.look.get("porches", []) if not porches else []:
            if q["kind"] == "stoop" and q.get("side", "front") == "front" and "at" in q:
                t = min(max(lo + (hi - lo) * q["at"], lo + 0.95), hi - 0.95)
                spans.append((t - 0.95, t + 0.95))
        for run in runs:
            mid, half = (run[0] + run[-1]) / 2, (run[-1] - run[0]) / 2
            gap = lambda s, mid=mid: max(s[0] - mid, mid - s[1])  # noqa: E731
            span, move = min(spans, key=gap, default=None), 0.0
            if span and (gap(span) < 0.5 or not (told or self.groups)):
                room = min(half + 0.95, (span[1] - span[0]) / 2)
                span = (span[0] + room, span[1] - room)
                move = min(max(mid, span[0]), span[1]) - mid
            else:
                span = (lo, hi)
            place = self.on_a_wall(mid + move, half + 0.6, span)
            if place is None:
                continue
            move = place - mid
            self.doors |= {t: t + move for t in run}
            self.groups.append((mid + move, half + fore.FREE))

    def bay(self, spec):
        """A bay window (porches.py bay_window) on the floors that it says."""
        s = self.side_named(spec.get("side", "front"))
        lo, hi = self.extent[s]
        t, floors = lo + (hi - lo) * spec["at"], spec.get("floors", [1])
        p = self.owner(s, t, max(floors))
        a, b = p.side(s)
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        high = self.storey(p)
        z0, z1 = self.base + high * (min(floors) - 1), self.base + high * max(floors)
        foot = None
        if min(floors) == 1 and not spec.get("hangs"):
            foot = min(self.ground(*self.xy(*e)) for e in (a, b)) - 0.3
        look = spec | ({"paint": self.paint(spec["wall"])} if "wall" in spec else {})
        top = min(z1 - 0.1, p.low - (0.0 if p.kind != "flat" else 0.05))
        if min(floors) == 1:
            c, half = t - self.line(p, s)[0], spec.get("wide", 2.6) / 2
            box = ((c - half, 0), (c + half, 0), (c + half, 1.0), (c - half, 1.0))
            self.fronts.append([w.at(e, 0, out)[:2] for e, out in box])
        fore.bay_window(w, t - self.line(p, s)[0], self.low + z0, self.low + top, look, self.look,
                        self.fine, len(floors), foot)  # fmt: skip

    def chimney(self, x, y, top, mat=None):
        """A chimney stands on the roof. One that the scan finds at the roof's edge stands outside
        the wall, down to the ground; at the front of a house it is a branch or a pole."""
        inside = [p for p in self.solids if p.x0 <= x <= p.x1 and p.y0 <= y <= p.y1]
        if not inside and "chimneys" not in self.look:
            return
        if inside:
            p = max(inside, key=lambda p: p.z(x, y))
        else:  # the part that it stands beside
            p = min(self.solids or [self.main], key=lambda p: math.hypot(
                max(p.x0 - x, 0, x - p.x1), max(p.y0 - y, 0, y - p.y1)))  # fmt: skip
        gap = {"s": y - p.y0, "n": p.y1 - y, "w": x - p.x0, "e": p.x1 - x}
        s = min(gap, key=gap.get)
        top = min(top, max(q.top() for q in self.parts) + 1.7)
        foot = p.z(x, y) - 0.5
        if gap[s] < 0.6 and not p.next[s] and "chimneys" not in self.look:
            if s == self.head:
                return
            away, d = fore.OUT[s], gap[s] - p.over[s] + 0.28
            x, y = x + away[0] * d, y + away[1] * d
            foot = self.ground(*self.xy(x, y)) - self.low - 0.3
        elif not inside:  # a look puts it before the wall
            foot = self.ground(*self.xy(x, y)) - self.low - 0.3
        if top > p.z(x, y) + 0.3:
            half = (0.42, 0.3) if s in "sn" else (0.3, 0.42)
            roofparts.cap(self, x, y, half, foot, top, mat or self.mats["chimney"],
                          self.look.get("pots", 1))  # fmt: skip

    def dormer_row(self, d):
        """What a look says of a dormer as a row of the scan's kind (dormer)."""
        s = self.side_named(d.get("side", "front"))
        lo, hi = self.extent[s]
        t, half = lo + (hi - lo) * d["at"], d.get("wide", 1.8) / 2
        p = max((q for q in self.solids if self.line(q, s)[0] <= t <= self.line(q, s)[1]
                 and s in RISES[q.kind]), key=Part.top, default=self.main)  # fmt: skip
        back, sign = d.get("back", 0.7), self.sign(s)
        a, b = sorted((sign * (t - half), sign * (t + half)))
        back = back + OVER if p.kind == "mansard" else back
        foot = p.low + p.climb(back)
        steep = roofparts.RISE.get(d.get("roof", "gable"), 0.0)
        tall = d.get("high", 1.5) + steep * half
        top = min(foot + tall, p.top() + (0.8 if d.get("roof") == "pointed" else 0.1))
        edge, way = self.face_of(p, s), 1 if s in "sw" else -1
        c, e = sorted((edge + way * back, edge + way * (back + 1.0)))
        return [a, b, c, e, s, top] if s in "sn" else [c, e, a, b, s, top]

    def front(self, p):
        """The side of a part that looks at the street, or the way the look says."""
        if self.look.get("front") is not None:
            x, y = sides.compass(self.look["front"])
            u, v = self.u, self.v
            way = {"e": u, "n": v, "w": (-u[0], -u[1]), "s": (-v[0], -v[1])}
            return max(SIDES, key=lambda s: way[s][0] * x + way[s][1] * y)

        def off(s):
            (ax, ay), (bx, by) = p.side(s)
            return self.street(*self.xy((ax + bx) / 2, (ay + by) / 2))

        return min(SIDES, key=off)

    def bare(self):
        """A building as low as a garage whose look says that it has no porch: the ground is cut
        out under all its parts (build.footprint), so all of them are drawn."""
        told = self.look.get("porches") or [{"kind": "open"}]
        return max(p.low for p in self.parts) < 3.6 and all(q["kind"] == "none" for q in told)

    def is_porch(self, p, main):
        """A low, narrow roof on the street side: a porch, open between its posts."""
        w, h = sorted((p.x1 - p.x0, p.y1 - p.y0))
        mid = lambda q: self.xy((q.x0 + q.x1) / 2, (q.y0 + q.y1) / 2)  # noqa: E731
        return (w < 4.0 and h > 2.0 and 2.4 < p.low < 4.6 and p.top() < main.low + 0.4
                and self.street(*mid(p)) < self.street(*mid(main)) - 1.5)  # fmt: skip

    def roof(self, p):
        planes = p.planes()
        front = None
        if "slope" in self.look and p is self.main:  # the slope to the street in its own colour
            middle = lambda f: self.xy(*(sum(k) / len(f) for k in zip(*f, strict=True)))  # noqa: E731
            front = min(planes, key=lambda f: self.street(*middle(f)))
        for f in planes:
            self.face([(x, y, p.z(x, y)) for x, y in f], "slope" if f is front else "roof")
        for s in SIDES:  # the board at the edge, and the underside to the wall
            if not p.over[s] or (p.next[s] and p.over[s] > OVER):
                continue
            a, b = p.side(s, inset=False)
            c, d = p.side(s)
            if s in "sn":
                c, d = (a[0], c[1]), (b[0], d[1])
            else:
                c, d = (c[0], a[1]), (d[0], b[1])
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            line = [a, mid, b] if p.z(*mid) > max(p.z(*a), p.z(*b)) + 0.05 else [a, b]
            line = sorted([*line, *p.knees(a, b)], key=lambda q, a=a: math.dist(q, a))
            share = [math.dist(q, a) / max(math.dist(a, b), 0.01) for q in line]
            inner = [(c[0] + (d[0] - c[0]) * t, c[1] + (d[1] - c[1]) * t) for t in share]
            self.edge_work(p, s, a, b)
            for (q, r), (g, h) in zip(
                zip(line, line[1:], strict=False), zip(inner, inner[1:], strict=False), strict=True
            ):
                za, zb = p.z(*q), p.z(*r)
                deep = 2.2 * EDGE if len(line) > 2 and self.look.get("bargeboard") else EDGE
                self.face([(*q, za - deep), (*r, zb - deep), (*r, zb), (*q, za)], "trim")
                # over the high wall of a shed roof the underside slopes down with the roof
                zg, zh = min(za, p.z(*g)), min(zb, p.z(*h))
                self.face([(*g, zg - EDGE), (*h, zh - EDGE), (*r, zb - EDGE), (*q, za - EDGE)],
                          "trim")  # fmt: skip

    def edge_work(self, p, s, a, b):
        """What hangs under the eaves: `eaves` 'brackets', 'rafters' or 'dentils' along the level
        ones; `returns` at the feet of a gable; the finial of a `bargeboard`."""
        kind, away = self.look.get("eaves"), fore.OUT[s]
        along, length = (self.u if s in "sn" else self.v), math.dist(a, b)
        hidden = p not in self.solids or any(q in self.solids for _, _, q in p.next[s])
        if not self.fine or length < 1.5 or hidden:
            return
        spot = lambda t, d: self.xy(a[0] + (b[0] - a[0]) * t - away[0] * d,  # noqa: E731
                                    a[1] + (b[1] - a[1]) * t - away[1] * d)  # fmt: skip
        z, trim = self.low + p.low - EDGE, self.mats["trim"]
        if s in GABLED.get(p.kind, ""):
            for t in (0.4 / length, 1 - 0.4 / length) if self.look.get("returns") else ():
                self.m.box(spot(t, 0.17), along, (0.4, 0.17), z, z + EDGE, trim, bottom=True)
            if self.look.get("rake"):
                roofparts.rake(self, p, s, OVER, EDGE)
            if self.look.get("bargeboard"):
                top = self.low + p.top()
                self.m.box(spot(0.5, 0.05), along, (0.05, 0.05), top - 0.9, top + 0.5, trim)
        elif kind and p.kind != "flat":
            step, half, high, deep = {"brackets": (0.95, 0.07, 0.38, 0.15),
                                      "rafters": (0.6, 0.04, 0.12, 0.16),
                                      "dentils": (0.32, 0.07, 0.12, 0.05)}[kind]  # fmt: skip
            step = step if self.fine > 1 else max(step, 0.95)
            n = max(2, round((length - 0.7) / step))
            for k in range(n + 1):
                t = (0.4 + (length - 0.8) * k / n) / length
                self.m.box(spot(t, OVER - deep), along, (half, deep), z - high, z, trim,
                           bottom=True)  # fmt: skip

    def tower(self, q):
        """A tower at a corner or in a side: `at`, `out` (its middle before the wall), `wide`,
        `shape` round, octagon, square or rounded (square with round corners), `high` (its
        eaves), `peak` (its roof), `roof` cone, dome or flat, `windows`, `every` (a window
        in each face that is free), `wall`."""
        s = self.side_named(q.get("side", "front"))
        (lo, hi), way, sign = self.extent[s], fore.OUT[s], self.sign(s)
        t, wide = lo + (hi - lo) * q["at"], q.get("wide", 3.0)
        d = self.wall_line(self.owner(s, min(max(t, lo), hi), 1), s) + sum(way) * q.get("out", 0.0)
        x, y = (sign * t, d) if s in "sn" else (d, sign * t)
        pts = [(x + a, y + b) for a, b in fore.plan_of(q.get("shape", "round"), wide)]
        n = len(pts)
        high = q.get("high") or self.main.low + 1.0
        floors = max(1, round((high - self.base) / 2.9))
        mats = self.mats | ({"wall": self.paint(q["wall"])} if "wall" in q else {})
        kind, foot = q.get("windows", self.look.get("window", "sash")), self.ground(*self.xy(x, y))
        # a window in every second face of a round one, unless `every` face has one
        each = 2 if n in (8, 12) and not q.get("every") else 1
        for k, (a, b) in enumerate(zip(pts, [*pts[1:], pts[0]], strict=True)):
            w = Wall(self.m, self.xy(*a), self.xy(*b), mats)
            w.flat(0, w.len, foot - 0.4, self.low + self.base, "base")
            for f in range(floors):
                z0 = self.low + self.base + (high - self.base) * f / floors
                z1 = self.low + self.base + (high - self.base) * (f + 1) / floors
                wide_ = min(sides.KINDS[kind][0], w.len - 0.3)
                row = [(w.len / 2, kind, {"w": wide_})] if k % each == 0 and wide_ > 0.4 else []
                half = (wide_ / 2 + 0.11) / w.len
                ends = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
                        for t in (0.5 - half, 0.5 + half)]  # fmt: skip
                if any(self.within(e, (z0 + z1) / 2 - self.low) for e in ends):
                    row = []  # it would look into the house
                sides.strip(w, z0, z1, row, self.look | {"heads": "none"}, self.fine)
        z, peak = self.low + high, q.get("peak", wide * 0.9)
        out = [self.xy(x + (a - x) * 1.14, y + (b - y) * 1.14) for a, b in pts]
        self.m.prism(out, z - 0.18, z + 0.02, mats["trim"], bottom=True)
        shape, c = q.get("roof", "cone"), self.xy(x, y)
        rows = {"cone": [(1.0, 0.0)], "flat": [],
                "dome": [(math.cos(h), math.sin(h)) for h in (0.0, 0.5, 0.95, 1.3)]}  # fmt: skip
        rings = [[(c[0] + (a - c[0]) * k, c[1] + (b - c[1]) * k, z + peak * h) for a, b in out]
                 for k, h in rows[shape]]  # fmt: skip
        for i in range(n):
            j = (i + 1) % n
            for e, f in zip(rings, rings[1:], strict=False):
                self.m.poly([e[i], e[j], f[j], f[i]], mats["roof"])
            if rings:
                self.m.poly([rings[-1][i], rings[-1][j], (*c, z + peak)], mats["roof"])

    def within(self, e, z):
        """Whether a point lies behind the walls of the house or of a closed porch."""
        for p in [*self.solids, *self.closed]:
            i = p.over if p in self.solids else dict.fromkeys(SIDES, 0.25)
            if (p.x0 + i["w"] < e[0] < p.x1 - i["e"] and p.y0 + i["s"] < e[1] < p.y1 - i["n"]
                    and z < p.z(*e)):  # fmt: skip
                return True
        return False

    def timbers(self, w, z0, z1, row):
        """The dark boards of a half-timbered floor, laid on its wall between the windows."""
        w.mats = w.mats | {"beam": paint(self.look["timbers"].get("color", "#4a372b"), "wood")}
        for z in (z0, z1 - 0.18):
            w.flat(0, w.len, z, z + 0.18, "beam", 0.025)
        n = max(1, round(w.len / 1.0))
        for k in range(n + 1):
            s = min(max(w.len * k / n, 0.08), w.len - 0.08)
            if all(abs(s - q[0]) > sides.size(*q[1:])[0] / 2 + 0.2 for q in row):
                w.flat(s - 0.08, s + 0.08, z0 + 0.18, z1 - 0.18, "beam", 0.025)

    def walls(self, p, rest, detail, porches):
        for s in SIDES:
            a, b = p.side(s)
            length = math.dist(a, b)
            if length < 0.3:
                continue
            u = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            axis = 0 if s in "sn" else 1
            spans = []
            for _, _, q in p.next[s]:
                shared = common(p, q, s)
                if q in porches or not shared:
                    continue
                e = sorted((k - a[axis]) * u[axis] for k in shared)
                spans.append((max(0.0, e[0]), min(length, e[1]), q))
            for q, shared in self.hiding(p, s):
                e = sorted((k - a[axis]) * u[axis] for k in shared)
                spans.append((max(0.0, e[0]), min(length, e[1]), q))
            cuts = sorted({0.0, length, *(k for x in spans for k in x[:2])})
            for c, d in zip(cuts, cuts[1:], strict=False):
                if d - c < 0.05:
                    continue
                q = next((q for e, f, q in spans if e - 0.01 <= (c + d) / 2 <= f + 0.01), None)
                ends = [(a[0] + u[0] * k, a[1] + u[1] * k) for k in (c, d)]
                self.wall(p, s, ends, q, detail)

    def hiding(self, p, s):
        """The rooms that the wall of `p` on the side `s` lies inside of, or in one plane with, and
        from where to where: a second wall there would hide the windows of the first."""
        axis, way = 0 if s in "sn" else 1, 1 if s in "ne" else -1
        back = {"s": "n", "n": "s", "e": "w", "w": "e"}[s]
        mine = p.side(s)[0][1 - axis] * way
        for k, q in enumerate(self.solids):
            if q is p or p not in self.solids:
                continue
            out = q.side(s)[0][1 - axis] * way - mine
            if out < -0.05 or mine < q.side(back)[0][1 - axis] * way + 0.05:
                continue
            if out < 0.05 and k > self.solids.index(p):  # one plane: the first has the windows
                continue
            a, b = (sorted(e[axis] for e in part.side(s)) for part in (p, q))
            low, high = max(a[0], b[0]), min(a[1], b[1])
            if high - low > 0.05:
                yield q, (low, high)

    def joints(self, p, porches):
        """The walls stand in from the eaves: what closes the strip between a part and the next one
        in the east and north."""
        for s, back in (("e", "w"), ("n", "s")):
            axis = 1 if s == "e" else 0
            for q in {id(n[2]): n[2] for n in p.next[s]}.values():
                shared = common(p, q, s)
                near, far = p.side(s)[0][1 - axis], q.side(back)[0][1 - axis]
                if q in porches or not shared or far - near < 0.02:
                    continue
                for k, first in zip(shared, (near, far) if s == "e" else (far, near), strict=True):
                    line = (first, near + far - first)
                    a, b = ((t, k) if axis else (k, t) for t in line)
                    top = [min(p.z(*e), q.z(*e)) for e in (a, b)]
                    foot = min(self.ground(*self.xy(*e)) for e in (a, b)) - self.low - 0.3
                    self.face([(*a, foot), (*b, foot), (*b, self.base), (*a, self.base)], "base")
                    self.face(
                        [(*a, self.base), (*b, self.base), (*b, top[1]), (*a, top[0])], "wall"
                    )

    def wall(self, p, s, ends, against, detail):
        """A piece of wall up to the roof over it; over a lower neighbour only what shows."""
        if s == self.head:  # what a walker stands before is drawn whole in every street
            detail = 2
        (a, b), tops = ends, [p.z(*e) for e in ends]
        ridge = p.ridge(a, b)
        peak = p.z(*ridge) if ridge else max(tops)
        eaves = min(tops) if p.kind != "flat" else p.low - 0.05
        if against:
            foot = min(against.z(*a), against.z(*b)) - 0.3
            if foot > max(peak, *tops) - 0.2:
                return
        else:
            foot = min(self.ground(*self.xy(*a)), self.ground(*self.xy(*b))) - self.low - 0.3
        name = self.name_of(s)
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        line = [(*b, tops[1]), (*a, tops[0])]  # the wall's top follows the roof, over a ridge too
        if ridge and p.z(*ridge) > max(tops) + 0.02:
            line.insert(1, (*ridge, p.z(*ridge)))
        for q in p.knees(a, b):
            line.append((*q, p.z(*q)))
        line.sort(key=lambda q: -math.dist(q[:2], a))
        # up to the underside of the eaves: nearer to the slope, the wall shows through it in dots
        drop = EDGE - 0.03 if p.over[s] > EDGE else 0.0
        gable = [(*a, eaves), (*b, eaves)]
        gable += [(x, y, h - drop) for x, y, h in line if h > eaves + 0.02 + drop]
        if len(gable) > 2:
            own = sides.wall_of(self.look, name, "gable") or sides.wall_of(
                self.look, name, max(1, self.floors(p)))  # fmt: skip
            with self.m.inferred(lambda mat: self.odd_wall(name, "gable")):
                self.m.poly([self.pt(*q) for q in gable],
                            self.paint(own) if own else self.mats["wall"])  # fmt: skip
        z = self.low
        if not against:
            w.flat(0, w.len, z + foot, z + self.base, "base")
            self.cellar(w, p, s, name, self.line(p, s)[0] + math.dist(p.side(s)[0], a))
            foot = self.base
        if eaves - foot < 0.2:
            return
        n = self.floors(p) if eaves - self.base > 1.7 else 0
        t0 = self.line(p, s)[0] + math.dist(p.side(s)[0], a)
        said = name in (self.look.get("windows") or {})
        openings = ("trim", "window", "door", "garage")
        floor = 1

        def guess(mat):
            if mat == w.mats["wall"]:
                return self.odd_wall(name, floor)
            unsure = not said or self.guesses("windows", name, floor)
            return unsure and mat[1].startswith(openings)

        with self.m.inferred(guess):
            for k in range(n):
                floor = k + 1
                z0, z1 = (
                    max(foot, self.base + (eaves - self.base) / n * k),
                    self.base + (eaves - self.base) / n * (k + 1),
                )
                if z1 <= foot + 0.05:
                    continue
                own = sides.wall_of(self.look, name, k + 1)
                w.mats = self.mats | ({"wall": self.paint(own)} if own else {})
                row = self.row_on(p, s, name, k + 1, t0, w.len)
                leaves = [t for t, kind, _ in row if kind in DOORS]
                if leaves and k == 0 and name == "front":
                    self.doorway = [w.at(t, 0)[:2] for t in (0, w.len, *leaves)]
                if (
                    not k
                    and not against
                    and fronts.shops(
                        w, self.look, name, self.extent[s], t0, z + z0, z + z1, detail, row
                    )
                ):
                    continue
                sides.strip(w, z + z0, z + z1, row, self.look, detail,
                            self.base + (eaves - self.base) / n * k - z0)  # fmt: skip
                beams = self.look.get("timbers", {})
                if k + 1 >= beams.get("from", 99) and name in beams.get("sides", [name]) and detail:
                    self.timbers(w, z + z0, z + z1, row)
            w.mats, floor = self.mats, "attic"
            self.over = lambda t: p.z(*(a[i] + (b[i] - a[i]) * t / w.len for i in (0, 1)))
            self.attic(w, name, t0, z, eaves, peak, s)
            self.over = None
        if not n:
            w.flat(0, w.len, z + foot, z + eaves, "wall")

    def cellar(self, w, p, s, name, t0):
        """The low windows in the foundation: the look's row "0" of the side; else two under the
        windows of a high one at the left and at the right (UNVERIFIED)."""
        rows = (self.look.get("windows") or {}).get(name)
        told = isinstance(rows, dict) and "0" in rows
        row = sides.items(rows["0"]) if told else []
        lo, hi = self.extent[s]
        if not told and (rows == [] or self.base < 0.5 or name in ("front", "back") or w.len < 6):
            return
        put = [(lo + (hi - lo) * at - t0, kind, more) for at, kind, more in row] if told else [
            (w.len * at, "cellar", {}) for at in (0.25, 0.75)]  # fmt: skip
        hid = [sorted(self.sign(s) * k - t0 for k in common(p, q, s) or (0, 0))
               for _, _, q in p.next[s] if q not in self.solids]  # fmt: skip
        doors = [r[0] for r in self.row_on(p, s, name, 1, t0, w.len) if r[1] in DOORS]
        put = [q for q in put if not any(a - 0.4 < q[0] < b + 0.4 for a, b in hid)
               and all(abs(q[0] - k) > 1.4 for k in doors)
               and self.ground(*w.at(q[0], 0)[:2]) < self.low + self.base - 0.5]  # fmt: skip
        with self.m.inferred(lambda mat: not told or self.guesses("windows", name, 0)):
            sides.cellar_row(w, self.low + self.base, put)

    def row_on(self, p, s, name, floor, t0, length):
        """The openings of one piece of wall [(metres from its left end, kind, more)]."""
        lo, hi = self.extent[s]
        row = sides.row_of(self.look, name, floor)
        if row is None:
            tall = max(1.0, self.storey(p) / 2.85) if "storeys" in self.row else 1.0
            kind = self.look.get("window", "sash")
            mids, bw = bays_of(length, self.row.get("bay", 2.9), 0.4)
            more = {"w": min(sides.KINDS[kind][0], bw - 0.5), "h": sides.KINDS[kind][1] * tall}
            row = [(m, kind, more) for m in mids]
            here = [t - t0 for t in self.doors.values() if floor == 1 and s == self.head
                    and t0 + 0.5 < t < t0 + length - 0.5 and self.owner(s, t, 1) is p]  # fmt: skip
            row = [r for r in row if all(abs(r[0] - m) > 0.65 + r[2]["w"] / 2 for m in here)]
            row += [(m, "door", {}) for m in here]
        else:
            put = [(lo + (hi - lo) * at, kind, more) for at, kind, more in row]
            if floor == 1 and s == self.head:
                put = [(self.doors.get(t, t) if q in DOORS else t, q, more) for t, q, more in put]
                put = [(t, q, more) for t, q, more in put if q in DOORS or all(
                    abs(t - k) > 0.55 + sides.size(q, more)[0] / 2
                    for d, k in self.doors.items() if abs(d - k) > 0.01)]  # fmt: skip
            row = [(t - t0, kind, more) for t, kind, more in put
                   if t0 <= t <= t0 + length and self.owner(s, t, floor) is p]  # fmt: skip
        for q in self.look.get("bays", []):  # no window behind a bay
            if q.get("side", "front") == name and floor in q.get("floors", [1]):
                m, half = lo + (hi - lo) * q["at"] - t0, q.get("wide", 2.6) / 2
                row = [r for r in row if abs(r[0] - m) > half + sides.size(*r[1:])[0] / 2]
        return row

    def attic(self, w, name, t0, z, eaves, peak, s):
        """The windows in a gable: the look's row 'attic' of the side, else one in its middle. The
        row is for all gables of the side: each has those that fit under its own roof (`over`), up
        to a hand lower than the row says."""
        top = self.over or (lambda t: math.inf)
        rows = (self.look.get("windows") or {}).get(name)
        row = rows.get("attic") if isinstance(rows, dict) else None
        if peak - eaves < 1.3 or w.len < 2.5:
            return
        lo, hi = self.extent[s]
        if row is None:
            if peak - eaves > 2.6 and w.len > 5 and top(w.len / 2) > eaves + 1.7:
                sides.flat_window(w, w.len / 2, z + eaves + 0.45, 0.8, 1.1, self.look)
            return
        for at, kind, more in sides.items(row):
            wide, tall = more.get("w"), min(more.get("h", 1.15), peak - eaves - 0.5)
            own = sides.KINDS[kind] if kind in sides.SHAPES else (0.75, 1.15)
            wide = wide or {"pair": 1.5, "triple": 2.2}.get(kind, own[0])
            tall = min(more.get("h", own[1]), peak - eaves - 0.5)
            m = lo + (hi - lo) * at - t0
            sill, roof = more.get("sill", 0.4), min(top(m - wide / 2), top(m + wide / 2)) - eaves
            low = min(sill, roof + 0.1 - tall)
            # a sill that a look puts under the eaves stays there
            least = max(0.0, sill - 0.3) if sill > 0 else sill - 0.3
            if wide / 2 < m < w.len - wide / 2 and tall > 0.4 and low > least:
                sides.flat_window(w, m, z + eaves + low, wide, tall, self.look, kind, more=more)

    def dormer_windows(self, w, row, foot, head):
        """The windows of a dormer that its look places: shares of its own wall, their heads in one
        line under its eave."""
        for at, kind, more in sides.items(row):
            wide = more.get("w") or {"pair": 1.5, "triple": 2.2}.get(kind, 0.8)
            tall, mid = min(more.get("h", 1.2), head - foot), w.len * at
            if wide / 2 < mid < w.len - wide / 2 and tall > 0.4:
                sides.flat_window(w, mid, head - tall, wide, tall, self.look, kind, more=more)

    def eyebrow(self, p, d):
        """A low window under a wave of the roof, with no walls beside it."""
        x0, x1, y0, y1, s, top = d
        axis, sign = (0 if s in "sn" else 1), self.sign(s)
        a, b = sorted(sign * k for k in ((x0, x1) if s in "sn" else (y0, y1)))
        front = {"s": y0, "n": y1, "w": x0, "e": x1}[s]
        edge, way = self.face_of(p, s), 1 if s in "sw" else -1
        foot = p.low + p.climb(abs(front - edge))
        spot = lambda t, q: (sign * t, q) if axis == 0 else (q, sign * t)  # noqa: E731
        n, high = 12, top - foot
        wave = [(a + (b - a) * k / n, high * (1 - math.cos(math.tau * k / n)) / 2)
                for k in range(n + 1)]  # fmt: skip
        back = [edge + way * max(p.run_to(foot + h - p.low), abs(front - edge)) for _, h in wave]
        for (t, h), (u, k), q, r in zip(wave, wave[1:], back, back[1:], strict=False):
            self.face([(*spot(t, front), foot + h), (*spot(u, front), foot + k),
                       (*spot(u, r), foot + k), (*spot(t, q), foot + h)], "roof")  # fmt: skip
        mid = (a + b) / 2
        for size, out, mat in ((1.0, 0.0, "trim"), (0.72, 0.03, "glass")):
            line = [(mid + (t - mid) * size, foot + (0.06 if size < 1 else 0) + h * size)
                    for t, h in wave]  # fmt: skip
            for (t, h), (u, k) in zip(line, line[1:], strict=False):
                q = front - way * out
                self.face([(*spot(t, q), foot), (*spot(u, q), foot), (*spot(u, q), k),
                           (*spot(t, q), h)], mat)  # fmt: skip

    def small_hip(self, d, eaves, far):
        """The roof of a hipped dormer: a slope to the front and two to its sides, with eaves."""
        x0, x1, y0, y1, s, top = d
        axis, sign, way = (0 if s in "sn" else 1), self.sign(s), 1 if s in "sw" else -1
        a, b = sorted(sign * k for k in ((x0, x1) if axis == 0 else (y0, y1)))
        front, out = {"s": y0, "n": y1, "w": x0, "e": x1}[s], 0.14
        half, mid = (b - a) / 2 + out, (a + b) / 2
        foot = top - (top - eaves) * half / (half - out)
        spot = lambda t, q, z: (*((sign * t, q) if axis == 0 else (q, sign * t)), z)  # noqa: E731
        near = front - way * out
        peak = spot(mid, near + way * min(half, abs(far - near)), top)
        ridge = spot(mid, far, top)
        c, e = spot(mid - half, near, foot), spot(mid + half, near, foot)
        g, h = spot(mid - half, far, foot), spot(mid + half, far, foot)
        for f in ([c, e, peak], [e, h, ridge, peak], [g, c, peak, ridge]):
            self.face(f, "roof")
        for f in ([c, e], [e, h], [g, c]):  # the board at its edge
            low = [(x, y, z - 0.1) for x, y, z in f]
            self.face([*low, *f[::-1]], "trim")
        self.face([(x, y, z - 0.1) for x, y, z in (c, g, h, e)], "trim")

    def carried(self, p, plan, s):
        """A dormer's plan without what would hang in the air: at each end it stops at the roof `p`
        it stands on, unless another roof as high goes on there."""
        k, out = 2 if s in "ew" else 0, list(plan)
        bounds = (p.y0, p.y1) if s in "ew" else (p.x0, p.x1)
        for i, end, way in ((k, bounds[0], -1), (k + 1, bounds[1], 1)):
            if (out[i] - end) * way < 0.15:
                continue
            at = [(plan[0] + plan[1]) / 2, (plan[2] + plan[3]) / 2]
            at[k // 2] = out[i] - 0.05 * way
            under = [q.z(*at) for q in self.parts
                     if q.x0 <= at[0] <= q.x1 and q.y0 <= at[1] <= q.y1]  # fmt: skip
            at[k // 2] = end
            if max(under, default=-9) < p.z(*at) - 0.5:
                out[i] = end - 0.1 * way
        return out

    def dormer(self, d, spec=None):
        """A dormer: [x0, x1, y0, y1, the side it looks to, its top]; `spec`: what a look says of
        its roof ('gable', 'pointed', 'round', 'hip', 'shed', 'eyebrow'), its windows (how many)
        and their `kind`."""
        x0, x1, y0, y1, s, top = d
        spec = spec or {}
        roof = spec.get("roof", self.look.get("dormer", "gable"))
        p = next((q for q in self.parts if q.x0 <= (x0 + x1) / 2 <= q.x1
                  and q.y0 <= (y0 + y1) / 2 <= q.y1), None)  # fmt: skip
        if not p:
            return
        along = s in "ew"  # its own ridge runs along x
        x0, x1, y0, y1 = self.carried(p, (x0, x1, y0, y1), s)
        d = [x0, x1, y0, y1, s, top]
        wide = (y1 - y0) if along else (x1 - x0)
        if roof == "eyebrow":
            self.eyebrow(p, d)
            return
        rise = roofparts.RISE.get("gable" if roof == "hip" else roof, 0.12)
        eaves = top - {"shed": 0.35, "round": 0.36 * wide}.get(roof, rise * wide / 2)
        run = min(p.run_to(top - p.low), 5.0)
        edge = {"s": p.y0, "n": p.y1, "w": p.x0, "e": p.x1}[s]
        way = 1 if s in "sw" else -1
        far = edge + way * run  # where its ridge meets the roof
        box = {"s": (x0, x1, y0, far), "n": (x0, x1, far, y1), "w": (x0, far, y0, y1),
               "e": (far, x1, y0, y1)}[s]  # fmt: skip
        q = Part([*box, "ridge_x" if along else "ridge_y", eaves, rise])
        if roof == "shed":
            q = Part([*box, fore.LEAN[s], eaves, 0.35 / max(run, 0.5)])
        q.over = dict.fromkeys(SIDES, 0.0)
        low, high = sorted(self.sign(s) * k for k in ((y0, y1) if along else (x0, x1)))
        front, out = {"s": y0, "n": y1, "w": x0, "e": x1}[s], 0.12
        line = roofparts.arched(low, high, eaves, top - eaves)
        if roof == "hip":
            self.small_hip(d, eaves, far)
        elif roof == "round":
            over = roofparts.arched(low - 0.08, high + 0.08, eaves, top - eaves + 0.08)
            roofparts.over_dormer(self, s, over, front - way * out, far)
        elif roof != "shed":
            foot = eaves - out * rise
            line = [(low, eaves), ((low + high) / 2, top), (high, eaves)]
            over = [(low - out, foot), ((low + high) / 2, top), (high + out, foot)]
            over = [(t, z + 0.03) for t, z in over]
            roofparts.over_dormer(self, s, over, front - way * out, far)
        else:
            for f in q.planes():
                self.face([(x, y, q.z(x, y)) for x, y in f], "roof")
        for side in SIDES:
            a, b = q.side(side)
            if side == {"s": "n", "n": "s", "e": "w", "w": "e"}[s]:
                continue
            if side != s:
                low = [min(p.z(*e) - 0.05, eaves) for e in (a, b)]
                self.face([(*a, low[0]), (*b, low[1]), (*b, eaves), (*a, eaves)], "wall")
                continue
            foot = min(p.z(*a), p.z(*b)) - 0.1
            put = lambda t, z: (*((self.sign(s) * t, front) if s in "sn"  # noqa: E731
                                  else (front, self.sign(s) * t)), z)  # fmt: skip
            peak = [put(*k) for k in line[-2:0:-1]] if roof not in ("shed", "hip") else []
            self.face([(*a, foot), (*b, foot), (*b, eaves), *peak, (*a, eaves)], "wall")
            w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
            told = spec.get("windows")
            if isinstance(told, list):
                self.dormer_windows(w, told, self.low + foot + 0.2, self.low + eaves - 0.12)
                continue
            n = told or max(1, round(w.len / 1.9))
            each = min(0.9, (w.len - 0.4) / n - 0.2)
            if each > 0.35 and eaves - foot > 0.9:
                with self.m.inferred(lambda mat: "windows" not in spec):
                    head = self.low + eaves - (0.12 if roof != "round" else -0.2 * wide)
                    kind = spec.get("kind", "arch" if roof == "round" else "sash")
                    for k in range(n):
                        at = (
                            w.len * (k + 0.5) / n
                            if n == 1
                            else w.len / 2 + (k - (n - 1) / 2) * (each + 0.25)
                        )
                        foot_ = max(self.low + foot + 0.3, head - 1.3)
                        sides.flat_window(w, at, foot_, each, head - foot_, self.look, kind)
