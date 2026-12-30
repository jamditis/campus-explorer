"""Houses that the kit builds from their looks (looks/-3_-4.json), each with what a look cannot
say: brown casings with flat caps on stucco and a blind arch, a vent in a porch's gable and a tall
antenna, a door with nine panes under a hipped hood, a bay with windows in its slanted faces only.
Seen in the street, view of 2020. UNVERIFIED: all sizes, the antenna's form and the casings of the
windows at the sides and behind."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

CASED, VENTED, PANED, BAYED = "s-443_-552", "s-434_-531", "s-388_-521", "s-390_-501"
IDS = (CASED, VENTED, PANED, BAYED)


class House(houses.House):
    """A house of the kit with the parts of its own."""

    def row_on(self, p, s, name, floor, t0, length):
        row = super().row_on(p, s, name, floor, t0, length)
        if self.row["id"] == CASED and self.fine:
            with self.m.inferred(lambda mat: name != "front"):
                casings(self, p, s, floor, t0, row)
        return row

    def attic(self, w, name, t0, z, eaves, peak, s):
        super().attic(w, name, t0, z, eaves, peak, s)
        if self.row["id"] == CASED and name == "front":
            blind(self, w, t0, z + eaves, s)

    def bay(self, spec):
        if self.row["id"] == BAYED and spec.get("shape") != "square":
            slanted(self, spec)
        else:
            super().bay(spec)


def casings(h, p, s, floor, t0, row):
    """Brown boards beside each opening of a floor and a flat cap over it on two small brackets."""
    a, b = p.side(s)
    w, eaves = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), min(p.z(*a), p.z(*b))
    high = (eaves - h.base) / max(1, h.floors(p))
    for t, kind, more in row:
        wide, tall, sill, _ = sides.size(kind, more)
        mid, foot = t + t0 - h.line(p, s)[0], h.low + h.base + high * (floor - 1)
        lo, hi, half = foot + sill, foot + min(sill + tall, high - 0.16), wide / 2
        if not half < mid < w.len - half:
            continue
        for c, d in ((mid - half - 0.13, mid - half), (mid + half, mid + half + 0.13)):
            w.slab(c, d, lo, hi + 0.02, 0.04, "casing")
            w.slab(c + 0.02, d - 0.02, hi + 0.02, hi + 0.2, 0.1, "casing")
        w.flat(mid - half - 0.13, mid + half + 0.13, hi, hi + 0.2, "casing", 0.04)
        w.slab(mid - half - 0.2, mid + half + 0.2, hi + 0.2, hi + 0.28, 0.15, "casing")


def blind(h, w, t0, z, s):
    """The arch in the gable closed with the wall's own stucco."""
    lo, hi = h.extent[s]
    at, _, more = sides.row_of(h.look, "front", "attic")[0]
    mid, r = lo + (hi - lo) * at - t0, more["w"] / 2
    if not r < mid < w.len - r:  # the front of a wing behind this gable
        return
    foot = z + more["sill"]
    spring = foot + more["h"] - r
    turn = [math.pi * k / 10 for k in range(11)]
    head = [(mid + r * math.cos(t), spring + r * math.sin(t)) for t in turn]
    h.m.poly([w.at(q, v, 0.035) for q, v in [(mid - r, foot), (mid + r, foot), *head]],
             h.mats["wall"])  # fmt: skip


def vent(w, s, z, r=0.2):
    """A small round vent: a dark disc with laths in a white ring."""
    turn = [math.tau * k / 12 for k in range(12)]
    w.m.poly([w.at(s + r * math.cos(t), z + r * math.sin(t), 0.02) for t in turn], w.mats["iron"])
    sides.ring(w, s, z, r, 0.07, "trim", math.tau, 12)
    for k in (-1, 0, 1):
        half = math.sqrt(r * r - (k * r / 2) ** 2)
        w.flat(s - half, s + half, z + k * r / 2 - 0.025, z + k * r / 2 + 0.025, "trim", 0.03)


def vented(h):
    """The vent in the gable of the front porch, and a mast beside the chimney."""
    p = max(h.parts, key=lambda q: q.x1)  # its front porch, also where the road is cut short
    a, b = (list(q) for q in p.side(h.head, inset=False))
    k, way = (1, fore.OUT[h.head][1]) if h.head in "sn" else (0, fore.OUT[h.head][0])
    for q in (a, b):  # the face of the gable stands in from the eaves
        q[k] -= way * 0.25
    mid = p.ridge(a, b)
    if not mid:  # the square beside it, built alone, has too little of the street to know the front
        return
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    vent(w, w.len / 2, h.low + (p.low + p.z(*mid)) / 2 - 0.08, 0.17)
    x, y, top = h.look["chimneys"][0]
    mast, foot = looks.paint("#8d9194", "metal"), h.low + top
    c = h.xy(x + 0.36, y)
    h.m.box(c, h.u, (0.025, 0.025), foot - 1.0, foot + 2.6, mast)
    h.m.box(c, h.v, (0.02, 0.75), foot + 2.45, foot + 2.49, mast, bottom=True)
    for k, half in enumerate((0.42, 0.36, 0.3, 0.24)):  # its cross bars
        q = h.xy(x + 0.36 - 0.6 + 0.4 * k, y)
        h.m.box(q, h.v, (0.015, half), foot + 2.49, foot + 2.52, mast, bottom=True)
    h.m.box(c, h.u, (0.7, 0.02), foot + 2.45, foot + 2.49, mast, bottom=True)


