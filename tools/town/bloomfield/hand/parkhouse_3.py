"""The park building beside John F. Kennedy Drive North as the engine house of an inclined plane of
the Morris Canal: plane 11 east climbed the hill near here, 0.3 to 0.9 km to the north. The outline,
the height, the dark roof and the red boards of three sides are those of the building that stands
here (looks/3_3.json). The south front is an invention after photographs of engine houses and planes
in the Historic American Engineering Record, HAER NJ-29 (numbers 86, 117, 161 and 162): rough stone,
lettering in white, a track that rises from the lawn to the roof, and a boat on its way up
(canalboat.py). The room behind the door is rooms/parkhouse_3.py."""

import math
from pathlib import Path

import build as kit
import doorway
import fronts
import letters
import looks
from canalboat import DARK, GAUGE, IRON, OAK, OAK2, ROPE, SEAT, WHITE, WORN, boat, car
from facade import Wall
from shaped import Shaped
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

ID, KEY = "468475960", "bloomfield_parkhouse"
SOUTH = ((511.61, 545.54), (531.98, 552.25))  # the stone front, from left to right
DOOR, HEAD = (5.9, 7.9), 2.4  # metres along it, and over the floor
PANES = ((1.5, 2.6), (3.7, 4.8), (19.4, 20.5))  # its windows, all at one height
SILL, LINTEL, REVEAL = 1.0, 2.15, 0.3
TRACK, FOOT, HIGH, DROP = 16.4, -31.0, 4.75, -0.7  # the track's middle; where it starts before the
#   front; the top of its rails at the front and at its foot, over the floor
BANK = 16.6  # metres of the track that lie on the stone bank, the rest on the trestle
SHEAVE = (1.6, 5.3, 0.75)  # behind the front, over the floor, radius
ROPES = (-0.3, 0.3)

STONE = looks.material("fieldstone", "#8f8878")
QUOIN, SLATE = looks.material("limestone", "#a39c8c"), looks.paint("#8b867a", "stone")
GRAVEL = looks.paint("#8a8478", "gravel")
MATS = {
    "wall": STONE,
    "quoin": QUOIN,
    "sill": SLATE,
    "door": looks.paint("#3f5a48", "wood"),
    "ledge": looks.paint("#35503f", "wood"),
    "iron": IRON,
    "frame": WHITE,
    "timber": DARK,
    "letters": looks.paint("#e6e1d2"),
    "board": WHITE,
    "ink": looks.paint("#2c3a33"),
    "glass": ("glass", "window", "#2b3640"),
    "lamp": looks.paint("#f3dfa8"),
}


def local(m, low):
    """The building's frame: x along the stone front, y into the house, z over its floor."""
    (x0, y0), (x1, y1) = SOUTH
    d = math.dist(*SOUTH)
    u = ((x1 - x0) / d, (y1 - y0) / d)
    return Shaped(m, (x0, y0, low), (*u, 0), (-u[1], u[0], 0))


def build(m, p):
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    known = looks.table(Path(__file__).parents[1])[ID]
    ring, low = list(orient(Polygon(b["body"][0][0])).exterior.coords), b["low"]
    near = [
        (s, q["body"][0][1])
        for q in p.d["buildings"]
        if q["id"] != ID
        for s in [Polygon(q["body"][0][0]).buffer(0)]
        if s.distance(Polygon(ring)) < 2
    ]
    old = fronts.Block.pieces
    fronts.Block.pieces = lambda self, walls, *rest: old(
        self, [w for w in walls if w[2] != "right"], *rest
    )
    try:
        kit.block(m, p, b, known, looks.of(b, known), near, p.shape("road"), 2)
    finally:
        fronts.Block.pieces = old
    with m.inferred():
        mansard(m, ring, b, known)
        s = local(m, low)
        ground = lambda x, y: p.z(*s.at(x, y, 0)[:2]) - low  # noqa: E731
        front(m, p, low, b["body"][0][1], ground)
        track(s, ground)
        sign(s, ground)
        path(m, p, s)


