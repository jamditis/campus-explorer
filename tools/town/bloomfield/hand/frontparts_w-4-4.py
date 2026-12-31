"""Houses that the kit builds from their looks (looks/-4_-4.json), each with the one thing that a
look cannot say: a porch let into the wall under a large gable, with rough stone beside it; two
garage doors in a high base and a low street wall with a brick top; windows round the upper floor
of a double porch; an upper floor that stands out a little; a wide eave; white lattice under a
porch; a striped awning as the roof of a porch; the wires of a chain fence;
evergreens and clipped trees before a front; shutters at an attic window; a gable with a clipped
top; a low wing at a side; letter boxes; posts under two small roofs. Seen in the
street, view of 2024. And what stands on their roofs or behind them, seen from above in
Google Earth, by eye, December 2026: roofs of two colours, pipes, skylights, chimneys of another
brick, a pergola, a canopy.
UNVERIFIED: all sizes, how much of the gable is clipped, the awning's second colour, and where each
plant, pipe and skylight stands."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

CLIP = 0.8  # the clip of a gable begins at this share of the way from the eaves to the ridge
RECESS, GARAGES, JUT = "s-633_-527", "s-585_-502", "s-579_-487"
GLAZED = {
    "s-586_-549": True,
}  # whether the wall under the panes is the house's
AWNING, FENCED = "s-584_-539", "s-538_-484"
CONES, SHUTTERED, BANDED = "s-547_-511", "s-542_-496", "s-617_-501"
GABLES, STACKED = "s-605_-483", "s-588_-558"
LATTICED = {"s-548_-527": None, "s-605_-483": None, "s-640_-540": None, "s-547_-540": None,
            "s-617_-501": "#55575a"}  # its laths, where they are not of the trim  # fmt: skip
IDS = (RECESS, GARAGES, JUT, *GLAZED, AWNING, FENCED, CONES, SHUTTERED, STACKED, *LATTICED)
MORE_EAVE = 0.35  # metres beyond the usual eave
EVERGREEN = ("grass", "BF_shrub_mass", "#2f4a2c")
STONE = looks.material("fieldstone", "#7d6656")
GREY, DARK, LIGHT = (looks.paint(c, "metal") for c in ("#8d9294", "#2c2f31", "#c9cac6"))
BROWN = looks.paint("#8a6a4c", "wood")
# a part's kind or its place in the look's list -> the colour of its roof
ROOFS = {"s-586_-549": {1: "#8a725c"}, "s-547_-540": {1: "#a9adab"}}
# x, y, how high over the roof, half its width along x and y, what it is made of
STACKS = {
    "s-586_-549": [(6.6, 4.5, 1.1, 0.11, 0.11, LIGHT)],
    "s-617_-501": [(5.6, 6.6, 0.9, 0.05, 0.05, DARK)],
    "s-605_-483": [(8.7, 5.45, 1.9, 0.35, 0.72, looks.material("brick", "#b99480"))],
    "s-579_-487": [(4.3, 5.4, 0.45, 0.2, 0.2, GREY), (7.6, 4.2, 0.35, 0.15, 0.15, GREY),
                   (5.0, 7.6, 1.5, 0.05, 0.05, DARK)],
    "s-585_-502": [(6.0, 4.2, 0.4, 0.06, 0.06, GREY), (8.6, 6.2, 0.4, 0.06, 0.06, GREY)],
}  # fmt: skip
SKYLIGHTS = {"s-605_-483": [(11.2, 3.2)], "s-542_-496": [(10.4, 5.4), (10.4, 6.6)]}
PALES = {"s-640_-540": "#9b9082", "s-617_-501": "#b39a88", "s-548_-527": "#a58a6c",
         "s-588_-558": "#b5b6b3"}  # chimneys that are not red  # fmt: skip
# share of the front, metres out from its wall, radius: pots seen in the street
POTS = {"s-588_-558": [(0.42, 2.75, 0.17), (0.42, 3.3, 0.14)],
        "s-548_-527": [(0.36, 3.0, 0.17), (0.36, 3.5, 0.14)]}  # fmt: skip
BACK = {"s": "n", "n": "s", "e": "w", "w": "e"}


class Clipped(houses.Part):
    """A ridge along x whose end at the street leans in at the top."""

    def knee(self):
        return (self.y1 - self.y0) / 2 * CLIP

    def z(self, x, y):
        side = min(y - self.y0, self.y1 - y)
        return self.low + self.rise * min(side, self.knee() + max(x - self.x0, 0.0))

    def knees(self, a, b):
        if abs(b[1] - a[1]) < 0.05 or min(a[0], b[0]) > self.x0 + 1:
            return []
        far = self.knee() + max(a[0] - self.x0, 0.0)
        ts = sorted((k - a[1]) / (b[1] - a[1]) for k in (self.y0 + far, self.y1 - far))
        return [(a[0], a[1] + (b[1] - a[1]) * t) for t in ts if 0 < t < 1]

    def planes(self):
        mid, far, x = (self.y0 + self.y1) / 2, self.knee(), self.x0
        e, f = (x + (self.y1 - self.y0) / 2 - far, mid), (self.x1, mid)
        s0, s1 = (x, self.y0 + far), (x, self.y1 - far)
        return [[(x, self.y0), (self.x1, self.y0), f, e, s0],
                [(self.x1, self.y1), (x, self.y1), s1, e, f], [s1, s0, e]]  # fmt: skip


class House(houses.House):
    """A house of the kit; the one with the recess has the wall under its gable of its own."""

    def wall(self, p, s, ends, against, detail):
        gable = self.row["id"] == RECESS and s == self.head and p.kind == "ridge_x"
        if gable and not against:
            self.recess(p, s, ends, detail)
        else:
            super().wall(p, s, ends, against, detail)

    def roof(self, p):
        own = ROOFS.get(self.row["id"], {})
        n = self.parts.index(p)
        with self.painted({"colors": {"roof": own[n]}} if n in own else None):
            super().roof(p)

    def recess(self, p, s, ends, detail, half=1.75, deep=1.9):
        """Rough stone at the left, the porch let in before the door, plaster at the right."""
        w, z = Wall(self.m, self.xy(*ends[0]), self.xy(*ends[1]), self.mats), self.low
        t0, z0, z1 = self.line(p, s)[0], z + self.base, z + p.low
        foot = min(self.ground(*q) for q in (w.at(0, 0)[:2], w.at(w.len, 0)[:2])) - 0.3
        top = p.top()
        knees = [(*self.xy(*q), z + p.z(*q)) for q in p.knees(*ends)]
        paint = self.paint(self.look["walls"]["gable"])
        self.m.poly([w.at(0, z1), w.at(w.len, z1), *knees[::-1]], paint)
        self.attic(w, "front", t0, z, p.low, top, s)
        w.flat(0, w.len, foot, z0, "base")
        door = min(self.doors.values()) - t0
        a, b, head = door - half, min(door + half, w.len - 0.25), z1 - 0.45
        row = self.row_on(p, s, "front", 1, t0, w.len)
        for c, d, mat in ((0, a, STONE), (b, w.len, self.mats["wall"])):
            v = Wall(self.m, w.at(c, 0)[:2], w.at(d, 0)[:2], self.mats | {"wall": mat})
            here = [(q - c, k, more) for q, k, more in row if c < q < d and k not in sides.DOORS]
            sides.strip(v, z0, z1, here, self.look, detail)
        w.flat(a, b, head, z1, "casing")
        for lift, mat in ((0.0, self.mats["trim"]), (0.07, self.mats["roof"])):  # its pent roof
            c, d, near, far = a - 0.1, w.len + 0.1, z1 - 0.12 + lift, z1 - 0.38 + lift
            ring = [w.at(c, far, 0.55), w.at(d, far, 0.55), w.at(d, near), w.at(c, near)]
            self.m.poly(ring if lift else ring[::-1], mat)
        w.flat(a - 0.1, w.len + 0.1, z1 - 0.38, z1 - 0.31, "trim", 0.55)
        self.m.poly([w.at(a, z0), w.at(b, z0), w.at(b, z0, -deep), w.at(a, z0, -deep)],
                    self.mats["floor"])  # fmt: skip
        self.m.poly([w.at(a, head, -deep), w.at(b, head, -deep), w.at(b, head), w.at(a, head)],
                    self.mats["casing"])  # fmt: skip
        cheek = [w.at(a, z0), w.at(a, z0, -deep), w.at(a, head, -deep), w.at(a, head)]
        self.m.poly(cheek, STONE)
        cheek = [w.at(b, z0, -deep), w.at(b, z0), w.at(b, head), w.at(b, head, -deep)]
        self.m.poly(cheek, self.mats["wall"])
        v = Wall(self.m, w.at(a, 0, -deep)[:2], w.at(b, 0, -deep)[:2], self.mats)
        sides.strip(v, z0, head, [(door - a, "door", {"light": 0.3})], self.look, detail)
        for t in (a + 0.12, b - 0.12):  # the white posts
            self.m.box(w.at(t, 0, -0.18)[:2], w.u, (0.18, 0.18), z0, z0 + 0.75, STONE)
            for k in range(4):  # slimmer toward the beam
                a_, b_ = (z0 + 0.75 + (head - z0 - 0.75) * n / 4 for n in (k, k + 1))
                half = 0.14 - 0.016 * k
                self.m.box(w.at(t, 0, -0.18)[:2], w.u, (half, half), a_, b_, self.mats["casing"])
        self.doorway = [w.at(t, 0)[:2] for t in (0, w.len, door)]


def front(h):
    p = h.main
    a, b = p.side(h.head)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats)


def garages(h, detail, wide=2.35, high=1.95):
    w = front(h)
    w.mats = w.mats | {"line": looks.paint("#8f918f", "metal")}
    for s in (1.55, 4.25):
        a, b = s - wide / 2, s + wide / 2
        z = max(h.ground(*w.at(t, 0, 0.3)[:2]) for t in (a, b)) + 0.02
        top = min(z + high, h.low + h.base - 0.06)
        w.slab(a - 0.1, b + 0.1, z - 0.3, top + 0.1, 0.06, "trim")
        w.flat(a, b, z, top, "garage", 0.075)
        h.m.gates.append((w.at(s, z), w.n, wide))  # the ground lays a drive to it
        for k in (1, 2, 3):
            y = z + (top - z) * k / 4
            w.flat(a, b, y - 0.012, y + 0.012, "line", 0.08)
        for k in range(4):  # small arched panes in its top panel
            c, y, half = a + wide * (k + 0.5) / 4, z + (top - z) * 0.79, 0.18
            arc = [(c + half * math.cos(t), y + 0.14 + half * math.sin(t) * 0.7)
                   for t in (0.0, 0.52, 1.05, 1.57, 2.09, 2.62, math.pi)]  # fmt: skip
            h.m.poly([w.at(q, v, 0.085) for q, v in [(c - half, y), (c + half, y), *arc]],
                     h.mats["glass"])  # fmt: skip
    # the low wall at the edge of the lawn, right of the stair
    out, white = 4.3, looks.paint("#eeede8")
    a, b = h.groups[0][0] - h.line(h.main, h.head)[0] + 1.6, w.len + 3.4
    n = max(1, round((b - a) / 1.5))
    for k in range(n):
        c, d = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        q = w.at((c + d) / 2, 0, out)[:2]
        z = h.ground(*q)
        h.m.box(q, w.u, ((d - c) / 2, 0.12), z - 0.3, z + 0.5, white)
        h.m.box(q, w.u, ((d - c) / 2, 0.15), z + 0.5, z + 0.6, h.mats["base"])


def jut(h, detail, out=0.26):
    """The upper floor before the lower one, up under the eaves."""
    w, p = front(h), h.main
    z0, z1 = h.low + h.base + h.storey(p), h.low + p.low - houses.EDGE
    v = Wall(h.m, w.at(0, 0, out)[:2], w.at(w.len, 0, out)[:2], h.mats)
    row = h.row_on(p, h.head, "front", 2, h.line(p, h.head)[0], w.len)
    sides.strip(v, z0, z1, row, h.look, detail)
    for t, far in ((0, 0), (w.len, 1)):
        ring = [w.at(t, z0), w.at(t, z0, out), w.at(t, z1, out), w.at(t, z1)]
        h.m.poly(ring if far == 0 else ring[::-1], h.mats["wall"])
    h.m.poly([w.at(0, z0), w.at(w.len, z0), w.at(w.len, z0, out), w.at(0, z0, out)],
             h.mats["trim"])  # fmt: skip


def open_sides(h):
    """The porch before the front, and its open sides {side: (from, to)} in the house's frame."""
    p, s = next(q for q in h.parts if q not in h.solids), h.head
    i = dict.fromkeys("senw", 0.25) | {BACK[s]: 0.0}
    x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
    line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip
    return p, {k: v for k, v in line.items() if k != BACK[s]}


