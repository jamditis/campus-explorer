"""Houses that the kit builds from their looks (looks/-3_-2.json), each with the one thing that a
look cannot say: closed blue panels on the upper porch only, a wide flight of steps, brick piers up
to the roof, one brick pier among white posts, white lattice under a porch, one arch over the window
in a gable, pointed dormers, a ramp, flower boxes, a small gable on a porch, roofs of several
colours. Seen in the street, 2017 to 2026, and from above in Google Earth, by eye, December 2026.
UNVERIFIED: all sizes."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

PANELS, WIDE, PIERS, CORNER = "s-378_-286", "s-463_-187", "s-463_-267", "s-375_-252"
LATTICE, ARCH, POINTED = "s-363_-161", "s-418_-234", "s-462_-173"
RAMP, BOXES = "s-424_-309", "s-419_-262"
GABLET = "s-366_-209"
ONE_WAY = ("s-376_-271", GABLET)  # no steps at the piece of the porch round the corner
LATTICES = (LATTICE, "s-414_-221", "s-408_-183", "s-365_-193", "s-381_-300")
TONES = {  # roofs of one outline in several colours: (kind, eaves of the part): colour
    "s-439_-160": {("ridge_x", 2.5): "#7d5f55", ("ridge_x", 2.6): "#a9adae"},
    "s-419_-248": {("hip", 3.7): "#e6e2d6"},
}
IDS = (PANELS, WIDE, PIERS, CORNER, ARCH, POINTED, RAMP, BOXES, GABLET, *LATTICES, *TONES, *ONE_WAY)
SURE = (PANELS, PIERS)  # what is made here the notes say in full, but for its size
BACK = {"s": "n", "n": "s", "e": "w", "w": "e"}


class House(houses.House):
    """A house of the kit; one with a wide way in, one with dormers of its own."""

    def set_doors(self, porches):
        super().set_doors(porches)
        if self.row["id"] == WIDE:  # the steps and the bay before them follow the group's width
            self.groups = [(t, 1.55) for t, _ in self.groups]
        if self.row["id"] == RAMP:  # the ramp's landing and the stairs right of it, one way in
            lo, hi = self.extent[self.head]
            t = lo + (hi - lo) * 0.76
            self.groups = [(t - 1.6, fore.FREE), (t, fore.FREE)]
        if self.row["id"] in ONE_WAY:
            out = fore.OUT[self.head]
            front = max(porches, key=lambda q: out[0] * q.x1 + out[1] * q.y1)
            for q in porches:
                q.piece = "" if q is front else "side"

    def roof(self, p):
        tone = TONES.get(self.row["id"], {}).get((p.kind, p.low))
        with self.painted({"colors": {"roof": tone}} if tone else None):
            super().roof(p)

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
    """One pier of brick at the right front corner, from the ground to the roof, and a brick foot
    at the left one."""
    p, open_ = porch_of(h)
    a, b, cuts, _ = open_[h.head]
    q = spot(a, b, h.head, fore.middles(cuts, math.dist(a, b), {})[-1])
    pillar(h, p, q, 0.26, h.ground(*h.xy(*q)) - 0.3)
    c = h.xy(*spot(a, b, h.head, 0.14))
    h.m.box(c, h.u, (0.27, 0.27), h.ground(*c) - 0.3, h.low + h.base + 0.02, h.mats["pier"])


def porch(h):
    return h.look["porches"][0]


def edges(h):
    """The open edges [(from, to)] of all pieces of a porch that goes on round the right corner."""
    r, out = h.side_named("right"), []
    for p in (q for q in h.parts if q not in h.solids):
        shows = {"side": r + BACK[h.head], "corner": h.head + r}.get(p.piece, h.head + BACK[r])
        i = {s: 0.25 if s in shows else 0.0 for s in "senw"}
        x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
        line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
                "w": ((x0, y1), (x0, y0))}  # fmt: skip
        out += [line[s] for s in shows]
    return out


def way_in(h):
    """Where the walk ends: before the steps, where they do not lie before the door."""
    a, b, *_ = porch_of(h)[1][h.head]
    k = porch(h)["steps"]
    return h.xy(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def lattice(h, step=0.26, wide=0.024):
    """Crossed white laths before the dark under the porch, in a white frame; on one house dark
    rails at its steps."""
    _, open_ = porch_of(h)
    top = h.low + h.base - 0.12
    for a, b in [q[:2] for q in open_.values()] if "wrap" not in porch(h) else edges(h):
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
    if h.row["id"] != LATTICE:
        return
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
    """One flat arch over both lights of the window in the gable, a white rail before them."""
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
    foot = z - more["h"] - 0.12
    for lo, hi in ((0.0, 0.06), (0.5, 0.57)):
        w.slab(s - half, s + half, foot + lo, foot + hi, 0.1, "trim")
    for k in range(13):
        t = s - half + 0.02 + (2 * half - 0.04) * k / 12
        w.slab(t - 0.02, t + 0.02, foot, foot + 0.5, 0.08, "trim")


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


def ramp(h, wide=1.05, gap=0.05, long=7.0):
    """A grey deck with rails before the porch: from the pavement at the left up to a landing beside
    the stairs."""
    a, b, *_ = porch_of(h)[1][h.head]
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    s = h.groups[0][0] - h.sign(h.head) * a[0 if h.head in "sn" else 1]
    top, land, start = h.low + h.base - 0.01, s - 0.82, s - 0.82 - long
    deck, rail = looks.paint("#8f918f", "wood"), looks.paint("#a4a6a4", "wood")
    near, far = gap, gap + wide
    foot = h.ground(*w.at(start, 0, (near + far) / 2)[:2]) + 0.02
    high = lambda t: foot + (top - foot) * min((t - start) / long, 1.0)  # noqa: E731
    for t, u in ((start, land), (land, s + 0.78)):
        c, d = high(t), high(u)
        for ring in (
            [(t, c, far), (u, d, far), (u, d, near), (t, c, near)],
            [(t, c - 0.22, near), (u, d - 0.22, near), (u, d - 0.22, far), (t, c - 0.22, far)],
            [(t, c - 0.22, far), (u, d - 0.22, far), (u, d, far), (t, c, far)],
            [(u, d - 0.22, near), (t, c - 0.22, near), (t, c, near), (u, d, near)],
        ):
            h.m.poly([w.at(*q) for q in ring], deck)
        for o in (near + 0.04, far - 0.04) if t == start else (far - 0.04,):
            bar(h, w, (t, c), (u, d), o, rail)
            n = max(1, round((u - t) / 1.5))
            for k in range(n + 1):
                q = t + (u - t) * k / n
                x = w.at(q, 0, o)[:2]
                h.m.box(x, w.u, (0.045, 0.045), h.ground(*x) - 0.2, high(q) + 0.95, rail)
    q = w.at(s, 0, wide / 2 + gap)[:2]  # the landing is closed below
    h.m.box(q, w.u, (0.78, wide / 2 + 0.08), h.ground(*q) - 0.2, top - 0.02, deck)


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
    """An orange-red flower box under each of the two sashes left of the porch."""
    red = looks.paint("#c24a2e", "wood")
    for at, kind, more in sides.row_of(h.look, "front", 1):
        if kind == "door":
            continue
        w, s, _ = wall_at(h, "front", at, 1)
        wide, _, sill, _ = sides.size(kind, more)
        w.mats = w.mats | {"box": red}
        z = h.low + h.base + sill - 0.12
        w.slab(s - wide / 2 - 0.1, s + wide / 2 + 0.1, z - 0.26, z, 0.26, "box")


def gablet(h, half=1.35, rise=0.85):
    """A small gable on the roof of the porch, over the way in."""
    p, s, t = porch_of(h)[0], h.head, h.groups[0][0]
    out, k = fore.OUT[s], 0 if s in "sn" else 1
    edge = h.face_of(p, s) + (out[0] + out[1]) * 0.06
    back = h.face_of(p, BACK[s])
    at = lambda q, d, z: (*((h.sign(s) * q, d) if k == 0 else (d, h.sign(s) * q)), z)  # noqa: E731
    z = p.low + 0.02
    left, right, peak = (t - half, z), (t + half, z), (t, z + rise)
    way = (*out, 0)
    h.face(fore.outward([at(q, edge, e) for q, e in (left, right, peak)], way), "trim")
    for (q, e), turn in ((left, -1), (right, 1)):
        side = (turn * h.sign(s), 0, 1) if k == 0 else (0, turn * h.sign(s), 1)
        ring = [at(q, edge, e), at(t, edge, z + rise), at(t, back, z + rise), at(q, back, e)]
        h.face(fore.outward(ring, side), "roof")


MADE = {PANELS: panels, PIERS: piers, CORNER: corner, ARCH: over_triple, RAMP: ramp, BOXES: boxes,
        GABLET: gablet} | dict.fromkeys(LATTICES, lattice)  # fmt: skip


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
            if "steps" in (known.get("porches") or [{}])[0]:
                h.doorway = [*h.doorway[:2], way_in(h)]
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
