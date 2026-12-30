"""Houses by Franklin and Montgomery Streets with something that a look cannot say: each is the
kit's house from its look (looks/1_-3.json, 1_-4.json, 2_-3.json), and beside it, after the street
photographs and notes that the look names:
  the two pointed dormers of the blue-grey house, small towers in its roof;
  the closed room before the pale house, with a dark door, dark steps and black rails;
  the oriel that stands on a porch roof, without a foot under it;
  the white bars between the casements of the restaurant's wing;
  the porch of white boards with fans over its windows and its door;
  white stair rails, and the board on two posts before the brick flats.
UNVERIFIED: the measures of all of them, the east side of the white porch, how the pointed dormers
look from the sides. The writing on the board cannot be read and is left out."""

import math

import looks
import porches as fore
import sides
from facade import Wall
from houses import DOORS, House
from shapely.geometry import Point, Polygon

SPIRES, CLOSED, ORIEL = "1238387539", "1238387537", "1289132290"
WING, FANS, STOOP, FLATS = "s175_-400", "1289132307", "1289132305", "1202455765"
IDS = (SPIRES, CLOSED, ORIEL, WING, FANS, STOOP, FLATS)
WHITE = "#f0efe9"


class Room(House):
    """A low part before the front is a closed room, not a porch."""

    def is_porch(self, p, main):
        return False


class Oriel(House):
    """Its bay stands on the porch roof."""

    def bay(self, spec):
        s = self.side_named(spec.get("side", "front"))
        lo, hi = self.extent[s]
        t = lo + (hi - lo) * spec["at"]
        p, foot = self.owner(s, t, 2), max(q[5] for q in self.row["parts"] if q[5] < 5)
        ends = [self.xy(*q) for q in p.side(s)]
        z0, z1 = self.low + foot - 0.02, self.low + p.low
        fore.bay_window(Wall(self.m, *ends, self.mats), t - self.line(p, s)[0], z0, z1,
                        spec | {"paint": self.paint(spec["wall"])}, self.look, self.fine, 1, z0)  # fmt: skip


def raised(m, p, key, kind=House, porch=None):
    """The kit's house from its look (its first porch with
    `porch`), or None where the plan does not have it."""
    b = next((q for q in p.d["buildings"] if q["id"] == key), None)
    if not b:
        return None
    known = looks.table(__file__.rsplit("/hand/", 1)[0])[key]
    b = looks.shaped(b, known) if "says" not in b else b
    if porch:
        b = b | {"says": b["says"] | {"porches": [b["says"]["porches"][0] | porch]}}
    road = p.shape("road")
    h = kind(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Polygon(b["body"][0][0])))
    if h.doorway:
        p.homes.append((key, *h.doorway))
    p.fronts += h.fronts
    return h


def spot(h, s, t, d):
    """`t` along the side `s`, `d` metres before its wall at t, in the house's frame."""
    line = h.wall_line(h.owner(s, t, 1), s) + sum(fore.OUT[s]) * d
    return (h.sign(s) * t, line) if s in "sn" else (line, h.sign(s) * t)


def flight(h, s, mid, half, mat, high=0.9, landing=0.0):
    """Rails with square posts and bars on both sides of the steps (porches.steps) that go down from
    `mid` on the side `s`; level for `landing` metres before them."""
    away = fore.OUT[s]
    along = (1, 0) if s in "sn" else (0, 1)
    foot = h.xy(mid[0] + away[0] * 0.9, mid[1] + away[1] * 0.9)
    drop = h.low + h.base - h.ground(*foot)
    run = 0.28 * max(1, min(9, math.ceil(drop / 0.19) - 1))
    level = h.low + h.base
    for side in (-half, half):
        at = lambda d, e=side: h.xy(mid[0] + away[0] * d + along[0] * e,  # noqa: E731
                                    mid[1] + away[1] * d + along[1] * e)  # fmt: skip
        z = lambda d: level - max(0.0, d) / run * drop  # noqa: E731
        for d in {-landing, 0.0, run}:
            h.m.box(at(d), h.u, (0.045, 0.045), z(d) - 0.2, z(d) + high + 0.06, mat)
        for a, b in ((-landing, 0.0), (0.0, run)):
            if b - a < 0.1:
                continue
            w, n = Wall(h.m, at(a), at(b), {"rail": mat}), max(2, round((b - a) / 0.14))
            bars = [((b - a) * k / n - 0.012, (b - a) * k / n + 0.012, 0.1, high - 0.05)
                    for k in range(1, n)]  # fmt: skip
            for c, d, z0, z1 in [(0, w.len, high - 0.06, high), (0, w.len, 0.08, 0.13), *bars]:
                q = [(c, z(a + c) + z0), (d, z(a + d) + z0), (d, z(a + d) + z1), (c, z(a + c) + z1)]
                w.m.poly([w.at(*e, 0.02) for e in q], mat)
                w.m.poly([w.at(*e, -0.02) for e in q[::-1]], mat)
            top = [(0, -0.02), (0, 0.02), (w.len, 0.02), (w.len, -0.02)]
            w.m.poly([w.at(c, z(a + c) + high, o) for c, o in top], mat)


