"""Houses with pitched roofs, from the parts that roofs.py finds in the scan. Pure: no numpy, no
shapely (tests/py/test_town_houses.py).

A house has a frame of its own: `at` (a corner) and `turn` (the direction of its x). A part is
[x0, x1, y0, y1, kind, eaves, rise], in metres of that frame, the eaves over the ground at `low`.
The outline and the slope of each roof are measured. UNVERIFIED: windows, doors, casings, posts and
rails of porches, how far the eaves stand out, the height of the foundation.
"""

import math

from facade import Wall, bays_of

OVER = 0.35  # how far the eaves stand out from the wall
EDGE = 0.2  # the depth of the eaves' board
PROUD = (
    1.2  # how far a dormer may stand over the ridge (a cupola); what is higher is something else
)
BASE = 0.55  # the foundation over the ground
SIDES = ("s", "e", "n", "w")
RISES = {"ridge_x": "sn", "ridge_y": "ew", "hip": "senw", "shed_n": "s", "shed_s": "n",
         "shed_e": "w", "shed_w": "e", "flat": ""}  # fmt: skip


class Part:
    """One roof with the walls under it."""

    def __init__(self, row):
        self.x0, self.x1, self.y0, self.y1, self.kind, self.low, self.rise = row
        self.over = dict.fromkeys(SIDES, OVER if self.kind != "flat" else 0.12)
        self.next = {s: [] for s in SIDES}  # what stands against each side: (from, to, part)

    def z(self, x, y):
        """The roof's height over the ground, inside the part or a little outside."""
        d = {"s": y - self.y0, "n": self.y1 - y, "w": x - self.x0, "e": self.x1 - x}
        run = [d[s] for s in RISES[self.kind]]
        return self.low + self.rise * min(run) if run else self.low

    def top(self):
        w, h = self.x1 - self.x0, self.y1 - self.y0
        run = {"flat": 0, "ridge_x": h / 2, "ridge_y": w / 2, "hip": min(w, h) / 2,
               "shed_n": h, "shed_s": h, "shed_e": w, "shed_w": w}[self.kind]  # fmt: skip
        return self.low + self.rise * run

    def ridge(self, a, b):
        """Where the wall from `a` to `b` passes under the ridge, or None."""
        axis = {"ridge_y": 0, "ridge_x": 1}.get(self.kind)
        if axis is None or abs(b[axis] - a[axis]) < 0.05:
            return None
        middle = (self.x0 + self.x1, self.y0 + self.y1)[axis] / 2
        t = (middle - a[axis]) / (b[axis] - a[axis])
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) if 0 < t < 1 else None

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
        if self.kind == "hip":
            if abs(w - h) < 0.3:
                return [[a, b, (mx, my)], [b, c, (mx, my)], [c, d, (mx, my)], [d, a, (mx, my)]]
            if w > h:
                e, f = (self.x0 + h / 2, my), (self.x1 - h / 2, my)
                return [[a, b, f, e], [b, c, f], [c, d, e, f], [d, a, e]]
            e, f = (mx, self.y0 + w / 2), (mx, self.y1 - w / 2)
            return [[a, b, e], [b, c, f, e], [c, d, f], [d, a, e, f]]
        return [[a, b, c, d]]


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
    for p in parts:
        ends = {"ridge_x": "we", "ridge_y": "sn"}.get(p.kind, "")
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


