"""Seven houses that the kit builds from their looks (looks/-3_3.json), each with what a look cannot
say: a sun room with one band of white sashes, a screened porch, the pointed top of a dormer in a
colour of its own, a hip roof cut off by a flat deck, wide steps with black rails and a light over a
door, and the yards that fall to the street: long stairs, a white wall under round clipped bushes, a
bank of dry field stones with loose shrubs, tall pale grasses; the brown boards of a gambrel's ends,
white corner boards on dark walls, dark flower boxes. Seen in the street,
October 2026 and view of 2025; the deck from the aerial of 2020. UNVERIFIED: all sizes, the number
of steps, bushes, shrubs and grasses, and how many panes the small ones are."""

import math
from contextlib import contextmanager
from pathlib import Path

import garden
import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

GRASSES, WHITEWALL, STONES = "1500282990", "s-373_531", "s-366_547"
SCREEN, DECK, FLOWERS = "s-343_485", "s-437_551", "s-339_499"
CLOSED = "s-381_514"  # the right part of its porch
IDS = (GRASSES, WHITEWALL, STONES, SCREEN, DECK, FLOWERS, CLOSED)
SASHES = {
    GRASSES: 3,
    WHITEWALL: 4,
    CLOSED: 4,
}  # white sashes side by side in the front of the sun room
TOPS = {SCREEN: "#705c4d", DECK: "#98a1b4"}  # the pointed tops of the front dormers
WHITE = looks.paint("#f5f3ec")
MESH = looks.paint("#2c302f", "metal")
BLACK = looks.paint("#232426", "metal")
PALE = looks.paint("#cbc6b9")
RUN = 3.4  # metres from the eaves to the deck


class Cut(houses.Part):
    """A hip roof that ends at a flat deck."""

    def climb(self, run):
        return self.rise * min(run, RUN)

    def deck(self):
        a, b, c, d = self.x0 + RUN, self.x1 - RUN, self.y0 + RUN, self.y1 - RUN
        return [(a, c), (b, c), (b, d), (a, d)]

    def planes(self):
        x0, x1, y0, y1 = self.x0, self.x1, self.y0, self.y1
        o, i = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], self.deck()
        return [[o[k], o[(k + 1) % 4], i[(k + 1) % 4], i[k]] for k in range(4)]


class House(houses.House):
    def __init__(self, *args):
        super().__init__(*args)
        if self.row["id"] == DECK:
            self.main.__class__ = Cut

    def roof(self, p):
        super().roof(p)
        if isinstance(p, Cut):
            old, self.mats = self.mats, self.mats | {"deck": looks.paint("#5b4d43")}
            self.face([(*q, p.z(*q)) for q in p.deck()], "deck")
            self.mats = old

    def face(self, pts, mat):
        """The boards along the slanting edges of the gambrel are dark brown, not cream."""
        if mat == "trim" and self.row["id"] == SCREEN and len(pts) == 4:
            if abs(pts[2][2] - pts[3][2]) > 0.02:
                old, self.mats = self.mats, self.mats | {"rake": looks.paint("#6b4c3a")}
                super().face(pts, "rake")
                self.mats = old
                return
        super().face(pts, mat)

    def dormer(self, d, spec=None):
        super().dormer(d, spec)
        s, top = d[4:]
        if s != self.head or self.row["id"] not in TOPS:
            return
        a, b = sorted(self.sign(s) * k for k in (d[:2] if s in "sn" else d[2:4]))
        q = {"s": d[2], "n": d[3], "w": d[0], "e": d[1]}[s]
        ends = [(self.sign(s) * t, q) if s in "sn" else (q, self.sign(s) * t) for t in (a, b)]
        w = Wall(self.m, *(self.xy(*e) for e in ends), self.mats)
        half, z = w.len / 2, self.low + top
        own = looks.paint(TOPS[self.row["id"]])
        for size, low, mat, out in (
            (half, 0.6 * half, self.mats["trim"], 0.02),
            (half - 0.3, 0.6 * half - 0.08, own, 0.035),
        ):
            peak = z - low + 0.6 * size
            m = [w.at(half - size, z - low, out), w.at(half + size, z - low, out)]
            self.m.poly([*m, w.at(half, peak, out)], mat)


