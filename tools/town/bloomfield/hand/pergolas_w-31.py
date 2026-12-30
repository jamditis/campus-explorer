"""Seven houses that the kit builds from their looks (looks/-3_1.json), each with what a look cannot
say: a large front gable with a Palladian window and an oval window beside the door, a steep pointed
front gable on a hipped roof, a wide shed dormer with three shuttered windows and a round hood on
two posts, a white chimney up the middle of a front gable over a low sun porch with white posts
under open rafter ends, a cream pergola over the way in and a low wall of round field stones, a
front gable whose right slope runs on over a lower part, and a lawn behind a retaining wall with
stairs in it at the left. Seen in the street, October 2026.
UNVERIFIED: all sizes, how many rafters, posts and stones; the glass and the low boards of the sun
porch; the height, colour and material of the retaining wall, that its lawn is level behind it (the
scan has a slope), how many steps it has."""

import math
import random
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

PALLADIAN, POINTED, HOOD = "s-425_178", "s-405_201", "s-460_216"
CHIMNEY, PERGOLA = "s-451_231", "s-434_251"
SWEEP, STAIRS = "s-397_215", "s-432_167"
IDS = (PALLADIAN, POINTED, HOOD, CHIMNEY, PERGOLA, SWEEP, STAIRS)
WHITE, CREAM = "#eeece4", "#e9dfc4"
LAWN = ("grass", "city_lawn", "#4b5d2c")
STONES = ("#a89f8e", "#b5ab98", "#968e80", "#bdb5a6", "#a39480")
BLIND = {"windows": 40}  # so many windows that the kit finds room for none


class House(houses.House):
    """A house of the kit whose front dormer, sun porch or eaves are its own."""

    def __init__(self, m, row, *more):
        super().__init__(m, row, *more)
        if row["id"] == CHIMNEY:  # its sun porch is drawn here (sun_porch)
            self.porch = next(q for q in self.look["porches"] if q["kind"] == "enclosed")
            self.look = self.look | {
                "porches": [q for q in self.look["porches"] if q is not self.porch]
            }

    def roof(self, p):
        if self.row["id"] == SWEEP and p is self.main:  # one slope from the ridge to the low eaves
            q = next(q for q in self.parts if q.kind == "shed_s")
            p.y1, p.over["n"] = q.y0, 0.0
        super().roof(p)

    def dormer(self, d, spec=None):
        key, front = self.row["id"], (spec or {}).get("side", "front") == "front"
        if spec and front and key == POINTED:
            pointed(self, d)
        elif spec and front and key in (PALLADIAN, HOOD):
            super().dormer(d, spec | BLIND)
            (palladian if key == PALLADIAN else three)(self, d)
        else:
            super().dormer(d, spec)


def before(h, d):
    """The front of a dormer as a wall, and the height of its foot over the ground at `h.low`."""
    x0, x1, y0, y1, s, _ = d
    a, b = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)),
            "n": ((x1, y1), (x0, y1)), "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    p = max((q for q in h.solids if q.x0 <= mid[0] <= q.x1 and q.y0 <= mid[1] <= q.y1),
            key=houses.Part.top)  # fmt: skip
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), p.z(*mid), p


def palladian(h, d):
    """A round-headed window between two lower ones, under one trim."""
    w, foot, _ = before(h, d)
    z, mid = h.low + foot + 0.45, w.len / 2
    for t in (mid - 0.87, mid + 0.87):
        sides.flat_window(w, t, z, 0.55, 1.05, h.look)
    sides.flat_window(w, mid, z, 0.85, 1.6, h.look, "arch")


def three(h, d):
    """Three windows with shutters across a wide dormer."""
    w, foot, _ = before(h, d)
    z, top = h.low + foot + 0.3, h.low + d[5] - 0.47
    for k in range(3):
        t = w.len * (2 * k + 1) / 6
        sides.flat_window(w, t, z, 0.95, top - z, h.look)
        for a in (t - 0.6 - 0.42, t + 0.6):
            w.slab(a, a + 0.42, z - 0.05, top + 0.05, 0.05, "shutter")


