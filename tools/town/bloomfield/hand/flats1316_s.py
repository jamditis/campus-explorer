"""Two flat buildings, two garden apartments and a pair of brick offices. The brick
apartment house on Broad Street with what its look (looks/0_3.json) cannot say: the white
chimneys, the round vent and the stair head on its flat roof, and the entry.

The roof: seen over the north wall in the photograph of 25 September 2021 that the look names; the
places from the marks on the aerial of 2020. The entry's transom, sidelights and metal scrollwork:
the NJDEP survey names them; the white arch over it was seen in the street in October 2026.
UNVERIFIED: their sizes, the pattern, the objects' depth, how flat the arch is.

The long cream block behind it (INSTITUTE, looks/0_2.json): at both doors a half-round portico on
four slim columns, with steps up from both sides behind solid walls, small panes in the doors and
a transom over them, as seen in the street in October 2026. UNVERIFIED: their sizes.

The two garden apartments beside their shared drive (ROWS, looks/0_3.json): their floors lie four
steps over the lawn, the row of cream garage doors in the long wall stands on the drive, lower than
a look can put it. UNVERIFIED: the number and the size of the garage doors.

The brick offices (OFFICES, looks/0_2.json) are the kit's house, drawn finely whatever their
distance from the route, for the six over six panes that were seen in the street."""

import math
from pathlib import Path

import build as town
import furniture
import garden
import houses
import looks
import sides
from facade import Wall
from letters import write
from shapely.geometry import LineString, Point, Polygon

ID, INSTITUTE = "1316392823", "1316392824"
ROWS = {"1316392820": "n", "1316392821": "s"}  # the side at the drive
OFFICES = "1316392822"
IDS = {ID, INSTITUTE, OFFICES, *ROWS}
CREAM, STEP, RAIL = (looks.paint("#ece6d6"), looks.paint("#aaa69c", "concrete"),
                     looks.paint("#2b2d2e", "metal"))  # fmt: skip
WHITE, CAP = looks.paint("#e4e3de"), looks.paint("#7d7e7c", "metal")
# x, y, half its length and width, metres over the parapet
STACKS = [(60.6, 491.0, 0.4, 0.4, 1.4), (58.6, 491.3, 0.5, 0.5, 1.9), (59.0, 499.4, 0.3, 0.3, 1.2)]
VENTS = [(60.4, 499.0, 0.6, 1.6), (53.0, 497.6, 0.6, 1.5)]
HEAD = (57.0, 498.0)  # the stair's, with a sloping roof


def build(m, p):
    here = {b["id"] for b in p.d["buildings"]}  # one square alone has not all five
    if INSTITUTE in here:
        b, known, look = block(m, p, INSTITUTE)
        a, c = b["body"][0][0][:2]  # the front, from its left end
        w = Wall(m, a, c, look["mats"] | {"cream": CREAM, "step": STEP, "rail": RAIL})
        with m.inferred():
            for at in (0.25, 0.75):
                portico(w, w.len * at, b["low"], b["low"] + known["levels"][1])
    if ID in here:
        house(m, p, *block(m, p, ID))
    for key, side in ROWS.items():
        if key in here:
            garages(m, home(m, p, key), side)
    if OFFICES in here:
        boards(home(m, p, OFFICES, 2))


def home(m, p, key, detail=None):
    """The kit's house from its look."""
    b = next(q for q in p.d["buildings"] if q["id"] == key)
    known, road = looks.table(Path(__file__).parent.parent)[key], p.shape("road")
    b = looks.shaped(b, known)
    h = houses.House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(detail or p.own.detail(Point(b["at"])))
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts
    return h