def glazed(h, detail):
    """Panes or screens between the posts of the upper floor of a double porch."""
    p, line = open_sides(h)
    z0, z1 = h.low + h.base + h.storey(None), h.low + p.low - 0.1
    under = h.mats["wall" if GLAZED[h.row["id"]] else "trim"]
    for a, b in line.values():
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"wall": h.mats["trim"], "under": under})
        n = max(1, round(w.len / 1.5))
        each = w.len / n
        more = {"w": each - 0.34, "h": min(1.45, z1 - z0 - 1.05), "sill": 0.85}
        row = [(each * (k + 0.5), "sash", more) for k in range(n)]
        sides.strip(w, z0, z1, row, h.look | {"shut": False}, 1)
        w.flat(0, w.len, z0, z0 + 0.72, "under", 0.02)
        w.mats = w.mats | {"band": looks.paint("#d3b29c")}  # pink-tan at its foot and its sill
        for low in (z0 - 0.02, z0 + 0.7):
            w.slab(0, w.len, low, low + 0.12, 0.06, "band")


def lattice(h, detail, step=0.3, wide=0.022):
    """Crossed white laths before the dark under a porch, in a white frame."""
    top, dark = h.low + h.base - 0.12, looks.paint("#34332f", "wood")
    own = LATTICED.get(h.row["id"])
    lath = looks.paint(own) if own else h.mats["trim"]
    for a, b in open_sides(h)[1].values():
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"dark": dark})
        foot = min(h.ground(*w.at(t, 0)[:2]) for t in (0, w.len)) - 0.1
        high = top - foot
        w.flat(0, w.len, foot, top, "dark", 0.01)
        for lean in (1, -1):
            for k in range(int((w.len + high) / step) + 1):
                base = k * step - high if lean > 0 else w.len + high - k * step
                u, v = sorted(min(max((e - base) * lean, 0.0), high) for e in (0.0, w.len))
                if v - u < 0.1:
                    continue
                s, t, o = base + lean * u, base + lean * v, 0.016 if lean > 0 else 0.022
                ring = [(s - wide, u), (s + wide, u), (t + wide, v), (t - wide, v)]
                h.m.poly([w.at(min(max(q, 0.0), w.len), foot + z, o) for q, z in ring],
                         lath)  # fmt: skip
        w.flat(0, w.len, top - 0.09, top, "trim", 0.03)
        for s in (0.0, w.len - 0.1):
            w.flat(s, s + 0.1, foot, top, "trim", 0.03)


