"""The engine house behind the stone front of hand/parkhouse_3.py: the drum that winds the rope of
the inclined plane, the wheel that a man steered it by, a desk, and a model of the plane on a table
with a boat that climbs. An invention: no plan of the engine house of plane 11 east was found. The
hand wheel, the gear frame, the desk with the lamp and the chair follow photographs of plane houses
in the Historic American Engineering Record, HAER NJ-29 (numbers 167 and 168)."""

import math

import doorway
import hand_parkhouse_3 as outside
import letters
import looks
from canalboat import DARK, GAUGE, IRON, OAK, OAK2, ROPE, SEAT, WORN, boat, car, ring
from facade import Wall

KEY = outside.KEY
E0, E1, N0, N1, HIGH = 0.34, 20.9, 0.34, 9.4, 4.0  # the inside: along the front, into the house, up
PIT = (14.75, 18.3, 1.9, 5.1, -0.75)  # from and to both ways, its floor
DRUM = (
    15.05,
    17.45,
    3.5,
    1.18,
    1.15,
)  # from, to; its axle into the house and over the floor; radius
TEETH, SMALL = 60, 12  # of the big gear and of the small one
TABLE = (9.7, 13.7, 6.3, 7.5, 0.86)
STAND = (6.9, 7.3)  # the reading desk that faces the door
SECONDS, REST = 16, 4  # of the model boat's way up, and at each end

STONE, LIME = looks.material("fieldstone", "#b3ab9a"), looks.material("stucco", "#d2cab9")
WAIST = 1.0  # metres of bare stone under the limewash
BOARDS = [looks.paint(c, "wood") for c in ("#7d6c56", "#75644f", "#85745d", "#6f5f4b")]
CEILING = [looks.paint(c, "wood") for c in ("#8f7f68", "#877761")]
BRASS, PAPER = looks.paint("#a88647", "metal"), looks.paint("#e3dcc8")
RED, GREEN = looks.paint("#7e3527", "metal"), looks.paint("#39523f", "metal")
HILL, WATER = looks.paint("#5c6b41", "grass"), looks.paint("#4d6a70")
INK, LINE = looks.paint("#2c3a33"), looks.paint("#8c3a2a")
HATCH = looks.paint("#b8ad92")
GLOW = looks.paint("#f3dfa8")
MATS = {"wall": LIME, "stone": STONE, "ink": INK, "paper": PAPER, "timber": DARK}


def room(p):
    b = next(b for b in p.d["buildings"] if b["id"] == outside.ID)
    low = b["low"]
    s = outside.local(None, low)
    flat = lambda x, y: s.at(x, y, 0)[:2]  # noqa: E731
    return {
        "door": s.at(sum(outside.DOOR) / 2, 0, 0),
        "floor": low,
        "ceiling": low + HIGH,
        "outline": b["body"][0][0],
        "ring": [flat(x, y) for x, y in ((E0, N0), (E1, N0), (E1, N1), (E0, N1))],
        "card": holder(s.inner((*STAND, 0))).inner((0, 0.0, 0.026)),
        "draw": lambda m: draw(outside.local(m, low), p.d["origin"]),
    }


def draw(s, origin):
    walls(s)
    floor(s)
    beams(s)
    pit(s)
    drum(s, origin)
    steering(s)
    desk(s.inner((2.95, N1 - 0.02, 0)))
    chair(s.inner((3.1, N1 - 1.25, 0), turn=-160))
    stove(s, 1.05, 5.6)
    model(s, origin)
    stand(s.inner((*STAND, 0)))
    drawing(s)
    stores(s)
    lamps(s)


def walls(s):
    """Bare stone up to the waist, a rail of timber, limewash over it."""
    low, top = s.o[2], s.o[2] + HIGH
    at = lambda x, y: s.at(x, y, 0)[:2]  # noqa: E731
    d0, d1 = outside.DOOR
    holes = [
        (d0, d1, 0.0, outside.HEAD),
        *((*q, outside.SILL, outside.LINTEL) for q in outside.PANES),
    ]
    holes = sorted((E1 - b, E1 - a, z0, z1) for a, b, z0, z1 in holes)
    for a, b, gaps in (
        ((E1, N1), (E1, N0), ()),
        ((E0, N0), (E0, N1), ()),
        ((E0, N1), (E1, N1), ()),
        ((E1, N0), (E0, N0), holes),
    ):
        w = Wall(s.m, at(*a), at(*b), MATS)
        done = 0.0
        for c, d, z0, z1 in (*gaps, (w.len, w.len, 0, 0)):
            w.flat(done, c, low, low + WAIST, "stone")
            w.flat(done, c, low + WAIST, top, "wall")
            if c > done:
                rail = d if z0 else c  # the door cuts it, a window stands on it
                doorway.lump(
                    w, (done, rail), (low + WAIST - 0.09, low + WAIST), (0, 0.03), "timber"
                )
            done = d
            if c == d:
                continue
            w.flat(c, d, low, low + z0, "stone")
            w.flat(c, d, low + z1, top, "wall")
            if z0:  # the reveal reaches to the window's frame
                doorway.sides(w, (c, d), (low + z0, low + z1), back=N0 - outside.REVEAL)
            doorway.lump(w, (c - 0.2, d + 0.2), (low + z1, low + z1 + 0.2), (-0.02, 0.03), "timber")


