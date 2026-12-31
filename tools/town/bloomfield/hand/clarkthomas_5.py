"""The house s-414_-43, whose look stands in looks/-3_-1.json: the Glen Ridge nomination of 1978-80
gives it a recessed corner porch with round-arched openings, which a look cannot say. In the street
(view of 2020) a front gambrel with a bay under it stands at the left, so the porch is put at the
right. UNVERIFIED: that corner, how deep the porch is, how many arches it has, its door and its
window.

`BANK` are two outlines on the edge of the railway's bank, 2 m wide. The aerial shows no building
there, only the bank, so nothing is drawn for them."""

import json
import math
from pathlib import Path

import build as town
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

BANK, CORNER = ("s-368_-70", "s-379_-44"), "s-414_-43"
IDS = (*BANK, CORNER)
PLACE = Path(__file__).parent.parent


def footprint():
    """The ground under the walls; the lawn goes on in the corner between two wings."""
    rows = json.loads((PLACE / "plan.json").read_text())["buildings"]
    return unary_union([town.footprint(b) for b in rows if b["id"] == CORNER])


class Recess(houses.House):
    """A house with an open porch cut out of the ground floor at its front right corner, behind two
    arches at the front and one at the side. Its front looks along -x of its own frame."""

    DEEP, WIDE, THICK, CEILING = 2.55, 3.9, 0.22, 3.4  # metres; the ceiling over the ground
    ARCH, HEAD, SILL = 1.4, 2.6, 0.75  # wide, high over the floor, the low wall under two of them

    def hiding(self, p, s):
        """The front stays one wall, whatever part lies in its plane: the porch is cut out of it."""
        return () if p is self.main else super().hiding(p, s)

    def wall(self, p, s, ends, against, detail):
        if p is not self.main:  # the cross gable begins on the roof, not in the porch under it
            return super().wall(p, s, ends, against or (self.main if p.low > 5 else None), detail)
        (ax, ay), (bx, by) = ends
        if s == "w":
            cut = (bx, by + self.WIDE)
            if ay <= cut[1]:  # a piece of the front beside another wing
                raise ValueError("the porch needs one wall as wide as itself")
            self.arcade(p, cut, ends[1])
            self.room(bx, by + self.WIDE, detail)
            return super().wall(p, s, [ends[0], cut], against, detail)
        if s == "s":
            cut = (ax + self.DEEP, ay)
            self.arcade(p, ends[0], cut)
            return super().wall(p, s, [cut, ends[1]], against, detail)
        return super().wall(p, s, ends, against, detail)

    def arcade(self, p, a, b):
        """The outer wall of the porch from `a` to `b` up to the roof, with its arches."""
        w, z, t, front = (
            Wall(self.m, self.xy(*a), self.xy(*b), self.mats),
            self.low,
            self.THICK,
            a[0] == b[0],
        )
        floor, ceiling = z + self.base, z + self.CEILING
        w.flat(0, w.len, min(self.ground(*self.xy(*e)) for e in (a, b)) - 0.3, floor, "base")
        way = a[1] + next(iter(self.doors.values()))  # the arch before the door
        mids = [way - 1.8, way] if front else [w.len / 2]
        top = z + min(p.z(*a), p.z(*b))
        w.flat(0, w.len, ceiling, top, "wall")
        if not front:  # the gable over it
            line = [q for q in (a, *p.knees(a, b), b) if z + p.z(*q) > top + 0.02]
            self.m.poly(
                [
                    self.pt(*a, top - z),
                    self.pt(*b, top - z),
                    # fmt: skip
                    *(self.pt(*q, p.z(*q)) for q in reversed(line)),
                ],
                self.mats["wall"],
            )
        r, spring = self.ARCH / 2, floor + self.HEAD - self.ARCH / 2
        turn = [math.pi * k / 12 for k in range(13)]
        lo, hi = (0.0, w.len - t) if front else (t, w.len)  # of the inner face
        for out, first, last in ((0.0, 0.0, w.len), (-t, lo, hi)):
            put = lambda mat, *q, o=out: self.m.poly(  # noqa: E731
                [w.at(*e, o) for e in (q if o == 0 else q[::-1])], self.mats[mat]
            )
            at = first
            for c in mids:
                put("wall", (at, floor), (c - r, floor), (c - r, ceiling), (at, ceiling))
                at = c + r
                arc = [(c + r * math.cos(k), spring + r * math.sin(k)) for k in turn]
                for e, f in zip(arc, arc[1:], strict=False):
                    put("wall", e, (e[0], ceiling), (f[0], ceiling), f)
                if c != way or not front:
                    put(
                        "wall",
                        (c - r, floor),
                        (c + r, floor),
                        (c + r, floor + self.SILL),
                        (c - r, floor + self.SILL),
                    )
            put("wall", (at, floor), (last, floor), (last, ceiling), (at, ceiling))
        for c in mids:
            foot = floor if front and c == way else floor + self.SILL
            line = [
                (c + r, foot),
                *((c + r * math.cos(k), spring + r * math.sin(k)) for k in turn),
                (c - r, foot),
            ]
            for e, f in zip(line, line[1:], strict=False):  # the reveals
                self.m.poly([w.at(*e), w.at(*e, -t), w.at(*f, -t), w.at(*f)], self.mats["trim"])
            sides.ring(w, c, spring, r, 0.13, "trim")
            for q in (c - r - 0.13, c + r):
                w.flat(q, q + 0.13, foot, spring, "trim", 0.03)
            if foot > floor:
                w.slab(c - r - 0.13, c + r + 0.13, foot - 0.08, foot, 0.07, "trim", back=-t - 0.03)
        if front:
            ends = [self.xy(a[0], self.main.side("w")[0][1]), w.at(w.len, 0)[:2]]
            self.doorway = [*ends, w.at(way, 0)[:2]]

    def room(self, x, y, detail):
        """The porch behind the arches: floor, ceiling, the wall with the door and the one
        beside it."""
        x1, y0, base, high = x + self.DEEP, y - self.WIDE, self.base, self.CEILING
        ring = [(x, y0), (x1, y0), (x1, y), (x, y)]
        self.face([(*q, base) for q in ring], "floor")
        self.face([(*q, high) for q in ring[::-1]], "trim")
        back = Wall(self.m, self.xy(x1, y), self.xy(x1, y0), self.mats)
        door = y + next(iter(self.doors.values()))
        row = [(door - 1.75, "sash", {}), (door, "door", {"light": 0.5})]
        sides.strip(back, self.low + base, self.low + high, row, self.look, detail)
        beside = Wall(self.m, self.xy(x, y), self.xy(x1, y), self.mats)
        beside.flat(0, beside.len, self.low + base, self.low + high, "wall")


def build(m, p):
    b = next((b for b in p.d["buildings"] if b["id"] == CORNER), None)
    if not b:  # a build of another square
        return
    known, road = json.loads((PLACE / "looks" / "-3_-1.json").read_text())[CORNER], p.shape("road")
    h = Recess(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0]).buffer(0)))
    p.homes.append((CORNER, *h.doorway))
    p.fronts += h.fronts