def awning(h, detail, step=0.27):
    """The sloping roof of the porch is the awning: stripes on it and on its valance, plain ends."""
    lattice(h, detail)
    p = open_sides(h)[0]
    a, b = p.side(h.head, inset=False)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    deep = p.x1 - p.x0 if h.head in "ew" else p.y1 - p.y0
    z, rise = h.low + p.low + 0.015, p.rise * deep
    cloth, stripe = looks.paint("#f4f3ee", "plaster"), looks.paint("#9ba09f", "plaster")
    n = 2 * round(w.len / step / 2) + 1
    for k in range(n):
        c, d, mat = w.len * k / n, w.len * (k + 1) / n, stripe if k % 2 else cloth
        h.m.poly([w.at(c, z, 0.02), w.at(d, z, 0.02), w.at(d, z + rise, -deep),
                  w.at(c, z + rise, -deep)], mat)  # fmt: skip
        hem = [w.at(c, z - 0.32, 0.02), w.at(d, z - 0.32, 0.02), w.at(d, z, 0.02), w.at(c, z, 0.02)]
        h.m.poly(hem, mat)
        h.m.poly(hem[::-1], mat)
    for s in (-0.015, w.len + 0.015):
        end = [w.at(s, z - 0.25, 0.02), w.at(s, z, 0.02), w.at(s, z + rise, -deep),
               w.at(s, z - 0.25, -deep)]  # fmt: skip
        h.m.poly(end, cloth)
        h.m.poly(end[::-1], cloth)