def front(m, p, low, top, ground):
    """Rough stone with worked corners, small windows and a door of planks."""
    w = Wall(m, *SOUTH, MATS)
    foot = low + min(ground(w.len * k / 8, 0) for k in range(9)) - 0.3
    holes = sorted([(*DOOR, 0.02, HEAD), *((*q, SILL, LINTEL) for q in PANES)])
    s = 0.0
    for a, b, z0, z1 in holes:
        w.flat(s, a, foot, top, "wall")
        w.flat(a, b, foot, low + z0, "wall")
        w.flat(a, b, low + z1, top, "wall")
        s = b
    w.flat(s, w.len, foot, top, "wall")
    doorway.sides(w, DOOR, (low + 0.02, low + HEAD))
    doorway.leaves(w, KEY, DOOR, (low + 0.02, low + HEAD), p.d["origin"])
    lump = lambda *q: doorway.lump(w, *q)  # noqa: E731
    lump((DOOR[0] - 0.3, DOOR[1] + 0.3), (low + HEAD, low + 2.66), (-0.02, 0.05), "timber")
    for a, b in PANES:
        window(w, a, b, low)
    for end, way in ((0, 1), (w.len, -1)):  # the corner stones, long and short in turn
        z, k = foot, 0
        while z < low + 2.7:
            long = (0.62, 0.38)[k % 2]
            lump(
                sorted((end, end + way * long)),
                (z + 0.012, min(z + 0.33, low + 2.7)),
                (-0.01, 0.035),
                "quoin",
            )
            z, k = z + 0.34, k + 1
    for side, way in ((DOOR[0], -1), (DOOR[1], 1)):
        z, k = low + 0.02, 0
        while z < low + HEAD - 0.1:
            long = (0.42, 0.26)[k % 2]
            lump(
                sorted((side, side + way * long)),
                (z + 0.01, min(z + 0.33, low + HEAD)),
                (-0.01, 0.03),
                "quoin",
            )
            z, k = z + 0.34, k + 1
        lantern(lump, side + way * 0.72, low + 1.75)
    z, k = low + 0.02, 0  # the threshold, and steps down to the lawn
    out = 1.1
    while z > low + ground(sum(DOOR) / 2, -out) + 0.03 and k < 6:
        lump((DOOR[0] - 0.35 - 0.1 * k, DOOR[1] + 0.35 + 0.1 * k), (foot, z), (0, out), "sill")
        z, k, out = z - 0.16, k + 1, out + 0.34
    letters.write(w, "PLANE No 11 EAST", 0.36, 11.35, low + 1.5, "letters", 0.012)


def path(m, p, s):
    """Gravel trodden into the lawn, from the walk of the street to the door, clear of the trees."""
    way = [
        (6.9, -1.0),
        (6.7, -2.6),
        (5.4, -4.2),
        (2.6, -5.0),
        (-1.2, -5.2),
        (-4.6, -5.4),
        (-7.6, -6.2),
    ]
    rims = []
    for k, (x, y) in enumerate(way):
        (x0, y0), (x1, y1) = way[max(k - 1, 0)], way[min(k + 1, len(way) - 1)]
        d = math.dist((x0, y0), (x1, y1))
        n = ((y0 - y1) / d, (x1 - x0) / d)
        a, b = 0.78 + 0.14 * math.sin(2.6 * k), 0.78 + 0.14 * math.sin(3.7 * k + 1)
        rims.append([s.at(x + n[0] * q, y + n[1] * q, 0)[:2] for q in (a, a - 0.3, 0.3 - b, -b)])
    for r, q in zip(rims, rims[1:], strict=False):
        for j in range(3):
            pts = [r[j], r[j + 1], q[j + 1], q[j]]
            tall = [0.035 if i in (1, 2) else -0.03 for i in (j, j + 1, j + 1, j)]
            pts = [(*e, p.z(*e) + t) for e, t in zip(pts, tall, strict=True)]
            m.tris(pts, [(0, 1, 2), (0, 2, 3)], GRAVEL)