def boards(h):
    """The dark green boards of the two shops, gold letters on them, and three bent lamps over each;
    the stone beam over the wide windows. Seen in the street, December 2026."""
    s = h.head
    ends = [h.xy(*q) for q in h.owner(s, h.extent[s][0] + 1.0, 1).side(s)]
    far = [h.xy(*q) for q in h.owner(s, h.extent[s][1] - 1.0, 1).side(s)]
    rows = ((ends[0], ends[1], ("Premier Family", "Dentistry"), 0.24),
            (far[0], far[1], ("iCare Pharmacy",), 0.3))  # fmt: skip
    for a, b, words, high in rows:
        w = Wall(h.m, a, b, {"green": looks.paint("#22443a"), "gold": looks.paint("#d6c68f"),
                 "beam": looks.paint("#b9b0a2"), "iron": RAIL})  # fmt: skip
        z, c, tall = h.low + h.base + 2.98, w.len / 2, 0.34 + 0.36 * len(words)
        w.slab(0.35, w.len - 0.35, z - 0.3, z - 0.06, 0.08, "beam")
        w.slab(c - 1.35, c + 1.35, z, z + tall, 0.1, "green")
        for k, text in enumerate(reversed(words)):
            write(w, text, high, c, z + 0.18 + 0.36 * k, "gold", 0.13, 0.9, face="DejaVu Serif")
        for e in (-0.8, 0.0, 0.8):
            x, y, q = w.at(c + e, z + tall + 0.22, 0.02)
            x1, y1, _ = w.at(c + e, 0, 0.5)
            furniture.beam(h.m, (x, y, q), (x1, y1, q + 0.06), 0.014, RAIL)
            h.m.prism(garden.ring_of((x1, y1), 0.09), q - 0.1, q + 0.06, RAIL, bottom=True)


def garages(m, h, side):
    """Eight garage doors at the foot of a house's long wall."""
    q, y = h.main, h.wall_line(h.main, side)
    ends = [h.xy(x, y) for x in ((q.x1, q.x0) if side == "n" else (q.x0, q.x1))]
    w, wide = Wall(m, *ends, h.mats), 1.3
    for k in range(8):
        s = w.len * (k + 0.5) / 8
        z = max(h.ground(*w.at(t, 0, 0.3)[:2]) for t in (s - wide, s + wide)) + 0.02
        w.slab(s - wide - 0.1, s + wide + 0.1, z - 0.3, z + 2.25, 0.03, "trim")
        w.slab(s - wide, s + wide, z, z + 2.15, 0.05, "garage")
        for j in range(1, 4):
            w.flat(s - wide, s + wide, z + 0.54 * j - 0.012, z + 0.54 * j + 0.012, "iron", 0.056)


def block(m, p, key):
    """The kit's building from its look: (its row in the plan, the table's look, the whole look)."""
    b = next(q for q in p.d["buildings"] if q["id"] == key)
    known = looks.table(Path(__file__).parent.parent)[key]
    look, ground = looks.of(b, known), Polygon(b["body"][0][0])
    near = [
        (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1] or q["low"] + 7.0)
        for q in p.d["buildings"]
        if q["id"] != key
    ]
    near = [q for q in near if q[0].distance(ground) < 2]
    far = ground.distance(LineString(p.own.ROUTE))
    town.block(m, p, b, known, look, near, p.shape("road"), 2 if far < p.own.NEAR else 1)
    return b, known, look


def house(m, p, b, known, look):
    ring = b["body"][0][0]
    a, c = ring[10], ring[11]  # the front, from its left end
    d = math.dist(a, c)
    u = ((c[0] - a[0]) / d, (c[1] - a[1]) / d)
    top = b["body"][0][1]
    along = town.fronts.Block(
        m, ring, b["low"], top, known, look["mats"], town.heading(b, known, p.shape("road"))
    )
    lo, hi = along.extent["front"]
    way = along.along("front")
    mid = (lo + hi) / 2 - a[0] * way[0] - a[1] * way[1]  # where the look puts its door
    with m.inferred():
        roof(m, u, top - known["parapet"], top)
        entry(
            Wall(m, a, c, look["mats"] | {"iron": looks.paint("#2b2d2e", "metal")}),
            b["low"] + known["levels"][1],
            mid,
        )
        lampposts(m, a, u, mid, b["low"], p.z)


def lampposts(m, a, u, mid, low, ground):
    """A white post with a round lamp at each side of the lowest step."""
    white, glow = looks.paint("#eeeeea", "metal"), looks.paint("#f4efdc", "plaster")
    for way in (-1, 1):
        s, out = mid + way * 1.75, 2.7
        c = (a[0] + u[0] * s + u[1] * out, a[1] + u[1] * s - u[0] * out)
        z = ground(*c)
        for r, z0, z1, mat in ((0.11, -0.2, 0.25, white), (0.045, 0.25, 2.05, white),
                               (0.1, 2.05, 2.12, white), (0.15, 2.12, 2.42, glow),
                               (0.08, 2.42, 2.5, white)):  # fmt: skip
            m.prism([(c[0] + r * math.cos(math.tau * k / 8), c[1] + r * math.sin(math.tau * k / 8))
                     for k in range(8)], z + z0, z + z1, mat, bottom=True)  # fmt: skip


