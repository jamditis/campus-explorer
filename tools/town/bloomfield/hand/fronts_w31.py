"""Houses that the kit builds from their looks (looks/-3_-1.json), each with the one thing that a
look cannot say: brown timber strips up into the gables, a wide flight of steps in the middle of a
porch whose door is at the left, red frames round one double window, shutters beside a window in a
gable, a bow window of five equal panes. Seen in the street, 2020 and 2021; the door's place is
from a photograph of 1978-79. UNVERIFIED: all sizes, and where each timber strip runs."""

import math
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

TIMBER, FLIGHT, RED = "s-464_-124", "s-463_-159", "s-427_-45"
SHUTTERS, BOW = "s-454_-43", "s-394_-83"
IDS = (TIMBER, FLIGHT, RED, SHUTTERS, BOW)
HALF, OUT = 0.07, 0.025  # of a strip: half its width, how far it stands before the wall


class House(houses.House):
    """A house of the kit with the one thing more that its id asks for."""

    def set_doors(self, porches):
        super().set_doors(porches)
        if self.row["id"] == FLIGHT:  # the open bay and the steps follow the group, not the door
            lo, hi = self.extent[self.head]
            self.groups = [((lo + hi) / 2, 1.35)]

    def timbers(self, w, z0, z1, row):
        if self.row["id"] != TIMBER:
            super().timbers(w, z0, z1, row)
            return
        boxes = []
        for s, kind, more in row:
            wide, tall, sill, _ = sides.size(kind, more)
            boxes.append((s - wide / 2, s + wide / 2, z0 + sill, min(z0 + sill + tall, z1 - 0.16)))
        strips(self, w, lambda s: z0, lambda s: z1, boxes)

    def wall(self, p, s, ends, against, detail):
        super().wall(p, s, ends, against, detail)
        if self.row["id"] != TIMBER or not detail or p.kind == "flat":
            return
        (a, b), length = ends, math.dist(*ends)
        eaves = min(p.z(*a), p.z(*b))
        peak = max([p.z(*a), p.z(*b), *(p.z(*q) for q in [p.ridge(a, b)] if q)])
        if peak - eaves < 1.3 or length < 0.5:
            return
        spot = lambda t: tuple(c + (d - c) * t / length for c, d in zip(a, b, strict=True))  # noqa: E731
        foot = lambda t: self.low + max(eaves, against.z(*spot(t)) if against else eaves)  # noqa: E731
        name = self.name_of(s)
        lo, hi = self.extent[s]
        t0 = self.line(p, s)[0] + math.dist(p.side(s)[0], a)
        rows, boxes = (self.look.get("windows") or {}).get(name), []
        for at, _, more in sides.items(rows.get("attic", [])) if isinstance(rows, dict) else []:
            m, half, z = lo + (hi - lo) * at - t0, more["w"] / 2, self.low + eaves + more["sill"]
            if half < m < length - half:
                boxes.append((m - half, m + half, z, z + more["h"]))
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        strips(self, w, foot, lambda t: self.low + p.z(*spot(t)), boxes)

    def attic(self, w, name, t0, z, eaves, peak, s):
        kind, old = self.row["id"], w.mats
        if kind == RED and name == "front":
            red = looks.paint("#9c3a30")
            w.mats = old | {"casing": red, "frame": red}
        super().attic(w, name, t0, z, eaves, peak, s)
        w.mats = old
        if kind == SHUTTERS and name == "front" and peak - eaves > 1.3:
            lo, hi = self.extent[s]
            for at, _, more in sides.row_of(self.look, "front", "attic"):
                m, half = lo + (hi - lo) * at - t0, more["w"] / 2 + 0.12
                c = z + eaves + more["sill"]
                for q in (m - half - 0.42, m + half):
                    w.slab(q, q + 0.42, c - 0.05, c + more["h"] + 0.05, 0.05, "shutter")

    def bay(self, spec):
        if self.row["id"] == BOW:
            bow(self, spec)
        else:
            super().bay(spec)