def window(w, a, b, low):
    """Many small panes in a white frame, deep in the stone."""
    z0, z1 = low + SILL, low + LINTEL
    doorway.sides(w, (a, b), (z0, z1), back=REVEAL)
    w.flat(a, b, z0, z1, "glass", -REVEAL + 0.03)
    lump = lambda *q: doorway.lump(w, *q)  # noqa: E731
    at = (-REVEAL + 0.035, -REVEAL + 0.075)
    for q in ((a, a + 0.06), (b - 0.06, b)):
        lump(q, (z0, z1), at, "frame")
    for q in ((z0, z0 + 0.06), (z1 - 0.06, z1), ((z0 + z1) / 2 - 0.025, (z0 + z1) / 2 + 0.025)):
        lump((a + 0.06, b - 0.06), q, at, "frame")
    for k in (1, 2, 3):
        s = a + (b - a) * k / 4
        lump((s - 0.012, s + 0.012), (z0 + 0.06, z1 - 0.06), (at[0], at[1] - 0.01), "frame")
    for k in (0.25, 0.75):
        z = z0 + (z1 - z0) * k
        lump((a + 0.06, b - 0.06), (z - 0.012, z + 0.012), (at[0], at[1] - 0.012), "frame")
    lump((a - 0.14, b + 0.14), (z0 - 0.13, z0), (-0.04, 0.09), "sill")
    lump((a - 0.2, b + 0.2), (z1, z1 + 0.2), (-0.02, 0.04), "timber")


def lantern(lump, s, z):
    lump((s - 0.03, s + 0.03), (z - 0.05, z + 0.4), (0, 0.02), "iron")
    lump((s - 0.012, s + 0.012), (z + 0.33, z + 0.36), (0, 0.17), "iron")
    lump((s - 0.09, s + 0.09), (z + 0.24, z + 0.28), (0.06, 0.24), "iron")
    lump((s - 0.05, s + 0.05), (z + 0.28, z + 0.33), (0.1, 0.2), "iron")
    lump((s - 0.06, s + 0.06), (z + 0.01, z + 0.24), (0.09, 0.21), "lamp")
    lump((s - 0.08, s + 0.08), (z - 0.02, z + 0.01), (0.07, 0.23), "iron")
    for a in (-0.08, 0.065):
        for o in (0.07, 0.215):
            lump((s + a, s + a + 0.015), (z + 0.01, z + 0.24), (o, o + 0.015), "iron")


def track(s, ground):
    """The incline: rails on ties, on a bank of stone and then on a trestle, with the boat."""
    rise = HIGH - DROP
    long = math.hypot(FOOT, rise)
    t = s.inner((TRACK, FOOT, DROP), lean=math.degrees(math.atan2(rise, -FOOT)))
    end = long + 1.0  # the rails end on the roof
    cos = -FOOT / long
    level = lambda n, down=0.0: DROP + rise * (n - FOOT) / -FOOT - down / cos  # noqa: E731
    mid, below = s.inner((TRACK, 0, 0)), lambda x, y: ground(x + TRACK, y)
    bank(mid, below, level)
    trestle(mid, below, level)
    for way in (-1, 1):
        x = way * GAUGE
        t.box(
            (x - 0.035, x + 0.035), (0, end), (-0.025, 0), WORN
        )  # the head, bright from the wheels
        t.box((x - 0.014, x + 0.014), (0, end), (-0.09, -0.025), IRON)
        t.box((x - 0.065, x + 0.065), (0, end), (-0.105, -0.09), IRON)
        t.box((x - 0.15, x + 0.15), (BANK - 0.3, long - 0.15), (-0.66, -0.265), OAK2)
        t.box((x - 0.16, x + 0.16), (end - 0.05, end + 0.25), (-0.26, 0.5), OAK)
    t.box((-2.3, 2.3), (end + 0.02, end + 0.2), (0.12, 0.4), OAK)
    n = int(end / 0.62)
    for k in range(n + 1):
        y = 0.12 + (end - 0.24) * k / n
        odd = 0.05 * math.sin(5.1 * k)
        t.box(
            (-2.45 + odd, 2.45 + odd),
            (y - 0.1, y + 0.1),
            (-0.265, -0.105),
            (OAK, OAK2, OAK2)[k % 3],
        )
    for k in range(17):  # planks to walk on, between the rails and beside them
        x = -2.4 + 0.28 * k
        if abs(abs(x + 0.13) - GAUGE) > 0.2:
            t.box(
                (x, x + 0.262),
                (BANK - 0.1 + 0.09 * (k % 3), end - 0.02),
                (-0.105, -0.06),
                (OAK, OAK2)[k * 7 % 3 == 1],
            )
    at = 9.6  # where the car stands: halfway
    c = t.inner((0, at, 0))
    car(c)
    boat(c.inner((0, 0.2, SEAT)))
    rope(s, t, at, end)


