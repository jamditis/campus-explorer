"""Four buildings drawn from their looks (looks/-5_1.json), with what a look cannot say,
seen in the street and from the air in October 2026: the white rail on the flat roof of a side wing
and the colour of a chimney; the lamp beside the door of the low house, the
panes and the strap hinges of that door, and its brown chimney; the garage whose gables are
clipped; the one with an open front. UNVERIFIED: all sizes."""

from pathlib import Path

import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point

TERRACE, LOW, CLIPPED, OPEN = "s-672_253", "s-672_173", "s-685_193", "s-661_199"
BRICK = {TERRACE: "#7d6759", LOW: "#754a3b", CLIPPED: "#7f4a3c", OPEN: "#7f4a3c"}
IDS = tuple(BRICK)
KNEE = 0.62  # the clip begins at this share of the way from the eaves to the ridge


class Clipped(houses.Part):
    """A ridge along y whose two ends lean in at the top."""

    def ends(self):
        half = (self.x1 - self.x0) / 2
        return half * KNEE, half * (1 - KNEE)  # in from the eaves, back from the gable

    def z(self, x, y):
        knee, _ = self.ends()
        end = knee + max(min(y - self.y0, self.y1 - y), 0.0)
        return self.low + self.rise * min(x - self.x0, self.x1 - x, end)

    def knees(self, a, b):
        knee, _ = self.ends()
        if abs(b[0] - a[0]) < 0.05:
            return []
        ts = sorted((k - a[0]) / (b[0] - a[0]) for k in (self.x0 + knee, self.x1 - knee))
        return [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts if 0 < t < 1]

    def planes(self):
        (knee, back), mid = self.ends(), (self.x0 + self.x1) / 2
        x0, x1, y0, y1 = self.x0, self.x1, self.y0, self.y1
        e, f, k0, k1 = (mid, y0 + back), (mid, y1 - back), x0 + knee, x1 - knee
        return [
            [(x1, y0), (x1, y1), (k1, y1), f, e, (k1, y0)],
            [(x0, y1), (x0, y0), (k0, y0), e, f, (k0, y1)],
            [(k0, y0), (k1, y0), e],
            [(k1, y1), (k0, y1), f],
        ]


class Carport(houses.House):
    """An open front: a room behind it with walls, floor and ceiling in place of the doors."""

    def wall(self, p, s, ends, against, detail):
        if p is not self.main or s != self.head or against:
            super().wall(p, s, ends, against, detail)
            return
        w = Wall(self.m, *(self.xy(*q) for q in ends), self.mats)
        z, eaves, n = self.low, self.low + min(p.z(*q) for q in ends), w.len
        foot = min(self.ground(*self.xy(*q)) for q in ends) - 0.3
        side, head, floor, deep = 0.5, eaves - 0.22, z + self.base, p.x1 - p.x0 - 1.2
        for a, b in ((0, side), (n - side, n)):
            w.flat(a, b, foot, floor, "base")
            w.flat(a, b, floor, eaves, "wall")
            c, d = (b, b + 0.11) if a == 0 else (a - 0.11, a)
            w.slab(c, d, floor, head, 0.03, "trim", back=-0.16)
        w.flat(side, n - side, foot, floor, "floor")
        w.flat(side, n - side, head, eaves, "wall")
        w.slab(side, n - side, head - 0.12, head, 0.03, "trim", back=-0.16)
        q, r = ends
        mid = p.ridge(q, r)
        self.m.poly([w.at(0, eaves), w.at(n, eaves), (*self.xy(*mid), z + p.z(*mid))],
                    self.mats["wall"])  # fmt: skip
        e, f, top, dark = 0.15, n - 0.15, eaves - 0.05, looks.paint("#8d877b")
        k0 = 0.03  # clear of the front wall
        inside, out = w.at(n / 2, z + 1.2, -deep / 2), lambda s, h, d: w.at(s, h, -d)
        for ring, mat in (
            ([out(e, floor, k0), out(e, floor, deep), out(e, top, deep), out(e, top, k0)], dark),
            ([out(f, floor, k0), out(f, floor, deep), out(f, top, deep), out(f, top, k0)], dark),
            ([out(e, floor, deep), out(f, floor, deep), out(f, top, deep), out(e, top, deep)],
             dark),
            ([out(e, floor, k0), out(f, floor, k0), out(f, floor, deep), out(e, floor, deep)],
             self.mats["floor"]),
            ([out(e, top, k0), out(f, top, k0), out(f, top, deep), out(e, top, deep)], dark),
        ):  # fmt: skip
            way = tuple(k - sum(v[i] for v in ring) / 4 for i, k in enumerate(inside))
            self.m.poly(fore.outward(ring, way), mat)