def pointed(h, d, rise=1.25):
    """A dormer with a steep gable to the street and a double window."""
    w, foot, p = before(h, d)
    x0, x1, y0, y1, s, top = d
    way, along = 1 if s in "sw" else -1, s in "ew"
    half = ((y1 - y0) if along else (x1 - x0)) / 2
    eaves = top - half * rise
    edge = h.face_of(p, s)
    far = edge + way * p.run_to(top - p.low)
    box = {"s": (x0, x1, y0, far), "n": (x0, x1, far, y1), "w": (x0, far, y0, y1),
           "e": (far, x1, y0, y1)}[s]  # fmt: skip
    q = houses.Part([*box, "ridge_x" if along else "ridge_y", eaves, rise])
    q.over = dict.fromkeys(houses.SIDES, 0.0)
    for f in q.planes():
        h.face([(x, y, q.z(x, y) + 0.04) for x, y in f], "roof")
    for side in houses.SIDES:
        a, b = q.side(side)
        if side == {"s": "n", "n": "s", "e": "w", "w": "e"}[s]:
            continue
        if side != s:
            low = [min(p.z(*e) - 0.05, eaves) for e in (a, b)]
            h.face([(*a, low[0]), (*b, low[1]), (*b, eaves), (*a, eaves)], "wall")
            continue
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        h.face([(*a, foot - 0.1), (*b, foot - 0.1), (*b, eaves), (*mid, top), (*a, eaves)], "wall")
    z, m, deep = h.low + eaves, half, 0.2
    for t, way_ in ((0.0, 1), (2 * half, -1)):  # the white boards along the gable
        ring = [(t, z - deep), (m, z + half * rise - deep), (m, z + half * rise + 0.06),
                (t, z + 0.06)]  # fmt: skip
        h.m.poly([w.at(i, k, 0.06) for i, k in ring[::way_]], h.mats["trim"])
    sides.flat_window(w, m, h.low + foot + 0.35, 1.5, 1.2, h.look, "pair")


def front(h, t=None):
    """The front wall that shows at `t` of the front, and `t` along it."""
    lo, hi = h.extent[h.head]
    t = (lo + hi) / 2 if t is None else t
    p = h.owner(h.head, t, 1)
    a, b = p.side(h.head)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, h.head)[0]


def oval(h):
    """Left of the door, in a white frame."""
    w, t = front(h, h.groups[0][0] - 1.35)
    for more, mat, out in ((0.09, "trim", 0.03), (0.0, "glass", 0.045)):
        ring = [math.tau * k / 16 for k in range(16)]
        h.m.poly([w.at(t + (0.26 + more) * math.cos(q),
                       h.low + h.base + 1.55 + (0.42 + more) * math.sin(q), out) for q in ring],
                 h.mats[mat])  # fmt: skip


def hood_posts(h, half=0.98, out=0.93):
    """The two posts under the outer edge of the hood, on the landing."""
    w, t = front(h, h.groups[0][0])
    for k in (t - half, t + half):
        h.m.box(w.at(k, 0, out)[:2], w.u, (0.07, 0.07), h.low + h.base - 0.05, h.low + h.base + 2.4,
                h.mats["trim"])  # fmt: skip


def whole(h):
    """The line of the whole front, from its left end to its right one, and where it begins."""
    lo, hi = h.extent[h.head]
    sign, d = h.sign(h.head), h.wall_line(h.owner(h.head, (lo + hi) / 2, 1), h.head)
    a, b = (((sign * t, d) if h.head in "sn" else (d, sign * t)) for t in (lo, hi))
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), lo


def sun_porch(h):
    """A low porch: white square posts from the floor to the beam, open rafter ends over them, and
    behind the posts a glazed front on a low wall of boards."""
    w, _ = whole(h)
    m, q, trim = h.m, h.porch, h.mats["trim"]
    a, b = w.len / 2 - q["wide"] / 2, w.len / 2 + q["wide"] / 2
    deep, floor, top = q["deep"], h.low - 0.1, h.low + q["height"]
    ring = [w.at(*e)[:2] for e in ((a, 0, 0), (a, 0, deep), (b, 0, deep), (b, 0, 0))]
    h.fronts.append(ring)
    m.prism(ring, min(h.ground(*e) for e in ring) - 0.3, floor, h.mats["base"])
    m.prism(ring, top, top + 0.14, trim, bottom=True)
    m.prism(ring, top + 0.14, top + 0.17, h.mats["roof"])
    n = 6
    line = deep - 0.1
    for k in range(n + 1):  # the posts
        m.box(
            w.at(a + 0.1 + (b - a - 0.2) * k / n, 0, line)[:2], w.u, (0.09, 0.09), floor, top, trim
        )
    for s in (a + 0.1, b - 0.1):
        m.box(w.at(s, 0, 0.1)[:2], w.u, (0.09, 0.09), floor, top, trim)
        m.box(w.at(s, 0, deep / 2)[:2], w.u, (0.06, deep / 2), top - 0.2, top, trim, bottom=True)
    m.box(
        w.at((a + b) / 2, 0, line)[:2], w.u, ((b - a) / 2, 0.06), top - 0.2, top, trim, bottom=True
    )
    back, c, d = line - 0.42, a + 0.42, b - 0.42  # the glazing stands in from the posts
    for e, f in (((c, 0), (c, back)), ((c, back), (d, back)), ((d, back), (d, 0))):
        g = Wall(m, w.at(e[0], 0, e[1])[:2], w.at(f[0], 0, f[1])[:2], h.mats)
        g.flat(0, g.len, floor, floor + 0.4, "wall")
        g.flat(0, g.len, floor + 0.4, top, "glass")
        g.slab(0, g.len, floor + 0.36, floor + 0.44, 0.05, "trim")
        g.slab(0, g.len, top - 0.3, top, 0.04, "trim")
        bars = [0.0, g.len / 2, g.len]
        if g.len > deep:  # each bar behind a post
            bars = [0.0, *((b - a - 0.2) * k / n - 0.32 for k in range(1, n)), g.len]
        for s in (min(max(q, 0.04), g.len - 0.04) for q in bars):
            g.slab(s - 0.04, s + 0.04, floor + 0.44, top - 0.3, 0.04, "trim")
    count = round((b - a) / 0.6)
    for k in range(count + 1):  # the rafter ends
        s = a + 0.05 + (b - a - 0.1) * k / count
        m.box(
            w.at(s, 0, deep + 0.05)[:2],
            w.u,
            (0.045, 0.42),
            top + 0.02,
            top + 0.2,
            trim,
            bottom=True,
        )


