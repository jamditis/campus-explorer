"""Houses that the kit builds from their looks (looks/-4_-3.json), each with the one thing that a
look cannot say: a front door one floor over the garages at the head of a high masonry stair, a
small gabled hood before a closed porch, and the portico of the old stone homestead: round columns
two floors high, balusters at its balcony and on its roof, red brick toothed into the stone beside
its windows (a free photograph of 2006 on Wikimedia Commons); a chimney of pale brick; a brick front
room with one wide white window beside brick steps; porch steps wider than their door. The rest was
seen in the street, 2018 to 2026.
UNVERIFIED: all sizes, and what the stair under the right-hand hood is made of."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

HOOD, STONE, PALE = "s-524_-414", "s-584_-459", "s-554_-413"
ROOM = "s-601_-350"
WIDE = {"s-494_-406": 1.5}  # half of what is free before the porch's door
# id: how wide and deep the landing is, the masonry under it, whether a gabled hood is over it
STAIRS = {
    "s-610_-361": {"wide": 1.7, "deep": 1.1, "wall": ("brick", "#74503f"), "hood": False},
    "s-638_-459": {"wide": 1.7, "deep": 1.1, "wall": ("concrete", "#cfc8b8"), "hood": True},
}
IDS = (*STAIRS, *WIDE, HOOD, STONE, PALE, ROOM)


class House(houses.House):
    """A house of the kit that keeps what openings its front has."""

    def build(self, detail=2):
        self.rows = []
        super().build(detail)

    def row_on(self, p, s, name, floor, t0, length):
        row = super().row_on(p, s, name, floor, t0, length)
        if name == "front":
            self.rows.append((p, s, floor, t0, row))
        return row

    def set_doors(self, porches):
        super().set_doors(porches)
        half = WIDE.get(self.row["id"])
        if half:
            self.groups = [(t, half) for t, _ in self.groups]


class Roomed(House):
    """One whose closed porch is a room with a single window, and whose door has its own stoop."""

    def draw(self, *args):
        kept, fore.walls = fore.walls, room
        try:
            super().draw(*args)
        finally:
            fore.walls = kept

    def sill_steps(self, groups):
        """None: the kit puts these before a door outside a porch, here inside the stoop."""


def room(h, p, spec, line, open_, out, _ways, _cuts):
    """The walls of the front room (in place of porches.walls): one wide window with white boards
    round it to the street, none at the sides."""
    mats, z0, z1 = h.mats | {"wall": h.paint(spec["wall"])}, h.low + h.base, h.low + p.low
    wide, tall, sill = 3.0, 1.45, 0.75
    for s in open_:
        a, b = line[s]
        w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
        more = {"w": wide, "h": tall, "sill": sill, "head": "none"}
        row = [(w.len / 2, "triple", more)] if s == out else []
        sides.strip(w, z0, z1, row, h.look, h.fine)
        if row and h.fine:
            c, d, m, e = z0 + sill, z0 + sill + tall, w.len / 2, wide / 2
            for q0, q1 in ((m - e - 0.12, m - e), (m + e, m + e + 0.12)):
                w.slab(q0, q1, c, d, 0.04, "trim")
            w.slab(m - e - 0.12, m + e + 0.12, d, d + 0.13, 0.05, "trim")
        za, zb = p.z(*a), p.z(*b)
        if max(za, zb) > p.low + 0.05:  # up to the roof that leans on the house
            h.face([(*a, p.low), (*b, p.low), (*b, zb), (*a, za)], "wall")


def before(h, line):
    """A wall along the whole front at the coordinate `line`, for what hangs on it."""
    s = h.head
    lo, hi = h.extent[s]
    spot = lambda t: (h.sign(s) * t, line) if s in "sn" else (line, h.sign(s) * t)  # noqa: E731
    return Wall(h.m, h.xy(*spot(lo)), h.xy(*spot(hi)), h.mats)


def stair(h, q, detail):
    """A solid flight straight out from the door on the second floor, with rails."""
    s, (lo, hi) = h.head, h.extent[h.head]
    row = sides.row_of(h.look, "front", 2)
    t = lo + (hi - lo) * next(at for at, kind, _ in row if kind == "door")
    part = h.owner(s, t, 2)
    z, face = h.base + h.storey(part), h.wall_line(part, s)
    away, along = fore.OUT[s], h.u if s in "sn" else h.v
    mid = (h.sign(s) * t, face) if s in "sn" else (face, h.sign(s) * t)
    side = (1, 0) if s in "sn" else (0, 1)
    spot = lambda d, e=0.0: h.xy(mid[0] + away[0] * d + side[0] * e,  # noqa: E731
                                 mid[1] + away[1] * d + side[1] * e)  # fmt: skip
    half, deep, tread = q["wide"] / 2, q["deep"], 0.24
    wall, top = looks.material(*q["wall"]), h.low + z - 0.02
    drop = h.low + z - h.ground(*spot(deep + 3.6))
    n = max(1, math.ceil(drop / 0.2) - 1)
    tops = [(0.0, deep, top)]
    tops += [(deep + tread * k, deep + tread * (k + 1), top - drop * (k + 1) / (n + 1))
             for k in range(n)]  # fmt: skip
    for a, b, up in tops:
        c = spot((a + b) / 2)
        h.m.box(c, along, (half, (b - a) / 2), h.ground(*c) - 0.3, up - 0.05, wall)
        h.m.box(c, along, (half + 0.02, (b - a) / 2), up - 0.05, up, h.mats["floor"])
    rail, old = h.mats.get("rail", h.mats["trim"]), h.base
    h.base = z  # the rail begins at the landing, not at the ground floor
    for e in (-half + 0.06, half - 0.06):
        run = (deep + 0.05, deep + tread * n - 0.05)
        fore.hand_rail(h, mid, s, e, run, drop, n)
        for z0, z1 in ((0.12, 0.18), (0.84, 0.92)):
            h.m.box(
                spot(deep / 2, e), along, (0.03, deep / 2), top + z0, top + z1, rail, bottom=True
            )
        for k in range(1, 6 if detail > 1 else 1):
            h.m.box(spot(deep * k / 6, e), along, (0.015, 0.015), top + 0.18, top + 0.84, rail)
    h.base = old
    w = before(h, face)
    if q["hood"]:
        fore.house_roof(w, t - lo - half, t - lo + half, deep, top + 2.3, "gable", 0.5)
    h.doorway = [w.at(e, 0)[:2] for e in (0, w.len, t - lo)]


def hood(h):
    """A small gabled hood on the closed porch, over its door."""
    s = h.head
    p = next(q for q in h.parts if q not in h.solids)
    w = before(h, h.face_of(p, s) - sum(fore.OUT[s]) * 0.25)
    t = h.groups[0][0] - h.extent[s][0]
    fore.house_roof(w, t - 0.85, t + 0.85, 0.95, h.low + h.base + 2.24, "gable", 0.42)


def column(h, q, z0, z1, r, detail):
    c, n = h.xy(*q), 16 if detail > 1 else 8
    for r1, a, b in ((r * 1.3, z0, z0 + 0.22), (r, z0 + 0.22, z1 - 0.2), (r * 1.25, z1 - 0.2, z1)):
        ring = [(c[0] + r1 * math.cos(math.tau * k / n), c[1] + r1 * math.sin(math.tau * k / n))
                for k in range(n)]  # fmt: skip
        h.m.prism(ring, h.low + a, h.low + b, h.mats["trim"])


def balusters(h, a, b, along, z, high):
    """A white rail with close balusters from `a` to `b` on the height `z`."""
    long, c = math.dist(a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    z, white = h.low + z, h.mats["trim"]
    for z0, z1 in ((0.08, 0.16), (high - 0.1, high)):
        h.m.box(h.xy(*c), along, (long / 2, 0.05), z + z0, z + z1, white, bottom=True)
    n = round(long / 0.14)
    for j in range(1, n):
        q = (a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n)
        h.m.box(h.xy(*q), along, (0.03, 0.025), z + 0.16, z + high - 0.1, white, top=False)


def portico(h, detail):
    """Two columns through both floors at the corners of the porch, balusters between them at its
    balcony and on its roof, at the front and at both returns."""
    s = h.head
    p = max((q for q in h.parts if q not in h.solids), key=lambda q: q.low)
    way, back = fore.OUT[s], {"s": "n", "n": "s", "e": "w", "w": "e"}[s]

    def lines(inset):
        """The edge of the porch, `inset` metres in from its roof's, but whole up to the house."""
        i = {k: 0.0 if k == back else inset for k in "senw"}
        x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
        return {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
                "w": ((x0, y1), (x0, y0))}  # fmt: skip

    for q in lines(0.4)[s]:
        column(h, q, h.base, p.low - 0.2, 0.3, detail)
    for inset, z, high in ((0.4, h.base + h.storey(None), 0.85), (0.25, p.low, 0.82)):
        for k, ends in lines(inset).items():
            if k != back:
                balusters(h, *ends, h.u if k in "sn" else h.v, z, high)
    for x, y in lines(0.25)[s]:
        spot = (x - way[0] * 0.12, y - way[1] * 0.12)
        h.m.box(h.xy(*spot), h.u, (0.16, 0.16), h.low + p.low, h.low + p.low + 0.95, h.mats["trim"])


