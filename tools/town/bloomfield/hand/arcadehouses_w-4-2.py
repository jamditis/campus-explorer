"""Nine houses that the kit builds from their looks (looks/-4_-2.json), each with what a look
cannot say, as it was seen in the street in 2018 to 2026: an open balcony on the roof of the porch,
a porch whose piece round the corner is closed, a porch with a half-round front, a closed porch
with openings of its own, an open recess behind a round arch, a porch of four equal arches,
shutters in a gable, a dark red line between the floors and at the eaves, a red-brown edge of the
roof, steps in two flights with a landing between them, a hipped dormer in the pointed roof of a
corner bay, columns on piers of block, basement windows, a bay that ends on the porch roof.
UNVERIFIED: the sizes of all of them, and where the openings of the closed porches and of the
basement stand."""

import math
from contextlib import contextmanager
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

BALCONY = ("s-493_-256", "s-607_-191")
SIDED = "s-493_-256"
BOW = "s-639_-231"
FOUR = "s-636_-172"
GAMBREL = "s-554_-283"
GLAZED = "s-533_-235"
EDGED = "s-607_-191"
# the openings of the front of a closed porch, from its left end: (share, kind, more); the door
# stands where the look has it
ARCH = {"w": 1.02, "h": 1.95, "sill": 0.55, "shutters": False}
CLOSED = {
    "s-623_-241": [(k, "arch", ARCH) for k in (0.08, 0.22, 0.36, 0.5, 0.89)],
    GAMBREL: [
        (None, "arch", {"w": 2.3, "h": 2.5, "sill": 0.0, "shutters": False}),
    ],
    GLAZED: [
        (k, "picture", {"w": 0.42, "h": 1.55, "sill": 0.5, "shutters": False}) for k in (0.13, 0.87)
    ],
}
POINTED = (BOW, "s-623_-241")  # a dormer in the pointed roof of the corner bay
SHUT_GABLES = (GAMBREL, "s-630_-309")
IDS = (*BALCONY, BOW, FOUR, *CLOSED, "s-630_-309")


def recess(w, t, more, z0, z1, thick=0.16):
    """A wall with an open round arch, no glass in it: what lies behind shows."""
    r, n, wall = more["w"] / 2, 14, w.mats["wall"]
    foot = min(z0 + more["h"], z1 - 0.16) - r
    arc = [(t - r * math.cos(math.pi * k / n), foot + r * math.sin(math.pi * k / n))
           for k in range(n + 1)]  # fmt: skip
    line = [(t - r, z0), *arc, (t + r, z0)]
    rings = [[(0, z0), (t - r, z0), (t - r, z1), (0, z1)],
             [(t + r, z0), (w.len, z0), (w.len, z1), (t + r, z1)]]  # fmt: skip
    rings += [[p, q, (q[0], z1), (p[0], z1)] for p, q in zip(arc, arc[1:], strict=False)]
    for ring in rings:
        w.m.poly([w.at(*q) for q in ring], wall)
        w.m.poly([w.at(*q, -thick) for q in ring[::-1]], wall)
    for p, q in zip(line, line[1:], strict=False):
        w.m.poly([w.at(*p), w.at(*p, -thick), w.at(*q, -thick), w.at(*q)], w.mats["trim"])
    for a, b in ((t - r - 0.12, t - r), (t + r, t + r + 0.12)):
        w.flat(a, b, z0, foot, "trim", 0.035)
    sides.ring(w, t, foot, r, 0.12, "trim", out=0.035)


def closed(rows):
    """What takes the place of porches.walls for a porch with the openings `rows` in its front."""

    def walls(house, p, spec, line, open_, out, ways, _cuts):
        mats = house.mats | ({"wall": house.paint(spec["wall"])} if spec.get("wall") else {})
        low, head = house.low + house.base, p.low
        for s in open_:
            a, b = line[s]
            w = Wall(house.m, house.xy(*a), house.xy(*b), mats)
            if s == out:
                door = ways[0][0]
                row = [(door if at is None else w.len * at, k, more) for at, k, more in rows]
                if all(at is not None for at, *_ in rows):
                    row = [r for r in row if abs(r[0] - door) > min(1.1, r[2]["w"] / 2 + 0.6)] + [
                        (door, "door", {"light": 0.6})
                    ]
            else:
                plain = any(at is None for at, *_ in rows)  # the ends of an open recess
                row = [(w.len / 2, *rows[-1][1:])] if w.len > 1.4 and not plain else []
                row = [(t, k, more | {"w": min(more["w"], w.len - 0.5)}) for t, k, more in row]
            if row and not row[-1][2].get("sill", 1):
                recess(w, row[-1][0], row[-1][2], low, house.low + head)
            else:
                sides.strip(w, low, house.low + head, row, house.look, 2)
                if any(at is None for at, *_ in rows):  # seen from within through the arch
                    ring = [(0, low), (w.len, low), (w.len, low + head), (0, low + head)]
                    ring = [w.at(t, min(z, house.low + head), -0.03) for t, z in ring]
                    w.m.poly(ring[::-1], w.mats["wall"])
            za, zb = p.z(*a), p.z(*b)
            if max(za, zb) > head + 0.05:  # up to a roof that leans on the house
                house.face([(*a, head), (*b, head), (*b, zb), (*a, za)], "wall")

    return walls


