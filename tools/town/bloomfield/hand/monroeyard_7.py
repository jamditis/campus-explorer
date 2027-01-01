"""The two ranges of garages behind Monroe Place, with the paved yard between them that the 2020
aerial shows: the kit's building as its look says it (looks/1_-1.json), and the rows of doors on
their long walls. Two rows look into the yard, which a look cannot say (it reaches only the
outermost wall of a side). The outer one of the east range faces the car park and was seen from
Liberty Street (view of 2025). And the house on Liberty Street with a garage under its wing,
whose door goes down to the drive: the kit sets it on the house's foundation. UNVERIFIED: how
many doors there are, and which of them stand open."""

from pathlib import Path

import houseparts
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

ID = "s325_-56"
IDS = {"786603388"}
GABLES = (5.0, 7.9, 19.4)  # the middles of the doors on the north, by x of the frame
# The long walls with doors: side of the frame, x. The first faces the car park and Liberty Street,
# the others the yard.
YARD = [("w", 0.0), ("e", 6.5), ("w", 16.2)]
WIDE, HIGH, EACH = 2.4, 2.1, 2.85


class Garage(houses.House):
    """A house that keeps its garage doors for later: [(wall, middle)]."""

    def row_on(self, p, s, name, floor, t0, length):
        row = super().row_on(p, s, name, floor, t0, length)
        a, b = p.side(s)
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        self.drives += [(w, t0 - self.line(p, s)[0] + r[0]) for r in row if r[1] == "garage"]
        return [r for r in row if r[1] != "garage"]


def garages(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        row = looks.shaped(b, known)
        h = Garage(
            m, row, looks.home_mats(row, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        h.drives = []
        with m.inferred(looks.guessed(row, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            for w, s in h.drives:
                door(w, s, p)
            if b["id"] == "786603388":
                greige(h, known)


def greige(h, known):
    """The boards of floor 1 to the right of the door; the left half has brick (seen in the street,
    October 2026)."""
    lo, hi = h.extent[h.head]
    p = h.owner(h.head, lo + 0.8 * (hi - lo), 1)
    a, b = p.side(h.head)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"boards": looks.material("siding", "#b9b0a0")})
    t0, each, holes = h.line(p, h.head)[0], (h.main.low - h.base) / 2, []
    for at, kind, *more in known["windows"]["front"]["1"]:
        wide, high, sill, _ = sides.size(kind, more[0] if more else {})
        s = lo + (hi - lo) * at - t0
        sill = 0.0 if kind == "door" else sill
        z = h.low + h.base + sill
        holes.append((s - wide / 2 - 0.13, s + wide / 2 + 0.13, z - 0.14, z + high + 0.16))
    door_at = lo + (hi - lo) * 0.54 - t0
    houseparts.coat(w, door_at, w.len, h.low + h.base, h.low + h.base + each, holes, "boards")


def build(m, p):
    garages(m, p)
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:  # a part of the town without it (square.py)
        return
    known = looks.table(Path(__file__).parents[1])[ID]
    h = houses.House(m, b, looks.home_mats(b, known), p.z)
    with m.inferred():
        h.build(p.own.detail(Point(b["at"])))
        for q in h.solids:
            for s in ("s", "e", "w"):
                (ax, ay), (cx, cy) = q.side(s)
                w = Wall(m, h.xy(ax, ay), h.xy(cx, cy), h.mats)
                if s == "s":
                    for x in GABLES:
                        if ay < 1 and ax + 1 < x < cx - 1:
                            door(w, x - ax, p)
                elif any(s == t and abs(ax - x) < 0.4 for t, x in YARD):
                    n = int((w.len - 0.6) / EACH)
                    for k in range(n):
                        door(w, w.len * (k + 0.5) / n, p, k % 4 == 1)


def door(w, s, p, up=False):
    """A door of four boards with its casing, from the ground up; `up`: it stands open, and one sees
    the brown inside (seen in the street, view of 2025; which of them is not known)."""
    w.mats = w.mats | {"inside": looks.paint("#4d3b2e")}
    a, b = s - WIDE / 2, s + WIDE / 2
    z = max(p.z(*w.at(t, 0, 0.3)[:2]) for t in (a, b))
    w.flat(a, b, z - 0.15, z + HIGH, "inside" if up else "garage", 0.03)
    for k in range(1, 1 if up else 4):
        w.flat(a, b, z + HIGH * k / 4 - 0.015, z + HIGH * k / 4 + 0.015, "frame", 0.04)
    for c, d, z0, z1 in ((a - 0.1, a, z - 0.15, z + HIGH), (b, b + 0.1, z - 0.15, z + HIGH),
                         (a - 0.1, b + 0.1, z + HIGH, z + HIGH + 0.12)):  # fmt: skip
        w.flat(c, d, z0, z1, "trim", 0.05)