def floor(s):
    """Planks from front to back, no two of a row ending side by side, round the pit."""
    x, k, wide = E0, 0, 0.27
    p0, p1, q0, q1, _ = PIT
    while x < E1 - 0.01:
        b = min(x + wide, E1)
        cuts = sorted({N0 + 2.9 + 1.7 * math.sin(2.4 * k), N0 + 6.4 + 1.5 * math.sin(1.7 * k + 1)})
        runs = [(N0, q0), (q1, N1)] if b > p0 and x < p1 else [(N0, N1)]
        for lo, hi in runs:
            ends = [lo, *(c for c in cuts if lo + 0.4 < c < hi - 0.4), hi]
            for j, (c, d) in enumerate(zip(ends, ends[1:], strict=False)):
                z = 0.02 + 0.003 * ((k + j) % 2)
                s.face(
                    BOARDS[(3 * k + 5 * j) % 4],
                    (x + 0.004, c + 0.003, z),
                    (b - 0.004, c + 0.003, z),
                    (b - 0.004, d - 0.003, z),
                    (x + 0.004, d - 0.003, z),
                )
            s.face(DARK, (x, lo, 0.01), (b, lo, 0.01), (b, hi, 0.01), (x, hi, 0.01))
        x, k = b, k + 1


def beams(s):
    """The boards under the roof, the beams that carry them, and posts with braces."""
    x, k = E0, 0
    while x < E1 - 0.01:
        b = min(x + 0.4, E1)
        s.face(CEILING[k % 2], (x, N1, HIGH), (b, N1, HIGH), (b, N0, HIGH), (x, N0, HIGH))
        x, k = b, k + 1
    for x in (2.0, 4.6, 9.0, 11.3, 13.6, 18.95):
        s.box((x - 0.1, x + 0.1), (N0, N1), (HIGH - 0.28, HIGH), OAK2)
    s.box((E0, E1), (5.5, 5.74), (HIGH - 0.56, HIGH - 0.28), OAK)
    for x in (4.6, 9.0, 13.6, 18.95):
        s.box((x - 0.11, x + 0.11), (5.51, 5.73), (0, HIGH - 0.56), OAK)
        s.box((x - 0.17, x + 0.17), (5.45, 5.79), (0, 0.16), OAK2)
        for way in (-1, 1):
            s.beam(
                (x + way * 0.08, 5.62, HIGH - 1.35),
                (x + way * 0.8, 5.62, HIGH - 0.52),
                0.12,
                0.14,
                OAK2,
                (0, 1, 0),
            )