def four(length, _free, ways, _step):
    """What takes the place of porches.spaced: four equal bays, open where the door is."""
    cuts = [length * k / 4 for k in range(5)]
    return cuts, {min(3, int(t / length * 4)) for t, _ in ways}


def flights(rail):
    """What takes the place of porches.steps for a porch with steps in two flights: one of the
    treads is a landing. `rail`: a rail along both sides of them."""

    def steps(house, mid, out, wide=0.75, foot=0.0, flight=None):
        away, along = fore.OUT[out], house.u if out in "sn" else house.v
        spot = lambda d, e=0.0: house.xy(mid[0] + away[0] * d + abs(away[1]) * e,  # noqa: E731
                                         mid[1] + away[1] * d + abs(away[0]) * e)  # fmt: skip
        floor = house.low + house.base
        drop = floor - house.ground(*spot(foot + flight))
        n = max(3, math.ceil(drop / 0.17) - 1)
        tread, half = 0.28, (n + 1) // 2
        long, line = max(0.9, flight - (n - 1) * tread), [(foot, floor)]
        for k in range(1, n + 1):
            a, top = line[-1][0], floor - k * drop / (n + 1)
            b = a + (long if k == half else tread)
            low = min(house.ground(*spot(q)) for q in (a, b)) - 0.2
            house.m.box(spot((a + b) / 2), along, (wide, (b - a) / 2), low, top,
                        house.mats["steps"])  # fmt: skip
            line.append((b, top))
        if not rail:
            return
        (a, za), (b, zb) = line[half - 1 : half + 1]
        nodes = [(foot + 0.05, floor - drop / (n + 1)), (a + 0.05, zb), (b - 0.05, zb),
                 (line[-1][0] - 0.05, line[-1][1])]  # fmt: skip
        mat = house.mats["rail"]
        for e in (0.05 - wide, wide - 0.05):
            for d, z in nodes:
                house.m.box(spot(d, e), along, (0.05, 0.05), z - 0.1, z + 0.98, mat)
            for (p, zp), (q, zq) in zip(nodes, nodes[1:], strict=False):
                if q - p < 0.15:
                    continue
                for lo, hi in ((0.12, 0.18), (0.84, 0.92)):
                    for t in (-0.03, 0.03):
                        face = [(*spot(p, e + t), zp + lo), (*spot(q, e + t), zq + lo),
                                (*spot(q, e + t), zq + hi), (*spot(p, e + t), zp + hi)]  # fmt: skip
                        house.m.poly(face, mat)
                        house.m.poly(face[::-1], mat)
                    for h, up in ((hi, 1), (lo, -1)):
                        ring = ((p, zp, -0.03), (q, zq, -0.03), (q, zq, 0.03), (p, zp, 0.03))
                        face = [(*spot(c, e + t), z + h) for c, z, t in ring]
                        house.m.poly(fore.outward(face, (0, 0, up)), mat)
                count = round((q - p) / 0.17)
                for k in range(1, count):
                    c, z = p + (q - p) * k / count, zp + (zq - zp) * k / count
                    house.m.box(spot(c, e), along, (0.015, 0.015), z + 0.18, z + 0.84, mat,
                                top=False)  # fmt: skip

    return steps


class Edged(houses.House):
    """A house whose roof has edges in a colour of their own; those of its porch are white."""

    EDGE = "#6b3a30"

    def roof(self, p):
        with self.painted({"colors": {"trim": self.EDGE}} if p in self.solids else None):
            super().roof(p)

    def tower(self, q):
        super().tower(q)
        if q.get("roof") == "flat":
            return
        s = self.head
        (lo, hi), way = self.extent[s], fore.OUT[s]
        t = lo + (hi - lo) * q["at"]
        d = self.wall_line(self.owner(s, min(max(t, lo), hi), 1), s) + sum(way) * q["out"]
        x, y = (self.sign(s) * t, d) if s in "sn" else (d, self.sign(s) * t)
        ring = [self.xy(x + a * 1.15, y + b * 1.15) for a, b in fore.plan_of(q["shape"], q["wide"])]
        z = self.low + q["high"]
        self.m.prism(ring, z - 0.19, z + 0.01, looks.paint(self.EDGE), bottom=True)


