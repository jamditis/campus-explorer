"""Houses that the kit builds from their looks (looks/-3_-2.json), each with the one thing that a
look cannot say: closed blue panels on the upper porch only, a wide flight of steps, steps at the
left of a porch with the door in its middle, brick piers up to the roof, one brick pier among white
posts, white lattice under a porch with dark rails at its steps, one arch over a triple window,
pointed dormers, a ramp, flower boxes. Seen in the street, 2021 to 2026. UNVERIFIED: all sizes; at
which corner the brick pier stands; on which floor the flower boxes hang; how long the ramp is, from
which end it comes and the side door that it leads to."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

PANELS, WIDE, PIERS, CORNER = "s-378_-286", "s-463_-187", "s-463_-267", "s-375_-252"
ASIDE = "s-376_-271"
LATTICE, ARCH, POINTED = "s-363_-161", "s-418_-234", "s-462_-173"
RAMP, BOXES = "s-424_-309", "s-419_-262"
IDS = (ASIDE, PANELS, WIDE, PIERS, CORNER, LATTICE, ARCH, POINTED, RAMP, BOXES)
SURE = (PANELS, PIERS, WIDE)  # what is made here the notes say in full, but for its size
BACK = {"s": "n", "n": "s", "e": "w", "w": "e"}


class House(houses.House):
    """A house of the kit; one with a wide way in, one with dormers of its own."""

    def set_doors(self, porches):
        super().set_doors(porches)
        if self.row["id"] == WIDE:  # the steps and the bay before them follow the group's width
            self.groups = [(t, 1.55) for t, _ in self.groups]
        if self.row["id"] == ASIDE:
            self.aside(porches)

    def aside(self, porches):
        """The steps and the walk lie left in the porch, not before the door; none at its piece
        round the corner."""
        s = self.head
        p = max(porches, key=lambda q: fore.OUT[s][0] * q.x1 + fore.OUT[s][1] * q.y1)
        for q in porches:
            q.piece = "" if q is p else "side"
        lo, hi = sorted(self.sign(s) * k for k in ((p.x0, p.x1) if s in "sn" else (p.y0, p.y1)))
        t, wall = lo + (hi - lo) * 0.17, self.wall_line(self.main, s)
        self.groups = [(t, fore.FREE)]
        t *= self.sign(s)
        self.way = self.xy(*((t, wall) if s in "sn" else (wall, t)))

    def dormer(self, d, spec=None):
        if self.row["id"] == POINTED and spec and spec["side"] == "front":
            pointed(self, d)
        else:
            super().dormer(d, spec)


def porch_of(h):
    """The porch before the front: its part and its open sides {side: (from, to, places of the
    posts, bays without a rail)}, as porches.porch sets them out."""
    p = next(q for q in h.parts if q not in h.solids)
    s = h.head
    i = dict.fromkeys("senw", 0.25) | {BACK[s]: 0.0}
    x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
    line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip
    out = {}
    for side in "senw":
        if side == BACK[s]:
            continue
        a, b = line[side]
        long = math.dist(a, b)
        if side == s:
            begin = h.sign(s) * (a[0] if s in "sn" else a[1])
            doors = [(t - begin, half) for t, half in h.groups]
            doors = [(t, half) for t, half in doors if -0.3 < t < long + 0.3]
            cuts, gates = fore.spaced(long, doors + doors, doors, 2.5)
        else:
            k = max(1, round(long / 2.6))
            cuts, gates = [long * j / k for j in range(k + 1)], ()
        out[side] = (a, b, cuts, gates)
    return p, out


def spot(a, b, side, t):
    """The point `t` metres along a side of a porch where its posts stand."""
    long, away = math.dist(a, b), fore.OUT[side]
    return (a[0] + (b[0] - a[0]) * t / long - away[0] * 0.12,
            a[1] + (b[1] - a[1]) * t / long - away[1] * 0.12)  # fmt: skip


def panels(h):
    """Closed panels between the posts of the upper floor, under the white top of its rail."""
    _, open_ = porch_of(h)
    z, mat = h.low + h.base + h.storey(None), looks.material("wood", "#4d82c0")
    for side, (a, b, cuts, _) in open_.items():
        mids = fore.middles(cuts, math.dist(a, b), {})
        for c, d in zip(mids, mids[1:], strict=False):
            half = (d - c) / 2 - 0.08
            if half > 0.05:
                h.m.box(h.xy(*spot(a, b, side, (c + d) / 2)), h.u if side in "sn" else h.v,
                        (half, 0.045), z + 0.07, z + 0.82, mat, bottom=True)  # fmt: skip


def pillar(h, p, q, half, foot):
    h.m.box(h.xy(*q), h.u, (half, half), foot, h.low + p.z(*q) - 0.1, h.mats["pier"])


def piers(h):
    """Brick from the floor to the flat roof at every post."""
    p, open_ = porch_of(h)
    for side, (a, b, cuts, _) in open_.items():
        for t in fore.middles(cuts, math.dist(a, b), {}):
            q = spot(a, b, side, t)
            if not h.before_a_door(q):
                pillar(h, p, q, 0.265, h.low + h.base)


def corner(h):
    """One pier of brick at the right front corner, from the ground to the roof."""
    p, open_ = porch_of(h)
    a, b, cuts, _ = open_[h.head]
    q = spot(a, b, h.head, fore.middles(cuts, math.dist(a, b), {})[-1])
    pillar(h, p, q, 0.26, h.ground(*h.xy(*q)) - 0.3)


def lattice(h, step=0.26, wide=0.024):
    """Crossed white laths before the dark under the porch, in a white frame; dark rails at its
    steps."""
    _, open_ = porch_of(h)
    top = h.low + h.base - 0.12
    for a, b, *_ in open_.values():
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        foot = min(h.ground(*h.xy(*q)) for q in (a, b)) - 0.1
        high = top - foot
        for lean in (1, -1):
            for k in range(int((w.len + high) / step) + 1):
                base = k * step - high if lean > 0 else w.len + high - k * step
                run = [min(max((e - base) * lean, 0.0), high) for e in (0.0, w.len)]
                u, v = min(run), max(run)
                if v - u < 0.1:
                    continue
                s, t, o = base + lean * u, base + lean * v, 0.012 if lean > 0 else 0.018
                ring = [(s - wide, u), (s + wide, u), (t + wide, v), (t - wide, v)]
                ring = [(min(max(q, 0.0), w.len), z) for q, z in ring]
                h.m.poly([w.at(q, foot + z, o) for q, z in ring], h.mats["trim"])
        w.flat(0, w.len, top - 0.1, top, "trim", 0.03)
        for s in (0.0, w.len - 0.1):
            w.flat(s, s + 0.1, foot, top, "trim", 0.03)
    a, b, *_ = open_[h.head]
    begin, away = h.sign(h.head) * a[0 if h.head in "sn" else 1], fore.OUT[h.head]
    h.mats = h.mats | {"rail": looks.paint("#3a3b3d", "metal")}
    for t, half in h.groups:  # beside the steps as porches.steps lays them
        k = (t - begin) / math.dist(a, b)
        mid = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        drop = h.low + h.base - h.ground(*h.xy(mid[0] + away[0] * 0.9, mid[1] + away[1] * 0.9))
        n = max(0, min(9, math.ceil(drop / 0.19) - 1))
        for side in (-1, 1) if n > 1 else ():
            fore.hand_rail(h, mid, h.head, side * (half - 0.15), (0.05, 0.28 * n - 0.05), drop, n)


def wall_at(h, name, at, floor):
    """The wall of a side that shows at a share of it, that share in metres of it, and its part."""
    s = h.side_named(name)
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * at
    p = h.owner(s, t, floor)
    a, b = p.side(s)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, s)[0], p


def over_triple(h, rise=0.62, thick=0.15, n=14):
    """One flat arch over all three lights of the window in the gable."""
    at, _, more = sides.row_of(h.look, "front", "attic")[0]
    w, s, p = wall_at(h, "front", at, 2)
    half = more["w"] / 2 + 0.1
    z = h.low + min(p.z(*q) for q in p.side(h.head)) + more["sill"] + more["h"] + 0.1
    line = [(math.cos(math.pi * k / n), math.sin(math.pi * k / n)) for k in range(n + 1)]
    for (a, c), (b, d) in zip(line, line[1:], strict=False):
        r, o = (half - thick, rise - thick), 0.05
        h.m.poly([w.at(s + r[0] * a, z + r[1] * c, o), w.at(s + half * a, z + rise * c, o),
                  w.at(s + half * b, z + rise * d, o), w.at(s + r[0] * b, z + r[1] * d, o)],
                 h.mats["trim"])  # fmt: skip


def pointed(h, d, steep=1.75):
    """A narrow dormer under a high sharp gable, with a board at its eaves (a pediment)."""
    x0, x1, y0, y1, s, _ = d
    sign, way, axis = h.sign(s), sum(fore.OUT[s]), 0 if s in "sn" else 1
    a, b = sorted(sign * k for k in ((x0, x1) if axis == 0 else (y0, y1)))
    front, mid, half = {"s": y0, "n": y1, "w": x0, "e": x1}[s], (a + b) / 2, (b - a) / 2
    at = lambda t, q, z: (*((sign * t, q) if axis == 0 else (q, sign * t)), z)  # noqa: E731
    p = max((q for q in h.solids if q.x0 <= (x0 + x1) / 2 <= q.x1
             and q.y0 <= (y0 + y1) / 2 <= q.y1), key=houses.Part.top)  # fmt: skip
    foot = p.z(*at(mid, front, 0)[:2]) - 0.1
    eaves = foot + 1.65
    peak = min(eaves + half * steep, p.top() - 0.1)
    slope = (peak - eaves) / half
    behind = lambda z: h.face_of(p, s) - way * p.run_to(z - p.low)  # noqa: E731
    out = fore.OUT[s]
    along = (sign, 0) if axis == 0 else (0, sign)

    def put(pts, look, mat):
        h.face(fore.outward([at(*q) for q in pts], look), mat)

    put([(a, front, foot), (b, front, foot), (b, front, eaves), (mid, front, peak),
         (a, front, eaves)], (*out, 0), "wall")  # fmt: skip
    near, low = front + way * 0.16, eaves - 0.14 * slope
    for t, e in ((a, -1), (b, 1)):
        side = (along[0] * e, along[1] * e)
        put([(t, front, foot), (t, front, eaves), (t, behind(eaves), eaves)], (*side, 0), "wall")
        edge = t + e * 0.14
        ring = [(edge, near, low), (mid, near, peak), (mid, behind(peak), peak),
                (edge, behind(low), low)]  # fmt: skip
        put(ring, (*side, 1), "roof")
        put(ring, (-side[0], -side[1], -1), "trim")
        put([(edge, near, low - 0.17), (edge, near, low), (mid, near, peak),
             (mid, near, peak - 0.17)], (*out, 0), "trim")  # fmt: skip
        put([(edge, near, low - 0.17), (edge, near, low), (edge, behind(low), low),
             (edge, behind(low), low - 0.17)], (*side, 0), "trim")  # fmt: skip
    ends = [h.xy(*at(t, front, 0)[:2]) for t in (a, b)]
    w = Wall(h.m, *ends, h.mats)
    w.slab(0, w.len, h.low + eaves - 0.06, h.low + eaves + 0.08, 0.1, "trim")
    if h.fine:
        sides.flat_window(w, w.len / 2, h.low + foot + 0.32, 0.8, 1.15, h.look)


def ramp(h, wide=1.05, gap=0.05, long=9.0):
    """A grey deck with rails along the right side: up from behind to a landing at a side door
    (before the house the road lies too near)."""
    at = next(k for k, kind, _ in sides.row_of(h.look, "right", 1) if kind == "door")
    w, s, _ = wall_at(h, "right", at, 1)
    top, land, start = h.low + h.base - 0.03, s + 0.9, s + 0.9 + long
    deck, rail = looks.paint("#8f918f", "wood"), looks.paint("#a4a6a4", "wood")
    near, far = gap, gap + wide
    foot = h.ground(*w.at(start, 0, (near + far) / 2)[:2]) + 0.02
    high = lambda t: foot + (top - foot) * min((start - t) / long, 1.0)  # noqa: E731
    for t, u in ((s - 0.9, land), (land, start)):
        c, d = high(t), high(u)
        for ring in (
            [(t, c, far), (u, d, far), (u, d, near), (t, c, near)],
            [(t, c - 0.22, near), (u, d - 0.22, near), (u, d - 0.22, far), (t, c - 0.22, far)],
            [(t, c - 0.22, far), (u, d - 0.22, far), (u, d, far), (t, c, far)],
            [(u, d - 0.22, near), (t, c - 0.22, near), (t, c, near), (u, d, near)],
        ):
            h.m.poly([w.at(*q) for q in ring], deck)
        for o in (near + 0.04, far - 0.04) if t == land else (far - 0.04,):
            bar(h, w, (t, c), (u, d), o, rail)
            n = max(1, round((u - t) / 1.5))
            for k in range(n + 1):
                q = t + (u - t) * k / n
                x = w.at(q, 0, o)[:2]
                h.m.box(x, w.u, (0.045, 0.045), h.ground(*x) - 0.2, high(q) + 0.95, rail)
    ends = w.at(s - 0.9, 0, 0)[:2], w.at(s - 0.9, 0, far)[:2]
    e = Wall(h.m, *ends, h.mats | {"deck": deck})
    e.flat(0, far, top - 0.22, top, "deck")
    bar(h, e, (near, top), (far, top), -0.04, rail)


def bar(h, w, a, b, o, mat):
    """Two slanting rails from `a` to `b` (metres along the wall, height), `o` before it."""
    for lo, hi in ((0.45, 0.53), (0.86, 0.95)):
        (s, c), (t, d) = a, b
        for q, turn in ((o + 0.025, 1), (o - 0.025, -1)):
            ring = [w.at(s, c + lo, q), w.at(t, d + lo, q), w.at(t, d + hi, q), w.at(s, c + hi, q)]
            h.m.poly(ring[::turn], mat)
        for z, turn in ((hi, 1), (lo, -1)):
            ring = [w.at(s, c + z, o + 0.025), w.at(t, d + z, o + 0.025),
                    w.at(t, d + z, o - 0.025), w.at(s, c + z, o - 0.025)]  # fmt: skip
            h.m.poly(ring[::turn], mat)


def boxes(h):
    """A red flower box under each of the two sashes of the upper floor."""
    red = looks.paint("#b23a34", "wood")
    for at, kind, more in sides.row_of(h.look, "front", 2):
        w, s, p = wall_at(h, "front", at, 2)
        wide, _, sill, _ = sides.size(kind, more)
        w.mats = w.mats | {"box": red}
        z = h.low + h.base + h.storey(p) + sill - 0.12
        w.slab(s - wide / 2 - 0.1, s + wide / 2 + 0.1, z - 0.26, z, 0.26, "box")


MADE = {PANELS: panels, PIERS: piers, CORNER: corner, LATTICE: lattice, ARCH: over_triple,
        RAMP: ramp, BOXES: boxes}  # fmt: skip


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if detail and b["id"] in MADE:
            with m.inferred(lambda mat, k=b["id"]: k not in SURE):
                MADE[b["id"]](h)
        if h.doorway:
            if b["id"] == ASIDE:  # the walk begins at the steps
                h.doorway = [*h.doorway[:2], h.way]
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