def band(house, p, spec, line, open_, out, ways, cuts):
    """The walls of a sun room: on each open side one wide window of white sashes, small panes in
    the upper ones."""
    n = SASHES[house.row["id"]]
    mats = house.mats | {"trim": WHITE, "casing": WHITE, "frame": WHITE}
    if spec.get("wall"):
        mats |= {"wall": house.paint(spec["wall"])}
    each = math.dist(*line[out]) / n
    look = house.look | {
        "heads": "none",
        "panes": [1, 1, 1, 1] if house.row["id"] == CLOSED else [3, 2, 1, 1],
    }
    for s in open_:
        a, b = line[s]
        w = Wall(house.m, house.xy(*a), house.xy(*b), mats)
        more = {"w": w.len - 0.5, "h": 1.75, "sill": 0.8, "leaves": max(2, round(w.len / each))}
        z = house.low + house.base
        sides.strip(w, z, house.low + p.low, [(w.len / 2, "triple", more)], look, 2)
        w.flat(0.14, w.len - 0.14, z + 2.55, z + 2.67, "trim", 0.03)
        lean(house, p, a, b)


def lean(house, p, a, b):
    """The wall over the windows up to a roof that leans on the house."""
    za, zb = p.z(*a), p.z(*b)
    if max(za, zb) > p.low + 0.05:
        house.face([(*a, p.low), (*b, p.low), (*b, zb), (*a, za)], "wall")


def screens(house, p, spec, line, open_, out, ways, cuts, foot=0.3):
    """The walls of a screened porch: dark fields from a low foot to the beam between slim posts."""
    z0, z1 = house.low + house.base, house.low + p.low
    for s in open_:
        a, b = line[s]
        w = Wall(house.m, house.xy(*a), house.xy(*b), house.mats | {"mesh": MESH})
        w.flat(0, w.len, z0, z1, "mesh")
        doors = [t for t, _ in ways] if s == out else []
        stops = [0.0, *(e for t in doors for e in (t - 0.55, t + 0.55)), w.len]
        for c, d in zip(stops[::2], stops[1::2], strict=True):
            w.slab(c, d, z0, z0 + foot, 0.03, "wall")
            w.slab(c, d, z0 + 0.95, z0 + 1.0, 0.03, "trim")
            n = max(1, round((d - c) / 1.2))
            for k in range(n + 1):
                t = min(max(c + (d - c) * k / n, 0.05), w.len - 0.05)
                w.slab(t - 0.05, t + 0.05, z0, z1, 0.06, "trim")
        for t in doors:  # a screen door
            for e in (-0.45, 0.45):
                w.slab(t + e - 0.045, t + e + 0.045, z0, z0 + 2.1, 0.035, "door")
            for low, high in ((0.0, 0.3), (0.98, 1.08), (2.0, 2.1)):
                w.slab(t - 0.45, t + 0.45, z0 + low, z0 + high, 0.035, "door")
            w.slab(t - 0.55, t + 0.55, z0 + 2.12, z0 + 2.2, 0.05, "trim")
        w.slab(0, w.len, z1 - 0.18, z1, 0.05, "trim")
        lean(house, p, a, b)


@contextmanager
def walled(name):
    """The kit's enclosed porch with other walls."""
    own = screens if name == SCREEN else band if name in SASHES else None
    old, fore.walls = fore.walls, own or fore.walls
    try:
        yield
    finally:
        fore.walls = old


def spot(h, t, d):
    """The place `d` metres before the line of the front wall, at `t` of the front."""
    s, away = h.head, fore.OUT[h.head]
    q = h.wall_line(h.main, s) + (away[0] + away[1]) * d
    return (h.sign(s) * t, q) if s in "sn" else (q, h.sign(s) * t)


def land(h, t, d):
    """That place in the plan, and the ground there."""
    at = h.xy(*spot(h, t, d))
    return at, h.ground(*at)


def along(h):
    return h.u if h.head in "sn" else h.v