def axis_of(h, q):
    """The middle of a tower on the front: `spot(t, d)`, t metres to the right of it and d before
    it, in the frame of the house."""
    s = h.head
    (lo, hi), way, sign = h.extent[s], sum(fore.OUT[s]), h.sign(s)
    t0 = lo + (hi - lo) * q["at"]
    face = h.wall_line(h.owner(s, min(max(t0, lo), hi), 1), s) + way * q["out"]

    def spot(t, d):
        a, b = sign * (t0 + t), face + way * d
        return (a, b) if s in "sn" else (b, a)

    return spot


def band(h, q, size, z0, z1, mat):
    """A board round a tower, `size` times as wide as it is."""
    x, y = axis_of(h, q)(0, 0)
    ring = [h.xy(x + a * size, y + b * size) for a, b in fore.plan_of(q["shape"], q["wide"])]
    h.m.prism(ring, h.low + z0, h.low + z1, mat, bottom=True)


class Pointed(houses.House):
    """A corner bay with a pointed roof and a hipped dormer with one window in the front of it."""

    def tower(self, q):
        strip = sides.strip

        def one_below(w, z0, z1, row, *more):
            """One wide window on the first floor, the pair on the second."""
            if z0 < self.low + self.base + 0.1:
                row = [(s, "sash", {"w": 1.3, "h": 1.6}) for s, *_ in row]
            strip(w, z0, z1, row, *more)

        with instead("strip", one_below if self.look["id"] == BOW else strip, sides):
            super().tower(q)
        spot, wide = axis_of(self, q), q["wide"]
        rim, half, near = wide / 2 * 1.14, 0.6, wide / 2 - 0.12
        up = lambda d: q["high"] + q["peak"] * (1 - d / rim)  # noqa: E731
        foot, eaves, top = up(near), q["high"] + 1.7, q["high"] + 2.45
        ends = [spot(t, d) for t in (-half, half) for d in (near, 0.3)]
        xs, ys = (sorted(e[k] for e in ends) for k in (0, 1))
        with self.m.inferred():
            far = spot(0, 0.3)[1 if self.head in "sn" else 0]
            self.small_hip([xs[0], xs[-1], ys[0], ys[-1], self.head, top], eaves, far)
            for a, b in ((spot(-half, near), spot(half, near)), (spot(half, near), spot(half, 0.3)),
                         (spot(-half, 0.3), spot(-half, near))):  # fmt: skip
                w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
                w.flat(0, w.len, self.low + foot - 0.35, self.low + eaves, "wall")
                if a == spot(-half, near):
                    sides.flat_window(w, half, self.low + foot + 0.16, 0.74, eaves - foot - 0.3,
                                      self.look)  # fmt: skip


def window_box(h, w, s, z, wide):
    """A white box with plants under a window, its upper edge at z."""
    w.slab(s - wide / 2, s + wide / 2, z - 0.24, z, 0.26, "trim")
    green = Wall(h.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2],
                 w.mats | {"green": h.solid("#4c6638", "hedge")})  # fmt: skip
    green.slab(s - wide / 2 + 0.05, s + wide / 2 - 0.05, z, z + 0.13, 0.22, "green", back=0.05)


def ends_on_the_porch(window):
    """porches.bay_window for a bay whose foot stands on the roof of the porch."""

    def own(w, s, z0, z1, spec, look, detail, storeys, _foot):
        window(w, s, z0, z1, spec, look, detail, storeys, z0 - 0.12)

    return own


def piered(post):
    """porches.post, a round column on a pier of block that goes down to the ground."""

    def own(house, q, kind, z, top, *more):
        c = house.xy(*q)
        house.m.box(c, house.u, (0.26, 0.26), house.ground(*c) - 0.2, house.low + z + 0.92,
                    house.mats["pier"])  # fmt: skip
        post(house, q, kind, z + 0.92, top, *more)

    return own


def turned_rail(bay):
    """porches.bay with the bars of its rail, however plain the rest of the house is drawn."""

    def own(house, *more):
        fine, house.fine = house.fine, 2
        bay(house, *more)
        house.fine = fine

    return own