def wires(h, detail):
    """The wires of the chain fence at the street."""
    for q in h.look["fences"]:
        if q["kind"] != "chain":
            continue
        s = h.side_named(q["side"])
        (lo, hi), over, high = h.extent[s], q.get("over", 1.5), q["high"]
        wall = h.wall_line(h.owner(s, (lo + hi) / 2, 1), s) + sum(fore.OUT[s]) * q["out"]
        a = lo + (hi - lo) * q["from"] if "from" in q else lo - over
        b = lo + (hi - lo) * q["to"] if "to" in q else hi + over
        gate = lo + (hi - lo) * q["gate"] if "gate" in q else None
        runs = [(a, b)] if gate is None else [(a, gate - 0.7), (gate + 0.7, b)]
        mat = h.solid("#8f9496", "chain")
        for c, d in runs:
            ends = [(h.sign(s) * t, wall) if s in "sn" else (wall, h.sign(s) * t) for t in (c, d)]
            w = Wall(h.m, h.xy(*ends[0]), h.xy(*ends[1]), h.mats | {"fence": mat})
            floor = lambda t, w=w: h.ground(*w.at(t, 0)[:2])  # noqa: E731
            tall = high - 0.12
            for lean in (1, -1):
                for k in range(int((w.len + tall) / 0.17) + 1):
                    base = k * 0.17 - tall if lean > 0 else w.len + tall - k * 0.17
                    u, v = sorted(min(max((e - base) * lean, 0.0), tall) for e in (0.0, w.len))
                    if v - u < 0.05:
                        continue
                    e, f = base + lean * u, base + lean * v
                    ring = [
                        w.at(e - 0.006, floor(e) + 0.05 + u),
                        w.at(e + 0.006, floor(e) + 0.05 + u),
                        w.at(f + 0.006, floor(f) + 0.05 + v),
                        w.at(f - 0.006, floor(f) + 0.05 + v),
                    ]
                    h.m.poly(ring, mat)
                    h.m.poly(ring[::-1], mat)