def stair(h, t, near, far, half, mat, rail, sides_=(1,)):
    """Long low steps down the yard, `near` to `far` metres before the wall, with a pipe rail."""
    z0, z1 = land(h, t, near)[1] + 0.1, land(h, t, far)[1] + 0.03
    n = max(2, math.ceil((z0 - z1) / 0.16))
    tread, tops = (far - near) / n, []
    for k in range(n):
        a = near + tread * k
        most = max(land(h, t + e, a + q)[1] for e in (-half, half) for q in (0, tread))
        top = max(z0 + (z1 - z0) * (k + 0.5) / n, most + 0.03)
        at, _ = land(h, t, a + tread / 2)
        h.m.box(at, along(h), (half, tread / 2), top - 0.6, top, mat)
        tops.append(top)
    for e in sides_:
        ends = [land(h, t + e * (half - 0.07), d)[0] for d in (near + 0.1, far - 0.1)]
        pipe(h, ends, (tops[0], tops[-1]), rail)


def pipe(h, ends, z, mat, high=0.9, r=0.025):
    """A slanting pipe over posts from one end to the other."""
    w = Wall(h.m, *ends, h.mats | {"pipe": mat})
    n = max(1, round(w.len / 1.9))
    for k in range(n + 1):
        q, zk = w.at(w.len * k / n, 0)[:2], z[0] + (z[1] - z[0]) * k / n
        h.m.box(q, w.u, (r, r), zk - 0.3, zk + high, mat)
    for up in (high * 0.5, high):
        ring = [(-r, -r), (r, -r), (r, r), (-r, r)]
        a, b = ([w.at(s, zk + up + v, o) for o, v in ring] for s, zk in ((0, z[0]), (w.len, z[1])))
        for k in range(4):
            j = (k + 1) % 4
            h.m.poly([a[j], a[k], b[k], b[j]], mat)
            h.m.poly([b[j], b[k], a[k], a[j]], mat)


def wall(h, d, runs, high, mat, cap=None, batter=0.0, wide=0.28):
    """A wall along the street whose top runs with the ground; `batter`: how far its foot stands out
    before its top."""
    for a, b in runs:
        n = max(1, round((b - a) / 1.5))
        ts = [a + (b - a) * k / n for k in range(n + 1)]
        rows = []
        for t in ts:
            z = land(h, t, d)[1]
            low = land(h, t, d + batter)[1] - 0.3
            row = [(batter, low), (0.0, z + high), (-wide, z + high), (-wide, z - 0.3)]
            rows.append([(*land(h, t, d + e)[0], q) for e, q in row])
        for p, q in zip(rows, rows[1:], strict=False):
            for k in range(3):
                h.m.poly([p[k], q[k], q[k + 1], p[k + 1]], cap if cap and k == 1 else mat)
        h.m.poly(rows[0], mat)
        h.m.poly(rows[-1][::-1], mat)


def runs_of(h, begin, end, t, half):
    lo, hi = h.extent[h.head]
    return [(lo + begin, t - half), (t + half, hi + end)]


def uneven(k):
    """A number from 0 to 1 that looks like chance and is the same in every build."""
    return (math.sin(k * 12.9898) * 43758.5453) % 1.0


def grasses(h):
    """Pale concrete stair, concrete wall, a row of tall straw-coloured grasses."""
    t = h.groups[0][0]
    stair(h, t, 5.0, 11.2, 0.75, PALE, looks.paint("#c9ccca", "metal"))
    runs = runs_of(h, -0.2, 0.3, t, 0.85)
    wall(h, 10.6, runs, 0.55, looks.paint("#b3aea2"), PALE)
    straw, plume = looks.paint("#b7a470"), looks.paint("#ddd0a8")
    lo, k = h.extent[h.head][0], 0
    q = lo + 0.5
    while q < t - 1.5:
        at, z = land(h, q, 8.9 + 0.7 * uneven(k))
        tall = 1.35 + 0.4 * uneven(k + 40)
        garden.grass(h.m, at, z - 0.05, 0.75, tall, straw, plume, blades=48)
        q, k = q + 0.75 + 0.3 * uneven(k + 80), k + 1