def basement(h):
    """Low windows in the high foundation at both flanks of the house."""
    for name, places in (("left", (0.16, 0.34, 0.68)), ("right", (0.3, 0.6))):
        s = h.side_named(name)
        lo, hi = h.extent[s]
        for at in places:
            t = lo + (hi - lo) * at
            p = h.owner(s, t, 1)
            w = Wall(h.m, *(h.xy(*q) for q in p.side(s)), h.mats)
            sides.flat_window(w, t - h.line(p, s)[0], h.low + 0.36, 0.75, 0.42, h.look, panes=False)


@contextmanager
def instead(name, own, of=fore):
    """One function of the kit replaced while a house is built."""
    old = getattr(of, name)
    setattr(of, name, own)
    try:
        yield
    finally:
        setattr(of, name, old)


def balcony(h):
    """A rail with posts round the flat roof of every open porch."""
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}
    for p in (q for q in h.parts if q not in h.solids):
        x0, x1, y0, y1 = p.x0 + 0.1, p.x1 - 0.1, p.y0 + 0.1, p.y1 - 0.1
        line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
                "w": ((x0, y1), (x0, y0))}  # fmt: skip
        shut = {back[h.head]} if p.piece not in ("side", "corner") else set()
        for s in "senw":
            if s in shut or s in p.joined or (p.piece == "side" and s == h.head):
                continue
            c = [sum(q[k] for q in line[s]) / 2 + fore.OUT[s][k] * 0.3 for k in (0, 1)]
            if any(q.x0 < c[0] < q.x1 and q.y0 < c[1] < q.y1 for q in h.parts if q is not p):
                continue  # the house stands there
            long = math.dist(*line[s])
            n = max(1, round(long / 2.4))
            cuts = [long * k / n for k in range(n + 1)]
            begin, rise = line[s][0], 0.08 / long  # an uneven top: no beam lies on the posts
            top = lambda x, y, b=begin, r=rise, z=p.low: z + 1.0 + r * math.dist((x, y), b)  # noqa: E731
            fore.bay(h, line[s], s, cuts, (), p.low, top, {"posts": "square"})


def bow(h, at=0.72, r=2.25, straight=0.7, tall=2.8):
    """A flat-roofed porch with a half-round front on paired columns, before an east side."""
    s, m, mats, low, top = h.head, h.m, h.mats, h.low, h.base + tall
    lo, hi = h.extent[s]
    t0, face = lo + (hi - lo) * at, h.wall_line(h.owner(s, lo + (hi - lo) * at, 1), s)
    way, sign = sum(fore.OUT[s]), h.sign(s)

    def spot(t, d):
        a, b = sign * (t0 + t), face + way * d
        return (a, b) if s in "sn" else (b, a)

    def curve(size, n=16):
        return [spot(size * math.cos(math.pi * k / n), straight + size * math.sin(math.pi * k / n))
                for k in range(n + 1)]  # fmt: skip

    def plate(size, z0, z1, mat, **more):
        ring = [h.xy(*q) for q in (spot(size, 0), *curve(size), spot(-size, 0))]
        if Polygon(ring).exterior.is_ccw is False:
            ring.reverse()
        m.prism(ring, z0, z1, mat, **more)
        return ring

    ring = plate(r, min(h.ground(*h.xy(*q)) for q in curve(r)) - 0.3, low + h.base - 0.12,
                 mats["base"], top=False)  # fmt: skip
    h.fronts.append(ring)
    plate(r, low + h.base - 0.12, low + h.base, mats["floor"], bottom=True)
    plate(r - 0.02, low + top - 0.3, low + top, mats["trim"], bottom=True)
    plate(r + 0.2, low + top, low + top + 0.14, mats["trim"], bottom=True)
    inner = r - 0.18
    on = lambda a: spot(inner * math.cos(a), straight + inner * math.sin(a))  # noqa: E731
    places = [0.0, 0.62, 1.16, math.pi - 1.16, math.pi - 0.62, math.pi]  # the steps in the middle
    for a in places:
        for d in (-0.075, 0.075):
            fore.post(h, on(min(max(a + d, 0.0), math.pi)), "round", h.base, top - 0.3, 0.085)
    for a, b in zip(places, places[1:], strict=False):
        if b - a > 0.75:
            continue
        n = 6
        for k in range(n):
            p, q = (h.xy(*on(a + (b - a) * (k + j) / n)) for j in (0, 1))
            long = math.dist(p, q)
            along = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            for z0, z1 in ((0.82, 0.9), (0.1, 0.16)):
                m.box(mid, along, (long / 2, 0.03), low + h.base + z0, low + h.base + z1,
                      mats["trim"], bottom=True)  # fmt: skip
            m.box(p, along, (0.02, 0.02), low + h.base + 0.16, low + h.base + 0.82, mats["trim"])
    fore.steps(h, spot(0, straight + r), s, 0.8)