def brick(h):
    """Red brick round the front's windows and doors, toothed into the stone: from the floor to
    over the head on the ground floor, beside the opening alone on the floor over it."""
    red, course = looks.material("brick", "#8d4a3a"), 0.23
    for p, s, floor, t0, row in h.rows:
        a, b = p.side(s)
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"red": red})
        z = h.low + h.base + h.storey(p) * (floor - 1)
        shift = t0 - h.line(p, s)[0]
        spans = [(t + shift, *sides.size(kind, more)[:3]) for t, kind, more in row]
        spans.sort()
        for k, (t, wide, tall, sill) in enumerate(spans):
            lo, hi = t - wide / 2, t + wide / 2
            least = (spans[k - 1][0] + spans[k - 1][1] / 2 + lo) / 2 if k else 0.0
            most = (spans[k + 1][0] - spans[k + 1][1] / 2 + hi) / 2 if k + 1 < len(spans) else w.len
            foot = 0.0 if floor == 1 else sill
            head = sill + tall + (course if floor == 1 else 0.0)
            n = round((head - foot) / course)
            for j in range(n):
                z0, z1 = (z + foot + (head - foot) * e / n for e in (j, j + 1))
                out = 0.4 if j % 2 else 0.52
                w.flat(max(lo - out, least), lo, z0, z1, "red", 0.012)
                w.flat(hi, min(hi + out, most), z0, z1, "red", 0.012)
            if floor == 1:
                w.flat(lo, hi, z + sill + tall, z + head, "red", 0.012)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        key = b["id"]
        if key not in IDS:
            continue
        known = table[key]
        mats = looks.home_mats(b, known)
        if key == PALE:
            mats = mats | {"chimney": looks.material("brick", "#c8bca6")}
        h = (Roomed if key == ROOM else House)(
            m, b, mats, p.z, lambda x, y: road.distance(Point(x, y))
        )
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if key in STAIRS:
            with m.inferred():
                stair(h, STAIRS[key], detail)
        elif key == HOOD:
            hood(h)
        elif key == STONE and detail:
            portico(h, detail)
            brick(h)
        if h.doorway:
            p.homes.append((key, *h.doorway))
        p.fronts += h.fronts