def arch(w, s, z, rx, ry, mat, out, wide=0.0, n=12):
    """Half an ellipse on the wall round (s, z): filled, or a band `wide` round it."""
    turn = [math.pi * k / n for k in range(n + 1)]
    spots = lambda a, b: [(s + a * math.cos(t), z + b * math.sin(t)) for t in turn]  # noqa: E731
    line = spots(rx, ry)
    if not wide:
        w.m.poly([w.at(*q, out) for q in line], w.mats[mat])
        return
    far = spots(rx + wide, ry + wide)
    for a, b, c, d in zip(line, far, far[1:], line[1:], strict=False):
        w.m.poly([w.at(*q, out) for q in (a, b, c, d)], w.mats[mat])


def signboard(m, ground, at, way, wide, high, foot, board, post, stripe=None, below=0):
    """A board on two posts at `at` of the plan, its foot over the ground, seen from the right of
    `way`; `stripe`: a coloured band in its lower part; `below`: narrow boards under it."""
    z = ground(*at) + foot
    mats = {"board": looks.paint(board), "post": looks.paint(post, "wood")}
    a, b = ((at[0] + way[0] * d, at[1] + way[1] * d) for d in (-wide / 2, wide / 2))
    for q in (a, b):
        m.box(q, way, (0.055, 0.055), ground(*q) - 0.3, z + high + 0.05, mats["post"])
    m.box(at, way, (wide / 2, 0.04), z, z + high, mats["board"], bottom=True)
    w = Wall(m, a, b, mats | {"stripe": looks.paint(stripe or board)})
    if stripe:
        w.flat(0.06, wide - 0.06, z + 0.12, z + 0.34, "stripe", 0.05)
        m.box(at, way, (wide / 2 + 0.15, 0.14), z + high + 0.05, z + high + 0.13, mats["post"],
              bottom=True)  # fmt: skip
    for k in range(below):
        m.box(at, way, (0.4, 0.03), z - 0.2 * (k + 1), z - 0.2 * k - 0.06, mats["board"],
              bottom=True)  # fmt: skip


