"""Houses that the kit builds from their looks (looks/-2_3.json), with what a look cannot say: a
room over the porch with one group of windows in the middle of its front (the kit fills every face
of a bay with rows of them), and the parts round their front doors. Seen in the street, view of
2025: the groups of windows; thin dark posts on piers of dark brown brick, a white door with many
small panes, a street wall of brick painted white (s-305_481); a corner bay on floor 2, a strip of
carved wood over the double door (s-300_490); a strip of glass over the door (s-296_499). Seen from
above in Google Earth, by eye, December 2026: pale chimneys, dark flat roofs of the porches and
the back parts. UNVERIFIED: all sizes, the single windows at the sides of the
rooms, the pattern of the carving, the ground floor of the corner bay of s-300_490."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

ROOMS = {  # id: the front of its room over the porch, [at, kind, more]
    "s-305_481": [0.5, "triple", {"w": 3.0}],
    "s-300_490": [0.5, "triple", {"w": 2.9}],
    "s-296_499": [0.5, "pair", {"w": 2.0}],
}
CHIMNEY = {"s-305_481": "#d0cabd", "s-300_490": "#d6d2c8", "s-296_499": "#cdbfae"}
DARK = {"colors": {"roof": "#4b4e50"}}  # the flat roofs
IDS = tuple(ROOMS)


class House(houses.House):
    def __init__(self, m, row, *more):
        super().__init__(m, row, *more)
        self.id, self.posts = row["id"], []
        self.mats["chimney"] = looks.material("brick", CHIMNEY[self.id])

    def roof(self, p):
        with self.painted(DARK if p.kind == "flat" else None):
            super().roof(p)

    def before_a_door(self, q):
        """The kit asks this of every post that it is about to set: where the piers stand."""
        hidden = super().before_a_door(q)
        if not hidden:
            self.posts.append(q)
        return hidden

    def solid(self, colour, kind):
        if self.id == "s-305_481" and kind == "wall":
            return looks.material("brick", colour)
        return super().solid(colour, kind)

    def fronting(self):
        """What the kit has not at a front door: piers, bars, a carved strip, a strip of glass."""
        a, b = self.doorway[:2]
        w = Wall(self.m, a, b, self.mats)
        z0, t = self.low + self.base, math.dist(a, self.doorway[2])
        if self.id == "s-305_481":
            for q in self.posts:
                top = z0 + 1.05
                self.m.box(self.xy(*q), self.u, (0.24, 0.24), z0, top, self.mats["pier"])
                self.m.box(self.xy(*q), self.u, (0.28, 0.28), top, top + 0.07, self.mats["trim"])
            lo, hi, foot, head = t - 0.36, t + 0.36, z0 + 0.67, z0 + 1.97
            out = -0.045 if self.fine > 1 else 0.047  # the leaf lies on the wall in the light build
            for k in range(1, 3):
                s = lo + (hi - lo) * k / 3
                w.flat(s - 0.014, s + 0.014, foot, head, "door", out)
            for k in range(1, 5):
                z = foot + (head - foot) * k / 5
                w.flat(lo, hi, z - 0.014, z + 0.014, "door", out)
        elif self.id == "s-300_490":
            z = z0 + 2.34
            w.slab(t - 0.96, t + 0.96, z, z + 0.36, 0.05, "trim")
            for k in range(7):  # raised lozenges
                s, h = t - 0.78 + 0.26 * k, z + 0.18
                ring = [(s, h - 0.12), (s + 0.11, h), (s, h + 0.12), (s - 0.11, h)]
                for (c, e), (d, f) in zip(ring, [*ring[1:], ring[0]], strict=True):
                    pts = [w.at(c, e, 0.052), w.at(d, f, 0.052), w.at(s, h, 0.1)]
                    self.m.poly(pts, self.mats["trim"])
        else:
            z = z0 + 2.28
            w.flat(t - 0.6, t + 0.6, z, z + 0.44, "trim", 0.03)
            w.flat(t - 0.49, t + 0.49, z + 0.05, z + 0.36, "glass", 0.04)

    def bay(self, spec):
        if spec["shape"] == "canted" and self.id == "s-300_490":  # shrubs hide its ground floor
            with self.m.inferred():
                super().bay(spec | {"floors": [1], "roof": "none"})
            super().bay(spec | {"floors": [2]})
            return
        if spec["shape"] != "square":
            super().bay(spec)
            return
        s = self.head
        lo, hi = self.extent[s]
        t = lo + (hi - lo) * spec["at"]
        p = self.owner(s, t, 2)
        a, b = p.side(s)
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        high, mid = self.storey(p), t - self.line(p, s)[0]
        z0 = self.low + self.base + high
        z1 = min(z0 + high - 0.1, self.low + p.low)
        pts = [(mid + q, out) for q, out in fore.outline("square", spec["wide"], spec["deep"])]
        for k, ((c, oc), (d, od)) in enumerate(zip(pts, pts[1:], strict=False)):
            f = Wall(self.m, w.at(c, 0, oc)[:2], w.at(d, 0, od)[:2], self.mats)
            at, kind, more = ROOMS[self.row["id"]] if k == 1 else [0.5, "sash", {}]
            sides.strip(f, z0, z1, [(f.len * at, kind, more)], self.look, self.fine)
            f.slab(-0.05, f.len + 0.05, z1 - 0.18, z1, 0.1, "trim", under=True)
        ring = [w.at(q, 0, out)[:2] for q, out in pts]
        self.m.prism(ring, z0 - 0.02, z0, self.mats["trim"], bottom=True)
        self.m.prism(ring, z1 - 0.05, z1 + 0.02, self.mats["trim"])


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
            if h.doorway and h.fine:
                h.fronting()
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