def terrace(h):
    """A white rail round the flat roof of the wing, on the sides that are free."""
    p, mat = next(q for q in h.parts if q.kind == "flat"), h.mats["trim"]
    z, x0, x1, y0, y1 = h.low + p.low, p.x0 + 0.15, p.x1, p.y0 + 0.15, p.y1 - 0.15
    for a, b in (((x1, y1), (x0, y1)), ((x0, y1), (x0, y0)), ((x0, y0), (x1, y0))):
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        along, half = h.u if a[1] == b[1] else h.v, w.len / 2
        for low, high in ((0.1, 0.17), (0.78, 0.86)):
            h.m.box(w.at(half, 0)[:2], along, (half, 0.03), z + low, z + high, mat, bottom=True)
        n = max(1, round(w.len / 1.9))
        for k in range(n + 1):
            h.m.box(w.at(w.len * k / n, 0)[:2], along, (0.07, 0.07), z - 0.05, z + 0.95, mat)
        n = round(w.len / 0.19)
        for k in range(1, n):
            c = w.at(w.len * k / n, 0)[:2]
            h.m.box(c, along, (0.018, 0.018), z + 0.15, z + 0.8, mat, top=False)


def doorside(h):
    """The wall lamp right of the door; four small panes in its leaf of planks, strap hinges."""
    p = max((q for q in h.solids if q.x0 < 1), key=lambda q: q.x1)
    a, b = p.side("s")
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"black": looks.paint("#1c1d1e", "metal")})
    door = next(iter(h.doors.values()), 5.9)
    s, z = door - a[0] + 0.72, h.low + h.base + 1.65
    w.slab(s - 0.07, s + 0.07, z, z + 0.3, 0.14, "black")
    s, z, o = door - a[0], h.low + h.base, -0.042
    for k in range(1, 7):  # the joints of the planks
        w.flat(s - 0.49 + 0.14 * k - 0.006, s - 0.49 + 0.14 * k + 0.006, z, z + 2.1, "black", o)
    for x in (-0.15, 0.15):
        for y in (1.42, 1.72):
            w.flat(s + x - 0.13, s + x + 0.13, z + y - 0.13, z + y + 0.13, "trim", o + 0.006)
            w.flat(s + x - 0.1, s + x + 0.1, z + y - 0.1, z + y + 0.1, "glass", o + 0.012)
    for y in (0.35, 1.1, 1.95):
        w.flat(s - 0.47, s + 0.2, z + y - 0.025, z + y + 0.025, "black", o + 0.018)


def build(m, p):
    road, table = p.shape("road"), looks.table(Path(__file__).parent.parent)
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        name = b["id"]
        known = table[name]
        b = looks.shaped(b, known, known.get("year"))
        mats = looks.home_mats(b, known) | {"chimney": looks.material("brick", BRICK[name])}
        kind = Carport if name == OPEN else houses.House
        h = kind(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        if name == CLIPPED:
            h.main.__class__ = Clipped
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
        with m.inferred():
            if name == TERRACE:
                terrace(h)
            if name == LOW:
                doorside(h)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