def strips(h, w, foot, top, boxes):
    """Dark strips on the wall `w` between the heights `foot` and `top` (of a place along it), clear
    of the windows `boxes` [(from, to, sill, head)]: uprights a metre apart and by each window, a
    board along the foot and a few slanting ones."""
    m = h.m
    mat = looks.paint(h.look["timbers"]["color"], "wood")
    put = lambda *q: m.poly([w.at(s, z, OUT) for s, z in q], mat)  # noqa: E731
    beside = [t for a, b, *_ in boxes for t in (a - 0.2, b + 0.2) if HALF < t < w.len - HALF]
    n = max(1, round(w.len))
    grid = [min(max(w.len * k / n, HALF), w.len - HALF) for k in range(n + 1)]
    at = sorted(beside + [t for t in grid if all(abs(t - q) > 0.45 for q in beside)])
    for t in at:
        a, b = t - HALF, t + HALF
        runs = [(foot(a), foot(b), top(a), top(b))]
        for c, d, z0, z1 in boxes:
            if c - 0.12 < b and a < d + 0.12:  # over and under the window
                lo0, lo1, hi0, hi1 = runs.pop()
                runs = [(lo0, lo1, z0 - 0.12, z0 - 0.12), (z1 + 0.2, z1 + 0.2, hi0, hi1)]
        for lo0, lo1, hi0, hi1 in runs:
            if min(hi0 - lo0, hi1 - lo1) > 0.15:
                put((a, lo0), (b, lo1), (b, hi1), (a, hi0))
    for k, (a, b) in enumerate(zip(at, at[1:], strict=False)):
        if top((a + b) / 2) - foot((a + b) / 2) > 0.3:
            put((a, foot(a)), (b, foot(b)), (b, foot(b) + 0.16), (a, foot(a) + 0.16))
        rise = 1.25
        if k % 2 or not 0.6 < b - a < 1.4 or any(a < d and c < b for c, d, *_ in boxes):
            continue
        if min(top(a) - foot(a), top(b) - foot(b)) < rise + 0.3:
            continue
        way = 1 if (a + b) / 2 < w.len / 2 else -1  # they lean to the middle of the wall
        c, d = (a, b) if way > 0 else (b, a)
        ring = [(c, foot(c) + 0.1), (d, foot(d) + rise), (d, foot(d) + rise + 0.18),
                (c, foot(c) + 0.28)]  # fmt: skip
        put(*(ring if way > 0 else ring[::-1]))
    line = [w.len * k / 24 for k in range(25)]
    for a, b in zip(line, line[1:], strict=False):  # along the upper edge
        if min(top(a) - foot(a), top(b) - foot(b)) > 0.2:
            put((a, top(a) - 0.18), (b, top(b) - 0.18), (b, top(b)), (a, top(a)))


def bow(h, spec, n=5):
    """A round bay on the ground floor with `n` equal faces along a flat arc, a sash in each."""
    s = h.side_named(spec["side"])
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * spec["at"]
    p = h.owner(s, t, 1)
    a, b = p.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    mid, half, deep = t - h.line(p, s)[0], spec["wide"] / 2, spec["deep"]
    r = (half * half + deep * deep) / (2 * deep)
    turn = math.asin(half / r)
    pts = [(mid + r * math.sin(q), r * math.cos(q) - r + deep)
           for q in (turn * (2 * k / n - 1) for k in range(n + 1))]  # fmt: skip
    z0, z1 = h.low + h.base, h.low + min(h.base + h.storey(p) - 0.1, p.low)
    foot = min(h.ground(*h.xy(*e)) for e in (a, b)) - 0.3
    h.fronts.append([w.at(q, 0, o)[:2] for q, o in pts])
    for (c, oc), (d, od) in zip(pts, pts[1:], strict=False):
        f = Wall(h.m, w.at(c, 0, oc)[:2], w.at(d, 0, od)[:2], h.mats)
        row = [(f.len / 2, "sash", {"w": f.len - 0.3, "shutters": False})]
        sides.strip(f, z0, z1, row, h.look | {"heads": "none"}, h.fine)
        f.flat(0, f.len, foot, z0, "base")
        f.slab(-0.03, f.len + 0.03, z1 - 0.18, z1, 0.1, "trim")


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if h.doorway:
            if b["id"] == FLIGHT:  # the walk leads to the steps
                c, d, *_ = h.doorway
                h.doorway = [c, d, ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2)]
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