def pit(s):
    x0, x1, y0, y1, z = PIT
    s.face(outside.GRAVEL, (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
    for a, b in (
        ((x0, y0), (x0, y1)),
        ((x0, y1), (x1, y1)),
        ((x1, y1), (x1, y0)),
        ((x1, y0), (x0, y0)),
    ):
        s.face(outside.STONE, (*a, z), (*b, z), (*b, 0.02), (*a, 0.02))
    rim = 0.14
    for x in ((x0 - rim, x0), (x1, x1 + rim)):
        s.box(x, (y0 - rim, y1 + rim), (0.0, 0.1), OAK2)
    for y in ((y0 - rim, y0), (y1, y1 + rim)):
        s.box((x0, x1), y, (0.0, 0.1), OAK2)
    rail = [
        (x0 - 0.3, y0 - 0.35),
        (x1 + 0.3, y0 - 0.35),
        (x1 + 0.3, y1 + 0.4),
        (x0 - 0.3, y1 + 0.4),
    ]
    for a, b in zip(rail, [*rail[1:], rail[0]], strict=True):  # a rail of pipe round it
        n = max(2, round(math.dist(a, b) / 1.4))
        for k in range(n):
            x, y = (a[i] + (b[i] - a[i]) * k / n for i in (0, 1))
            s.rod((x, y, 0), (x, y, 1.02), 0.024, GREEN, 8)
            s.turned((x, y, 0.02), (x, y, 0.06), [(0, 0.06), (0.04, 0.06), (0.04, 0)], GREEN, 8)
        for z in (0.52, 1.02):
            s.rod((*a, z), (*b, z), 0.021, GREEN, 8)


def turning(s, name, origin, c, axis, degrees):
    """What is added next turns about the axle through `c`, there and back with the model boat."""
    x, y, z = s.at(*c)
    s.m.named(
        f"MOVE_{KEY}_{name}",
        {
            "move": {
                "id": KEY,
                "building": KEY,
                "kind": "swing",
                "axis": [round(v, 6) for v in s.way(*axis)],
                "open": degrees,
                "hinge": [round(x + origin[0], 4), round(y + origin[1], 4), round(z, 4)],
                "seconds": SECONDS,
                "rest": REST,
            }
        },
    )


def teeth(s, x, c, r, n, mat, turn=0.0):
    """The teeth of a gear whose axle runs along the front."""
    step = 2 * math.pi / n
    for k in range(n):
        t = (k + turn) * step
        spot = lambda u, q: (c[0] + q * math.cos(t + u), c[1] + q * math.sin(t + u))  # noqa: E731, B023
        out = [
            spot(-0.27 * step, r - 0.01),
            spot(0.27 * step, r - 0.01),
            spot(0.14 * step, r + 0.07),
            spot(-0.14 * step, r + 0.07),
        ]
        s.bar([(x[0], *q) for q in out], [(x[1], *q) for q in out], mat)


def drum(s, origin):
    x0, x1, y, z, r = DRUM
    whole = 540
    ratio = TEETH / SMALL
    big, small = 1.3, 1.3 / ratio
    turning(s, "drum", origin, (0, y, z), (1, 0, 0), whole)
    coils, long = 32, x1 - x0 - 0.2
    wave = [
        (0.1 + long * (k + q) / coils, r + lift)
        for k in range(coils)
        for q, lift in ((0.0, -0.05), (0.3, 0.0), (0.7, 0.0))
    ]
    s.turned(
        (x0, y, z), (x1, y, z), [(0.1, 0), *wave, (0.1 + long, r - 0.05), (0.1 + long, 0)], ROPE, 32
    )
    for x in (x0, x1 - 0.1):
        s.turned(
            (x, y, z),
            (x + 0.1, y, z),
            [(0, r - 0.2), (0, r + 0.12), (0.1, r + 0.12), (0.1, r - 0.2), (0, r - 0.2)],
            IRON,
            40,
        )
        for k in range(8):
            t = 2 * math.pi * k / 8
            v = (math.cos(t), math.sin(t))
            s.beam(
                (x + 0.05, y + 0.12 * v[0], z + 0.12 * v[1]),
                (x + 0.05, y + (r - 0.15) * v[0], z + (r - 0.15) * v[1]),
                0.12,
                0.07,
                IRON,
                (1, 0, 0),
            )
    s.rod((14.35, y, z), (18.7, y, z), 0.075, WORN, 14)
    s.wheel((17.78, y, z), (1, 0, 0), big, 0.16, RED, 0.13, 0.2, 8, 40)
    teeth(s, (17.7, 17.86), (y, z), big, TEETH, IRON)
    y2 = y + big + small + 0.065
    turning(s, "pinion", origin, (0, y2, z), (1, 0, 0), -whole * ratio)
    s.rod((17.7, y2, z), (17.86, y2, z), small, IRON, 20)
    teeth(s, (17.7, 17.86), (y2, z), small, SMALL, IRON, 0.5)
    s.rod((17.35, y2, z), (19.75, y2, z), 0.05, WORN, 12)
    s.wheel((19.35, y2, z), (1, 0, 0), 0.62, 0.2, RED, 0.08, 0.13, 6, 32)
    s.m.named(None)
    for x in (14.55, 18.5):  # the frames that carry the drum's axle
        s.box((x - 0.12, x + 0.12), (1.5, 5.35), (0, 0.22), OAK2)
        for way in (-1, 1):
            s.beam(
                (x, y + way * 1.35, 0.2), (x, y + way * 0.24, z - 0.12), 0.2, 0.22, OAK, (0, 1, 0)
            )
        s.box((x - 0.13, x + 0.13), (y - 0.42, y + 0.42), (z - 0.24, z - 0.06), OAK2)
        bearing(s, x, y, z)
    for x in (18.5, 19.68):
        s.box((x - 0.1, x + 0.1), (y2 - 0.13, y2 + 0.13), (0, z - 0.06), OAK)
        s.box((x - 0.14, x + 0.14), (y2 - 0.3, y2 + 0.3), (0, 0.12), OAK2)
        bearing(s, x, y2, z)
    for dx in outside.ROPES:  # the ropes that come down through the roof
        x = outside.TRACK + dx
        y1 = outside.SHEAVE[0] + outside.SHEAVE[2]
        s.rod((x, y1, z), (x, y1, HIGH), 0.028, ROPE, 8)
    s.box(
        (outside.TRACK - 0.5, outside.TRACK + 0.5), (2.05, 2.65), (HIGH - 0.05, HIGH - 0.01), DARK
    )


def bearing(s, x, y, z):
    s.box((x - 0.1, x + 0.1), (y - 0.2, y + 0.2), (z - 0.08, z + 0.02), IRON)
    s.turned(
        (x - 0.09, y, z),
        (x + 0.09, y, z),
        [(0, 0.05), (0, 0.13), (0.18, 0.13), (0.18, 0.05), (0, 0.05)],
        IRON,
        16,
    )
    for way in (-1, 1):
        s.rod((x, y + way * 0.165, z), (x, y + way * 0.165, z + 0.06), 0.022, WORN, 6)
    s.turned(
        (x, y, z + 0.12),
        (x, y, z + 0.22),
        [(0, 0.03), (0.05, 0.03), (0.05, 0.045), (0.1, 0.045), (0.1, 0)],
        BRASS,
        10,
    )


def steering(s):
    """The hand wheel on its post, with a stay on three sides, and the timber frame of the gear that
    it turned."""
    x, y = 13.0, 3.3
    s.turned(
        (x, y, 0.02),
        (x, y, 1.12),
        [
            (0, 0.17),
            (0.03, 0.17),
            (0.05, 0.06),
            (0.1, 0.045),
            (0.95, 0.045),
            (0.97, 0.1),
            (1.03, 0.1),
            (1.03, 0),
        ],
        IRON,
        16,
    )
    s.turned(
        (x, y, 1.02),
        (x, y, 1.12),
        [(0, 0), (0, 0.46), (0.07, 0.46), (0.1, 0.43), (0.1, 0)],
        WORN,
        32,
    )
    for t in (0.5, 2.6, 4.7):
        s.rod(
            (x + 0.42 * math.cos(t), y + 0.42 * math.sin(t), 0.02),
            (x + 0.05 * math.cos(t), y + 0.05 * math.sin(t), 0.92),
            0.014,
            IRON,
            6,
        )
    t = 2.2
    a = (x + 0.4 * math.cos(t), y + 0.4 * math.sin(t))
    s.rod((*a, 1.1), (*a, 1.17), 0.018, IRON, 8)
    s.turned(
        (*a, 1.16),
        (*a, 1.34),
        [(0, 0), (0, 0.022), (0.08, 0.034), (0.16, 0.026), (0.18, 0)],
        OAK,
        12,
    )
    f = s.inner((13.0, 1.75, 0), turn=0)
    for e in (-0.42, 0.42):
        for way in (-1, 1):
            f.beam((e, way * 0.42, 0.06), (e, way * 0.13, 1.3), 0.11, 0.13, OAK2, (1, 0, 0))
        f.box((e - 0.07, e + 0.07), (-0.55, 0.55), (0, 0.1), OAK2)
        f.box((e - 0.07, e + 0.07), (-0.24, 0.24), (1.28, 1.42), OAK)
        f.box((e - 0.05, e + 0.05), (-0.09, 0.09), (1.42, 1.5), IRON)
    f.rod((-0.62, 0, 1.52), (0.72, 0, 1.52), 0.03, WORN, 10)
    f.wheel((0, 0, 1.52), (1, 0, 0), 0.34, 0.07, IRON, 0.05, 0.07, 5, 24)
    teeth(f, (-0.035, 0.035), (0, 1.52), 0.34, 28, IRON)
    f.beam((0.7, 0, 1.52), (0.7, 0.24, 1.78), 0.03, 0.05, IRON, (1, 0, 0))
    f.rod((0.7, 0.24, 1.78), (0.9, 0.24, 1.78), 0.025, OAK, 10)


def desk(q):
    """A clerk's desk against a wall: `q` with y into the wall."""
    q.box((-1.05, 1.05), (-0.75, 0), (0.78, 0.82), OAK)
    q.box((-1.0, 1.0), (-0.7, 0), (0.6, 0.78), OAK2)
    for x in (-0.95, 0.95):
        for y in (-0.66, -0.05):
            q.box((x - 0.04, x + 0.04), (y - 0.04, y + 0.04), (0, 0.6), OAK2)
    for x in (-0.5, 0.5):
        q.box((x - 0.4, x + 0.4), (-0.715, -0.7), (0.63, 0.75), OAK)
        q.rod((x, -0.75, 0.69), (x, -0.7, 0.69), 0.018, BRASS, 8)
    for x in (0.2, 0.54, 0.88):  # pigeonholes with letters
        q.box((x - 0.01, x + 0.01), (-0.28, 0), (0.82, 1.42), OAK2)
    for k in range(4):
        q.box((0.2, 0.88), (-0.28, 0), (0.82 + 0.193 * k, 0.835 + 0.193 * k), OAK2)
    q.box((0.2, 0.88), (-0.02, 0), (0.82, 1.42), DARK)
    for i in range(2):
        for j in range(3):
            for k in range(3 + (i + j) % 3):
                x, z = 0.24 + 0.34 * i + 0.045 * k, 0.835 + 0.193 * j
                q.box(
                    (x, x + 0.018),
                    (-0.24, -0.04),
                    (z, z + 0.12 + 0.03 * math.sin(3 * k + j)),
                    PAPER,
                )
    for x, y, turn, n in ((-0.55, -0.4, 8, 5), (-0.1, -0.5, -12, 2), (-0.62, -0.15, 30, 3)):
        o = q.inner((x, y, 0.82), turn=turn)
        o.box((-0.15, 0.15), (-0.105, 0.105), (0, 0.006 * n), PAPER)
    lamp(q, -0.22, -0.2, 0.82)
    for x in (0.02, 0.1):
        q.turned(
            (x, -0.14, 0.82),
            (x, -0.14, 0.93),
            [(0, 0), (0, 0.028), (0.06, 0.028), (0.08, 0.012), (0.11, 0.012), (0.11, 0)],
            INK,
            10,
        )


def lamp(q, x, y, z):
    """An oil lamp of brass with a round shade of glass and a chimney."""
    q.turned(
        (x, y, z),
        (x, y, z + 0.2),
        [
            (0, 0),
            (0, 0.07),
            (0.02, 0.07),
            (0.04, 0.025),
            (0.08, 0.025),
            (0.1, 0.06),
            (0.15, 0.06),
            (0.18, 0.03),
            (0.2, 0.03),
            (0.2, 0),
        ],
        BRASS,
        16,
    )
    q.turned(
        (x, y, z + 0.2),
        (x, y, z + 0.46),
        [(0, 0), (0, 0.035), (0.05, 0.06), (0.09, 0.055), (0.14, 0.026), (0.26, 0.022), (0.26, 0)],
        GLOW,
        16,
    )


def chair(q):
    q.turned(
        (0, 0, 0.42),
        (0, 0, 0.47),
        [(0, 0), (0, 0.19), (0.03, 0.22), (0.05, 0.21), (0.05, 0)],
        OAK,
        20,
    )
    for x, y in ((-0.15, -0.14), (0.15, -0.14), (-0.14, 0.14), (0.14, 0.14)):
        q.rod((x * 1.35, y * 1.35, 0), (x, y, 0.43), 0.018, OAK2, 8)
    for y in (-0.17, 0.17):
        q.rod((-0.18, y, 0.17), (0.18, y, 0.17), 0.011, OAK2, 6)
    bow = [
        (0.24 * math.cos(t), 0.22 * math.sin(t) - 0.02)
        for t in (math.pi * (1 + k / 8) for k in range(9))
    ]
    for k, (a, b) in enumerate(zip(bow, bow[1:], strict=False)):
        q.beam((*a, 0.78), (*b, 0.78), 0.05, 0.035 + 0.08 * math.sin(math.pi * (k + 0.5) / 8), OAK)
        q.rod((a[0] * 0.8, a[1] * 0.8, 0.45), (*a, 0.78), 0.009, OAK2, 6)
    q.rod((bow[-1][0] * 0.8, bow[-1][1] * 0.8, 0.45), (*bow[-1], 0.78), 0.009, OAK2, 6)


def stove(s, x, y):
    s.box((x - 0.45, x + 0.45), (y - 0.45, y + 0.45), (0.02, 0.06), outside.SLATE)
    for t in (0.6, 2.7, 4.8):
        s.rod(
            (x + 0.22 * math.cos(t), y + 0.22 * math.sin(t), 0.06),
            (x + 0.18 * math.cos(t), y + 0.18 * math.sin(t), 0.24),
            0.02,
            IRON,
            6,
        )
    s.turned(
        (x, y, 0.22),
        (x, y, 1.12),
        [
            (0, 0),
            (0, 0.2),
            (0.06, 0.24),
            (0.16, 0.24),
            (0.18, 0.2),
            (0.34, 0.25),
            (0.52, 0.27),
            (0.68, 0.24),
            (0.72, 0.28),
            (0.76, 0.28),
            (0.8, 0.2),
            (0.86, 0.11),
            (0.9, 0.09),
            (0.9, 0),
        ],
        IRON,
        24,
    )
    s.rod((x, y, 1.1), (x, y, HIGH), 0.075, IRON, 14)
    for z in (1.9, 2.8):
        s.turned(
            (x, y, z),
            (x, y, z + 0.04),
            [(0, 0.075), (0, 0.088), (0.04, 0.088), (0.04, 0.075)],
            IRON,
            14,
        )
    s.box((x + 0.24, x + 0.28), (y - 0.1, y + 0.1), (0.62, 0.8), WORN)
    s.box((x + 0.35, x + 0.75), (y + 0.75, y + 1.05), (0.02, 0.06), IRON)


def model(s, origin):
    """The plane at one to fifteen on a table: a hill, two tracks, water at its foot and its head,
    and a boat in its car that climbs."""
    x0, x1, y0, y1, z = TABLE
    s.box((x0, x1), (y0, y1), (z - 0.05, z), OAK)
    s.box((x0 + 0.08, x1 - 0.08), (y0 + 0.08, y1 - 0.08), (z - 0.16, z - 0.05), OAK2)
    for x in (x0 + 0.16, (x0 + x1) / 2, x1 - 0.16):
        for y in (y0 + 0.16, y1 - 0.16):
            s.turned(
                (x, y, 0.02),
                (x, y, z - 0.05),
                [
                    (0, 0.035),
                    (0.1, 0.05),
                    (0.5, 0.04),
                    (0.62, 0.055),
                    (0.7, 0.055),
                    (0.79, 0.055),
                    (0.79, 0),
                ],
                OAK2,
                12,
            )
    foot, head, rise = x0 + 0.55, x1 - 0.85, 0.52
    mid, half = (y0 + y1) / 2, (y1 - y0) / 2 - 0.05
    lean = math.atan2(rise, head - foot)
    # the hill: a side seen from the front, drawn out over the table's depth
    side = [
        (x0 + 0.05, z),
        (x1 - 0.05, z),
        (x1 - 0.05, z + rise + 0.03),
        (head, z + rise + 0.03),
        (foot, z + 0.03),
        (x0 + 0.05, z + 0.03),
    ]
    s.bar([(x, mid - half, h) for x, h in side], [(x, mid + half, h) for x, h in side], HILL)
    for a, b, h in (
        (x0 + 0.1, foot - 0.02, z + 0.034),
        (head + 0.05, x1 - 0.42, z + rise + 0.034),
    ):  # water
        s.box((a, b), (mid - 0.32, mid + 0.32), (h - 0.01, h), WATER)
        for y in (mid - 0.35, mid + 0.32):
            s.box((a, b), (y, y + 0.03), (h - 0.01, h + 0.015), outside.SLATE)
    k = 1 / 15
    long = math.hypot(head - foot, rise)
    ways = []
    for y in (mid - 0.18, mid + 0.18):
        # x of the frame looks to the front, y up the hill
        t = s.inner((foot, y, z + 0.055), k, turn=-90, lean=math.degrees(lean))
        ways.append(t)
        far = long / k
        for e in (-GAUGE, GAUGE):
            t.box((e - 0.07, e + 0.07), (0, far), (-0.12, 0), WORN)
        n = round(far / 1.3)
        for j in range(n):
            q = far * (j + 0.5) / n
            t.box((-2.45, 2.45), (q - 0.17, q + 0.17), (-0.36, -0.12), OAK2)
        t.rod((0, 0.5, 0.35), (0, far, 0.35), 0.05, ROPE, 5)
    house(s, x1 - 0.23, mid, z + rise + 0.03)
    t = ways[0]
    span = long / k - 13.2
    a, b = t.at(0, 0, 0), t.at(0, span, 0)
    s.m.named(
        f"MOVE_{KEY}_boat",
        {
            "move": {
                "id": KEY,
                "building": KEY,
                "kind": "slide",
                "travel": [round(b[i] - a[i], 4) for i in range(3)],
                "seconds": SECONDS,
                "rest": REST,
            }
        },
    )
    c = t.inner((0, 0.6, 0))
    car(c, False)
    boat(c.inner((0, 0.2, SEAT)), False)
    s.m.named(None)
    plate = Wall(s.m, s.at(x0, mid - half, 0)[:2], s.at(x1, mid - half, 0)[:2], {"ink": PAPER})
    letters.write(plate, "Plane 11 east", 0.09, x1 - x0 - 0.62, s.o[2] + z + 0.2, "ink", 0.004)
    letters.write(plate, "Bloomfield", 0.06, x1 - x0 - 0.62, s.o[2] + z + 0.09, "ink", 0.004)


def house(s, x, y, z):
    """The engine house of the model, its gable to the track."""
    s.box((x - 0.14, x + 0.14), (y - 0.3, y + 0.3), (z, z + 0.24), outside.QUOIN)
    s.bar(
        [(x - 0.17, y - 0.33, z + 0.24), (x + 0.17, y - 0.33, z + 0.24), (x, y - 0.33, z + 0.4)],
        [(x - 0.17, y + 0.33, z + 0.24), (x + 0.17, y + 0.33, z + 0.24), (x, y + 0.33, z + 0.4)],
        DARK,
    )
    for e in (-0.18, 0.18):
        s.box((x - 0.145, x - 0.14), (y + e - 0.05, y + e + 0.05), (z + 0.02, z + 0.16), INK)


def slope(q):
    """The top of the reading desk."""
    return q.inner((0, 0, 1.0), lean=28)


def holder(q):
    """The little block on the desk in which the card stands, leaning back to one who comes near."""
    return q.inner((0, 0.02, 1.03), lean=72)


def stand(q):
    """A reading desk with a slope, for one who comes in by the door."""
    for x in (-0.26, 0.26):
        q.box((x - 0.035, x + 0.035), (-0.05, 0.05), (0, 1.0), OAK2)
        q.box((x - 0.045, x + 0.045), (-0.25, 0.25), (0, 0.07), OAK2)
    q.box((-0.24, 0.24), (-0.02, 0.02), (0.28, 0.36), OAK)
    t = slope(q)
    t.box((-0.42, 0.42), (-0.28, 0.28), (-0.03, 0.02), OAK)
    t.box((-0.42, 0.42), (-0.28, -0.25), (0.02, 0.05), OAK2)
    q.box((-0.045, 0.045), (-0.015, 0.075), (1.0, 1.05), DARK)
    holder(q).box((-0.025, 0.025), (-0.01, 0.07), (0.016, 0.022), DARK)  # what the card leans on


def drawing(s):
    """The canal's climb out of Newark as a line on a board, on the wall behind the reading desk.
    UNVERIFIED: the shape of the line between its planes and locks."""
    low = s.o[2]
    mats = {"paper": PAPER, "ink": INK, "line": LINE, "wood": OAK2}
    w = Wall(s.m, s.at(4.9, N1, 0)[:2], s.at(8.9, N1, 0)[:2], mats)
    z0, z1 = low + 1.4, low + 3.0
    doorway.lump(w, (0.0, 4.0), (z0, z1), (0, 0.03), "paper")
    for a, b, c, d in (
        (-0.06, 4.06, z0 - 0.06, z0),
        (-0.06, 4.06, z1, z1 + 0.06),
        (-0.06, 0, z0, z1),
        (4, 4.06, z0, z1),
    ):
        doorway.lump(w, (a, b), (c, d), (0, 0.05), "wood")
    letters.write(w, "UP THE HILL BY ROPE", 0.17, 2.0, z1 - 0.32, "ink", 0.034)
    line = [
        (0.25, 0.22),
        (0.95, 0.22),
        (1.12, 0.3),
        (1.6, 0.3),
        (2.3, 0.78),
        (3.1, 0.78),
        (3.18, 0.84),
        (3.75, 0.84),
    ]
    for (a, c), (b, d) in zip(line, line[1:], strict=False):  # the canal, its plane in red
        steep = d - c > 0.2
        half = 0.022 if steep else 0.014
        w.m.poly(
            [
                w.at(a, z0 + c - half, 0.034),
                w.at(b, z0 + d - half, 0.034),
                w.at(b, z0 + d + half, 0.034),
                w.at(a, z0 + c + half, 0.034),
            ],
            mats["line" if steep else "ink"],
        )
        w.m.poly(
            [
                w.at(a, z0 + 0.08, 0.032),
                w.at(b, z0 + 0.08, 0.032),
                w.at(b, z0 + d, 0.032),
                w.at(a, z0 + c, 0.032),
            ],
            HATCH,
        )
    letters.write(w, "Newark", 0.085, 0.55, z0 + 0.32, "ink", 0.034)
    letters.write(w, "Plane 11 east", 0.085, 1.42, z0 + 0.62, "ink", 0.034)
    letters.write(w, "Bloomfield", 0.085, 2.72, z0 + 0.88, "ink", 0.034)


def stores(s):
    """What lies about in such a house."""
    for x, y in ((1.0, 1.2), (1.72, 0.95)):
        staves(s, x, y)
    for k in range(5):  # a coil of rope on the floor
        ring(s, (13.0, 8.5, 0.05 + 0.055 * k), 0.42 - 0.012 * (k % 2), 0.03, ROPE, 20)
        ring(s, (13.0, 8.5, 0.05 + 0.055 * k), 0.35, 0.03, ROPE, 18)
    s.box((E1 - 0.05, E1), (6.3, 9.0), (1.55, 1.67), OAK2)  # poles and tools on the east wall
    for k, (y, long, mat) in enumerate(
        ((6.5, 2.7, OAK), (6.85, 2.9, OAK2), (7.3, 1.5, OAK), (7.75, 1.55, OAK2), (8.3, 1.3, OAK))
    ):
        x = E1 - 0.2
        s.rod((x - 0.22, y, 0.03), (E1 - 0.075, y + 0.03 * k, long * 0.985), 0.017, mat, 8)
        if k < 2:  # boat hooks
            s.rod(
                (E1 - 0.075, y + 0.03 * k, long * 0.98),
                (E1 - 0.06, y + 0.03 * k, long + 0.14),
                0.012,
                IRON,
                6,
            )
            s.rod(
                (E1 - 0.065, y + 0.03 * k, long + 0.02),
                (E1 - 0.12, y + 0.03 * k + 0.05, long + 0.08),
                0.01,
                IRON,
                6,
            )
        elif k < 4:  # shovels
            s.beam((x - 0.22, y, 0.02), (x - 0.17, y, 0.34), 0.22, 0.012, IRON, (1, 0, 0))
        else:
            s.box((x - 0.27, x - 0.17), (y - 0.2, y + 0.2), (0.02, 0.09), IRON)
    q = s.inner((16.2, 8.75, 0))  # a work bench with a vice
    q.box((-1.3, 1.3), (-0.35, 0.6), (0.82, 0.89), OAK)
    for x in (-1.15, 1.15):
        for y in (-0.27, 0.5):
            q.box((x - 0.05, x + 0.05), (y - 0.05, y + 0.05), (0, 0.82), OAK2)
    q.box((-1.15, 1.15), (-0.27, 0.5), (0.2, 0.24), OAK2)
    q.box((0.7, 0.86), (-0.42, -0.1), (0.89, 0.97), IRON)
    q.box((0.68, 0.88), (-0.42, -0.36), (0.93, 1.09), IRON)
    q.box((0.68, 0.88), (-0.31, -0.25), (0.93, 1.09), IRON)
    q.rod((0.78, -0.62, 0.99), (0.78, -0.3, 0.99), 0.016, WORN, 8)
    q.rod((0.68, -0.6, 0.99), (0.88, -0.6, 0.99), 0.008, WORN, 6)
    q.box((-0.9, -0.35), (0.05, 0.35), (0.89, 1.1), GREEN)
    for x, y in ((-0.1, 0.1), (0.05, 0.25), (0.2, 0.12)):
        q.turned(
            (x, y, 0.89),
            (x, y, 1.07),
            [(0, 0), (0, 0.05), (0.13, 0.05), (0.18, 0.012), (0.18, 0)],
            BRASS,
            12,
        )
    s.box((0.36, 0.78), (2.4, 4.3), (0.42, 0.47), OAK)  # a bench along the west wall
    for y in (2.55, 4.1):
        s.box((0.4, 0.74), (y, y + 0.05), (0, 0.42), OAK2)


def staves(s, x, y):
    prof = [
        (0, 0),
        (0, 0.24),
        (0.2, 0.285),
        (0.42, 0.3),
        (0.64, 0.285),
        (0.84, 0.24),
        (0.84, 0.215),
        (0.8, 0.215),
        (0.8, 0),
    ]
    s.turned((x, y, 0.02), (x, y, 0.86), prof, OAK2, 20)
    for z, r in ((0.08, 0.262), (0.26, 0.297), (0.6, 0.297), (0.78, 0.262)):
        s.turned(
            (x, y, 0.02 + z - 0.02),
            (x, y, 0.02 + z + 0.02),
            [(0, r - 0.02), (0, r), (0.04, r), (0.04, r - 0.02)],
            IRON,
            20,
        )


def lamps(s):
    """Lanterns on hooks under the beams."""
    for x, y in ((6.9, 4.6), (11.7, 4.6), (16.2, 7.2), (2.9, 6.9)):
        z = 2.75
        s.rod((x, y, z + 0.34), (x, y, HIGH), 0.008, IRON, 6)
        s.turned(
            (x, y, z),
            (x, y, z + 0.36),
            [(0, 0), (0, 0.1), (0.05, 0.1), (0.07, 0.06), (0.07, 0)],
            IRON,
            14,
        )
        s.turned(
            (x, y, z + 0.07),
            (x, y, z + 0.25),
            [(0, 0), (0, 0.055), (0.07, 0.08), (0.13, 0.07), (0.18, 0.05), (0.18, 0)],
            GLOW,
            14,
        )
        s.turned(
            (x, y, z + 0.25),
            (x, y, z + 0.36),
            [(0, 0), (0, 0.12), (0.02, 0.12), (0.06, 0.05), (0.11, 0.03), (0.11, 0)],
            IRON,
            14,
        )
        for t in (0.4, 2.5, 4.6):
            s.rod(
                (x + 0.09 * math.cos(t), y + 0.09 * math.sin(t), z + 0.04),
                (x + 0.1 * math.cos(t), y + 0.1 * math.sin(t), z + 0.26),
                0.006,
                IRON,
                5,
            )