def bank(s, ground, level):
    """Rough stone on both sides, a coping on it, gravel between."""
    n, half = 11, 2.75
    ys = [FOOT + (BANK * 0.985) * k / n for k in range(n + 1)]
    top = [level(y, 0.2) for y in ys]
    for way in (-1, 1):
        x = way * half
        low = [min(ground(x, y), top[k]) - 0.35 for k, y in enumerate(ys)]
        for k in range(n):
            a, b = ys[k], ys[k + 1]
            pts = [(x, a, low[k]), (x, b, low[k + 1]), (x, b, top[k + 1]), (x, a, top[k])]
            s.face(STONE, *(pts if way > 0 else pts[::-1]))
            if top[k] > ground(x, a) - 0.05:
                lo, hi = sorted((way * (half - 0.32), way * (half + 0.06)))
                s.bar(
                    [
                        (lo, a + 0.01, top[k] - 0.1),
                        (hi, a + 0.01, top[k] - 0.1),
                        (hi, b - 0.01, top[k + 1] - 0.1),
                        (lo, b - 0.01, top[k + 1] - 0.1),
                    ],
                    [
                        (lo, a + 0.01, top[k] + 0.07),
                        (hi, a + 0.01, top[k] + 0.07),
                        (hi, b - 0.01, top[k + 1] + 0.07),
                        (lo, b - 0.01, top[k + 1] + 0.07),
                    ],
                    QUOIN,
                )
    for k in range(n):
        s.face(
            GRAVEL,
            (-half, ys[k], top[k]),
            (half, ys[k], top[k]),
            (half, ys[k + 1], top[k + 1]),
            (-half, ys[k + 1], top[k + 1]),
        )
    y, z = ys[-1], min(ground(-half, ys[-1]), ground(half, ys[-1])) - 0.35
    s.face(STONE, (half, y, z), (-half, y, z), (-half, y, top[-1]), (half, y, top[-1]))
    y = ys[0]
    s.face(
        STONE,
        (-half, y, top[0] - 0.9),
        (half, y, top[0] - 0.9),
        (half, y, top[0]),
        (-half, y, top[0]),
    )


