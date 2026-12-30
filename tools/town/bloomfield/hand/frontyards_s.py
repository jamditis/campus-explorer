"""Four houses of Belleville Avenue and Spruce Street: the kit's houses from their looks
(looks/1_2.json, looks/2_2.json), with what stands before them as it was seen in the street and a
look cannot say: stairs in two flights (STAIRS), an iron fence with all its bars before a hedge with
leaves (IRON), a closed front without shutters whose door has an oval glass (OVAL), wooden steps and
a large evergreen (WOODEN). UNVERIFIED: the sizes of all of it, the rails of the wooden steps, how
far the hedges stand from the walls, and which kind of evergreen."""

import math
from contextlib import contextmanager
from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon

STAIRS, IRON, OVAL, WOODEN = "s304_328", "s290_327", "s420_415", "s456_399"
IDS = {STAIRS, IRON, OVAL, WOODEN}
EVERGREEN = (442.2, 397.0)  # the tree of the scan before WOODEN, 13.7 m high
FRONT = Polygon([(286.4, 335.8), (295.7, 335.2), (295.4, 330.4), (286.1, 331.0)])  # before IRON
WOOD = ("wood", "trim_8a7257", "#8a7257")


class Yard(houses.House):
    def solid(self, colour, kind):
        return garden.HEDGE if kind == "hedge" else super().solid(colour, kind)

    @contextmanager
    def painted(self, spec):
        with super().painted(spec):
            if spec and spec.get("kind") == "enclosed":
                self.mats = {k: v for k, v in self.mats.items() if k != "shutter"}
            yield


def spot(h, t, d):
    """The place `d` metres before the wall at `t` of the front, in the house's frame, and the
    wall's own line."""
    s, p = h.head, h.owner(h.head, t, 1)
    face, away, sign = h.wall_line(p, s), fore.OUT[s], h.sign(s)
    return (sign * t, face + away[1] * d) if s in "sn" else (face + away[0] * d, sign * t)


def last_posts(h, q):
    """The posts where the fence ends at the gate and at its far end; the kit's runs begin with a
    post and end without one."""
    lo, hi = h.extent[h.head]
    mat, d = h.solid(q["color"], q["kind"]), q["out"]
    base = spot(h, (lo + hi) / 2, d)  # its line is measured from the wall in the front's middle
    for t in (lo + (hi - lo) * q["gate"] - 0.7, hi + q.get("over", 1.5)):
        at = (h.sign(h.head) * t, base[1]) if h.head in "sn" else (base[0], h.sign(h.head) * t)
        c = h.xy(*at)
        z = h.ground(*c)
        h.m.box(c, h.u, (0.04, 0.04), z - 0.2, z + q["high"], mat)


def landing(h, deep, tread=0.3, rest=1.2):
    """Two flights before the door in place of the kit's one, which they cover: as many low steps
    above a landing as below it."""
    t, along = h.groups[0][0], h.u if h.head in "sn" else h.v
    drop = h.low + h.base - h.ground(*h.xy(*spot(h, t, deep + 0.9)))
    half = max(3, math.ceil(drop / 2 / 0.17))  # the rises of one flight
    d = deep
    for k in range(1, 2 * half):
        long = rest if k == half else tread
        c = h.xy(*spot(h, t, d + long / 2))
        h.m.box(c, along, (0.8, long / 2), h.ground(*c) - 0.2,
                h.low + h.base - k * drop / (2 * half), h.mats["floor"])  # fmt: skip
        d += long


def rails(h, deep, half):
    """A slanted rail on both sides of the wooden steps, on a post at their foot."""
    t, trim, along = h.groups[0][0], h.mats["trim"], h.u if h.head in "sn" else h.v
    far = deep + 0.95
    z0, z1 = h.low + h.base, h.ground(*h.xy(*spot(h, t, far)))
    for e in (-half, half):
        a, b = (h.xy(*spot(h, t + e, d)) for d in (deep - 0.05, far))
        h.m.box(a, along, (0.045, 0.045), z0 - 0.1, z0 + 0.95, trim)
        h.m.box(b, along, (0.045, 0.045), z1 - 0.2, z1 + 0.95, trim)
        for up in (0.82, 0.4):
            w = Wall(h.m, a, b, h.mats)
            for out in (0.03, -0.03):
                r = [w.at(0, z0 + up, out), w.at(w.len, z1 + up, out),
                     w.at(w.len, z1 + up + 0.08, out), w.at(0, z0 + up + 0.08, out)]  # fmt: skip
                h.m.poly(r if out > 0 else r[::-1], trim)
            top = ((0, z0, 0.03), (w.len, z1, 0.03), (w.len, z1, -0.03), (0, z0, -0.03))
            h.m.poly([w.at(s, z + up + 0.08, out) for s, z, out in top], trim)


def oval(h):
    """The door of the closed front, which looks to the east of the plan's frame: a leaf with an
    oval glass in a white ring."""
    front = next(q for q in h.parts if q not in h.solids)
    t, c = h.groups[0][0], h.v
    x, y = h.xy(front.x1 - 0.25, t)
    w = Wall(h.m, (x - c[0], y - c[1]), (x + c[0], y + c[1]), h.mats)
    z = h.low + h.base
    w.flat(0.53, 1.47, z + 0.02, z + 2.07, "door", 0.05)  # over the kit's own leaf
    for r, high, mat, off in ((0.29, 0.68, "trim", 0.06), (0.23, 0.62, "glass", 0.07)):
        ring = [(1 + r * math.cos(math.tau * j / 20), z + 1.2 + high * math.sin(math.tau * j / 20))
                for j in range(20)]  # fmt: skip
        h.m.poly([w.at(*q, off) for q in ring], h.mats[mat])


def green():
    """The front yard of IRON is lawn up to the walls: the scan's front stands further out than the
    look's, and the plan has no ground under it."""
    return FRONT


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        b = looks.shaped(b, known)
        mats = looks.home_mats(b, known)
        if b["id"] == WOODEN:
            mats["floor"] = WOOD
        h = Yard(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        fences = h.look.pop("fences", [])
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        deep = known["porches"][0].get("deep", 1.2)
        with m.inferred():
            h.fine = 2  # the bars of the fence show from the walk
            for q in fences:
                fore.fence(h, q, h.side_named(q["side"]))
                if q["kind"] == "iron":
                    last_posts(h, q)
            if b["id"] == STAIRS:
                landing(h, deep)
            elif b["id"] == OVAL:
                oval(h)
            elif b["id"] == WOODEN:
                rails(h, deep, 0.75)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
    kind = p.d["kinds"].index("NorwaySpruce") if "NorwaySpruce" in p.d["kinds"] else None
    for t in p.d["trees"] if kind is not None else ():
        if math.dist(t[:2], EVERGREEN) < 1.5:
            t[4] = kind