def corner_porches(h, detail, half=0.78):
    """White posts under the low roof at each of the two doors, and the fence at the street."""
    wires(h, detail)
    w, z = front(h), h.low + h.base
    begin = h.line(h.main, h.head)[0]
    for t, _ in h.groups:
        for side in (-half, half):
            q = w.at(t - begin + side, 0, 0.9)[:2]
            h.m.box(q, w.u, (0.06, 0.06), z - 0.05, z + 2.35, h.mats["trim"])


def planted(h, share, out):
    """A place before the front, `share` of its width from the left, and the ground there."""
    w = front(h)
    q = w.at(w.len * share, 0, out)[:2]
    return q, h.ground(*q)


def cones(h, detail):
    """Four evergreens cut as cones between the hedge and the house."""
    for share in (0.0, 0.45, 0.62, 0.98):
        q, z = planted(h, share, 3.35)
        garden.cypress(h.m, q, z - 0.05, 0.45, 1.6, EVERGREEN, 12, 14)


def clipped(h, detail):
    """The upper floor that stands out, two round clipped trees left of the door, low bushes."""
    jut(h, detail)
    trunk = looks.paint("#5d4a3a", "wood")
    for share in (0.05, 0.38):
        q, z = planted(h, share, 1.6)
        h.m.box(q, h.u, (0.05, 0.05), z - 0.2, z + 1.1, trunk)
        garden.bush(h.m, q, z + 0.75, 0.62, 1.2, EVERGREEN)
    for share in (0.13, 0.21, 0.29, 0.7, 0.79, 0.88):
        q, z = planted(h, share, 0.95)
        garden.bush(h.m, q, z - 0.05, 0.42, 0.65 + 0.1 * math.sin(share * 40))


def hedged(h, detail):
    cones(h, detail)
    attic_shutters(h, detail)


def attic_shutters(h, detail, wide=0.34):
    """Shutters beside the small window in the gable, which the kit draws bare."""
    w = front(h)
    at, _, more = h.look["windows"]["front"]["attic"][0]
    z = h.low + h.main.low + more["sill"]
    for side in (-1, 1):
        c = w.len * at + side * (more["w"] / 2 + 0.1 + wide / 2)
        w.slab(c - wide / 2, c + wide / 2, z - 0.05, z + more["h"] + 0.05, 0.05, "shutter")


def over(h, x, y):
    """The highest roof of the house at a place."""
    there = [p for p in h.solids if p.x0 <= x <= p.x1 and p.y0 <= y <= p.y1]
    return max((p.z(x, y) for p in there), default=0.0)


def on_roof(h):
    """Pipes, stacks and skylights."""
    for x, y, high, a, b, mat in STACKS.get(h.row["id"], []):
        z = h.low + over(h, x, y)
        h.m.box(h.xy(x, y), h.u, (a, b), z - 0.8, z + high, mat)
    for x, y in SKYLIGHTS.get(h.row["id"], []):
        for half, up, mat in ((0.42, 0.07, "trim"), (0.34, 0.09, "glass")):
            ring = [(x - half, y - half), (x + half, y - half), (x + half, y + half),
                    (x - half, y + half)]  # fmt: skip
            h.face([(*q, over(h, *q) + up) for q in ring], mat)