class House:
    def __init__(self, m, row, mats, ground, street=None):
        self.m, self.mats, self.low = m, mats, row["low"]
        self.at, self.u = row["at"], row["turn"]
        self.v = (-self.u[1], self.u[0])
        self.ground = ground
        self.parts = [Part(r) for r in row["parts"]]
        self.street = street or (lambda x, y: 0.0)  # metres from a point to the street
        self.row = row

    def xy(self, x, y):
        a, u, v = self.at, self.u, self.v
        return (a[0] + u[0] * x + v[0] * y, a[1] + u[1] * x + v[1] * y)

    def pt(self, x, y, z):
        return (*self.xy(x, y), self.low + z)

    def face(self, pts, mat):
        self.m.poly([self.pt(*q) for q in pts], self.mats[mat])

    def build(self, detail=2):
        parts = self.parts
        main = max(parts, key=lambda p: (p.x1 - p.x0) * (p.y1 - p.y0) * p.top())
        porches = [p for p in parts if p is not main and self.is_porch(p, main)]
        rest = [p for p in parts if p not in porches]
        meet(parts)
        front = self.front(main)
        for p in parts:
            self.roof(p)
            if p in porches:
                with self.m.inferred():
                    self.porch(p, main)
            else:
                self.walls(p, rest, detail, front if p is main else None, porches)
                self.joints(p, porches)
        with self.m.inferred():
            for x, y, top in self.row.get("chimneys", []):
                self.m.box(self.xy(x, y), self.u, (0.42, 0.3), self.low + 2, self.low + top,
                           self.mats["chimney"])  # fmt: skip
        ridge = max(p.top() for p in self.parts)
        for d in self.row.get("dormers", []):
            if d[5] < ridge + PROUD:  # higher than that it is a tree or a steeple
                self.dormer(d)

    def front(self, p):
        """The side of a part that looks at the street."""

        def off(s):
            (ax, ay), (bx, by) = p.side(s)
            return self.street(*self.xy((ax + bx) / 2, (ay + by) / 2))

        return min(SIDES, key=off)

    def is_porch(self, p, main):
        """A low, narrow roof on the street side: a porch, open between its posts."""
        w, h = sorted((p.x1 - p.x0, p.y1 - p.y0))
        mid = lambda q: self.xy((q.x0 + q.x1) / 2, (q.y0 + q.y1) / 2)  # noqa: E731
        return (w < 4.0 and h > 2.0 and 2.4 < p.low < 4.6 and p.top() < main.low + 0.4
                and self.street(*mid(p)) < self.street(*mid(main)) - 1.5)  # fmt: skip

    def roof(self, p):
        for f in p.planes():
            self.face([(x, y, p.z(x, y)) for x, y in f], "roof")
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
            inner = [c, ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2), d] if len(line) == 3 else [c, d]
            for (q, r), (g, h) in zip(
                zip(line, line[1:], strict=False), zip(inner, inner[1:], strict=False), strict=True
            ):
                za, zb = p.z(*q), p.z(*r)
                self.face([(*q, za - EDGE), (*r, zb - EDGE), (*r, zb), (*q, za)], "trim")
                self.face([(*g, za - EDGE), (*h, zb - EDGE), (*r, zb - EDGE), (*q, za - EDGE)],
                          "trim")  # fmt: skip

    def walls(self, p, rest, detail, front, porches):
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
            cuts = sorted({0.0, length, *(k for x in spans for k in x[:2])})
            for c, d in zip(cuts, cuts[1:], strict=False):
                if d - c < 0.05:
                    continue
                q = next((q for e, f, q in spans if e - 0.01 <= (c + d) / 2 <= f + 0.01), None)
                ends = [(a[0] + u[0] * k, a[1] + u[1] * k) for k in (c, d)]
                self.wall(p, ends, q, detail, front == s)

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
                    self.face([(*a, foot), (*b, foot), (*b, BASE), (*a, BASE)], "base")
                    self.face([(*a, BASE), (*b, BASE), (*b, top[1]), (*a, top[0])], "wall")

    def wall(self, p, ends, against, detail, door):
        """A piece of wall up to the roof over it; over a lower neighbour only what shows."""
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
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        line = [(*b, tops[1]), (*a, tops[0])]  # the wall's top follows the roof, over a ridge too
        if ridge and p.z(*ridge) > max(tops) + 0.02:
            line.insert(1, (*ridge, p.z(*ridge)))
        gable = [(*a, eaves), (*b, eaves), *(q for q in line if q[2] > eaves + 0.02)]
        if len(gable) > 2:
            self.face(gable, "wall")
        z = self.low
        if not against:
            w.flat(0, w.len, z + foot, z + BASE, "base")
            foot = BASE
        if eaves - foot < 0.2:
            return
        n = max(1, round((eaves - BASE) / 2.85)) if eaves - BASE > 2.0 else 0
        if n > 1:
            n = self.row.get("storeys", n)
        with self.m.inferred(lambda mat: mat[1].startswith(("trim", "window", "door"))):
            self.windows(w, z, foot, eaves, n, detail, door, bool(against))
            if peak - eaves > 2.6 and w.len > 5:  # the window of the attic
                self.window(w, w.len / 2 - 0.4, w.len / 2 + 0.4, z + eaves + 0.45,
                            z + eaves + 1.55, 0)  # fmt: skip

    def windows(self, w, z, foot, eaves, n, detail, door, blind):
        if not n:
            w.flat(0, w.len, z + foot, z + eaves, "wall")
            return
        mids, bw = bays_of(w.len, self.row.get("bay", 2.9), 0.4)
        storey = (eaves - BASE) / n
        tall = 1.45 * (max(1.0, storey / 2.85) if "storeys" in self.row else 1.0)
        for k in range(n):
            z0, z1 = max(foot, BASE + storey * k), BASE + storey * (k + 1)
            if z1 <= foot + 0.05:
                continue
            h0, h1 = BASE + storey * k + 0.8, min(BASE + storey * k + 0.8 + tall, z1 - 0.3)
            wide = min(0.95, bw - 0.5)
            leaf = None
            if door and k == 0 and mids:
                leaf = mids[len(mids) // 2] if len(mids) % 2 else (mids[0] + mids[1]) / 2 if (
                    len(mids) == 2 and bw > 2.6) else mids[len(mids) // 2]  # fmt: skip
            holes = [(s - wide / 2, s + wide / 2, z + h0, z + h1) for s in mids
                     if wide > 0.45 and h1 - h0 > 0.5 and h0 > z0 + 0.05
                     and (leaf is None or abs(s - leaf) > wide / 2 + 0.6)]  # fmt: skip
            w.row(z + z0, z + z1, holes, min(detail, 1), 0.08, "pane")
            for a, b, c, d in holes if detail else []:
                self.window(w, a, b, c, d, detail)
            if leaf is not None:
                w.slab(leaf - 0.62, leaf + 0.62, z + BASE, z + BASE + 2.25, 0.05, "trim")
                w.flat(leaf - 0.46, leaf + 0.46, z + BASE, z + BASE + 2.1, "door", 0.06)

    def window(self, w, a, b, c, d, detail):
        """The casing, and in detail the two sashes; detail 0 also draws the glass on the wall."""
        k = 0.11
        if not detail:
            w.flat(a, b, c, d, "glass", 0.03)
        for r in ((a - k, a, c - k, d + k), (b, b + k, c - k, d + k), (a, b, d, d + k),
                  (a, b, c - k, c)):  # fmt: skip
            w.flat(*r, "trim", 0.035)
        if detail > 1:
            w.flat(a, b, (c + d) / 2 - 0.03, (c + d) / 2 + 0.03, "trim", -0.05)
        if "shutter" in self.mats:
            for r in ((a - k - 0.42, a - k), (b + k, b + k + 0.42)):
                if r[0] > 0.05 and r[1] < w.len - 0.05:
                    w.slab(*r, c - 0.05, d + 0.05, 0.05, "shutter")

    def porch(self, p, main):
        """A floor on its foundation, posts along the open sides, rails between them, steps."""
        shut = max(SIDES, key=lambda s: sum(b - a for a, b, _ in p.next[s]))
        out = {"s": "n", "n": "s", "e": "w", "w": "e"}[shut]
        i = {s: 0.3 for s in SIDES} | {shut: 0.0}
        x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
        ring = [self.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
        foot = min(self.ground(*q) for q in ring) - 0.3
        self.m.prism(ring, foot, self.low + BASE, self.mats["floor"])
        line = {"s": ((x0, y0), (x1, y0)), "n": ((x1, y1), (x0, y1)), "e": ((x1, y0), (x1, y1)),
                "w": ((x0, y1), (x0, y0))}  # fmt: skip
        (ax, ay), (bx, by) = line[out]
        length = math.dist((ax, ay), (bx, by))
        n = max(1, round(length / 2.6))
        u = ((bx - ax) / length, (by - ay) / length)
        inner = {"s": (0, 1), "n": (0, -1), "e": (-1, 0), "w": (1, 0)}[out]
        posts = [(ax + u[0] * length * k / n, ay + u[1] * length * k / n) for k in range(n + 1)]
        for x, y in posts:
            q = (x + inner[0] * 0.12, y + inner[1] * 0.12)
            top = p.z(*q) - 0.12 if p.kind != "flat" else p.low - 0.1
            self.m.box(self.xy(*q), self.u, (0.08, 0.08), self.low + BASE, self.low + top,
                       self.mats["trim"])  # fmt: skip
        gate = n // 2
        for k, (a, b) in enumerate(zip(posts, posts[1:], strict=False)):
            if k == gate:
                self.steps(a, b, out)
                continue
            c = ((a[0] + b[0]) / 2 + inner[0] * 0.12, (a[1] + b[1]) / 2 + inner[1] * 0.12)
            half = (math.dist(a, b) / 2, 0.03)
            along = self.u if out in "sn" else self.v
            for z0, z1 in ((0.82, 0.9), (0.1, 0.16)):
                self.m.box(self.xy(*c), along, half, self.low + BASE + z0, self.low + BASE + z1,
                           self.mats["trim"], bottom=True)  # fmt: skip

    def steps(self, a, b, out):
        away = {"s": (0, -1), "n": (0, 1), "e": (1, 0), "w": (-1, 0)}[out]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for k in range(3):
            d = 0.15 + 0.3 * k
            c = self.xy(mid[0] + away[0] * d, mid[1] + away[1] * d)
            along = self.u if out in "sn" else self.v
            top = self.low + BASE - (k + 1) * BASE / 4
            self.m.box(c, along, (0.7, 0.15), self.ground(*c) - 0.2, top, self.mats["floor"])

    def dormer(self, d):
        """A dormer: [x0, x1, y0, y1, the side it looks to, its top]."""
        x0, x1, y0, y1, s, top = d
        p = next((q for q in self.parts if q.x0 <= (x0 + x1) / 2 <= q.x1
                  and q.y0 <= (y0 + y1) / 2 <= q.y1), None)  # fmt: skip
        if not p:
            return
        along = s in "ew"  # its own ridge runs along x
        wide = (y1 - y0) if along else (x1 - x0)
        eaves, rise = top - wide * 0.3, 0.6
        run = min((top - p.low) / max(p.rise, 0.1), 5.0)
        edge = {"s": p.y0, "n": p.y1, "w": p.x0, "e": p.x1}[s]
        way = 1 if s in "sw" else -1
        far = edge + way * run  # where its ridge meets the roof
        box = {"s": (x0, x1, y0, far), "n": (x0, x1, far, y1), "w": (x0, far, y0, y1),
               "e": (far, x1, y0, y1)}[s]  # fmt: skip
        q = Part([*box, "ridge_x" if along else "ridge_y", eaves, rise])
        q.over = dict.fromkeys(SIDES, 0.0)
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
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            self.face([(*a, foot), (*b, foot), (*b, eaves), (*mid, q.top()), (*a, eaves)], "wall")
            w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
            half = min(0.45, w.len / 2 - 0.25)
            if half > 0.2 and eaves - foot > 0.9:
                with self.m.inferred():
                    head = self.low + eaves
                    self.window(w, w.len / 2 - half, w.len / 2 + half,
                                max(self.low + foot + 0.3, head - 1.3), head, 0)  # fmt: skip
