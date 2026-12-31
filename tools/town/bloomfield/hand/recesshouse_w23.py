"""A house that the kit builds from its look (s-287_556 in looks/-2_3.json), with what a look
cannot say: it stands askew to the plan's frame, and its front door lies in an open porch cut into
the left half of the ground floor, under the second one.

How it stands, where its parts begin: aerial 2020. The low roof before the steep one: photograph,
August 2018. The porch, the door at its right end, the blank wall and the lattice right of it, the
window of one broad pane and two narrow ones with its shutters: seen in the street, view of 2025.
The pale grey-green roof of the back part: seen from above in Google Earth, by eye, December 2026.
UNVERIFIED: all sizes and heights, how deep the porch is, the posts at its corners."""

import math
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

ID = "s-287_556"
AT, TURN = [-301.71, 555.39], [0.89879, -0.43837]  # its own frame, turned about its middle
FROM, TO, DEEP, HIGH = 0.3, 3.05, 1.5, 2.4  # the porch: along the front, into the house, its height
DOOR = 2.35  # the door's middle along the front
BACK_ROOF = "#a5afa4"


class House(houses.House):
    def roof(self, p):
        with self.painted({"colors": {"roof": BACK_ROOF}} if p.kind == "flat" else None):
            super().roof(p)

    def wall(self, p, s, ends, against, detail):
        if p.kind != "shed_n" or s != self.head:
            super().wall(p, s, ends, against, detail)
            return
        w = Wall(self.m, *(self.xy(*q) for q in ends), self.mats)
        foot = min(self.ground(*self.xy(*q)) for q in ends) - 0.3
        z0, z2 = self.low + self.base, self.low + p.low
        z1, zc = (z0 + z2) / 2, z0 + HIGH
        self.doorway = [w.at(t, 0)[:2] for t in (0, w.len, DOOR)]
        w.flat(0, w.len, foot, z0, "base")
        w.flat(0, FROM, z0, zc, "wall")
        w.flat(TO, w.len, z0, zc, "wall")
        w.flat(0, w.len, zc, z1, "wall")
        t0 = self.line(p, s)[0]
        sides.strip(w, z1, z2, self.row_on(p, s, "front", 2, t0, w.len), self.look, detail)
        self.recess(w, z0, zc, detail)
        if detail:
            self.fittings(w, foot, z0, z1, z2)

    def sill_steps(self, groups):
        """None: the look's stoop lies before the front door (the kit asks for the side porch)."""

    def recess(self, w, z0, zc, detail):
        at = lambda t, out: w.at(t, 0, out)[:2]  # noqa: E731
        back = Wall(self.m, at(FROM, -DEEP), at(TO, -DEEP), self.mats)
        sides.strip(back, z0, zc, [(DOOR - FROM, "door", {"light": 0.5})], self.look, detail)
        for a, b in (((FROM, 0), (FROM, -DEEP)), ((TO, -DEEP), (TO, 0))):
            Wall(self.m, at(*a), at(*b), self.mats).flat(0, DEEP, z0, zc, "wall")
        ring = [(FROM, 0), (TO, 0), (TO, -DEEP), (FROM, -DEEP)]
        self.m.poly([w.at(t, z0, out) for t, out in ring], self.mats["floor"])
        self.m.poly([w.at(t, zc, out) for t, out in reversed(ring)], self.mats["trim"])

    def fittings(self, w, foot, z0, z1, z2):
        """The white frame of the porch, its rail, corner boards, the lattice, the shutters."""
        w.slab(FROM - 0.14, TO + 0.14, z0 + HIGH - 0.02, z0 + HIGH + 0.18, 0.05, "trim")
        for t in (FROM - 0.07, TO + 0.07):
            w.slab(t - 0.07, t + 0.07, z0, z0 + HIGH, 0.05, "trim")
        for t in (0.06, w.len - 0.06):
            w.slab(t - 0.06, t + 0.06, z0, z2, 0.03, "trim")
        rail = "rail" if "rail" in self.mats else "trim"
        end = DOOR - 0.8
        for z in (z0 + 0.12, z0 + 0.9):
            w.slab(FROM, end, z, z + 0.06, 0.0, rail, back=-0.06)
        for k in range(1, 9):
            t = FROM + (end - FROM) * k / 9
            w.slab(t - 0.015, t + 0.015, z0 + 0.18, z0 + 0.9, -0.015, rail, back=-0.045)
        lo, hi = max(foot + 0.4, z0 - 1.15), z0 - 0.1
        a, b, h = TO + 0.35, w.len - 0.15, hi - lo
        if h > 0.3:
            w.flat(a, b, lo, hi, "iron", 0.01)
            n = math.floor((b - a - h) / 0.22)
            for k in range(-math.floor(h / 0.22), n + math.floor(h / 0.22) + 1):
                for way in (1, -1):
                    self.slat(w, a + 0.22 * k, way, (a, b, lo, hi))
            for z in (lo, hi):
                w.slab(a, b, z - 0.05, z + 0.05, 0.04, "trim")
            for t in (a, b):
                w.slab(t - 0.05, t + 0.05, lo, hi, 0.04, "trim")
        for t in (w.len / 2 - 1.66, w.len / 2 + 1.66):
            w.slab(t - 0.2, t + 0.2, z1 + 0.72, z1 + 2.36, 0.05, "shutter")

    def slat(self, w, s, way, field):
        """One slanting slat of the lattice, cut at the ends of its field."""
        a, b, lo, hi = field
        h = hi - lo
        k0, k1 = max(0.0, a - s), min(h, b - s)
        if k1 - k0 < 0.05:
            return
        z = lambda k: lo + k if way > 0 else hi - k  # noqa: E731
        ring = [(s + k0, z(k0) - 0.03), (s + k1, z(k1) - 0.03),
                (s + k1, z(k1) + 0.03), (s + k0, z(k0) + 0.03)]  # fmt: skip
        self.m.poly([w.at(t, q, 0.02 + 0.005 * way) for t, q in ring], self.mats["trim"])


def turned(b):
    return b | {"at": AT, "turn": TURN}


def footprint():
    """The walls' ground, from the look's own parts."""
    from build import footprint as ground

    known = looks.table(Path(__file__).parent.parent)[ID]
    return ground({"at": AT, "turn": TURN, "parts": known["parts"]})


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] != ID:
            continue
        known, b = table[ID], turned(b)
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:
            p.homes.append((ID, *h.doorway))
        p.fronts += h.fronts