def panels(h):
    """Solar panels on the slope of the large front gable that looks to the right."""
    p = next(q for q in h.parts if q.kind == "ridge_x")
    dark = ("metal", "trim_161c28", "#161c28")
    for near, count in ((1.0, 2), (2.2, 3)):
        for k in range(count):
            x, y = p.x0 + 0.75 + 1.04 * k, p.y0 + near
            ring = [(x, y), (x + 1.0, y), (x + 1.0, y + 1.16), (x, y + 1.16)]
            h.m.poly([h.pt(*q, over(h, *q) + 0.1) for q in ring], dark)


def outhouse(m, p, c, size, high, rise, mats, split):
    """A small white building with its gable and its doors to the east or west (`way` +1, -1)."""
    (way, wide, deep), z = size, p.z(*c)
    at = lambda f, s: (c[0] + way * f, c[1] + way * s)  # noqa: E731
    f, s = deep / 2, wide / 2
    ring = [at(f, -s), at(f, s), at(-f, s), at(-f, -s)]
    foot, top = min(p.z(*q) for q in ring) - 0.2, z + high
    for k in range(4):
        w = Wall(m, ring[k], ring[(k + 1) % 4], mats)
        w.flat(0, w.len, foot, top, "wall")
        if k % 2 == 0:
            m.poly([w.at(0, top), w.at(w.len, top), w.at(s, top + rise)], mats["wall"])
    w = Wall(m, ring[0], ring[1], mats)
    low = max(p.z(*w.at(t, 0, 0.3)[:2]) for t in (0, w.len)) + 0.02
    n = 2
    each = (wide - 0.5) / n
    for k in range(n):
        a = 0.25 + each * k + 0.05
        b, d = a + each - 0.1, top - 0.15
        w.flat(a - 0.06, b + 0.06, low, d + 0.08, "trim", 0.02)
        w.flat(a, b, low, d, "door", 0.04)
        for j in range(1, split):
            y = low + (d - low) * j / split
            w.flat(a, b, y - 0.012, y + 0.012, "line", 0.05)
    e, tilt = 0.18, rise / s
    for side in (-1, 1):
        eave = top - e * tilt
        q = [(*at(f + e, side * (s + e)), eave), (*at(f + e, 0), top + rise),
             (*at(-f - e, 0), top + rise), (*at(-f - e, side * (s + e)), eave)]  # fmt: skip
        q = q if side > 0 else q[::-1]
        m.poly([(x, y, v + 0.08) for x, y, v in q], mats["roof"])
        m.poly(q[::-1], mats["trim"])
        for a, b in zip(q, [*q[1:], q[0]], strict=True):
            m.poly([a, b, (b[0], b[1], b[2] + 0.08), (a[0], a[1], a[2] + 0.08)], mats["trim"])


def outhouses(m, p):
    """Two that the plan has not: a white shed with a picket fence at the end of the drive between
    83 and 79 Clinton Street, and a white double garage behind 80 and 84. Seen in the street;
    UNVERIFIED: their sizes and where they stand, give or take 4 m."""
    white = looks.paint("#f1f0ea")
    mats = {"wall": looks.material("siding", "#efeee9"), "trim": white, "door": white,
            "roof": looks.paint("#43474a", "plaster"), "line": GREY}  # fmt: skip
    outhouse(m, p, (-536.2, -524.2), (-1, 2.0, 2.2), 1.85, 0.5, mats, 1)
    outhouse(m, p, (-588.0, -516.6), (1, 5.6, 5.8), 2.4, 0.9, mats, 4)
    for k in range(20):  # the pickets, a gap before the doors
        y = -527.0 + 0.16 * k + (1.4 if k > 9 else 0.0)
        q = (-538.0, y)
        m.box(q, (0, 1), (0.04, 0.012), p.z(*q) + 0.05, p.z(*q) + 0.95, white)
    for y in (-526.28, -523.28):
        for up in (0.3, 0.7):
            q = (-537.97, y)
            m.box(q, (0, 1), (0.8, 0.02), p.z(*q) + up, p.z(*q) + up + 0.07, white, bottom=True)


def peaked(h):
    """The steep hipped peak over the mansard's foot."""
    p, i = h.main, houses.OVER + houses.STEEP
    q = houses.Part([p.x0 + i, p.x1 - i, p.y0 + i, p.y1 - i, "hip", p.top() - 0.02, 0.95])
    for f in q.planes():
        h.face([(x, y, q.z(x, y)) for x, y in f], "roof")


