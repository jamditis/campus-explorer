"""Houses at Oak and Beach Streets with small things that the kit does not draw: the kit's houses
from their looks (looks/2_1.json) and
- WALK: the red brick walk to a door, which the kit lays in concrete,
- CHIMNEYS: chimneys that are not of red brick,
- SHUTTERS: shutters beside the windows of a wide dormer,
- BOXES: flower boxes under the windows of dormers,
- SILLS: flower boxes under windows of the front's first floor,
- TERRACE: an iron rail round the flat roof of a front part, and a black stair on the west wall
  from the low roof up to the attic,
- GARAGES: garages of the house whose doors stand on the drive while the house has steps.
Seen in the street, views of 2020 and 2025. UNVERIFIED: the width of the walk and its course, the
sizes of boxes, shutters, rail and stair, the colour of the boxes of s332_245."""

import math
from pathlib import Path

import build as town
import fittings
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

WALK, TERRACE = "s367_244", "s373_171"
CHIMNEYS = {"s366_229": "#8d8d8a", "s333_210": "#b98f74", TERRACE: "#6f4a3a"}
SHUTTERS = {WALK, "s339_302"}
BOXES = {"s333_210": "#c4703a"}
# the colour, whether it is known, and the windows by their `at` in the look
SILLS = {"s374_287": ("#262728", True, (0.84,)), "s332_245": ("#97a2aa", False, (0.17, 0.48))}
IDS = {WALK, TERRACE, "s339_302", "s330_170", *CHIMNEYS, *SILLS}
RED = looks.material("brick", "#8b4a3b")
REACH = 24.0
DECK = (0.12, 13.68, 0.12, 2.9, 4.0)  # the terrace of TERRACE in its frame, and its height
STAIR = (3.15, 13.15, 3.95, 5.95)  # its wall: x and the north end; its foot and its landing
DRIVE = 0.15  # the floor of a garage on the drive
GARAGES = {TERRACE: 14.0, "s330_170": 10.0}  # from here on the frame's x is one


class House(houses.House):
    """The kit's house with what its street shows beside it."""

    def dormer(self, d, spec=None):
        super().dormer(d, spec)
        name = self.row["id"]
        x0, x1, y0, y1, s, top = d
        if s != self.head or not spec or not (name in SHUTTERS or name in BOXES):
            return
        ends = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)),
                "n": ((x1, y1), (x0, y1)), "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip
        w = Wall(self.m, self.xy(*ends[0]), self.xy(*ends[1]), self.mats)
        n, steep = spec.get("windows") or 1, spec.get("roof", "gable") in ("gable", "hip")
        each = min(0.9, (w.len - 0.4) / n - 0.2)  # as the kit sets them (houses.py)
        half = (n * each + (n - 1) * 0.25) / 2 + 0.11
        head = self.low + (top - w.len * 0.3 if steep else top - 0.35) - 0.12
        p = self.owner(s, self.line(self.main, s)[0] + 0.1, 1)
        foot = max(self.low + min(p.z(*ends[0]), p.z(*ends[1])) + 0.2, head - 1.3)
        if name in SHUTTERS:
            for a in (w.len / 2 - half - 0.4, w.len / 2 + half):
                w.slab(a, a + 0.4, foot - 0.03, head + 0.03, 0.05, "shutter")
        if name in BOXES:
            w.mats = self.mats | {"box": looks.paint(BOXES[name])}
            w.slab(w.len / 2 - half, w.len / 2 + half, foot - 0.24, foot - 0.02, 0.24, "box",
                   under=True)  # fmt: skip

    def walls(self, p, *more):
        base = self.base
        if p.x0 >= GARAGES.get(self.row["id"], 99):
            self.base = DRIVE
        super().walls(p, *more)
        self.base = base

    def wall(self, p, s, ends, against, detail):
        super().wall(p, s, ends, against, detail)
        if s != self.head or against or self.row["id"] not in SILLS:
            return
        colour, known, places = SILLS[self.row["id"]]
        w = Wall(self.m, self.xy(*ends[0]), self.xy(*ends[1]), self.mats)
        w.mats = self.mats | {"box": looks.paint(colour)}
        t0, (lo, hi) = self.line(p, s)[0] + math.dist(p.side(s)[0], ends[0]), self.extent[s]
        spots = [lo + (hi - lo) * at - t0 for at in places]
        with self.m.inferred(lambda mat: not known):
            for t, kind, more in self.row_on(p, s, "front", 1, t0, w.len):
                if min(abs(t - q) for q in spots) < 0.01:
                    wide, _, sill, _ = sides.size(kind, more)
                    top, half = self.low + self.base + sill - 0.11, wide / 2 + 0.11
                    w.slab(t - half, t + half, top - 0.24, top, 0.24, "box", under=True)