def trestle(s, ground, level):
    """Bents of four posts with braces crossed between them."""
    first, last, n = FOOT + BANK + 1.1, -1.25, 5
    ys = [first + (last - first) * k / n for k in range(n + 1)]
    feet = []
    for y in ys:
        cap = level(y, 0.665)
        spots = (
            (-2.75, -2.05),
            (-GAUGE + 0.75, -GAUGE + 0.75),
            (GAUGE - 0.75, GAUGE - 0.75),
            (2.75, 2.05),
        )
        z = min(ground(x, y) for x, _ in spots)
        feet.append((z + 0.2, cap))
        s.box((-3.2, 3.2), (y - 0.3, y + 0.3), (z - 0.4, z + 0.12), SLATE)  # footing, sill, cap
        s.box((-3.05, 3.05), (y - 0.14, y + 0.14), (z + 0.12, z + 0.38), OAK2)
        s.box((-2.5, 2.5), (y - 0.15, y + 0.15), (cap - 0.3, cap), OAK)
        for x0, x1 in spots:
            s.beam((x0, y, z + 0.38), (x1, y, cap - 0.3), 0.24, 0.24, OAK2, (0, 1, 0))
        if cap - z > 1.5:
            for way in (-1, 1):  # one on each face of the bent
                s.beam(
                    (way * 2.62, y + way * 0.16, z + 0.45),
                    (-way * 2.1, y + way * 0.16, cap - 0.4),
                    0.07,
                    0.2,
                    OAK,
                    (0, 1, 0),
                )
    for k in range(n):
        (z0, c0), (z1, c1) = feet[k], feet[k + 1]
        for way in (-1, 1):
            s.beam(
                (way * 2.72, ys[k], z0 + 0.3),
                (way * 2.17, ys[k + 1], c1 - 0.42),
                0.09,
                0.2,
                OAK,
                (1, 0, 0),
            )
            s.beam(
                (way * 2.17, ys[k], c0 - 0.42),
                (way * 2.72, ys[k + 1], z1 + 0.3),
                0.09,
                0.2,
                OAK2,
                (1, 0, 0),
            )


def rope(s, t, at, end):
    """Two ropes from the car up over the sheaves on the roof and down to the drum, rollers under
    them, and the tail rope that goes round a sheave at the foot."""
    y, z, r = SHEAVE

    def back(q):
        """A point of the track's frame in the building's."""
        d = [a - b for a, b in zip(t.at(*q), s.o, strict=True)]
        return tuple(sum(a * b for a, b in zip(d, axis, strict=True)) for axis in s.axes)

    front_ = at + 11.8
    for dx in ROPES:
        a = back((dx, front_ - 0.1, 0.74))
        # where the line from the car touches the wheel; from there round to the far side
        up = (
            math.atan2(z - a[2], y - a[1])
            + math.asin(r / math.hypot(z - a[2], y - a[1]))
            + math.pi / 2
        )
        arc = [
            (TRACK + dx, y + r * math.cos(up * (1 - k / 7)), z + r * math.sin(up * (1 - k / 7)))
            for k in range(8)
        ]
        for p, q in zip([a, *arc], [*arc, (TRACK + dx, y + r, 4.38)], strict=True):
            s.rod(p, q, 0.028, ROPE, 7)
        c = (TRACK + dx, y, z)
        s.wheel(c, (1, 0, 0), r - 0.02, 0.1, IRON, 0.09, 0.12, 6, 28)
        for e in (-0.075, 0.05):
            s.turned(
                (c[0] + e, y, z),
                (c[0] + e + 0.025, y, z),
                [(0, r - 0.1), (0, r + 0.06), (0.025, r + 0.06), (0.025, r - 0.1), (0, r - 0.1)],
                IRON,
                28,
            )
        t.rod((dx, at - 0.2, 0.74), (dx, 7.9, 0.27), 0.028, ROPE, 7)
        t.rod((dx, 7.9, 0.27), (dx, 1.2, 0.27), 0.028, ROPE, 7)
    s.rod((TRACK - 0.85, y, z), (TRACK + 0.85, y, z), 0.06, IRON)
    for x in (TRACK - 0.75, TRACK + 0.75):  # the head frame
        s.box((x - 0.13, x + 0.13), (y - 1.3, y + 1.5), (4.3, 4.56), OAK2)
        s.box((x - 0.13, x + 0.13), (y - 0.13, y + 0.13), (4.5, z - 0.08), OAK)
        s.box((x - 0.15, x + 0.15), (y - 0.2, y + 0.2), (z - 0.1, z + 0.14), IRON)
        s.beam((x, y - 1.2, 4.55), (x, y - 0.1, z - 0.2), 0.16, 0.18, OAK, (1, 0, 0))
        s.beam((x, y + 1.4, 4.55), (x, y + 0.1, z - 0.2), 0.16, 0.18, OAK, (1, 0, 0))
    s.box((TRACK - 0.55, TRACK + 0.55), (y + r - 0.3, y + r + 0.3), (4.3, 4.52), DARK)  # the hatch
    for k in range(9):
        q = 2.0 + 3.4 * k
        if at - 0.6 < q < front_ + 0.6 or q > end - 1.5:
            continue
        t.rod((-0.5, q, 0.12), (0.5, q, 0.12), 0.12, IRON, 14)
        t.rod((-0.62, q, 0.12), (0.62, q, 0.12), 0.03, WORN, 8)
        for x in (-0.6, 0.6):
            t.box((x - 0.05, x + 0.05), (q - 0.14, q + 0.14), (-0.12, 0.18), OAK)
    t.wheel((0, 1.2, 0.27), (0, 0, 1), 0.33, 0.12, IRON, 0.07, 0.09, 6, 24)
    t.rod((0, 1.2, -0.2), (0, 1.2, 0.42), 0.05, IRON)
    t.box((-0.7, 0.7), (1.08, 1.32), (-0.15, 0.1), OAK)


