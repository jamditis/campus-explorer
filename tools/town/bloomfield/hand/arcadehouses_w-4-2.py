"""Nine houses that the kit builds from their looks (looks/-4_-2.json), each with the one thing a
look cannot say, as it was seen in the street in 2020, 2025 and 2026: an open balcony on the roof of
the porch, a porch with a half-round front, a closed porch with openings of its own (round arches,
or windows without the shutters of the house), a porch of four equal arches, a door with a round
head in a small gable of brick, shutters in a gable, a red-brown edge of the roof, steps in two
flights with a landing between them. UNVERIFIED: the sizes of all of them, and where
the openings of the closed porches stand."""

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
BOW = "s-639_-231"
FOUR = "s-636_-172"
ROUND_DOOR = "s-548_-226"
GAMBREL = "s-554_-283"
GLAZED = "s-533_-235"
EDGED = "s-607_-191"
# the openings of the front of a closed porch, from its left end: (share, kind, more); the door
# stands where the look has it
ARCH = {"w": 1.05, "h": 1.95, "sill": 0.55, "shutters": False}
PAIR = {"w": 1.4, "h": 1.45, "sill": 0.75, "shutters": False}
CLOSED = {
    "s-623_-241": [(k, "arch", ARCH) for k in (0.09, 0.25, 0.41, 0.75, 0.91)],
    GAMBREL: [
        (None, "arch", {"w": 2.3, "h": 2.5, "sill": 0.0, "shutters": False}),
        (0.72, "pair", PAIR | {"w": 2.2}),
    ],
    GLAZED: [
        (k, "picture", {"w": 0.42, "h": 1.55, "sill": 0.5, "shutters": False}) for k in (0.13, 0.87)
    ],
    "s-630_-309": [(k, "pair", PAIR) for k in (0.13, 0.37, 0.87)],
}
IDS = (*BALCONY, BOW, FOUR, ROUND_DOOR, *CLOSED)  # fmt: skip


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
                row = [(w.len / 2, *rows[-1][1:])] if w.len > 1.4 else []
                row = [(t, k, more | {"w": min(more["w"], w.len - 0.5)}) for t, k, more in row]
            sides.strip(w, low, house.low + head, row, house.look, 2)
            for t, kind, more in row:  # an open arch: dark, without the bars of a sash
                if kind == "arch" and not more["sill"]:
                    half = more["w"] / 2
                    sides.glass(w, t - half, t + half, low, low + more["h"], True, -0.03)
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


class Tudor(houses.House):
    """A house whose small front gables are of brick on every side."""

    def walls(self, p, *more):
        old = self.look
        if p is not self.main and p.kind == "ridge_x":
            brick = old["walls"]["front"]
            self.look = old | {"walls": dict.fromkeys(("front", "left", "right"), brick)}
        super().walls(p, *more)
        self.look = old


@contextmanager
def instead(name, own):
    """One function of the kit's porches replaced while a house is built."""
    old = getattr(fore, name)
    setattr(fore, name, own)
    try:
        yield
    finally:
        setattr(fore, name, old)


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


def bow(h, at=0.72, r=2.25, straight=0.7, top=3.35):
    """A flat-roofed porch with a half-round front on paired columns, before an east side."""
    s, m, mats, low = h.head, h.m, h.mats, h.low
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


def round_head(h):
    """The half circle over the front door: its dark boards in a ring of the trim."""
    s = h.head
    t = h.groups[0][0]
    p = h.owner(s, t, 1)
    w = Wall(h.m, *(h.xy(*q) for q in p.side(s)), h.mats)
    mid, z = t - h.line(p, s)[0], h.low + h.base + 2.1
    for r, out, mat in ((0.62, 0.05, "trim"), (0.5, 0.07, "door")):
        ring = [w.at(mid + r * math.cos(math.pi * k / 12), z + r * math.sin(math.pi * k / 12), out)
                for k in range(13)]  # fmt: skip
        h.m.poly(ring, h.mats[mat])


def gable_shutters(h):
    """Two shutters beside the wide window in the front gable."""
    s, at = h.head, h.look["windows"]["front"]["attic"][0]
    w = Wall(h.m, *(h.xy(*q) for q in h.main.side(s)), h.mats)
    mid, half = w.len * at[0], at[2]["w"] / 2
    z = h.low + h.main.z(*h.main.side(s)[0]) + at[2]["sill"]
    for a in (mid - half - 0.62, mid + half + 0.14):
        w.slab(a, a + 0.48, z - 0.05, z + at[2]["h"] + 0.05, 0.05, "shutter")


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
        kind = {ROUND_DOOR: Tudor, EDGED: Edged}.get(i, houses.House)
        h = kind(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        own = ("walls", closed(CLOSED[i])) if i in CLOSED else ("spaced", four)
        with m.inferred(looks.guessed(b, known).__contains__):
            if i in CLOSED or i == FOUR:
                two = flights(i == GLAZED) if i in (GLAZED, FOUR) else fore.steps
                with instead(*own), instead("steps", two):
                    h.build(detail)
            else:
                h.build(detail)
        with m.inferred():
            if i in BALCONY:
                balcony(h)
            elif i == BOW:
                bow(h)
            elif i == ROUND_DOOR and h.groups:
                round_head(h)
            if i == FOUR:
                back_of(h)
            if i == GAMBREL:
                gable_shutters(h)
        if h.doorway:
            p.homes.append((i, *h.doorway))
        p.fronts += h.fronts