def spires(h):
    """Two square dormers with windows under the eaves and a steep pointed roof."""
    s, p, (lo, hi) = h.head, h.main, h.extent[h.head]
    mats = h.mats | {"wall": looks.material(*h.look["walls"]["gable"])}
    half, back, eaves, peak = 1.15, 1.0, 9.6, 12.8
    for at in (0.43, 0.87):
        y = h.sign(s) * (lo + (hi - lo) * at)
        c = (p.x0 + back + half, y)
        ring = [(c[0] + i * half, y + j * half) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        z0 = h.low + p.z(ring[0][0], y) - 0.2
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
            w.flat(0, w.len, z0, h.low + eaves, "wall")
            before = a[0] == b[0] < c[0]
            sides.flat_window(w, w.len / 2, h.low + eaves - 1.2, 1.7 if before else 0.75, 1.0,
                              h.look, "pair" if before else "sash")  # fmt: skip
        over = [(c[0] + (q[0] - c[0]) * 1.16, y + (q[1] - y) * 1.16) for q in ring]
        h.m.prism([h.xy(*q) for q in over], h.low + eaves - 0.14, h.low + eaves, h.mats["trim"],
                  bottom=True, top=False)  # fmt: skip
        for a, b in zip(over, [*over[1:], over[0]], strict=True):
            h.face([(*a, eaves), (*b, eaves), (*c, peak)], "roof")


def casements(h):
    """White bars between the casements and round them."""
    s, white = h.head, h.mats["frame"]
    lo, hi = h.extent[s]
    for at, kind, more in sides.row_of(h.look, "front", 1):
        if kind in DOORS:
            continue
        t = lo + (hi - lo) * at
        p = h.owner(s, t, 1)
        w = Wall(h.m, *(h.xy(*q) for q in p.side(s)), {"white": white})
        wide, tall, sill, n = sides.size(kind, more)
        a, z0 = t - h.line(p, s)[0] - wide / 2, h.low + h.base + sill
        for k in range(n + 1):
            c = a + wide * k / n
            w.slab(c - 0.075, c + 0.075, z0 - 0.02, z0 + tall, 0.03, "white", ends=False)
        for z in (z0 - 0.1, z0 + tall):
            w.slab(a - 0.075, a + wide + 0.075, z, z + 0.1, 0.045, "white")


def fans(h):
    """The walls of the porch: boards of the house's clapboard up to the sills, over them white wood
    with three lights under a wide fan, and a fan over the door and the light on each side of it."""
    p = next(q for q in h.parts if q is not h.main and q.kind == "hip")
    i, z, head = 0.25, h.low + h.base, h.low + p.low - 0.02
    sill, top = z + 0.78, z + 1.95
    x0, x1, y0, y1 = p.x0 + i, p.x1 - i, p.y0 + i, p.y1
    mats = h.mats | {"white": looks.paint(WHITE, "wood")}

    def light(w, s, wide, low, bars):
        w.flat(s - wide / 2, s + wide / 2, low, top, "glass", 0.02)
        for k in range(1, bars + 1):
            q = low + (top - low) * k / (bars + 1)
            w.flat(s - wide / 2, s + wide / 2, q - 0.02, q + 0.02, "white", 0.03)

    def fan(w, s, z, half, high, mat="glass"):
        arch(w, s, z, half, high, mat, 0.02)
        arch(w, s, z, half, high, "white", 0.035, 0.06)
        for t in (0.25, 0.5, 0.75):
            c, d = half * math.cos(math.pi * t), high * math.sin(math.pi * t)
            line = [(s - 0.012, z), (s + 0.012, z), (s + c + 0.012, z + d), (s + c - 0.012, z + d)]
            w.m.poly([w.at(*q, 0.03) for q in line], w.mats["white"])

    def side(a, b):
        w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
        w.flat(0, w.len, z, sill, "wall")
        w.flat(0, w.len, sill, head, "white")
        w.slab(0, w.len, sill - 0.1, sill, 0.06, "white")
        return w

    w = side((x0, y0), (x1, y0))
    t = min(max(h.groups[0][0] - x0, 0.6), w.len - 0.6)
    w.flat(t - 0.56, t + 0.56, z, sill, "white", 0.065)
    sides.door(w, t - 0.46, t + 0.46, z, z + 2.0, "door", {}, 0.0, 2)
    w.flat(t - 0.33, t + 0.33, z + 0.95, z + 1.85, "glass", 0.04)
    fan(w, t, z + 2.08, 0.42, 0.36)
    for s in (t - 0.95, t + 0.95):
        light(w, s, 0.42, sill, 2)
        fan(w, s, z + 2.08, 0.2, 0.3)
    each = 0.62
    for a, b, guess in (((x0, y1), (x0, y0), False), ((x1, y0), (x1, y1), True)):
        with h.m.inferred(lambda mat, guess=guess: guess):  # no picture shows the east side
            w = side(a, b)
            c = w.len / 2
            for k in (-1, 0, 1):
                light(w, c + k * (each + 0.1), each, sill, 1)
            fan(w, c, z + 2.08, 0.95, 0.42)


def build(m, p):
    if h := raised(m, p, SPIRES):
        spires(h)
    if h := raised(m, p, CLOSED, Room):
        with m.inferred():
            s, t = h.head, h.groups[0][0]
            deep = h.look["porches"][0]["deep"]
            flight(h, s, spot(h, s, t, deep), 0.75, looks.paint("#26282a", "metal"), 0.9, deep)
    raised(m, p, ORIEL, Oriel)
    if h := raised(m, p, WING):
        casements(h)
    # an open porch without posts: its floor, steps, ceiling and roof
    bare = {"kind": "open", "posts": "none", "rail": False}
    if h := raised(m, p, FANS, porch=bare):
        fans(h)
        porch = next(q for q in h.parts if q is not h.main and q.kind == "hip")
        flight(h, h.head, (h.groups[0][0], porch.y0 + 0.25), 0.7, looks.paint(WHITE, "metal"))
    if h := raised(m, p, STOOP):
        s, t = h.head, h.groups[0][0]
        flight(h, s, spot(h, s, t, 1.2), 0.75, looks.paint(WHITE, "wood"), 0.9, 1.1)
    if h := raised(m, p, FLATS):
        s = h.head
        porch = next(q for q in h.parts if q.kind.startswith("ridge") and q.low < 5)
        flight(h, s, (porch.x0 + 0.25, h.sign(s) * h.groups[0][0]), 0.75, h.mats["rail"])
        at, way = h.xy(-3.6, 5.6), (-h.v[0], -h.v[1])
        signboard(m, p.z, at, way, 1.5, 1.2, 1.1, "#d9d6bd", "#6b665e")