def sign(s, ground):
    """The board beside the way to the track, for those who come over the lawn from the street."""
    x, y, turn = 10.6, -17.5, -42
    q = s.inner((x, y, ground(x, y)), turn=turn)
    for e in (-1.5, 1.5):
        q.box((e - 0.07, e + 0.07), (0.0, 0.14), (-0.4, 2.2), OAK2)
        q.bar(
            [
                (e - 0.09, -0.02, 2.2),
                (e + 0.09, -0.02, 2.2),
                (e + 0.09, 0.16, 2.2),
                (e - 0.09, 0.16, 2.2),
            ],
            [
                (e - 0.01, 0.06, 2.32),
                (e + 0.01, 0.06, 2.32),
                (e + 0.01, 0.08, 2.32),
                (e - 0.01, 0.08, 2.32),
            ],
            OAK2,
        )
    for k in range(4):
        q.box(
            (-1.7, 1.7), (-0.05 + 0.004 * (k % 2), 0.0), (1.02 + 0.265 * k, 1.28 + 0.265 * k), WHITE
        )
    for z in (0.96, 2.08):
        q.box((-1.76, 1.76), (-0.075, 0.0), (z, z + 0.06), DARK)
    a, b = q.at(-1.7, -0.05, 0), q.at(1.7, -0.05, 0)
    w = Wall(s.m, a[:2], b[:2], MATS)
    letters.write(w, "Boats uphill.", 0.29, 1.7, a[2] + 1.63, "ink", 0.006)
    letters.write(w, "Please wait your turn.", 0.19, 1.7, a[2] + 1.22, "ink", 0.006)


def mansard(m, ring, b, known):
    """The steep dark roof from an edge before the walls up to the flat deck."""
    pts, n = ring[:-1], len(ring) - 1
    out = []
    for i in range(n):
        a, v, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        n1, n2 = (
            ((e[1] - d[1]) / math.dist(d, e), (d[0] - e[0]) / math.dist(d, e))
            for d, e in ((a, v), (v, c))
        )
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        out.append(((n1[0] + n2[0]) / k, (n1[1] + n2[1]) / k))

    def line(d, z):
        return [(v[0] + o[0] * d, v[1] + o[1] * d, z) for v, o in zip(pts, out, strict=True)]

    top, foot = b["body"][0][1] + 0.02, b["low"] + 2.7
    roof, edge = ("shingle", "roof_" + known["roof"][1:], known["roof"]), looks.paint(known["trim"])
    walls, under = line(0, foot), line(0.75, foot)
    fascia, high = line(0.75, foot + 0.16), line(0, top)
    for low, up, mat in ((walls, under, edge), (under, fascia, edge), (fascia, high, roof)):
        for i in range(n):
            j = (i + 1) % n
            m.poly([low[i], low[j], up[j], up[i]], mat)