def arched(h):
    """A window in three parts, the middle one round-headed, under the ridge of both gables."""
    x, z = h.main.x1, h.low + h.main.low + 4.0
    for s in "sn":
        a, b = h.main.side(s)
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        t = abs(x - a[0])
        if s == "n":  # that wall begins at the ridge
            w = Wall(h.m, h.xy(a[0] + 2.0, a[1]), h.xy(*b), h.mats)
            t += 2.0
        for d, wide, high, kind in ((-0.72, 0.5, 1.2, "sash"), (0, 0.8, 1.65, "arch"),
                                    (0.72, 0.5, 1.2, "sash")):  # fmt: skip
            sides.flat_window(w, t + d, z, wide, high, h.look, kind)


def roofed(h, side, near, far, deep, high, mat, slats=0):
    """A light roof on posts behind a side, from `near` to `far` along it (shares of the wall): a
    flat sheet, or beams with gaps."""
    a, b = h.main.side(h.side_named(side))
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    c, d = w.len * near, w.len * far
    z = max(h.ground(*w.at(t, 0, o)[:2]) for t in (c, d) for o in (0, deep)) + high
    n = slats or 1
    for k in range(n):
        o = deep * (k + 0.5) / n
        half = 0.05 if slats else deep / 2
        h.m.box(
            w.at((c + d) / 2, 0, o)[:2], w.u, ((d - c) / 2, half), z, z + 0.14, mat, bottom=True
        )
    for t in (c + 0.1, d - 0.1):
        for o in (0.1, deep - 0.1) if slats else (deep - 0.1,):
            q = w.at(t, 0, o)[:2]
            h.m.box(q, w.u, (0.06, 0.06), h.ground(*q) - 0.2, z, mat)
        if slats and t < (c + d) / 2:  # the deck under it
            floor = z - high + 0.3
            mid = w.at((c + d) / 2, 0, deep / 2)[:2]
            h.m.box(mid, w.u, ((d - c) / 2, deep / 2), floor - 1.0, floor, mat)
        if slats:  # the beams that carry the slats
            q, v = w.at(t, 0, deep / 2)[:2], (-w.u[1], w.u[0])
            h.m.box(q, v, (deep / 2, 0.05), z - 0.14, z, mat, bottom=True)


def bands(h):
    """White boards between the floors, and at the foot of the gable."""
    w = front(h)
    for z in (h.low + h.base + h.storey(h.main), h.low + h.main.low - 0.08):
        w.slab(0, w.len, z - 0.12, z + 0.12, 0.05, "trim")
    # the wide windows of the closed porch have three panes each
    p, line = open_sides(h)
    a, b = line[h.head]
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    begin = h.sign(h.head) * a[0 if h.head in "sn" else 1]
    ways = [(t - begin, half) for t, half in h.groups]
    cuts, gates = fore.spaced(w.len, ways, ways, w.len / h.look["porches"][0]["bays"])
    z = h.low + h.base + 0.75
    for k, (c, d) in enumerate(zip(cuts, cuts[1:], strict=False)):
        for share in (1 / 3, 2 / 3) if k not in gates and d - c > 1.5 else ():
            t = c + 0.22 + (d - c - 0.45) * share
            w.slab(t - 0.05, t + 0.05, z, z + 1.45, 0.03, "trim", back=-0.1)


def boxes(h, detail):
    """The screens of the upper porch, and two black letter boxes beside the one door."""
    glazed(h, detail)
    a, b, door = h.doorway
    w = Wall(h.m, a, b, h.mats | {"black": looks.paint("#1f2123", "metal")})
    s, z = math.dist(a, door), h.low + h.base + 1.25
    for k in (0.8, 1.12):
        w.slab(s + k - 0.11, s + k + 0.11, z, z + 0.3, 0.1, "black")