def chimney(h):
    """A white chimney on the front, from the porch's roof up past the peak, over the sun porch; the
    walk goes to the door on the right side."""
    sun_porch(h)
    w, t = front(h)
    top, mat = h.low + h.main.top() + 0.9, looks.material("brick", "#f3f1eb")
    foot = h.low + h.porch["height"] + 0.1
    h.m.box(w.at(t, 0, 0.22)[:2], w.u, (0.55, 0.42), foot, top, mat)
    h.m.box(w.at(t, 0, 0.22)[:2], w.u, (0.62, 0.49), top - 0.3, top - 0.12, mat, bottom=True)


def side_door(h):
    s = h.side_named("right")
    a, b = h.main.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    lo, hi = h.extent[s]
    at = next(k for k, kind, _ in sides.row_of(h.look, "right", 1) if kind == "door")
    t = lo + (hi - lo) * at - h.line(h.main, s)[0]
    return [w.at(q, 0)[:2] for q in (0, w.len, t)]


def pergola(h, half=1.75, deep=2.3, high=2.75):
    """Four posts, two beams and open rafters before the door."""
    w, t = front(h, h.groups[0][0])
    m, mat, z = h.m, looks.paint(CREAM), h.low + h.base + high
    for s in (t - half + 0.15, t + half - 0.15):
        for out in (0.09, deep - 0.25):
            c = w.at(s, 0, out)[:2]
            m.box(c, w.u, (0.08, 0.08), h.ground(*c) - 0.2, z, mat)
    for out in (0.09, deep - 0.25):
        m.box(w.at(t, 0, out)[:2], w.u, (half, 0.06), z - 0.02, z + 0.18, mat, bottom=True)
    n = 9
    for k in range(n):
        s = t - half + 0.1 + (2 * half - 0.2) * k / (n - 1)
        m.box(
            w.at(s, 0, deep / 2)[:2], w.u, (0.035, deep / 2), z + 0.16, z + 0.32, mat, bottom=True
        )
    for k in range(1, 6):
        m.box(w.at(t, 0, deep * k / 6)[:2], w.u, (half, 0.025), z + 0.3, z + 0.36, mat, bottom=True)


def stone(m, c, u, half, z, mat):
    """A round field stone: rings of ten sides, the widest at the height `z`; it fills a little more
    of its place than an egg would."""
    fat = lambda q: math.copysign(abs(q) ** 0.75, q)  # noqa: E731
    rings = []
    for lat in (-1.25, -0.8, -0.3, 0.3, 0.8, 1.25):
        r, ring = fat(math.cos(lat)), []
        for k in range(10):
            q = math.tau * k / 10
            s, o = half[0] * r * fat(math.cos(q)), half[1] * r * fat(math.sin(q))
            x, y = c[0] + u[0] * s - u[1] * o, c[1] + u[1] * s + u[0] * o
            ring.append((x, y, z + half[2] * fat(math.sin(lat))))
        rings.append(ring)
    for low, high in zip(rings, rings[1:], strict=False):
        for k in range(10):
            m.poly([low[k], low[(k + 1) % 10], high[(k + 1) % 10], high[k]], mat)
    m.poly(rings[-1], mat)