def portico(w, s, low, floor):
    """A half-round roof on four slim columns over the landing before a door; along the wall a
    flight of steps from each side, a solid wall before each, a dark rail on it."""
    half, deep, head, n = 1.6, 1.7, floor + 2.95, 14
    turn = [math.pi * k / n for k in range(n + 1)]
    arc = lambda r: [w.at(s + r * math.cos(t), 0, r * math.sin(t))[:2] for t in turn]  # noqa: E731
    ring = lambda r: arc(r)[::-1]  # noqa: E731
    m, cream = w.m, w.mats["cream"]
    a, b, foot, top = s - 0.95, s + 0.95, floor + 2.4, floor + 2.75  # the transom
    w.flat(a - 0.09, b + 0.09, foot, top + 0.09, "cream", 0.02)
    w.flat(a, b, foot + 0.07, top, "glass", 0.03)
    for k in range(1, 6):
        w.flat(a + 1.9 * k / 6 - 0.014, a + 1.9 * k / 6 + 0.014, foot + 0.07, top, "frame", 0.04)
    for a, b in ((s - 0.82, s - 0.13), (s + 0.13, s + 0.82)):  # the panes of both leaves
        z0, z1, out = floor + 0.72, floor + 2.27, -0.115
        for k in (1, 2):
            t = a + (b - a) * k / 3
            w.flat(t - 0.014, t + 0.014, z0, z1, "frame", out)
        for k in (1, 2, 3):
            t = z0 + (z1 - z0) * k / 4
            w.flat(a, b, t - 0.014, t + 0.014, "frame", out)
    circle = lambda c, r: [(c[0] + r * math.cos(math.tau * k / 10),  # noqa: E731
                            c[1] + r * math.sin(math.tau * k / 10)) for k in range(10)]  # fmt: skip
    for r, z0, z1 in ((half, head, head + 0.3), (half + 0.12, head + 0.3, head + 0.42)):
        m.prism(ccw(ring(r)), z0, z1, cream, bottom=True)
    for t in (0.2, 1.15, math.pi - 1.15, math.pi - 0.2):
        c = w.at(s + 1.45 * math.cos(t), 0, 1.45 * math.sin(t))
        for r, z0, z1 in ((0.13, floor, floor + 0.12), (0.085, floor + 0.12, head - 0.12),
                          (0.13, head - 0.12, head)):  # fmt: skip
            m.prism(circle(c, r), z0, z1, cream)
    w.slab(s - half, s + half, low - 0.4, floor, deep, "step")
    w.slab(s - half, s + half, low - 0.4, floor + 0.02, deep + 0.12, "cream", back=deep)
    count = 6
    rise, tread = (floor - low) / count, 0.32
    for way in (-1, 1):
        for k in range(1, count):
            a, b = sorted(s + way * (half + tread * j) for j in (k - 1, k))
            w.slab(a, b, low - 0.4, floor - rise * k, 1.35, "step")
            w.slab(a, b, low - 0.4, floor - rise * k + 0.28, 1.5, "cream", back=1.35)
        far = s + way * (half + tread * (count - 1))
        for q, z in ((s + way * half, floor), (far, low + rise)):
            a, b = q - 0.025, q + 0.025
            w.slab(a, b, z, z + 0.95, 1.45, "rail", back=1.4)
        a, b = s + way * half, far
        bar = [(a, floor + 0.9), (b, low + rise + 0.9), (b, low + rise + 0.96), (a, floor + 0.96)]
        for q in (1.4, 1.45):
            face = [w.at(x, z, q) for x, z in bar]
            m.poly(face, RAIL)
            m.poly(face[::-1], RAIL)


def ccw(ring):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1], strict=True))
    return ring if area > 0 else ring[::-1]