def low_wing(h, detail):
    """The shutters in the gable, and the low blue wing at the left side, set back."""
    attic_shutters(h, detail)
    q, z = planted(h, 0.02, 4.4)  # a black lamp post at the walk
    black = looks.paint("#1f2123", "metal")
    h.m.box(q, h.u, (0.035, 0.035), z - 0.2, z + 1.75, black)
    h.m.box(q, h.u, (0.1, 0.1), z + 1.75, z + 2.02, looks.paint("#eeeadb"), bottom=True)
    h.m.box(q, h.u, (0.14, 0.14), z + 2.02, z + 2.08, black, bottom=True)
    x0, x1, y0, y1 = 4.4, 7.2, 8.0, 9.9
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    foot = min(h.ground(*h.xy(*q)) for q in ring) - 0.3
    c, low = h.xy((x0 + x1) / 2, (y0 + y1) / 2), h.low + 2.6
    h.m.box(c, h.u, ((x1 - x0) / 2, (y1 - y0) / 2), foot, low, h.mats["wall"])
    e = 0.2
    a, b, d, f = ((x0 - e, y0), (x1 + e, y0), (x1 + e, y1 + e), (x0 - e, y1 + e))
    h.face([(*a, 3.15), (*f, 2.6), (*d, 2.6), (*b, 3.15)][::-1], "roof")
    h.face([(*f, 2.6), (*f, 2.45), (*d, 2.45), (*d, 2.6)][::-1], "trim")
    for p, q in ((a, f), (b, d)):
        ring = [(*p, 3.15), (*p, 2.45), (*q, 2.45), (*q, 2.6)]
        h.face(ring, "wall")
        h.face(ring[::-1], "wall")
    w = Wall(h.m, h.xy(x0, y1), h.xy(x0, y0), h.mats)  # a small window to the street (a guess)
    sides.flat_window(w, w.len / 2, h.low + 1.25, 0.7, 0.95, h.look)


def pots(h):
    """Two flower pots beside the foot of the front steps."""
    clay = looks.paint("#a4452f", "stone")
    for share, out, r in POTS[h.row["id"]]:
        q, z = planted(h, share, out)
        ring = [(q[0] + r * math.cos(k * math.tau / 10), q[1] + r * math.sin(k * math.tau / 10))
                for k in range(10)]  # fmt: skip
        h.m.prism(ring, z - 0.05, z + 1.9 * r, clay)
        garden.bush(h.m, q, z + 1.6 * r, 1.15 * r, 0.3)


def cellar(h):
    """Two low basement windows in the foundation of the left side, seen in the street."""
    a, b = h.main.side(h.side_named("left"))
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    for share in (0.2, 0.75):
        s, z = w.len * share, h.low + h.base - 0.1
        w.flat(s - 0.42, s + 0.42, z - 0.36, z, "trim", 0.02)
        w.flat(s - 0.35, s + 0.35, z - 0.3, z - 0.06, "glass", 0.03)


MADE = {
    GARAGES: garages,
    JUT: clipped,
    AWNING: awning,
    FENCED: corner_porches,
    CONES: hedged,
    SHUTTERED: low_wing,
    **dict.fromkeys(GLAZED, boxes),
}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        if b["id"] in PALES:
            h.mats["chimney"] = looks.material("brick", PALES[b["id"]])
        if b["id"] == RECESS:
            next(q for q in h.parts if q.kind == "ridge_x").__class__ = Clipped
        if b["id"] == GARAGES:
            for q in h.parts:
                q.over = {s: q.over[s] + MORE_EAVE for s in "senw"}
                q.x0, q.y0 = q.x0 - MORE_EAVE, q.y0 - MORE_EAVE  # the walls stay where they are
                q.x1, q.y1 = q.x1 + MORE_EAVE, q.y1 + MORE_EAVE
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if detail and b["id"] in MADE:
            with m.inferred():
                MADE[b["id"]](h, detail)
        with m.inferred():
            on_roof(h)
            if detail and b["id"] in LATTICED:
                lattice(h, detail)
            if detail and b["id"] == FENCED:
                for share in (0.3, 0.7):  # two big bushes before the bay
                    q, z = planted(h, share, 1.9)
                    garden.bush(m, q, z - 0.05, 0.8, 1.3)
            if detail and b["id"] in POTS:
                pots(h)
            if detail and b["id"] == "s-548_-527":
                cellar(h)
            if detail and b["id"] == BANDED:
                bands(h)
            if b["id"] == RECESS:
                panels(h)
            if b["id"] == AWNING:
                peaked(h)
            elif b["id"] == GABLES:
                arched(h)
            elif b["id"] == CONES:
                roofed(h, "back", 0.68, 1.0, 5.2, 2.5, BROWN, slats=9)
            elif b["id"] == GARAGES:
                roofed(h, "back", 0.62, 0.98, 3.0, 2.3, DARK)
            elif b["id"] == JUT:
                roofed(h, "back", 0.06, 0.3, 1.5, 2.7, GREY)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
    with m.inferred():
        outhouses(m, p)