def walk(m, p, h, wide):
    """Brick over the walk from the steps of a kit's house straight out to the pavement."""
    a, b, door = h.doorway[:3]
    d = math.dist(a, b)
    out = (b[1] - a[1]) / d, (a[0] - b[0]) / d
    ray = LineString([door, (door[0] + out[0] * REACH, door[1] + out[1] * REACH)])
    pave = p.laid.get("pave") or p.shape("pave")
    hit = ray.intersection(pave)
    if hit.is_empty:
        return
    end = ray.interpolate(Point(door).distance(hit) + 0.6)  # the near side of the street
    strip = LineString([door, end]).buffer(wide / 2, cap_style="flat")
    strip = strip.difference(unary_union([pave, *(Polygon(q).buffer(0) for q in h.fronts)]))
    strip = strip.segmentize(0.8)  # it follows the ground
    for g in getattr(strip, "geoms", [strip]):
        if g.area > 0.1:
            town.lay(m, g, RED, lambda x, y: p.z(x, y) + 0.025, p.up)


def terrace(h):
    """An iron rail along the open edges of a flat roof."""
    x0, x1, y0, y1, z = DECK
    iron, z = h.mats["iron"], h.low + z
    for a, b in (((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1))):
        long, mid = math.dist(a, b), h.xy((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        along = h.u if a[1] == b[1] else h.v
        for lo, hi in ((0.1, 0.14), (0.9, 0.95)):
            h.m.box(mid, along, (long / 2, 0.02), z + lo, z + hi, iron, bottom=True)
        n = round(long / 0.2)
        for k in range(n + 1):
            q = h.xy(*(a[i] + (b[i] - a[i]) * k / n for i in (0, 1)))
            stout = 0.025 if k % 8 == 0 or k == n else 0.009
            h.m.box(q, along, (stout, stout), z - 0.05, z + 0.92, iron)


def stair(h):
    """A flight along the wall from the low roof to a landing under the eaves, on brackets."""
    x, y, low, high = STAIR
    w = Wall(h.m, h.xy(x, y), h.xy(x, 3.35), h.mats)
    low, high, foot, head, end, deep = h.low + low, h.low + high, 9.2, 5.9, 4.4, 1.0
    fittings.stair(w, foot, head, low, high, deep)
    w.slab(end, head, high, high + 0.07, deep, "iron")
    for s in (end, head - 0.05):  # a slanting bracket down to the wall
        ring = [w.at(s, high - 0.8, 0), w.at(s, high, deep), w.at(s, high, deep - 0.1),
                w.at(s, high - 0.68, 0)]  # fmt: skip
        h.m.poly(ring, h.mats["iron"])
        h.m.poly(ring[::-1], h.mats["iron"])
    w.slab(end, head, high + 0.92, high + 0.96, deep, "iron", back=deep - 0.04)
    w.slab(end, end + 0.04, high + 0.92, high + 0.96, deep, "iron")
    for k in range(6):
        s = end + (head - end - 0.03) * k / 5
        w.slab(s, s + 0.03, high, high + 0.93, deep, "iron", back=deep - 0.03)
    o = deep * 0.86
    bar = [w.at(foot, low + 0.95, o), w.at(head, high + 0.95, o), w.at(head, high + 0.99, o),
           w.at(foot, low + 0.99, o)]  # fmt: skip
    h.m.poly(bar, h.mats["iron"])
    h.m.poly(bar[::-1], h.mats["iron"])
    for k in range(9):
        s, z = foot + (head - foot) * k / 8, low + (high - low) * k / 8
        w.slab(s - 0.015, s + 0.015, z, z + 0.97, o + 0.015, "iron", back=o - 0.015)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        name = b["id"]
        if name not in IDS:
            continue
        known = table[name]
        b = looks.shaped(b, known)
        mats = looks.home_mats(b, known)
        if name in CHIMNEYS:
            mats["chimney"] = looks.material("brick", CHIMNEYS[name])
        h = House(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
        if h.doorway:
            p.homes.append((name, *h.doorway))
        p.fronts += h.fronts
        if name == TERRACE:
            terrace(h)
            stair(h)
        if name == WALK:
            with m.inferred():
                walk(m, p, h, 1.3)