def gable_shutters(h):
    """Two shutters beside the wide window in the front gable."""
    s, (at, _, more) = h.head, h.look["windows"]["front"]["attic"][0]
    p = next((q for q in h.parts if q.kind == "gambrel_x"), h.main)
    w = Wall(h.m, *(h.xy(*q) for q in p.side(s)), h.mats)
    (lo, hi), half = h.extent[s], more["w"] / 2
    mid, leaf = lo + (hi - lo) * at - h.line(p, s)[0], 0.48 if half > 0.8 else 0.3
    z = h.low + p.z(*p.side(s)[0]) + more["sill"]
    for a in (mid - half - 0.14 - leaf, mid + half + 0.14):
        w.slab(a, a + leaf, z - 0.05, z + more["h"] + 0.05, 0.05, "shutter")


def closed_side(porch):
    """porches.porch, the piece round the corner closed with windows."""

    def own(house, p, spec, shut):
        if p.piece == "side":
            spec = spec | {"kind": "enclosed", "wall": house.look["walls"]["1"]}
        porch(house, p, spec, shut)

    return own


def line_round(h, colour="#6d2a28"):
    """A thin dark red board between the floors, and one on the edge of the eaves."""
    p, mat = h.main, looks.paint(colour)
    for s in houses.SIDES:
        for inset, z, half, out in ((True, h.base + h.storey(p), 0.06, 0.05),
                                    (False, p.low - 0.05, 0.05, 0.02)):  # fmt: skip
            w = Wall(h.m, *(h.xy(*q) for q in p.side(s, inset)), h.mats | {"line": mat})
            w.slab(0, w.len, h.low + z - half, h.low + z + half, out, "line", under=True)
    for q in h.look["towers"]:
        band(h, q, 1.027, h.base + h.storey(p) - 0.06, h.base + h.storey(p) + 0.06, mat)
        band(h, q, 1.155, q["high"] - 0.1, q["high"] + 0.005, mat)


def back_of(h):
    """Where the lean-to of the porch goes on past the main house: the wall behind its roof."""
    p = next(q for q in h.parts if q not in h.solids)
    a, b = h.main.y0 + houses.OVER, p.y0
    if a - b > 0.1:
        w = Wall(h.m, h.xy(p.x0, a), h.xy(p.x0, b), h.mats)
        z0, z1 = h.low + p.low - houses.EDGE, h.low + p.z(p.x0, a)
        w.slab(0, w.len, z0, z1 - 0.01, 0.06, "trim")


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        i = b["id"]
        if i not in IDS:
            continue
        known = table[i]
        kind = {EDGED: Edged} | dict.fromkeys(POINTED, Pointed)
        h = kind.get(i, houses.House)(
            m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        h.look = h.look | {"id": i}
        detail = p.own.detail(Polygon(b["body"][0][0]))
        own = ("walls", closed(CLOSED[i])) if i in CLOSED else ("spaced", four)
        if i == SIDED:
            own = ("porch", closed_side(fore.porch))
            h.mats["chimney"] = looks.material("brick", "#4b4644")  # small and dark
        elif i == EDGED:
            own = ("bay_window", ends_on_the_porch(fore.bay_window))
        rail = turned_rail(fore.bay) if i in BALCONY else fore.bay
        post = piered(fore.post) if i == SIDED else fore.post
        with m.inferred(looks.guessed(b, known).__contains__):
            if i in CLOSED or i in (FOUR, SIDED, EDGED):
                two = flights(i == GLAZED) if i in (GLAZED, FOUR) else fore.steps
                with instead(*own), instead("steps", two), instead("bay", rail):
                    with instead("post", post):
                        h.build(detail)
            else:
                h.build(detail)
        with m.inferred():
            if i in BALCONY:
                with instead("bay", rail):
                    balcony(h)
            elif i == BOW:
                bow(h)
                line_round(h)
                q = h.look["towers"][0]
                spot, d, z = axis_of(h, q), q["wide"] / 2, (h.base + q["high"]) / 2 + 0.78
                w = Wall(m, *(h.xy(*spot(t, d)) for t in (-1.2, 1.2)), h.mats)
                window_box(h, w, 1.2, h.low + z - 0.12, 1.7)
            if i == SIDED:
                basement(h)
            if i == FOUR:
                back_of(h)
            if i in SHUT_GABLES:
                gable_shutters(h)
        if h.doorway:
            p.homes.append((i, *h.doorway))
        p.fronts += h.fronts