def whitewall(h):
    """Low white walls beside the brick steps, the concrete stair, the white wall, its bushes."""
    t = h.groups[0][0]
    for e in (-0.92, 0.92):
        at, z = land(h, t + e, 2.85)
        for r, top, mat in ((0, -0.12, WHITE), (0.03, -0.06, PALE)):
            h.m.box(at, along(h), (0.13 + r, 0.62 + r), z - 0.3 if not r else h.low + h.base - 0.12,
                    h.low + h.base + top, mat, bottom=bool(r))  # fmt: skip
    stair(h, t, 3.6, 10.2, 0.75, PALE, BLACK, ())
    runs = runs_of(h, -0.3, 0.3, t, 0.9)
    stucco = looks.material("stucco", "#f6f4ee")
    wall(h, 9.6, runs, 0.75, stucco, WHITE)
    for a, b in runs:
        n = max(1, round((b - a - 0.9) / 1.2))
        for k in range(n + 1):
            at, z = land(h, a + 0.5 + (b - a - 1.0) * k / n, 8.6)
            garden.bush(h.m, at, z - 0.05, 0.52, 1.0)


def stones(h):
    """The bank of field stones, its shrubs, the stone stair with an iron rail."""
    t = h.groups[0][0]
    stair(h, t, 4.8, 11.0, 0.7, looks.material("limestone", "#a19889"), BLACK)
    runs = runs_of(h, -0.6, 0.5, t, 0.8)
    wall(h, 9.7, runs, 0.55, looks.material("fieldstone", "#8f8778"), batter=0.75, wide=0.4)
    corners(h)
    k = 0
    for a, b in runs:
        q = a + 0.3
        while q < b - 0.2:
            for d, r, high in ((8.7, 0.62, 0.95), (9.75, 0.36, 0.95)):
                if d > 9 and uneven(k + 7) < 0.45:
                    continue
                at, z = land(h, q + 0.5 * uneven(k), d - 0.4 * uneven(k + 20))
                f = 0.75 + 0.5 * uneven(k + 50)
                garden.bush(h.m, at, z - 0.05, r * f, high * (0.8 + 0.4 * uneven(k + 90)))
            q, k = q + 0.7 + 0.8 * uneven(k + 30), k + 1


def corners(h):
    """White boards at the corners of the dark walls: the whole right side, the first floor of the
    front."""
    for name, floors in (("front", 1), ("right", 2)):
        a, b = h.main.side(h.side_named(name))
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        z0 = h.low + h.base
        z1 = z0 + h.storey(h.main) * floors - 0.05
        for c in (0.0, w.len - 0.14):
            w.slab(c, c + 0.14, z0, z1, 0.035, "trim")


def boxes(h):
    """Dark flower boxes under the bay and under the single sash of the second floor."""
    lo, hi = h.extent[h.head]
    z = h.low + h.base + h.storey(h.main) + 0.72
    dark = looks.paint("#2d2c2a")
    for at, d, half in ((0.26, 0.86, 0.62), (0.75, 0.13, 0.75)):
        h.m.box(land(h, lo + (hi - lo) * at, d)[0], along(h), (half, 0.11), z - 0.22, z, dark,
                bottom=True)  # fmt: skip


def entry(h):
    """Wide low steps with black rails before the forward middle of the porch, and the light over
    the door."""
    t, away = h.groups[0][0], fore.OUT[h.head]
    p = min((q for q in h.parts if q not in h.solids),
            key=lambda q: -(away[0] + away[1]) * h.face_of(q, h.head))  # fmt: skip
    d = abs(h.face_of(p, h.head) - h.wall_line(h.main, h.head)) - 0.25
    old, h.mats = h.mats, h.mats | {"rail": BLACK}
    fore.steps(h, spot(h, t, d), h.head, 1.4, 0.0, 1.3)
    h.mats = old
    a, b = h.main.side(h.head)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    c, z = t - h.line(h.main, h.head)[0], h.low + h.base + 2.24
    w.slab(c - 0.95, c + 0.95, z, z + 0.42, 0.045, "trim")
    w.flat(c - 0.85, c + 0.85, z + 0.08, z + 0.34, "glass", 0.055)


MADE = {GRASSES: grasses, WHITEWALL: whitewall, STONES: stones, DECK: entry, FLOWERS: boxes}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        b = looks.shaped(b, known)
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__), walled(b["id"]):
            h.build(detail)
        if detail and b["id"] in MADE:
            MADE[b["id"]](h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