def paned(h, half=1.05, deep=1.15, rise=0.6):
    """Nine panes in the front door and a small grey hipped hood over it."""
    s = h.head
    t = next(iter(h.doors.values()))
    p = h.owner(s, t, 1)
    a, b = p.side(s)
    w, mid, z = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, s)[0], h.low + h.base
    wide, tall, *_ = sides.size("door", {})
    light = next(q for _, kind, q in sides.row_of(h.look, "front", 1) if kind == "door")["light"]
    c, d = mid - wide / 2 + 0.13, mid + wide / 2 - 0.13
    lo, hi = z + max(0.15, tall * (1 - light)), z + tall - 0.13
    for k in (1, 2):
        q, v = c + (d - c) * k / 3, lo + (hi - lo) * k / 3
        w.flat(q - 0.02, q + 0.02, lo, hi, "door", -0.11)
        w.flat(c, d, v - 0.02, v + 0.02, "door", -0.11)
    roof, put, z = looks.paint("#55585c", "shingle"), h.m.poly, z + 2.45
    w.slab(mid - half, mid + half, z - 0.14, z, deep, "trim")
    low = [(mid - half - 0.06, 0), (mid - half - 0.06, deep + 0.06),
           (mid + half + 0.06, deep + 0.06), (mid + half + 0.06, 0)]  # fmt: skip
    e = [w.at(q, z, o) for q, o in low]
    u, v = (w.at(mid + k * 0.3, z + rise, 0) for k in (-1, 1))
    put([e[0], e[1], u], roof)
    put([e[1], e[2], v, u], roof)
    put([e[2], e[3], v], roof)
    put(e, looks.paint("#f1f0ea"))
    for q in (mid - half + 0.05, mid + half - 0.13):
        fore.bracket(w, q, z - 0.14, deep * 0.7)


def slanted(h, spec):
    """A canted bay of two storeys with one window in each slanted face and none in the middle."""
    s = h.side_named(spec.get("side", "front"))
    lo, hi = h.extent[s]
    t, floors = lo + (hi - lo) * spec["at"], spec["floors"]
    p = h.owner(s, t, max(floors))
    a, b = p.side(s)
    w, mid = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, s)[0]
    z0, step = h.low + h.base, h.storey(p)
    z1 = min(z0 + step * max(floors) - 0.1, h.low + p.low)
    pts = [(mid + q, o) for q, o in fore.outline("canted", spec["wide"], spec["deep"])]
    foot = min(h.ground(*h.xy(*q)) for q in (a, b)) - 0.3
    tall = (z1 - z0) / len(floors)
    for n, ((q, o), (r, e)) in enumerate(zip(pts, pts[1:], strict=False)):
        f = Wall(h.m, w.at(q, 0, o)[:2], w.at(r, 0, e)[:2], h.mats)
        row = [] if n == 1 else [(f.len / 2, "sash", {"w": min(0.8, f.len - 0.4)})]
        for k in range(len(floors)):
            sides.strip(f, z0 + tall * k, z0 + tall * (k + 1), row, h.look, h.fine)
        f.flat(0, f.len, foot, z0, "base")
        f.slab(-0.05, f.len + 0.05, z1 - 0.18, z1, 0.1, "trim")
    over = [(mid + (q - mid) * 1.08, o + 0.12 if o else 0) for q, o in pts]
    for (q, o), (r, e) in zip(over, over[1:], strict=False):
        c, d = (min(max(k, mid - 0.5), mid + 0.5) for k in (r, q))
        top = [w.at(c, z1 + 0.6, 0), w.at(d, z1 + 0.6, 0)]
        h.m.poly([w.at(q, z1, o), w.at(r, z1, e), *(top if c != d else top[:1])], h.mats["roof"])
    half = spec["wide"] / 2
    box = ((mid - half, 0), (mid + half, 0), (mid + half, 1.0), (mid - half, 1.0))
    h.fronts.append([w.at(q, 0, o)[:2] for q, o in box])


MADE = {VENTED: vented, PANED: paned}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in (q for q in p.d["buildings"] if q["id"] in IDS):
        known = table[b["id"]]
        mats = looks.home_mats(b, known)
        if b["id"] == CASED:  # tan from above
            mats["chimney"] = looks.material("brick", "#b39a78")
        h = House(m, b, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if detail and b["id"] in MADE:
            MADE[b["id"]](h)
        if h.doorway:  # the walk to its door, as for the kit's houses
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