def stone_wall(h, out=14.2, ends=(-0.1, 1.03)):
    """A low wall of round field stones along the street, its top uneven, open for the walk."""
    w, lo = whole(h)
    rand, door = random.Random(434), h.groups[0][0] - lo
    mats, mortar = [looks.paint(c, "stone") for c in STONES], looks.paint("#9a9181", "stone")
    ground = lambda s: h.ground(*w.at(s, 0, out)[:2])  # noqa: E731
    for a, b in ((ends[0] * w.len, door - 0.85), (door + 0.85, ends[1] * w.len)):
        n = round((b - a) / 1.0)
        for k in range(n):
            s = a + (b - a) * (k + 0.5) / n
            half = ((b - a) / n / 2 - (0.1 if k in (0, n - 1) else 0), 0.17)
            h.m.box(w.at(s, 0, out)[:2], w.u, half, ground(s) - 0.3, ground(s) + 0.52, mortar)
        for z in (0.08, 0.31, 0.53):
            s = a - rand.uniform(0.0, 0.2)
            while s < b - 0.12:
                wide = min(rand.uniform(0.3, 0.54), b - s)
                if z < 0.5 or rand.random() < 0.85:
                    size = (wide / 2 + 0.01, rand.uniform(0.22, 0.27), rand.uniform(0.115, 0.15))
                    c = w.at(s + wide / 2, 0, out + rand.uniform(-0.03, 0.03))[:2]
                    high = ground(s + wide / 2) + z + rand.uniform(-0.04, 0.04)
                    stone(h.m, c, w.u, size, high, rand.choice(mats))
                s += wide


def terrace(h, out=10.2, right=2.9, left=0.5, rise=0.17):
    """The lawn before the house, level behind a retaining wall, with a flight of steps between
    side walls through it, before the front door."""
    w, lo = whole(h)
    m, door, a, b = h.m, h.groups[0][0] - lo, -left, w.len + right
    lawn, near, head, half = h.low - 0.08, 2.3, out - 1.35, 0.75
    top, wall = h.low + 0.25, looks.paint("#a7a196", "stone")
    cap, step = looks.paint("#b9b4a8", "stone"), looks.paint("#b3aea3")
    ground = lambda s, d: h.ground(*w.at(s, 0, d)[:2])  # noqa: E731
    level = lambda s, d: w.at(s, max(lawn, ground(s, d) + 0.03), d)  # noqa: E731

    def cuts(*e):
        """About a metre from one to the next, with a cut at each of `e`."""
        out_ = []
        for p, q in zip(e, e[1:], strict=False):
            n = max(1, round(q - p))
            out_ += [p + (q - p) * k / n for k in range(n)]
        return [*out_, e[-1]]

    along, away = cuts(a, door - half, door + half, b), cuts(near, head, out)
    for s, t in zip(along, along[1:], strict=False):
        for d, e in zip(away, away[1:], strict=False):
            if not (abs((s + t) / 2 - door) < half and d > head - 0.01):
                m.poly([level(s, e), level(t, e), level(t, d), level(s, d)], LAWN)
    for s, t in ((a, door - half), (door + half, b)):  # the wall along the street
        c, foot = w.at((s + t) / 2, 0, out)[:2], min(ground(q, out + 0.2) for q in (s, t)) - 0.4
        m.box(c, w.u, ((t - s) / 2, 0.15), foot, top, wall)
        m.box(c, w.u, ((t - s) / 2, 0.2), top, top + 0.07, cap, bottom=True)
    for s, d in (
        (a, near + 1.5),
        (b, near),
        (door - half - 0.12, head),
        (door + half + 0.12, head),
    ):
        c = w.at(s, 0, (d + out) / 2)[:2]  # back to the house at both ends, and beside the steps
        high = top if d == head else lawn + 0.12
        m.box(c, w.n, ((out - d) / 2, 0.12), ground(s, out) - 0.4, high, wall)
    foot = ground(door, out + 0.2)
    n = max(3, round((lawn - foot) / rise))
    tread = (out + 0.05 - head) / (n - 1)
    for k in range(1, n):
        c = w.at(door, 0, head + tread * (n - k - 0.5))[:2]
        m.box(c, w.u, (half, tread / 2), foot - 0.3, foot + (lawn - foot) * k / n, step)
    c = w.at(door, 0, head)[:2]
    m.box(c, w.u, (half, 0.05), foot - 0.3, lawn + 0.02, step)
    c = w.at(door, 0, (near + 1.0 + head) / 2)[:2]
    m.box(c, w.u, (0.6, (head - near - 1.0) / 2), lawn - 0.1, lawn + 0.02, step)


def garden(h):
    pergola(h)
    stone_wall(h)


MADE = {PALLADIAN: oval, HOOD: hood_posts, CHIMNEY: chimney, PERGOLA: garden, STAIRS: terrace}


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
        if b["id"] in MADE:
            with m.inferred(lambda mat, k=b["id"]: k == STAIRS):
                MADE[b["id"]](h)
        door = side_door(h) if b["id"] == CHIMNEY else h.doorway
        if door:
            p.homes.append((b["id"], *door))
        p.fronts += h.fronts