def roof(m, u, z, top):
    for x, y, h, w, high in STACKS:
        m.box((x, y), u, (h, w), z, top + high, WHITE)
        m.box((x, y), u, (h * 0.6, w * 0.6), top + high, top + high + 0.2, CAP)
    for x, y, r, high in VENTS:
        turn = [math.tau * k / 10 for k in range(10)]
        for r1, z0, z1, mat in (
            (r, z, top + high, WHITE),
            (r + 0.06, top + high, top + high + 0.12, CAP),
        ):
            pts = [(x + r1 * math.cos(t), y + r1 * math.sin(t)) for t in turn]
            m.prism(pts, z0, z1, mat, bottom=True)
    v = (u[1], -u[0])  # out of the front

    # noqa: E731
    def at(s, o, h):
        return (HEAD[0] + u[0] * s + v[0] * o, HEAD[1] + u[1] * s + v[1] * o, h)

    low, high = top + 0.3, top + 1.5
    m.poly([at(-1, 1.2, z), at(1, 1.2, z), at(1, 1.2, high), at(-1, 1.2, high)], WHITE)
    m.poly([at(1, -1.2, z), at(-1, -1.2, z), at(-1, -1.2, low), at(1, -1.2, low)], WHITE)
    m.poly([at(1, 1.2, z), at(1, -1.2, z), at(1, -1.2, low), at(1, 1.2, high)], WHITE)
    m.poly([at(-1, -1.2, z), at(-1, 1.2, z), at(-1, 1.2, high), at(-1, -1.2, low)], WHITE)
    m.poly([at(-1, 1.2, high), at(1, 1.2, high), at(1, -1.2, low), at(-1, -1.2, low)], CAP)


def entry(w, z, s):
    """Beside and over the double door of the look (1.7 by 2.4 m): sidelights, and a flat arch of
    white stone round a glazed one."""
    half, side, head = 0.85, 0.42, 2.4
    out = half + side + 0.1
    w.flat(s - out - 0.12, s - half, z, z + head, "trim", 0.03)
    w.flat(s + half, s + out + 0.12, z, z + head, "trim", 0.03)
    for way in (-1, 1):
        a, c = sorted((s + way * (half + 0.1), s + way * (half + 0.1 + side)))
        w.flat(a, c, z + 0.5, z + head, "glass", 0.04)
        for k in range(5):
            sides.ring(w, (a + c) / 2, z + 0.7 + 0.38 * k, 0.15, 0.03, "iron", math.tau, 10, 0.05)
    foot = z + head + 0.02
    turn = [math.pi * k / 16 for k in range(17)]
    curve = lambda r, h: [(s + r * math.cos(t), foot + h * math.sin(t)) for t in turn]  # noqa: E731
    outer, inner = curve(out + 0.5, 1.12), curve(out, 0.72)
    white = looks.paint("#eeeade")
    w.m.poly([w.at(*q, 0.055) for q in inner], w.mats["glass"])
    for a, b, c, d in zip(inner, outer, outer[1:], inner[1:], strict=False):
        w.m.poly([w.at(*q, 0.2) for q in (a, b, c, d)], white)
        w.m.poly([w.at(*b), w.at(*c), w.at(*c, 0.2), w.at(*b, 0.2)], white)
        w.m.poly([w.at(*a, 0.2), w.at(*d, 0.2), w.at(*d, 0.04), w.at(*a, 0.04)], white)
    w.slab(s - 0.16, s + 0.16, foot + 0.66, foot + 1.22, 0.26, "trim")  # the keystone
    w.flat(s - out, s + out, foot - 0.04, foot + 0.05, "trim", 0.06)
    for t in (0.25, 0.5, 0.75):  # the bars of the fan
        x, y = out * math.cos(math.pi * t), 0.72 * math.sin(math.pi * t)
        w.m.poly([w.at(s - 0.03, foot, 0.06), w.at(s + 0.03, foot, 0.06),
                  w.at(s + x + 0.03, foot + y, 0.06), w.at(s + x - 0.03, foot + y, 0.06)],
                 w.mats["iron"])  # fmt: skip
    for k in (-1, 1):  # on the glass of both leaves
        for h in (1.0, 1.45, 1.9):
            sides.ring(w, s + k * half / 2, z + h, 0.17, 0.03, "iron", math.tau, 10, -0.1)
